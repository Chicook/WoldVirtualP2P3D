using System;
using System.Collections.Concurrent;
using System.Diagnostics;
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

        /// <summary>True si hay proceso de túnel vivo y URL pública publicada.</summary>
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
            _slot = $"p2p-{puertoLocal}";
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
                // Migración: barre también el slot legado compartido ("p2p") durante una versión.
                TunnelProcessRegistry.BarrerHuerfano("p2p");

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
                // Se recalcula cada vuelta: si cloudflared aparece (p. ej. descargado en runtime),
                // el siguiente intento ya lo tendrá en cuenta.
                var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
                if (candidatos.Count == 0) break;
                var cand = candidatos[idx % candidatos.Count];
                idx++;

                bool establecido = false;
                ResultadoSalud? saludFallo = null;
                string causa = "sin-url";
                try
                {
                    establecido = await EjecutarIntentoAsync(cand, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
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
                    : "No encuentro el cliente OpenSSH (ssh.exe).");
                return (false, null);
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
            if (cand.EsCloudflare)
                EstadoSesionTunel.AplicarPerfilEfimero(psi);

            Process? proc = null;
            IDisposable? turno = null;
            var tcsUrl = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
            var regex = new Regex(cand.PatronUrl, RegexOptions.Compiled | RegexOptions.IgnoreCase);
            var ultimasLineas = new ConcurrentQueue<string>();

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
                    lock (_sync) _urlPublica = url;
                    TunelLog.Info($"[P2PTunnel] Túnel activo ({cand.Nombre}): {url}");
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
