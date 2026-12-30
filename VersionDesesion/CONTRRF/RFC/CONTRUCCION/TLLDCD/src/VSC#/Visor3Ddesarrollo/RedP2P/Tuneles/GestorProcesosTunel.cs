using System;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>
    /// Una sesión de túnel ya establecida: proceso vivo + URL pública + hora de inicio.
    /// Porta el <c>SesionTunel</c> de TNLC# con integración en <see cref="TunnelProcessRegistry"/>
    /// para que ningún proceso quede huérfano al cerrar.
    /// </summary>
    public sealed class SesionTunel : IAsyncDisposable
    {
        private readonly Process _proceso;
        private readonly Task _salida;
        private readonly string _slot;
        private int _liberada;

        internal SesionTunel(
            ProveedorTunel proveedor,
            string url,
            Process proceso,
            Task salida,
            string slot)
        {
            Proveedor = proveedor;
            Url = url;
            _proceso = proceso;
            _salida = salida;
            _slot = slot;
            Inicio = DateTimeOffset.UtcNow;
        }

        /// <summary>Proveedor que sostiene la sesión.</summary>
        public ProveedorTunel Proveedor { get; }

        /// <summary>URL HTTPS pública anunciada.</summary>
        public string Url { get; }

        /// <summary>Instante de creación de la sesión (base para la renovación por tiempo).</summary>
        public DateTimeOffset Inicio { get; }

        /// <summary>True si el proceso del túnel ya terminó.</summary>
        public bool HaTerminado
        {
            get
            {
                try { return _proceso.HasExited; }
                catch { return true; }
            }
        }

        /// <summary>Espera a que el proceso del túnel salga o a que se cancele la espera.</summary>
        public async Task EsperarSalidaAsync(CancellationToken token)
        {
            Task cancelacion = Task.Delay(Timeout.Infinite, token);
            Task ganador = await Task.WhenAny(_salida, cancelacion).ConfigureAwait(false);
            if (ganador == cancelacion) token.ThrowIfCancellationRequested();
        }

        public ValueTask DisposeAsync()
        {
            if (Interlocked.Exchange(ref _liberada, 1) != 0) return ValueTask.CompletedTask;
            TunnelProcessRegistry.MatarYOlvidar(_slot, _proceso);
            return ValueTask.CompletedTask;
        }
    }

    /// <summary>
    /// Lanza el proceso del proveedor, escucha su salida y extrae la URL pública con el patrón
    /// del catálogo. Si no hay URL en <see cref="ProveedorTunel.TimeoutMs"/>, mata el proceso.
    /// Persiste el PID en <see cref="TunnelProcessRegistry"/> con el slot del supervisor.
    /// </summary>
    public sealed class GestorProcesosTunel
    {
        private readonly string _slot;
        private readonly Action<string> _log;

        public GestorProcesosTunel(string slot, Action<string>? log = null)
        {
            _slot = string.IsNullOrWhiteSpace(slot) ? "rotador" : slot;
            _log = log ?? (mensaje => TunelLog.Info(mensaje));
        }

        /// <summary>
        /// Inicia el túnel y devuelve la sesión con la URL, o <c>null</c> si no arrancó o no
        /// imprimió una URL válida dentro del tiempo.
        /// </summary>
        public async Task<SesionTunel?> IniciarAsync(
            ProveedorTunel proveedor,
            int puertoLocal,
            CancellationToken token)
        {
            token.ThrowIfCancellationRequested();

            if (string.IsNullOrWhiteSpace(proveedor.Ejecutable))
            {
                _log($"[{proveedor.Clave}] Ejecutable no disponible.");
                return null;
            }

            string argumentos;
            try
            {
                argumentos = string.Format(proveedor.PlantillaArgs, puertoLocal);
            }
            catch (FormatException ex)
            {
                _log($"[{proveedor.Clave}] Plantilla de argumentos inválida: {ex.Message}");
                return null;
            }

            var psi = new ProcessStartInfo
            {
                FileName = proveedor.Ejecutable,
                Arguments = argumentos,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };
            if (proveedor.EsCloudflare)
                EstadoSesionTunel.AplicarPerfilEfimero(psi);

            var regex = new Regex(
                proveedor.PatronUrl,
                RegexOptions.Compiled | RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);

            var urlTcs = new TaskCompletionSource<string>(
                TaskCreationOptions.RunContinuationsAsynchronously);

            Process? proceso = null;

            try
            {
                proceso = new Process { StartInfo = psi, EnableRaisingEvents = true };

                void Escanear(string? linea)
                {
                    if (string.IsNullOrWhiteSpace(linea)) return;
                    if (urlTcs.Task.IsCompleted) return;
                    Match m = regex.Match(linea);
                    if (m.Success) urlTcs.TrySetResult(m.Value.Trim().TrimEnd('/'));
                }

                proceso.OutputDataReceived += (_, e) => Escanear(e.Data);
                proceso.ErrorDataReceived += (_, e) => Escanear(e.Data);

                if (!proceso.Start())
                {
                    _log($"[{proveedor.Clave}] No se pudo iniciar el proceso.");
                    return null;
                }

                TunnelProcessRegistry.Persistir(_slot, proceso.Id);
                proceso.BeginOutputReadLine();
                proceso.BeginErrorReadLine();

                Task salida = proceso.WaitForExitAsync(CancellationToken.None);
                _ = salida.ContinueWith(t => { _ = t.Exception; }, TaskContinuationOptions.OnlyOnFaulted);

                using var timeoutCts = CancellationTokenSource.CreateLinkedTokenSource(token);
                timeoutCts.CancelAfter(proveedor.TimeoutMs);
                Task timeout = Task.Delay(Timeout.Infinite, timeoutCts.Token);

                Task ganador = await Task.WhenAny(urlTcs.Task, salida, timeout).ConfigureAwait(false);

                if (ganador == urlTcs.Task && urlTcs.Task.Status == TaskStatus.RanToCompletion)
                {
                    string url = await urlTcs.Task.ConfigureAwait(false);
                    _log($"[{proveedor.Clave}] URL obtenida: {url}");
                    return new SesionTunel(proveedor, url, proceso, salida, _slot);
                }

                _log(ganador == salida
                    ? $"[{proveedor.Clave}] El proceso terminó sin URL."
                    : $"[{proveedor.Clave}] Sin URL en {proveedor.TimeoutMs} ms.");

                Matar(proceso);
                return null;
            }
            catch (OperationCanceledException)
            {
                Matar(proceso);
                throw;
            }
            catch (Exception ex)
            {
                _log($"[{proveedor.Clave}] Excepción al iniciar: {ex.Message}");
                Matar(proceso);
                return null;
            }
        }

        private void Matar(Process? proceso)
        {
            TunnelProcessRegistry.MatarYOlvidar(_slot, proceso);
        }
    }
}