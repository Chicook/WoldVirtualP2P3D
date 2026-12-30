using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P.Tuneles;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Gestiona un túnel SSH inverso efímero hacia servicios públicos (localhost.run / serveo.net)
    /// utilizando el cliente OpenSSH de Windows, sin instalaciones adicionales.
    ///
    /// Características:
    ///  · Arranque asíncrono: <see cref="IniciarAsync"/> devuelve el control de inmediato; la URL
    ///    pública se comunica por el evento <see cref="UrlObtenida"/>.
    ///  · Reconexión automática con backoff exponencial (máx. 30 s) si el proceso SSH muere o no
    ///    consigue publicar la URL.
    ///  · Rotación con cuarentena (F3/E3): el <see cref="RotadorTuneles"/> salta proveedores en
    ///    cuarentena; un 429 entra en cuarentena inmediata (≥ Retry-After) y nunca es salud OK.
    ///  · Control de procesos huérfanos: el PID se persiste en disco y se barren los restos de una
    ///    ejecución anterior (crash / cierre forzado) al arrancar. Al detenerse se mata el árbol
    ///    completo de procesos.
    /// </summary>
    public class P2PTunnelManager : IDisposable
    {
        private const int BackoffMaxSeg = 30;         // tope del backoff entre reconexiones
        private const string SlotHeredado = "p2p";    // slot de versiones anteriores (migración)

        // Health-check de la URL pública (TT-15): verifica que el túnel siga vivo aunque el
        // proceso no haya terminado (Cloudflare puede morir en silencio dejando la URL muerta).
        private const int HealthGraciaInicialSeg = 12; // gracia inicial tras publicar URL
        private const int HealthAvisoDnsSeg = 60;      // cadencia del aviso de DNS pendiente
        private const int HealthIntervaloSeg = 20;     // periodo entre comprobaciones
        private const int HealthTimeoutSeg = 10;       // timeout de la petición GET
        private const int HealthFallosMax = 3;         // fallos seguidos para declarar el túnel muerto

        private readonly object _sync = new();
        private readonly string _slot;             // identificador del PID persistido (uno por slot/puerto)
        private readonly string _rutaSalud;        // ruta GET comprobada por el health-check (p. ej. /api/p2p-status)
        private readonly RotadorTuneles _rotador;
        private readonly Func<VerificadorSalud>? _fabricaSalud;
        private Process? _proceso;
        private CancellationTokenSource? _cts;
        private Task? _bucle;
        private bool _disposeado;
        private bool _deseaActivo;
        private string? _urlPublica;
        private string? _ultimoFallo;
        private string? _proveedorActual;
        private bool _esModoDegradado;

        /// <summary>Gracia inicial tras publicar la URL antes del primer health-check (ajustable en pruebas).</summary>
        internal TimeSpan GraciaInicialSalud { get; set; } = TimeSpan.FromSeconds(HealthGraciaInicialSeg);

        /// <summary>Periodo entre health-checks de la URL publicada (ajustable en pruebas).</summary>
        internal TimeSpan IntervaloSalud { get; set; } = TimeSpan.FromSeconds(HealthIntervaloSeg);

        /// <summary>Disparado cuando el túnel publica una (nueva) URL accesible desde Internet.</summary>
        public event Action<string>? UrlObtenida;

        /// <summary>Disparado antes de cada reintento de reconexión (intento, segundos de espera).</summary>
        public event Action<int, int>? Reintentando;

        /// <summary>Disparado cuando el túnel deja de estar activo (caída detectada).</summary>
        public event Action<string>? TunnelMuerto;

        /// <summary>Motivo del último fallo de conexión, útil para diagnóstico en la vista previa.</summary>
        public event Action<string>? FalloConexion;

        /// <summary>Puerto local al que se reenvía el tráfico entrante del túnel.</summary>
        public int PuertoLocal { get; }

        public string? UltimoFallo
        {
            get { lock (_sync) return _ultimoFallo; }
        }

        /// <summary>Última URL pública conocida, o <c>null</c> si aún no está lista.</summary>
        public string? UrlPublica
        {
            get { lock (_sync) return _urlPublica; }
        }

        /// <summary>Nombre legible del último proveedor que publicó URL (diagnóstico/UI).</summary>
        public string? ProveedorActual
        {
            get { lock (_sync) return _proveedorActual; }
        }

        /// <summary>True si el último proveedor activo no es Cloudflare (SSH/agente gratuito).</summary>
        public bool EsModoDegradado
        {
            get { lock (_sync) return _esModoDegradado; }
        }

        /// <summary>True si hay proceso SSH vivo y URL pública publicada.</summary>
        public bool Activo
        {
            get
            {
                lock (_sync)
                    return _urlPublica != null && _proceso != null && !_proceso.HasExited;
            }
        }

        public P2PTunnelManager(int puertoLocal = -1, string? slot = null, string rutaSalud = "/",
            RotadorTuneles? rotador = null, Func<VerificadorSalud>? fabricaSalud = null, bool soloCloudflare = false)
        {
            if (puertoLocal < 0) puertoLocal = ConfigRed.PuertoApiP2P;
            PuertoLocal = puertoLocal;
            SoloCloudflare = soloCloudflare;
            // Un slot por instancia/servicio: varios túneles no deben pisarse el PID persistido.
            _slot = string.IsNullOrWhiteSpace(slot) ? $"p2p-{puertoLocal}" : slot.Trim();
            _rutaSalud = string.IsNullOrWhiteSpace(rutaSalud) ? "/" : (rutaSalud.StartsWith('/') ? rutaSalud : "/" + rutaSalud);
            _rotador = rotador ?? (soloCloudflare
                ? new RotadorTuneles(CatalogoProveedoresTunel.ObtenerSoloCloudflare())
                : new RotadorTuneles());
            _fabricaSalud = fabricaSalud;
        }

        /// <summary>True si el gestor está restringido a Cloudflare Quick Tunnel (flujo de cadena efímera).</summary>
        public bool SoloCloudflare { get; }

        internal RotadorTuneles RotadorPruebas => _rotador;

        /// <summary>
        /// Arranca (de forma no bloqueante) el bucle de vigilancia del túnel. Es idempotente:
        /// si ya hay un bucle activo no hace nada.
        /// </summary>
        public Task IniciarAsync()
        {
            lock (_sync)
            {
                if (_disposeado) return Task.CompletedTask;

                // Barrido de restos de una ejecución previa que no pudo limpiarse (crash).
                TunnelProcessRegistry.BarrerHuerfano(_slot);
                // Migración: barrer también el slot único de versiones anteriores.
                if (!string.Equals(_slot, SlotHeredado, StringComparison.Ordinal))
                    TunnelProcessRegistry.BarrerHuerfano(SlotHeredado);

                if (_bucle is { IsCompleted: false }) return Task.CompletedTask;

                _deseaActivo = true;
                _cts = new CancellationTokenSource();
                var token = _cts.Token;
                _bucle = Task.Run(() => BucleAsync(token), token);
            }
            return Task.CompletedTask;
        }

        /// <summary>
        /// Bucle de vigilancia: el rotador elige el proveedor (saltando cuarentenas), y el
        /// backoff exponencial con jitter espacia los reintentos. Un 429 pone al proveedor
        /// en cuarentena inmediata (≥ Retry-After) y rota al siguiente (E3).
        /// </summary>
        private async Task BucleAsync(CancellationToken token)
        {
            int intento = 0;
            int vueltasSinProveedor = 0;
            int idxLegacy = 0;
            string? claveAnterior = null;
            string? forzarClave = null;
            bool rotacion = ConfigRed.RotacionTunelesActiva;

            while (!token.IsCancellationRequested && QuiereActivo())
            {
                // Catálogo único de proveedores: mismo orden y parámetros que el resto de motores.
                ProveedorTunel cand;
                if (rotacion)
                {
                    ProveedorTunel? renovar = forzarClave is not null ? _rotador.PorClave(forzarClave) : null;
                    forzarClave = null;
                    if (renovar is { } mismo)
                    {
                        cand = mismo;
                    }
                    else if (_rotador.Siguiente(claveAnterior) is not { } elegido)
                    {
                        TimeSpan esperaQ = _rotador.EsperaAntesDeReintentar(++vueltasSinProveedor);
                        TunelLog.Info($"[P2PTunnel] Todos los proveedores en cuarentena; reintento en {esperaQ.TotalSeconds:F0} s.");
                        Reintentando?.Invoke(++intento, (int)Math.Ceiling(esperaQ.TotalSeconds));
                        try { await Task.Delay(esperaQ, token).ConfigureAwait(false); }
                        catch (OperationCanceledException) { break; }
                        claveAnterior = null;
                        continue;
                    }
                    else
                    {
                        cand = elegido;
                    }
                }
                else
                {
                    // Canario revertido (WVP_TUNNEL_ROTATION=0): ciclado clásico sin cuarentenas,
                    // respetando el catálogo efectivo del gestor (p. ej. solo Cloudflare en la cadena).
                    IReadOnlyList<ProveedorTunel> candidatos = _rotador.Proveedores.Count > 0
                        ? _rotador.Proveedores
                        : CatalogoProveedoresTunel.ObtenerCandidatos();
                    cand = candidatos[idxLegacy % candidatos.Count];
                    idxLegacy++;
                }
                vueltasSinProveedor = 0;
                claveAnterior = cand.Clave;

                bool establecido = false;
                ResultadoSalud? saludFallo = null;
                string causa = "sin-url";
                try
                {
                    (establecido, saludFallo) = await EjecutarIntentoAsync(cand, token).ConfigureAwait(false);
                    if (establecido && saludFallo is null) causa = "proceso-terminado";
                    else if (saludFallo is not null) causa = "salud:" + saludFallo.Motivo;
                }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
                    TunelLog.Error($"[P2PTunnel] Error en intento '{cand.Nombre}': {ex.Message}");
                    RegistrarFallo($"{cand.Nombre}: {ex.Message}");
                    causa = "error:" + ex.Message;
                }

                if (token.IsCancellationRequested || !QuiereActivo()) break;

                // Si llegamos aquí, el túnel ya no está operativo (nunca se estableció o se cayó).
                lock (_sync) _urlPublica = null;
                TunnelMuerto?.Invoke(cand.Nombre);

                // Renovación programada por vida máxima: reconectar el mismo proveedor sin
                // penalizarlo (no es un fallo; p. ej. Pinggy corta a los 60 min).
                bool renovacion = saludFallo is { Motivo: "limite-tiempo" };
                if (rotacion && !renovacion)
                {
                    if (saludFallo is { Motivo: "limite-429" })
                    {
                        _rotador.PonerEnCuarentena(cand.Clave, causa, saludFallo.RetryAfter);
                        TunelLog.Info($"[P2PTunnel] '{cand.Nombre}' en cuarentena por 429" +
                            (saludFallo.RetryAfter is { } ra ? $" (Retry-After {ra.TotalSeconds:F0} s)" : "") + "; se rota al siguiente.");
                    }
                    else
                    {
                        _rotador.RegistrarFallo(cand.Clave, causa);
                    }
                }

                // Tras una sesión que funcionó, reiniciamos el contador; si falló, incrementamos.
                if (renovacion)
                {
                    TunelLog.Info($"[P2PTunnel] Renovación anticipada de '{cand.Nombre}' antes del corte.");
                    forzarClave = cand.Clave;
                    intento = 0;
                }
                else
                {
                    intento = establecido ? 1 : intento + 1;
                }
                int baseEspera = (int)Math.Min(BackoffMaxSeg, Math.Pow(2, Math.Min(intento, 5)));
                // Jitter ±20 %: evita que varias instancias reconecten en sincronía (H-06).
                int espera = CatalogoProveedoresTunel.ConJitter(baseEspera);
                Reintentando?.Invoke(intento, espera);

                try
                {
                    await Task.Delay(TimeSpan.FromSeconds(espera), token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
            }
        }

        /// <summary>
        /// Ejecuta un intento de túnel con un proveedor concreto del catálogo. Devuelve
        /// <c>Establecido=true</c> si llegó a publicar la URL, y la salud que provocó el corte
        /// (null si murió el proceso, se canceló o nunca se estableció).
        /// </summary>
        private async Task<(bool Establecido, ResultadoSalud? Salud)> EjecutarIntentoAsync(ProveedorTunel cand, CancellationToken token)
        {
            string? ejecutable = cand.Ejecutable;
            if (cand.EsCloudflare && (string.IsNullOrWhiteSpace(ejecutable) ||
                (!string.Equals(ejecutable, "cloudflared", StringComparison.OrdinalIgnoreCase) && !File.Exists(ejecutable))))
            {
                ejecutable = await AsegurarCloudflaredAsync(token).ConfigureAwait(false);
            }

            if (string.IsNullOrWhiteSpace(ejecutable))
            {
                RegistrarFallo(cand.EsCloudflare
                    ? "No encuentro cloudflared.exe. Revisa CLOUDFLARED_EXE en el lanzador de vista previa."
                    : "No encuentro el cliente OpenSSH (ssh.exe).");
                return (false, null);
            }

            var psi = new ProcessStartInfo
            {
                FileName = ejecutable,
                Arguments = string.Format(cand.PlantillaArgs, PuertoLocal),
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };
            if (cand.EsCloudflare)
                EstadoSesionTunel.AplicarPerfilEfimero(psi);

            Process? proc = null;
            IDisposable? turno = null;
            var tcsUrl = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
            var regex = new Regex(cand.PatronUrl, RegexOptions.Compiled | RegexOptions.IgnoreCase);
            var ultimasLineas = new System.Collections.Concurrent.ConcurrentQueue<string>();

            try
            {
                // Turno por proveedor: serializa los intentos del mismo proveedor para no chocar
                // con el límite 1-túnel/IP (p. ej. localhost.run) entre varias instancias.
                turno = await CatalogoProveedoresTunel.AdquirirTurnoAsync(
                    cand.Clave, TimeSpan.FromSeconds(20), token).ConfigureAwait(false);

                proc = new Process { StartInfo = psi, EnableRaisingEvents = true };

                void Escanear(string? linea)
                {
                    if (string.IsNullOrWhiteSpace(linea)) return;
                    ultimasLineas.Enqueue(linea.Trim());
                    while (ultimasLineas.Count > 8) ultimasLineas.TryDequeue(out _);
                    if (tcsUrl.Task.IsCompleted) return;
                    var m = regex.Match(linea);
                    if (!m.Success) return;
                    tcsUrl.TrySetResult(m.Value.Trim().TrimEnd('/'));
                }

                proc.OutputDataReceived += (_, e) => Escanear(e.Data);
                proc.ErrorDataReceived += (_, e) => Escanear(e.Data);

                if (!proc.Start()) return (false, null);

                lock (_sync) _proceso = proc;
                TunnelProcessRegistry.Persistir(_slot, proc.Id);

                proc.BeginOutputReadLine();
                proc.BeginErrorReadLine();

                var esperaExit = proc.WaitForExitAsync(CancellationToken.None);
                // Observar la tarea para evitar UnobservedTaskException si el proceso se libera antes.
                _ = esperaExit.ContinueWith(t => { _ = t.Exception; }, TaskContinuationOptions.OnlyOnFaulted);

                var esperaTimeout = Task.Delay(cand.TimeoutMs, token);
                var ganador = await Task.WhenAny(tcsUrl.Task, esperaExit, esperaTimeout).ConfigureAwait(false);

                if (ganador == tcsUrl.Task && tcsUrl.Task.Status == TaskStatus.RanToCompletion)
                {
                    string url = tcsUrl.Task.Result;
                    lock (_sync)
                    {
                        _urlPublica = url;
                        _proveedorActual = cand.Nombre;
                        _esModoDegradado = !cand.EsCloudflare;
                    }
                    TunelLog.Info($"[P2PTunnel] Túnel activo ({cand.Nombre}): {url}");
                    _rotador.RegistrarExito(cand.Clave);
                    UrlObtenida?.Invoke(url);

                    // El túnel ya está publicado: liberar el turno del proveedor y vigilar su
                    // salud hasta que muera, se solicite detener o deje de responder.
                    turno?.Dispose(); turno = null;
                    ResultadoSalud? salud = await VigilarSaludAsync(url, cand, esperaExit, DateTimeOffset.UtcNow, token).ConfigureAwait(false);
                    return (true, salud);
                }

                string detalle = string.Join(" | ", ultimasLineas.ToArray().TakeLast(4));
                if (string.IsNullOrWhiteSpace(detalle))
                    detalle = ganador == esperaExit
                        ? $"El proceso terminó sin publicar una URL (código {(proc.HasExited ? proc.ExitCode.ToString() : "desconocido")})."
                        : $"No publicó URL en {cand.TimeoutMs / 1000} s.";
                TunelLog.Error($"[P2PTunnel] Fallo ({cand.Nombre}): {detalle}");
                RegistrarFallo($"{cand.Nombre}: {detalle}");

                return (false, null);
            }
            finally
            {
                turno?.Dispose();
                MatarProceso(proc);
                lock (_sync)
                {
                    if (ReferenceEquals(_proceso, proc)) _proceso = null;
                }
                TunnelProcessRegistry.Olvidar(_slot);
            }
        }

        /// <summary>
        /// Vigila que la URL pública siga respondiendo mientras el proceso del túnel esté vivo
        /// (TT-15), con la clasificación compartida de <see cref="VerificadorSalud"/>: 401/403/404
        /// significan túnel vivo; 429 es rate-limit y devuelve el fallo de inmediato para rotar
        /// con cuarentena (E3); el resto de fallos tolera <see cref="HealthFallosMax"/> seguidos.
        /// En Cloudflare, <c>dns-pendiente</c> no cuenta como fallo: un subdominio recién creado
        /// puede tardar en propagarse (o quedar en la caché negativa del resolutor local) y
        /// relanzar el túnel solo crearía otro subdominio con el mismo retraso, además de gastar
        /// cuota de aprovisionamiento (429) y cambiar la URL publicada. Un túnel caído sigue
        /// detectándose por la muerte del proceso o por fallos que no sean de DNS.
        /// Devuelve la salud que provocó el corte, o null si murió el proceso o se canceló.
        /// </summary>
        private async Task<ResultadoSalud?> VigilarSaludAsync(
            string url, ProveedorTunel cand, Task esperaExit, DateTimeOffset inicioSesion, CancellationToken token)
        {
            using var verificador = _fabricaSalud?.Invoke()
                ?? new VerificadorSalud(TimeSpan.FromSeconds(HealthTimeoutSeg));
            string destino = url.TrimEnd('/') + _rutaSalud;

            // Gracia inicial para propagación DNS de subdominios recién creados (*.trycloudflare.com).
            var gracia = Task.Delay(GraciaInicialSalud, token);
            if (await Task.WhenAny(esperaExit, gracia).ConfigureAwait(false) == esperaExit) return null;
            try { await gracia.ConfigureAwait(false); } catch (OperationCanceledException) { return null; }

            int fallos = 0;
            DateTime ultimoAvisoDns = DateTime.MinValue;
            while (!token.IsCancellationRequested)
            {
                if (_rotador.DebeRenovar(cand.Clave, inicioSesion))
                    return new ResultadoSalud(false, "limite-tiempo", null);

                ResultadoSalud salud = await verificador.ComprobarAsync(destino, token).ConfigureAwait(false);
                if (salud.Ok)
                {
                    fallos = 0;
                    ultimoAvisoDns = DateTime.MinValue;
                    _rotador.RegistrarExito(cand.Clave);
                }
                else if (salud.Motivo == "dns-pendiente" && cand.EsCloudflare)
                {
                    DateTime ahora = DateTime.UtcNow;
                    if (ultimoAvisoDns == DateTime.MinValue ||
                        (ahora - ultimoAvisoDns).TotalSeconds >= HealthAvisoDnsSeg)
                    {
                        ultimoAvisoDns = ahora;
                        TunelLog.Info($"[P2PTunnel] Esperando propagación DNS local para {url}; el túnel sigue publicado y no se relanza.");
                    }
                }
                else if (salud.Motivo == "limite-429")
                {
                    TunelLog.Error($"[P2PTunnel] 429 (rate-limit) en {url}; se corta y rota sin reintentar este proveedor.");
                    return salud;
                }
                else
                {
                    fallos++;
                    TunelLog.Info($"[P2PTunnel] Health-check sin respuesta {fallos}/{HealthFallosMax}: {url} ({salud.Motivo})");
                    if (fallos >= HealthFallosMax)
                    {
                        TunelLog.Error($"[P2PTunnel] URL sin respuesta {HealthFallosMax} veces; se relanzará el túnel: {url}");
                        return salud;
                    }
                }

                var espera = Task.Delay(IntervaloSalud, token);
                var ganador = await Task.WhenAny(esperaExit, espera).ConfigureAwait(false);
                if (ganador == esperaExit) return null;   // el proceso murió; el bucle se encarga de la reconexión
                try { await espera.ConfigureAwait(false); } catch (OperationCanceledException) { return null; }
            }
            return null;
        }

        /// <summary>Localiza o descarga cloudflared.exe en LocalAppData\WoldVirtualP2P3D.</summary>
        private static async Task<string?> AsegurarCloudflaredAsync(CancellationToken token)
        {
            string? existente = CatalogoProveedoresTunel.ResolverCloudflared();
            if (!string.IsNullOrWhiteSpace(existente)) return existente;

            try
            {
                string dir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D");
                Directory.CreateDirectory(dir);
                string target = Path.Combine(dir, "cloudflared.exe");
                if (File.Exists(target) && new FileInfo(target).Length > 0) return target;

                const string cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe";
                using var dl = HttpClientesVisor.Obtener(TimeSpan.FromMinutes(3));
                using var dlReq = new HttpRequestMessage(HttpMethod.Get, cfUrl);
                dlReq.Headers.UserAgent.ParseAdd("WoldVirtualP2P/1.0");
                using var resp = await dl.SendAsync(dlReq, HttpCompletionOption.ResponseHeadersRead, token).ConfigureAwait(false);
                if (resp.IsSuccessStatusCode)
                {
                    // Descarga atómica: un corte a medias no debe dejar un cloudflared.exe corrupto.
                    string temporal = target + "." + Guid.NewGuid().ToString("N") + ".tmp";
                    try
                    {
                        await using (var fs = File.Create(temporal))
                        {
                            await resp.Content.CopyToAsync(fs, token).ConfigureAwait(false);
                        }
                        if (new FileInfo(temporal).Length <= 0) return null;
                        File.Move(temporal, target, overwrite: true);
                        return target;
                    }
                    finally
                    {
                        try { if (File.Exists(temporal)) File.Delete(temporal); } catch { /* limpieza best-effort */ }
                    }
                }
            }
            catch (OperationCanceledException) when (token.IsCancellationRequested) { throw; }
            catch (Exception ex)
            {
                TunelLog.Info($"[P2PTunnel] No se pudo descargar cloudflared.exe: {ex.Message}");
            }
            return null;
        }

        private void RegistrarFallo(string detalle)
        {
            lock (_sync) _ultimoFallo = detalle;
            FalloConexion?.Invoke(detalle);
        }

        /// <summary>Mata y libera un proceso de túnel de forma defensiva.</summary>
        private static void MatarProceso(Process? proc)
        {
            try
            {
                if (proc != null && !proc.HasExited)
                    proc.Kill(entireProcessTree: true);
            }
            catch (Exception ex)
            {
                VisorLog.Error("P2PTunnelManager: error matando proceso", ex);
            }
            try { proc?.Dispose(); }
            catch (Exception ex)
            {
                VisorLog.Error("P2PTunnelManager: error disposing proceso", ex);
            }
        }

        private bool QuiereActivo()
        {
            lock (_sync) return _deseaActivo && !_disposeado;
        }

        /// <summary>Reinicia el administrador del túnel auxiliar y espera el cierre del bucle anterior.</summary>
        public async Task ReiniciarAsync()
        {
            Task? bucleAnterior;
            lock (_sync) bucleAnterior = _bucle;
            Detener();

            if (bucleAnterior != null)
            {
                try { await bucleAnterior.WaitAsync(TimeSpan.FromSeconds(5)).ConfigureAwait(false); }
                catch (OperationCanceledException) { }
                catch (TimeoutException)
                {
                    // El bucle anterior sigue vivo: conservar la referencia impide
                    // que IniciarAsync cree un segundo vigilante antes de que cierre.
                    lock (_sync)
                    {
                        if (_bucle is null) _bucle = bucleAnterior;
                    }
                    RegistrarFallo("El bucle anterior del túnel no se cerró en 5 s; no se reinicia.");
                    return;
                }
            }

            await IniciarAsync().ConfigureAwait(false);
        }

        /// <summary>
        /// Detiene el túnel y libera puertos/procesos. Idempotente y seguro de llamar
        /// aunque nunca se haya iniciado.
        /// </summary>
        public void Detener()
        {
            CancellationTokenSource? cts;
            Process? proc;
            lock (_sync)
            {
                _deseaActivo = false;
                cts = _cts; _cts = null;
                proc = _proceso; _proceso = null;
                _bucle = null;
                _urlPublica = null;
            }

            try { cts?.Cancel(); }
            catch (Exception ex) { VisorLog.Error("P2PTunnelManager: error cancelando CTS", ex); }
            MatarProceso(proc);
            try { cts?.Dispose(); }
            catch (Exception ex) { VisorLog.Error("P2PTunnelManager: error disposing CTS", ex); }
            TunnelProcessRegistry.Olvidar(_slot);
        }

        public void Dispose()
        {
            lock (_sync)
            {
                if (_disposeado) return;
                _disposeado = true;
            }
            Detener();
        }
    }
}
