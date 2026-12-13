#nullable enable
using System;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Orquestador de la rotación para un slot (por ejemplo <c>webnodo</c> o <c>mundo</c>).
    ///
    /// Flujo:
    /// <list type="number">
    ///   <item>Pide al rotador el siguiente proveedor (saltando cuarentenas).</item>
    ///   <item>Adquiere el turno del proveedor y lanza el proceso.</item>
    ///   <item>Espera la URL y hace un health-check inicial.</item>
    ///   <item>Solo entonces publica la URL (evento para la UI).</item>
    ///   <item>Vigila el proceso y la salud; renueva por tiempo o rota por fallo.</item>
    /// </list>
    /// </summary>
    public sealed class SupervisorRotacion : IDisposable, IAsyncDisposable
    {
        public const string SlotPredeterminado = "webnodo";

        private const string CausaProceso = "proceso-terminado";
        private const string CausaRenovacion = "limite-tiempo";
        private const string CausaSinUrl = "sin-url";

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
            _gestor = gestor ?? new GestorProcesosTunel(
                mensaje => RegistroTunel.Escribir(_slot, mensaje));
            _salud = salud ?? new VerificadorSalud();
            _intervaloSalud = intervaloSalud ?? TimeSpan.FromSeconds(20);
            _fallosSaludParaRotar = Math.Max(1, fallosSaludParaRotar);
        }

        /// <summary>URL pública anunciada (null hasta que el health-check responde).</summary>
        public string? UrlActual { get { lock (_sync) return _urlActual; } }

        /// <summary>Nombre legible del proveedor activo.</summary>
        public string? ProveedorActual { get { lock (_sync) return _proveedorActual; } }

        /// <summary>Se dispara solo cuando la URL ya pasó el health-check.</summary>
        public event Action<string, string, bool>? UrlPublicada;   // slot, url, degradado

        /// <summary>Se dispara en cada cambio o renovación de proveedor.</summary>
        public event Action<EventoRotacion>? RotacionOcurrida;

        /// <summary>Se dispara cuando la URL publicada deja de servir.</summary>
        public event Action<string, string>? TunelCaido;           // slot, causa

        /// <summary>
        /// Bucle principal. Se mantiene hasta cancelación. No vuelve a lanzar excepciones de red:
        /// los fallos se convierten en rotaciones.
        /// </summary>
        public async Task EjecutarAsync(int puertoLocal, CancellationToken token)
        {
            RegistroTunel.Escribir(_slot, $"Supervisor de rotación iniciado en el puerto {puertoLocal}.");

            ProveedorTunel? objetivo = _rotador.Siguiente(null);
            int vueltasSinProveedor = 0;

            while (!token.IsCancellationRequested)
            {
                try
                {
                    if (objetivo is null)
                    {
                        TimeSpan espera = _rotador.EsperaAntesDeReintentar(++vueltasSinProveedor);
                        RegistroTunel.Escribir(_slot,
                            $"Todos los proveedores en cuarentena; reintento en {espera.TotalSeconds:F0} s.", "WARN");
                        await Task.Delay(espera, token).ConfigureAwait(false);
                        objetivo = _rotador.Siguiente(null);
                        continue;
                    }

                    vueltasSinProveedor = 0;

                    IDisposable? turno = null;
                    SesionTunel? sesion = null;

                    try
                    {
                        turno = await TurnoProveedor
                            .AdquirirAsync(objetivo.Clave, TimeSpan.FromSeconds(10), token)
                            .ConfigureAwait(false);

                        if (turno is null)
                        {
                            RegistroTunel.Escribir(_slot,
                                $"Sin turno para {objetivo.Clave}; se prueba otro proveedor.", "WARN");
                            objetivo = _rotador.Siguiente(objetivo.Clave);
                            continue;
                        }

                        sesion = await _gestor.IniciarAsync(objetivo, puertoLocal, token)
                            .ConfigureAwait(false);

                        if (sesion is null)
                        {
                            objetivo = FallarYRotar(objetivo, CausaSinUrl);
                            await EsperaRotacionAsync(token).ConfigureAwait(false);
                            continue;
                        }

                        ResultadoSalud saludInicial = await _salud
                            .ComprobarAsync(sesion.Url, token).ConfigureAwait(false);

                        if (!saludInicial.Ok)
                        {
                            RegistroTunel.Escribir(_slot,
                                $"Health-check inicial falló ({saludInicial.Motivo}); no se anuncia {sesion.Url}.",
                                "WARN");
                            objetivo = FallarYRotar(objetivo, "health-inicial:" + saludInicial.Motivo);
                            await EsperaRotacionAsync(token).ConfigureAwait(false);
                            continue;
                        }

                        _rotador.RegistrarExito(objetivo.Clave);
                        _rotador.MarcarActivo(objetivo.Clave);
                        Publicar(sesion.Url, objetivo);

                        string? causa = await VigilarAsync(sesion, objetivo, token)
                            .ConfigureAwait(false);

                        if (causa is null) break; // cancelado

                        _rotador.LimpiarActivo();
                        LimpiarUrl();
                        TunelCaido?.Invoke(_slot, causa);

                        if (causa == CausaRenovacion)
                        {
                            // Renovar = reconectar el MISMO proveedor con URL nueva.
                            RegistroTunel.Escribir(_slot,
                                $"Renovación por tiempo de {objetivo.Clave} antes del corte.", "WARN");
                            EmitirRotacion(objetivo.Clave, objetivo.Clave, CausaRenovacion);
                            objetivo = _rotador.PorClave(objetivo.Clave) ?? _rotador.Siguiente(null);
                        }
                        else
                        {
                            objetivo = FallarYRotar(objetivo, causa);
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
                    RegistroTunel.Escribir(_slot, $"Error inesperado en el supervisor: {ex.Message}", "ERROR");
                    try { await Task.Delay(TimeSpan.FromSeconds(5), token).ConfigureAwait(false); }
                    catch (OperationCanceledException) { break; }
                }
            }

            _rotador.LimpiarActivo();
            LimpiarUrl();
            RegistroTunel.Escribir(_slot, "Supervisor de rotación detenido.");
        }

        /// <summary>
        /// Vigila la sesión publicada. Devuelve la causa del corte, o null si se canceló.
        /// Renueva por tiempo, detecta la muerte del proceso y tolera 2 fallos de salud antes
        /// de rotar al tercero.
        /// </summary>
        private async Task<string?> VigilarAsync(
            SesionTunel sesion,
            ProveedorTunel proveedor,
            CancellationToken token)
        {
            int fallosSalud = 0;

            while (!token.IsCancellationRequested)
            {
                if (sesion.HaTerminado) return CausaProceso;

                if (_rotador.DebeRenovar(proveedor.Clave, sesion.Inicio))
                    return CausaRenovacion;

                try
                {
                    await Task.Delay(_intervaloSalud, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException)
                {
                    return null;
                }

                if (sesion.HaTerminado) return CausaProceso;

                ResultadoSalud salud = await _salud
                    .ComprobarAsync(sesion.Url, token).ConfigureAwait(false);

                if (salud.Ok)
                {
                    fallosSalud = 0;
                    continue;
                }

                fallosSalud++;
                RegistroTunel.Escribir(_slot,
                    $"Health-check {fallosSalud}/{_fallosSaludParaRotar} falló: {salud.Motivo}.", "WARN");

                if (fallosSalud >= _fallosSaludParaRotar)
                    return "salud:" + salud.Motivo;
            }

            return null;
        }

        /// <summary>Registra el fallo, avanza al siguiente y emite el evento de rotación.</summary>
        private ProveedorTunel? FallarYRotar(ProveedorTunel proveedor, string causa)
        {
            bool cuarentena = _rotador.RegistrarFallo(proveedor.Clave, causa);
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
                RegistroTunel.Escribir(_slot, $"Un suscriptor de rotación falló: {ex.Message}", "WARN");
            }
        }

        private async Task EsperaRotacionAsync(CancellationToken token)
        {
            // Espera corta + jitter antes de probar el siguiente proveedor.
            await Task.Delay(Tiempo.ConJitter(2), token).ConfigureAwait(false);
        }

        private void Publicar(string url, ProveedorTunel proveedor)
        {
            lock (_sync)
            {
                _urlActual = url;
                _proveedorActual = proveedor.Nombre;
            }

            string modo = proveedor.EsDegradado
                ? "Modo degradado (SSH/agente gratuito)"
                : "Cloudflare Túnel";

            RegistroTunel.Escribir(_slot, $"Túnel ACTIVO ({proveedor.Nombre}): {url} [{modo}]");

            try { UrlPublicada?.Invoke(_slot, url, proveedor.EsDegradado); }
            catch (Exception ex)
            {
                RegistroTunel.Escribir(_slot, $"Un suscriptor de URL falló: {ex.Message}", "WARN");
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

        public ValueTask DisposeAsync()
        {
            Dispose();
            return ValueTask.CompletedTask;
        }
    }
}
