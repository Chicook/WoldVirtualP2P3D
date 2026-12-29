using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Gestiona un túnel efímero hacia servicios públicos (Cloudflare Quick Tunnel /
    /// localhost.run / serveo.net) reutilizando el cliente que resuelva el catálogo único
    /// <see cref="CatalogoProveedoresTunel"/>, sin instalaciones adicionales.
    ///
    /// Características:
    ///  · Candidatos y argumentos: los aporta <see cref="CatalogoProveedoresTunel"/> (una sola
    ///    fuente de verdad; elimina las copias divergentes de argumentos, patrón y timeout).
    ///  · Arranque asíncrono: <see cref="IniciarAsync"/> devuelve el control de inmediato; la URL
    ///    pública se comunica por el evento <see cref="UrlObtenida"/>.
    ///  · Reconexión automática con backoff exponencial (máx. 30 s) y jitter, para que varias
    ///    instancias no reconecten en sincronía.
    ///  · Turno por proveedor: serializa los intentos contra el mismo proveedor (evita el límite
    ///    1-túnel/IP de localhost.run y el "thundering herd").
    ///  · Control de procesos huérfanos: el PID se persiste por instancia (slot único por puerto
    ///    local) y se barren los restos de una ejecución anterior (crash / cierre forzado) al
    ///    arrancar. Al detenerse se mata el árbol completo de procesos.
    /// </summary>
    public class P2PTunnelManager : IDisposable
    {
        private const int BackoffMaxSeg = 30;      // tope del backoff entre reconexiones

        // Espera máxima para obtener el turno de conexión del proveedor (mutex lógico).
        private static readonly TimeSpan EsperaTurno = TimeSpan.FromSeconds(10);

        private readonly string _slot;             // slot único de PID persistido (uno por puerto local)
        private readonly object _sync = new();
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

        /// <summary>True si hay proceso de túnel vivo y URL pública publicada.</summary>
        public bool Activo
        {
            get
            {
                lock (_sync)
                    return _urlPublica != null && _proceso != null && !_proceso.HasExited;
            }
        }

        public P2PTunnelManager(int puertoLocal = 7890)
        {
            PuertoLocal = puertoLocal;
            _slot = $"p2p-{puertoLocal}";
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
                // Migración: barre también el slot legado compartido ("p2p") durante una versión.
                TunnelProcessRegistry.BarrerHuerfano("p2p");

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
                // Se recalcula cada vuelta: si cloudflared aparece (p. ej. descargado en runtime),
                // el siguiente intento ya lo tendrá en cuenta.
                var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
                if (candidatos.Count == 0) break;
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
                    RegistrarFallo($"{cand.Nombre}: {ex.Message}");
                }

                if (token.IsCancellationRequested || !QuiereActivo()) break;

                // Si llegamos aquí, el túnel ya no está operativo (nunca se estableció o se cayó).
                lock (_sync) _urlPublica = null;
                TunnelMuerto?.Invoke(cand.Nombre);

                // Tras una sesión que funcionó, reiniciamos el contador; si falló, incrementamos.
                intento = establecido ? 1 : intento + 1;
                int espera = CatalogoProveedoresTunel.ConJitter(
                    (int)Math.Min(BackoffMaxSeg, Math.Pow(2, Math.Min(intento, 5))));
                Reintentando?.Invoke(intento, espera);

                try
                {
                    await Task.Delay(TimeSpan.FromSeconds(espera), token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
            }
        }

        /// <summary>
        /// Ejecuta un intento de túnel con un proveedor concreto. Devuelve <c>true</c> si llegó a
        /// publicar la URL (el túnel estuvo operativo, aunque luego se cayera).
        /// </summary>
        private async Task<bool> EjecutarIntentoAsync(ProveedorTunel cand, CancellationToken token)
        {
            if (cand.Ejecutable is null)
            {
                string error = cand.EsCloudflare
                    ? "No encuentro cloudflared.exe. Revisa CLOUDFLARED_EXE en el lanzador de vista previa."
                    : "No encuentro el cliente OpenSSH (ssh.exe).";
                RegistrarFallo(error);
                return false;
            }

            // Turno por proveedor: si no se consigue, se continúa en modo best-effort (no bloquea).
            using var turno = await CatalogoProveedoresTunel
                .AdquirirTurnoAsync(cand.Clave, EsperaTurno, token).ConfigureAwait(false);

            var psi = new ProcessStartInfo
            {
                FileName = cand.Ejecutable,
                Arguments = string.Format(cand.PlantillaArgs, PuertoLocal),
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };

            Process? proc = null;
            var tcsUrl = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
            var regex = new Regex(cand.PatronUrl, RegexOptions.Compiled | RegexOptions.IgnoreCase);
            var ultimasLineas = new ConcurrentQueue<string>();

            try
            {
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

                    // Mantener el proceso vivo hasta que muera o se solicite detener.
                    await esperaExit.ConfigureAwait(false);
                    return true;
                }

                string detalle = string.Join(" | ", ultimasLineas.ToArray().TakeLast(4));
                if (string.IsNullOrWhiteSpace(detalle))
                    detalle = ganador == esperaExit
                        ? $"El proceso terminó sin publicar una URL (código {(proc.HasExited ? proc.ExitCode.ToString() : "desconocido")})."
                        : $"No publicó URL en {cand.TimeoutMs / 1000} s.";
                RegistrarFallo($"{cand.Nombre}: {detalle}");

                return false;
            }
            finally
            {
                MatarProceso(proc);
                lock (_sync)
                {
                    if (ReferenceEquals(_proceso, proc)) _proceso = null;
                }
                TunnelProcessRegistry.Olvidar(_slot);
            }
        }

        private void RegistrarFallo(string detalle)
        {
            lock (_sync) _ultimoFallo = detalle;
            TunelLog.Error($"[P2PTunnel] {detalle}");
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
