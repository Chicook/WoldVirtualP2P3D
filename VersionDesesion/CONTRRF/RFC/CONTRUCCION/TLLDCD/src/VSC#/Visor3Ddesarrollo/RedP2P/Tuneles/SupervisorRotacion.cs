using System;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>
    /// Orquestador de la rotación para un slot (p. ej. <c>webnodo</c> o <c>mundo</c>).
    /// Porta el <c>SupervisorRotacion</c> de TNLC# sobre el catálogo vivo y el registro de
    /// procesos del visor. Flujo:
    /// <list type="number">
    ///   <item>Pide al rotador el siguiente proveedor (saltando cuarentenas).</item>
    ///   <item>Adquiere el turno del proveedor y lanza el proceso.</item>
    ///   <item>Espera la URL y hace un health-check inicial.</item>
    ///   <item>Solo entonces publica la URL (evento para la UI).</item>
    ///   <item>Vigila el proceso y la salud; renueva por tiempo o rota por fallo.</item>
    /// </list>
    /// El <c>429</c> provoca cuarentena inmediata del proveedor (respetando <c>Retry-After</c>),
    /// nunca se trata como salud OK (E3).
    /// </summary>
    public sealed class SupervisorRotacion : IDisposable
    {
        public const string SlotPredeterminado = "webnodo";

        private const string CausaProceso = "proceso-terminado";
        private const string CausaRenovacion = "limite-tiempo";
        private const string CausaSinUrl = "sin-url";
        private const string CausaLimite429 = "limite-429";

        private readonly RotadorTuneles _rotador;
        private readonly GestorProcesosTunel _gestor;
        private readonly VerificadorSalud _salud;
        private readonly TimeSpan _intervaloSalud;
        private readonly int _fallosSaludParaRotar;
        private readonly string _slot;
        private readonly object _sync = new();

        private string? _urlActual;
        private string? _proveedorActual;
        private bool _disposed;

        public SupervisorRotacion(
            RotadorTuneles rotador,
            GestorProcesosTunel? gestor = null,
            VerificadorSalud? salud = null,
            string slot = SlotPredeterminado,
            TimeSpan? intervaloSalud = null,
            int fallosSaludParaRotar = 3)
        {
            _rotador = rotador ?? throw new ArgumentNullException(nameof(rotador));
            _slot = string.IsNullOrWhiteSpace(slot) ? SlotPredeterminado : slot;
            _gestor = gestor ?? new GestorProcesosTunel(_slot);
            _salud = salud ?? new VerificadorSalud();
            _intervaloSalud = intervaloSalud ?? TimeSpan.FromSeconds(20);
            _fallosSaludParaRotar = Math.Max(1, fallosSaludParaRotar);
        }

        /// <summary>URL pública anunciada (null hasta que el health-check responde).</summary>
        public string? UrlActual { get { lock (_sync) return _urlActual; } }

        /// <summary>Nombre legible del proveedor activo.</summary>
        public string? ProveedorActual { get { lock (_sync) return _proveedorActual; } }

        /// <summary>Se dispara solo cuando la URL ya pasó el health-check (slot, url, degradado).</summary>
        public event Action<string, string, bool>? UrlPublicada;

        /// <summary>Se dispara en cada cambio o renovación de proveedor.</summary>
        public event Action<EventoRotacion>? RotacionOcurrida;

        /// <summary>Se dispara cuando la URL publicada deja de servir (slot, causa).</summary>
        public event Action<string, string>? TunelCaido;

        /// <summary>
        /// Bucle principal. Se mantiene hasta cancelación. No vuelve a lanzar excepciones de red:
        /// los fallos se convierten en rotaciones.
        /// </summary>
        public async Task EjecutarAsync(int puertoLocal, CancellationToken token)
        {
            TunelLog.Info($"[Rotacion/{_slot}] Supervisor iniciado en el puerto {puertoLocal}.");
            TunnelProcessRegistry.BarrerHuerfano(_slot);

            ProveedorTunel? objetivo = _rotador.Siguiente(null);
            int vueltasSinProveedor = 0;

            while (!token.IsCancellationRequested)
            {
                try
                {
                    if (objetivo is null)
                    {
                        TimeSpan espera = _rotador.EsperaAntesDeReintentar(++vueltasSinProveedor);
                        TunelLog.Info($"[Rotacion/{_slot}] Todos los proveedores en cuarentena; reintento en {espera.TotalSeconds:F0} s.");
                        await Task.Delay(espera, token).ConfigureAwait(false);
                        objetivo = _rotador.Siguiente(null);
                        continue;
                    }

                    vueltasSinProveedor = 0;

                    IDisposable? turno = null;
                    SesionTunel? sesion = null;

                    try
                    {
                        turno = await CatalogoProveedoresTunel.AdquirirTurnoAsync(
                            objetivo.Clave, TimeSpan.FromSeconds(10), token).ConfigureAwait(false);

                        if (turno is null)
                        {
                            TunelLog.Info($"[Rotacion/{_slot}] Sin turno para {objetivo.Clave}; se prueba otro proveedor.");
                            objetivo = _rotador.Siguiente(objetivo.Clave);
                            continue;
                        }

                        sesion = await _gestor.IniciarAsync(objetivo, puertoLocal, token).ConfigureAwait(false);

                        if (sesion is null)
                        {
                            objetivo = FallarYRotar(objetivo, CausaSinUrl);
                            await EsperaRotacionAsync(token).ConfigureAwait(false);
                            continue;
                        }

                        ResultadoSalud saludInicial = await SaludInicialConGraciaAsync(
                            sesion.Url, objetivo.EsCloudflare, token).ConfigureAwait(false);

                        if (!saludInicial.Ok)
                        {
                            TunelLog.Info($"[Rotacion/{_slot}] Health-check inicial falló ({saludInicial.Motivo}); no se anuncia {sesion.Url}.");
                            objetivo = FallarYRotar(objetivo, "health-inicial:" + saludInicial.Motivo, saludInicial);
                            await EsperaRotacionAsync(token).ConfigureAwait(false);
                            continue;
                        }

                        _rotador.RegistrarExito(objetivo.Clave);
                        _rotador.MarcarActivo(objetivo.Clave);
                        Publicar(sesion.Url, objetivo);

                        var (causa, ultimaSalud) = await VigilarAsync(sesion, objetivo, token).ConfigureAwait(false);

                        if (causa is null) break; // cancelado

                        _rotador.LimpiarActivo();
                        LimpiarUrl();
                        TunelCaido?.Invoke(_slot, causa);

                        if (causa == CausaRenovacion)
                        {
                            // Renovar = reconectar el MISMO proveedor con URL nueva.
                            TunelLog.Info($"[Rotacion/{_slot}] Renovación por tiempo de {objetivo.Clave} antes del corte.");
                            EmitirRotacion(objetivo.Clave, objetivo.Clave, CausaRenovacion);
                            objetivo = _rotador.PorClave(objetivo.Clave) ?? _rotador.Siguiente(null);
                        }
                        else
                        {
                            objetivo = FallarYRotar(objetivo, causa, ultimaSalud);
                            await EsperaRotacionAsync(token).ConfigureAwait(false);
                        }
                    }
                    finally
                    {
                        if (sesion is not null)
                            await sesion.DisposeAsync().ConfigureAwait(false);
                        turno?.Dispose();
                    }
                }
                catch (OperationCanceledException)
                {
                    break;
                }
                catch (Exception ex)
                {
                    TunelLog.Error($"[Rotacion/{_slot}] Error inesperado en el supervisor: {ex.Message}");
                    try { await Task.Delay(TimeSpan.FromSeconds(5), token).ConfigureAwait(false); }
                    catch (OperationCanceledException) { break; }
                }
            }

            _rotador.LimpiarActivo();
            LimpiarUrl();
            TunelLog.Info($"[Rotacion/{_slot}] Supervisor de rotación detenido.");
        }

        /// <summary>
        /// Health-check inicial con gracia de propagación DNS para subdominios recién creados
        /// (*.trycloudflare.com): hasta 45 s de reintentos solo mientras el motivo sea dns-pendiente.
        /// </summary>
        private async Task<ResultadoSalud> SaludInicialConGraciaAsync(
            string url, bool esCloudflare, CancellationToken token)
        {
            var inicio = DateTimeOffset.UtcNow;
            while (true)
            {
                ResultadoSalud r = await _salud.ComprobarAsync(url, token).ConfigureAwait(false);
                if (r.Ok || !esCloudflare || r.Motivo != "dns-pendiente" ||
                    (DateTimeOffset.UtcNow - inicio).TotalSeconds >= 45)
                    return r;
                await Task.Delay(TimeSpan.FromSeconds(5), token).ConfigureAwait(false);
            }
        }

        /// <summary>
        /// Vigila la sesión publicada. Devuelve la causa del corte, o null si se canceló.
        /// Renueva por tiempo, detecta la muerte del proceso y tolera los fallos de salud
        /// configurados antes de rotar; el 429 rota de inmediato.
        /// </summary>
        private async Task<(string? Causa, ResultadoSalud? Salud)> VigilarAsync(
            SesionTunel sesion,
            ProveedorTunel proveedor,
            CancellationToken token)
        {
            int fallosSalud = 0;

            while (!token.IsCancellationRequested)
            {
                if (sesion.HaTerminado) return (CausaProceso, null);

                if (_rotador.DebeRenovar(proveedor.Clave, sesion.Inicio))
                    return (CausaRenovacion, null);

                try
                {
                    await Task.Delay(_intervaloSalud, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException)
                {
                    return (null, null);
                }

                if (sesion.HaTerminado) return (CausaProceso, null);

                ResultadoSalud salud = await _salud.ComprobarAsync(sesion.Url, token).ConfigureAwait(false);

                if (salud.Ok)
                {
                    fallosSalud = 0;
                    continue;
                }

                if (salud.Motivo == CausaLimite429)
                    return ("salud:" + salud.Motivo, salud);

                fallosSalud++;
                TunelLog.Info($"[Rotacion/{_slot}] Health-check {fallosSalud}/{_fallosSaludParaRotar} falló: {salud.Motivo}.");

                if (fallosSalud >= _fallosSaludParaRotar)
                    return ("salud:" + salud.Motivo, salud);
            }

            return (null, null);
        }

        /// <summary>
        /// Registra el fallo, avanza al siguiente y emite el evento de rotación. El 429 entra
        /// en cuarentena inmediata con duración ≥ Retry-After; el resto usa el umbral del proveedor.
        /// </summary>
        private ProveedorTunel? FallarYRotar(ProveedorTunel proveedor, string causa, ResultadoSalud? salud = null)
        {
            bool cuarentena;
            if (salud is { Motivo: CausaLimite429 })
            {
                _rotador.PonerEnCuarentena(proveedor.Clave, causa, salud.RetryAfter);
                cuarentena = true;
            }
            else
            {
                cuarentena = _rotador.RegistrarFallo(proveedor.Clave, causa);
            }

            ProveedorTunel? siguiente = _rotador.Siguiente(proveedor.Clave);

            string causaFinal = cuarentena ? causa + " (cuarentena)" : causa;
            EmitirRotacion(proveedor.Clave, siguiente?.Clave ?? "(espera)", causaFinal);
            return siguiente;
        }

        private void EmitirRotacion(string anterior, string nueva, string causa)
        {
            try
            {
                RotacionOcurrida?.Invoke(
                    new EventoRotacion(DateTimeOffset.UtcNow, anterior, nueva, causa));
            }
            catch (Exception ex)
            {
                TunelLog.Error($"[Rotacion/{_slot}] Un suscriptor de rotación falló: {ex.Message}");
            }
        }

        private static async Task EsperaRotacionAsync(CancellationToken token)
        {
            await Task.Delay(CatalogoProveedoresTunel.ConJitter(2), token).ConfigureAwait(false);
        }

        private void Publicar(string url, ProveedorTunel proveedor)
        {
            lock (_sync)
            {
                _urlActual = url;
                _proveedorActual = proveedor.Nombre;
            }

            string modo = proveedor.EsCloudflare ? "Cloudflare Túnel" : "Modo degradado (SSH/agente gratuito)";
            TunelLog.Info($"[Rotacion/{_slot}] Túnel ACTIVO ({proveedor.Nombre}): {url} [{modo}]");

            try { UrlPublicada?.Invoke(_slot, url, !proveedor.EsCloudflare); }
            catch (Exception ex)
            {
                TunelLog.Error($"[Rotacion/{_slot}] Un suscriptor de URL falló: {ex.Message}");
            }
        }

        private void LimpiarUrl()
        {
            lock (_sync)
            {
                _urlActual = null;
                _proveedorActual = null;
            }
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            _salud.Dispose();
        }
    }
}