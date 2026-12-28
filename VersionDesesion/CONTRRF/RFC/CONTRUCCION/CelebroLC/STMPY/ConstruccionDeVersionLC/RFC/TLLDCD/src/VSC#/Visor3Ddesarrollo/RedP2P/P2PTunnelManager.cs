using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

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
        private const int HealthGraciaDnsSeg = 45;     // margen para propagación DNS local
        private const int HealthIntervaloSeg = 20;     // periodo entre comprobaciones
        private const int HealthTimeoutSeg = 10;       // timeout de la petición GET
        private const int HealthFallosMax = 3;         // fallos seguidos para declarar el túnel muerto

        private readonly object _sync = new();
        private readonly string _slot;             // identificador del PID persistido (uno por slot/puerto)
        private readonly string _rutaSalud;        // ruta GET comprobada por el health-check (p. ej. /api/p2p-status)
        private Process? _proceso;
        private CancellationTokenSource? _cts;
        private Task? _bucle;
        private bool _disposeado;
        private bool _deseaActivo;
        private string? _urlPublica;
        private string? _ultimoFallo;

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

        /// <summary>True si hay proceso SSH vivo y URL pública publicada.</summary>
        public bool Activo
        {
            get
            {
                lock (_sync)
                    return _urlPublica != null && _proceso != null && !_proceso.HasExited;
            }
        }

        public P2PTunnelManager(int puertoLocal = -1, string? slot = null, string rutaSalud = "/")
        {
            if (puertoLocal < 0) puertoLocal = ConfigRed.PuertoApiP2P;
            PuertoLocal = puertoLocal;
            // Un slot por instancia/servicio: varios túneles no deben pisarse el PID persistido.
            _slot = string.IsNullOrWhiteSpace(slot) ? $"p2p-{puertoLocal}" : slot.Trim();
            _rutaSalud = string.IsNullOrWhiteSpace(rutaSalud) ? "/" : (rutaSalud.StartsWith('/') ? rutaSalud : "/" + rutaSalud);
        }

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

                if (_bucle != null) return Task.CompletedTask;

                _deseaActivo = true;
                _cts = new CancellationTokenSource();
                var token = _cts.Token;
                _bucle = Task.Run(() => BucleAsync(token), token);
            }
            return Task.CompletedTask;
        }

        /// <summary>Bucle de vigilancia: intenta mantener un túnel vivo y se reconecta si cae.</summary>
        private async Task BucleAsync(CancellationToken token)
        {
            int intento = 0;
            int idx = 0;

            while (!token.IsCancellationRequested && QuiereActivo())
            {
                // Catálogo único de proveedores: mismo orden y parámetros que el resto de motores.
                var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
                var cand = candidatos[idx % candidatos.Count];
                idx++;

                bool establecido = false;
                try
                {
                    establecido = await EjecutarIntentoAsync(cand, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
                    TunelLog.Error($"[P2PTunnel] Error en intento '{cand.Nombre}': {ex.Message}");
                    RegistrarFallo($"{cand.Nombre}: {ex.Message}");
                }

                if (token.IsCancellationRequested || !QuiereActivo()) break;

                // Si llegamos aquí, el túnel ya no está operativo (nunca se estableció o se cayó).
                lock (_sync) _urlPublica = null;
                TunnelMuerto?.Invoke(cand.Nombre);

                // Tras una sesión que funcionó, reiniciamos el contador; si falló, incrementamos.
                intento = establecido ? 1 : intento + 1;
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
        /// <c>true</c> si llegó a publicar la URL (el túnel estuvo operativo, aunque luego se cayera).
        /// </summary>
        private async Task<bool> EjecutarIntentoAsync(ProveedorTunel cand, CancellationToken token)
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
                return false;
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

                if (!proc.Start()) return false;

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
                    lock (_sync) _urlPublica = url;
                    TunelLog.Info($"[P2PTunnel] Túnel activo ({cand.Nombre}): {url}");
                    UrlObtenida?.Invoke(url);

                    // El túnel ya está publicado: liberar el turno del proveedor y vigilar su
                    // salud hasta que muera, se solicite detener o deje de responder.
                    turno?.Dispose(); turno = null;
                    await VigilarSaludAsync(url, _rutaSalud, cand.EsCloudflare, esperaExit, token).ConfigureAwait(false);
                    return true;
                }

                string detalle = string.Join(" | ", ultimasLineas.ToArray().TakeLast(4));
                if (string.IsNullOrWhiteSpace(detalle))
                    detalle = ganador == esperaExit
                        ? $"El proceso terminó sin publicar una URL (código {(proc.HasExited ? proc.ExitCode.ToString() : "desconocido")})."
                        : $"No publicó URL en {cand.TimeoutMs / 1000} s.";
                TunelLog.Error($"[P2PTunnel] Fallo ({cand.Nombre}): {detalle}");
                RegistrarFallo($"{cand.Nombre}: {detalle}");

                return false;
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
        /// (TT-15). Si la URL deja de responder <see cref="HealthFallosMax"/> veces seguidas, termina
        /// para que el bucle mate el proceso y reconecte con backoff + jitter. También termina en
        /// cuanto el proceso del túnel muere o se solicita detener.
        /// </summary>
        private static async Task VigilarSaludAsync(
            string url, string rutaSalud, bool esCloudflare, Task esperaExit, CancellationToken token)
        {
            using var http = Visor3D.Services.HttpClientFactory.Crear(
                TimeSpan.FromSeconds(HealthTimeoutSeg));
            var inicio = DateTime.UtcNow;

            // Gracia inicial para propagación DNS de subdominios recién creados (*.trycloudflare.com).
            var gracia = Task.Delay(TimeSpan.FromSeconds(HealthGraciaInicialSeg), token);
            if (await Task.WhenAny(esperaExit, gracia).ConfigureAwait(false) == esperaExit) return;
            try { await gracia.ConfigureAwait(false); } catch (OperationCanceledException) { return; }

            int fallos = 0;
            while (!token.IsCancellationRequested)
            {
                var estado = await RespondeAsync(http, url, rutaSalud, token).ConfigureAwait(false);
                if (estado == ResultadoSonda.Ok)
                {
                    fallos = 0;
                }
                else if (estado == ResultadoSonda.DnsPendiente &&
                         esCloudflare &&
                         (DateTime.UtcNow - inicio).TotalSeconds < HealthGraciaDnsSeg)
                {
                    TunelLog.Info($"[P2PTunnel] Esperando propagación DNS local para {url}");
                }
                else
                {
                    fallos++;
                    TunelLog.Info($"[P2PTunnel] Health-check sin respuesta {fallos}/{HealthFallosMax}: {url}");
                    if (fallos >= HealthFallosMax)
                    {
                        TunelLog.Error($"[P2PTunnel] URL sin respuesta {HealthFallosMax} veces; se relanzará el túnel: {url}");
                        return;
                    }
                }

                var espera = Task.Delay(TimeSpan.FromSeconds(HealthIntervaloSeg), token);
                var ganador = await Task.WhenAny(esperaExit, espera).ConfigureAwait(false);
                if (ganador == esperaExit) return;   // el proceso murió; el bucle se encarga de la reconexión
                try { await espera.ConfigureAwait(false); } catch (OperationCanceledException) { return; }
            }
        }

        private enum ResultadoSonda { Ok, DnsPendiente, Fallo }

        /// <summary>Comprueba si la URL pública responde mediante GET ligero.</summary>
        private static async Task<ResultadoSonda> RespondeAsync(
            HttpClient http, string url, string rutaSalud, CancellationToken token)
        {
            try
            {
                string destino = url.TrimEnd('/') + rutaSalud;
                using var req = new HttpRequestMessage(HttpMethod.Get, destino);
                req.Headers.UserAgent.ParseAdd("WoldVirtualP2P/1.0");
                using var resp = await http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, token).ConfigureAwait(false);
                return (int)resp.StatusCode < 500 ? ResultadoSonda.Ok : ResultadoSonda.Fallo;
            }
            catch (OperationCanceledException) when (token.IsCancellationRequested) { throw; }
            catch (HttpRequestException ex) when (ex.InnerException is System.Net.Sockets.SocketException sock &&
                (sock.SocketErrorCode == System.Net.Sockets.SocketError.HostNotFound ||
                 sock.SocketErrorCode == System.Net.Sockets.SocketError.TryAgain))
            {
                return ResultadoSonda.DnsPendiente;
            }
            catch { return ResultadoSonda.Fallo; /* intencional: timeout o fallo de red cuentan como URL sin respuesta */ }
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
                if (File.Exists(target)) return target;

                const string cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe";
                using var dl = Visor3D.Services.HttpClientFactory.Crear(TimeSpan.FromMinutes(3));
                using var dlReq = new HttpRequestMessage(HttpMethod.Get, cfUrl);
                dlReq.Headers.UserAgent.ParseAdd("WoldVirtualP2P/1.0");
                using var resp = await dl.SendAsync(dlReq, HttpCompletionOption.ResponseHeadersRead, token).ConfigureAwait(false);
                if (resp.IsSuccessStatusCode)
                {
                    await using var fs = File.Create(target);
                    await resp.Content.CopyToAsync(fs, token).ConfigureAwait(false);
                    return target;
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
            catch { /* intencional: kill best-effort; el proceso puede haber muerto */ }
            try { proc?.Dispose(); } catch { /* intencional: dispose defensivo del proceso */ }
        }

        private bool QuiereActivo()
        {
            lock (_sync) return _deseaActivo && !_disposeado;
        }

        /// <summary>
        /// Reinicia solo el túnel público: cierra el proceso actual y vuelve a arrancar
        /// el bucle de vigilancia. El nodo local sigue atendiendo.
        /// </summary>
        public Task ReiniciarAsync()
        {
            Detener();
            return IniciarAsync();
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

            try { cts?.Cancel(); } catch { /* intencional: cancelacion best-effort */ }
            MatarProceso(proc);
            try { cts?.Dispose(); } catch { /* intencional: dispose defensivo del CTS */ }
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
