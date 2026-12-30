using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Net.Http;
using System.Net.Sockets;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P.Tuneles;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Gestiona un túnel inverso efímero hacia servicios públicos
    /// (Cloudflare Quick Tunnel / localhost.run / serveo.net) sin instalaciones adicionales.
    ///
    /// Mejoras de estabilidad (2026-12-16):
    ///  · Un slot de PID por instancia (<c>p2p-&lt;puerto&gt;</c>): tres managers ya no se
    ///    pisan ni matan el túnel legítimo de otro.
    ///  · El proceso tiene un único dueño: <see cref="Detener"/> sólo mata; el
    ///    <c>finally</c> del intento es quien libera el objeto <see cref="Process"/>.
    ///  · Catálogo único de proveedores, con IPv4 explícito (127.0.0.1) y turno por proveedor.
    ///  · Health-check de la URL pública con clasificación de 429/5xx y cuarentena con
    ///    Retry-After. Un 429 nunca se anuncia como túnel sano.
    ///  · Backoff exponencial acotado con jitter para evitar tormentas sincronizadas.
    /// </summary>
    public class P2PTunnelManager : IDisposable
    {
        private const int BackoffMaxSeg = 30;
        private const int IntervaloSaludSeg = 20;
        private const int FallosSaludPermitidos = 2;
        private const int IntentosSaludInicial = 4;
        private const int EsperaSaludInicialSeg = 3;
        private const int EsperaTurnoProveedorSeg = 8;
        private const int CuarentenaRateLimitMin = 10;

        private static int _barridoLegadoHecho;

        private readonly string _slot;
        private readonly object _sync = new();
        private readonly Dictionary<string, DateTimeOffset> _cuarentenas =
            new(StringComparer.OrdinalIgnoreCase);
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

        /// <summary>Identificador del PID persistido en disco (uno por puerto local).</summary>
        public string Slot => _slot;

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

        public bool EsModoDegradado => ProveedorActivo != null && ProveedorActivo != "Cloudflare Quick Tunnel";
        public string? ProveedorActivo { get; private set; }

        public string? UltimoFallo
        {
            get { lock (_sync) return _ultimoFallo; }
        }

        /// <summary>Última URL pública conocida, o <c>null</c> si aún no está lista.</summary>
        public string? UrlPublica
        {
            get { lock (_sync) return _urlPublica; }
        }

        /// <summary>True si hay proceso vivo y URL pública publicada.</summary>
        public bool Activo
        {
            get
            {
                lock (_sync)
                    return _urlPublica != null && EstaVivo(_proceso);
            }
        }

        public P2PTunnelManager(int puertoLocal = ConfigRed.PuertoApiP2P)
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

                // Durante una versión se limpia también el slot histórico "p2p" que
                // compartían todos los managers. Después nadie lo vuelve a escribir.
                if (Interlocked.Exchange(ref _barridoLegadoHecho, 1) == 0)
                    TunnelProcessRegistry.BarrerHuerfano("p2p");

                // Barrido de restos de una ejecución previa que no pudo limpiarse (crash).
                TunnelProcessRegistry.BarrerHuerfano(_slot);

                if (_bucle is { IsCompleted: false }) return Task.CompletedTask;

                _deseaActivo = true;
                _cts = new CancellationTokenSource();
                var token = _cts.Token;
                _bucle = Task.Run(() => BucleAsync(token), token);
            }
            return Task.CompletedTask;
        }

        /// <summary>Reinicia el administrador del túnel y espera el cierre del bucle anterior.</summary>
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
                    RegistrarFallo("El bucle anterior del túnel no se cerró en 5 s; no se reinicia.");
                    return;
                }
            }

            await IniciarAsync().ConfigureAwait(false);
        }

        /// <summary>Bucle de vigilancia: intenta mantener un túnel vivo y se reconecta si cae.</summary>
        private async Task BucleAsync(CancellationToken token)
        {
            int intento = 0;
            int cursor = 0;

            while (!token.IsCancellationRequested && QuiereActivo())
            {
                IReadOnlyList<ProveedorTunel> candidatos;
                try
                {
                    candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
                }
                catch (Exception ex)
                {
                    RegistrarFallo($"No se pudo consultar el catálogo de proveedores: {ex.Message}");
                    await EsperarAsync(TimeSpan.FromSeconds(10), token).ConfigureAwait(false);
                    continue;
                }

                if (candidatos.Count == 0)
                {
                    RegistrarFallo("No hay proveedores de túnel disponibles (cloudflared/ssh no encontrados).");
                    await EsperarAsync(TimeSpan.FromSeconds(10), token).ConfigureAwait(false);
                    continue;
                }

                DateTimeOffset ahora = DateTimeOffset.UtcNow;
                var libres = candidatos.Where(c => !EstaEnCuarentena(c.Clave, ahora)).ToList();
                if (libres.Count == 0)
                {
                    TimeSpan esperaCuarentena = EsperaHastaFinCuarentena(candidatos, ahora);
                    int segundos = Math.Max(1, (int)Math.Ceiling(esperaCuarentena.TotalSeconds));
                    InvocarReintento(intento + 1, segundos);
                    await EsperarAsync(esperaCuarentena, token).ConfigureAwait(false);
                    continue;
                }

                // Se avanza el cursor por los candidatos libres para no insistir en el
                // mismo proveedor después de un fallo. Las cuarentenas lo saltan.
                ProveedorTunel cand = libres[cursor % libres.Count];
                cursor++;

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
                    Debug.WriteLine($"[P2PTunnel] Error en intento '{cand.Nombre}': {ex.Message}");
                    RegistrarFallo($"{cand.Nombre}: {ex.Message}");
                    causa = "error:" + ex.Message;
                }

                if (token.IsCancellationRequested || !QuiereActivo()) break;

                // Si llegamos aquí, el túnel ya no está operativo (nunca se estableció o se cayó).
                lock (_sync) _urlPublica = null;
                InvocarMuerto(cand.Nombre);

                // Tras una sesión que funcionó, el siguiente intento empieza con 2 s.
                intento = establecido ? 1 : intento + 1;
                int esperaBase = (int)Math.Min(BackoffMaxSeg, Math.Pow(2, Math.Min(intento, 5)));
                int espera = CatalogoProveedoresTunel.ConJitter(esperaBase);
                InvocarReintento(intento, espera);

                await EsperarAsync(TimeSpan.FromSeconds(espera), token).ConfigureAwait(false);
            }
        }

        /// <summary>
        /// Ejecuta un intento de túnel con un proveedor concreto. Devuelve <c>true</c> si
        /// llegó a publicar una URL que superó el chequeo de salud (aunque luego se cayera).
        /// </summary>
        private async Task<bool> EjecutarIntentoAsync(ProveedorTunel proveedor, CancellationToken token)
        {
            string? ejecutable = proveedor.Ejecutable;
            if (string.IsNullOrWhiteSpace(ejecutable))
            {
                RegistrarFallo($"{proveedor.Nombre}: no hay ejecutable de túnel disponible.");
                return false;
            }

            Process? proc = null;
            IDisposable? turno = null;

            try
            {
                // Turno lógico por proveedor: evita conexiones simultáneas de varios managers
                // contra un proveedor con límite de 1 túnel/IP. Si no se consigue, se sigue
                // en modo best-effort (el bucle puede rotar en el siguiente intento).
                try
                {
                    turno = await CatalogoProveedoresTunel
                        .AdquirirTurnoAsync(proveedor.Clave, TimeSpan.FromSeconds(EsperaTurnoProveedorSeg), token)
                        .ConfigureAwait(false);
                }
                catch (OperationCanceledException) { throw; }

                var psi = new ProcessStartInfo
                {
                    FileName = ejecutable,
                    Arguments = string.Format(proveedor.PlantillaArgs, PuertoLocal),
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true
                };

                var tcsUrl = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
                var regex = new Regex(proveedor.PatronUrl, RegexOptions.Compiled | RegexOptions.IgnoreCase);
                var ultimasLineas = new System.Collections.Concurrent.ConcurrentQueue<string>();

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

                proc = new Process { StartInfo = psi, EnableRaisingEvents = true };
                proc.OutputDataReceived += (_, e) => Escanear(e.Data);
                proc.ErrorDataReceived += (_, e) => Escanear(e.Data);

                if (!proc.Start())
                {
                    RegistrarFallo($"{proveedor.Nombre}: no se pudo iniciar el proceso de túnel.");
                    return false;
                }

                lock (_sync) _proceso = proc;
                TunnelProcessRegistry.Persistir(_slot, proc.Id);

                proc.BeginOutputReadLine();
                proc.BeginErrorReadLine();

                var esperaExit = proc.WaitForExitAsync(CancellationToken.None);
                // Observar la tarea para evitar UnobservedTaskException si el proceso se libera antes.
                _ = esperaExit.ContinueWith(t => { _ = t.Exception; }, TaskContinuationOptions.OnlyOnFaulted);

                var esperaTimeout = Task.Delay(proveedor.TimeoutMs, token);
                var ganador = await Task.WhenAny(tcsUrl.Task, esperaExit, esperaTimeout).ConfigureAwait(false);

                if (ganador == tcsUrl.Task && tcsUrl.Task.Status == TaskStatus.RanToCompletion)
                {
                    string url = tcsUrl.Task.Result;
                    ChequeoSalud salud = await EsperarSaludInicialAsync(url, proc, token).ConfigureAwait(false);
                    if (!salud.EsSana || !EstaVivo(proc))
                    {
                        if (salud.EsLimite)
                            Cuarentenar(proveedor.Clave, salud.RetryAfter);

                        RegistrarFallo($"{proveedor.Nombre}: URL publicada pero no saludable ({salud.Detalle}).");
                        return false;
                    }

                    // La conexión ya está validada: se suelta el turno para no retener
                    // indefinidamente al resto de managers durante toda la sesión.
                    try { turno?.Dispose(); } catch { /* intencional: liberar turno best-effort */ }
                    turno = null;

                    lock (_sync)
                    {
                        _urlPublica = url;
                        ProveedorActivo = proveedor.Nombre;
                    }
                    LimpiarCuarentena(proveedor.Clave);

                    string modo = EsModoDegradado ? "Modo degradado (SSH gratuito)" : "Cloudflare Túnel";
                    Debug.WriteLine($"[P2PTunnel] Túnel activo ({proveedor.Nombre}): {url} [{modo}]");
                    TunnelLogger.Escribir(_slot, $"Túnel activo ({proveedor.Nombre}): {url} [{modo}]");
                    InvocarUrl(url);

                    await SupervisarTunelAsync(proc, url, proveedor, esperaExit, token).ConfigureAwait(false);
                    return true;
                }

                string detalle = string.Join(" | ", ultimasLineas.ToArray().TakeLast(4));
                if (string.IsNullOrWhiteSpace(detalle))
                {
                    detalle = ganador == esperaExit
                        ? $"El proceso terminó sin publicar una URL (código {(EstaVivo(proc) ? "desconocido" : "terminado")})."
                        : $"No publicó URL en {proveedor.TimeoutMs / 1000} s.";
                }
                RegistrarFallo($"{proveedor.Nombre}: {detalle}");
                return false;
            }
            finally
            {
                try { turno?.Dispose(); } catch { /* intencional: liberar turno best-effort */ }

                // El dueño del objeto Process es este intento. Detener() no lo libera,
                // así evitamos el "No process is associated with this object" por doble dispose.
                MatarProcesoSeguro(proc);
                if (proc != null)
                {
                    try { proc.Dispose(); }
                    catch (Exception ex) { VisorLog.FalloMudo(ex); }
                }

                lock (_sync)
                {
                    if (ReferenceEquals(_proceso, proc)) _proceso = null;
                }
                TunnelProcessRegistry.Olvidar(_slot);
            }
        }

        /// <summary>
        /// Espera a que la URL pública recién publicada responda. La propagación DNS de
        /// Cloudflare/SSH puede tardar unos segundos, por eso se reintenta antes de rotar.
        /// </summary>
        private async Task<ChequeoSalud> EsperarSaludInicialAsync(
            string url, Process proc, CancellationToken token)
        {
            ChequeoSalud ultimo = ChequeoSalud.Fallo("sin intentos");
            for (int i = 0; i < IntentosSaludInicial; i++)
            {
                if (!EstaVivo(proc))
                    return ChequeoSalud.Fallo("el proceso de túnel terminó durante el arranque");

                ultimo = await ComprobarSaludAsync(url, token).ConfigureAwait(false);
                if (ultimo.EsSana || ultimo.EsLimite) return ultimo;

                if (i < IntentosSaludInicial - 1)
                    await Task.Delay(TimeSpan.FromSeconds(EsperaSaludInicialSeg), token).ConfigureAwait(false);
            }
            return ultimo;
        }

        /// <summary>
        /// Vigila el túnel ya publicado. Si la URL deja de responder o devuelve 429,
        /// devuelve el control al bucle para que limpie la URL y reconecte/rote.
        /// </summary>
        private async Task SupervisarTunelAsync(
            Process proc, string url, ProveedorTunel proveedor, Task esperaExit, CancellationToken token)
        {
            int fallos = 0;
            while (!token.IsCancellationRequested && QuiereActivo() && EstaVivo(proc))
            {
                var espera = Task.Delay(TimeSpan.FromSeconds(IntervaloSaludSeg), token);
                var ganador = await Task.WhenAny(esperaExit, espera).ConfigureAwait(false);
                if (token.IsCancellationRequested) return;
                if (ganador == esperaExit) return;

                ChequeoSalud salud = await ComprobarSaludAsync(url, token).ConfigureAwait(false);
                if (salud.EsSana)
                {
                    fallos = 0;
                    continue;
                }

                if (salud.EsLimite)
                {
                    Cuarentenar(proveedor.Clave, salud.RetryAfter);
                    RegistrarFallo($"{proveedor.Nombre}: límite 429 en la URL pública ({salud.Detalle}).");
                    return;
                }

                fallos++;
                if (fallos >= FallosSaludPermitidos)
                {
                    RegistrarFallo($"{proveedor.Nombre}: la URL pública dejó de responder ({salud.Detalle}).");
                    return;
                }
            }
        }

        /// <summary>
        /// Clasifica la respuesta pública. Cualquier 2xx/3xx/4xx (salvo 429) indica que
        /// el túnel está llegando al servicio; 5xx, timeout o error de red son fallos.
        /// </summary>
        private async Task<ChequeoSalud> ComprobarSaludAsync(string url, CancellationToken token)
        {
            try
            {
                using var http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(8));
                using var req = new HttpRequestMessage(HttpMethod.Get, url);
                using var resp = await http
                    .SendAsync(req, HttpCompletionOption.ResponseHeadersRead, token)
                    .ConfigureAwait(false);

                int codigo = (int)resp.StatusCode;
                if (codigo == 429)
                {
                    TimeSpan? reintento = null;
                    var retryAfter = resp.Headers.RetryAfter;
                    if (retryAfter?.Delta is { } delta)
                        reintento = delta;
                    else if (retryAfter?.Date is { } fecha)
                        reintento = fecha - DateTimeOffset.UtcNow;

                    return ChequeoSalud.Limite($"HTTP {codigo}", reintento);
                }

                if (codigo >= 500)
                    return ChequeoSalud.Fallo($"HTTP {codigo}");

                return ChequeoSalud.Sana($"HTTP {codigo}");
            }
            catch (OperationCanceledException) when (token.IsCancellationRequested)
            {
                throw;
            }
            catch (OperationCanceledException)
            {
                return ChequeoSalud.Fallo("timeout del chequeo de salud");
            }
            catch (HttpRequestException ex)
            {
                if (ex.InnerException is SocketException socket &&
                    (socket.SocketErrorCode == SocketError.HostNotFound ||
                     socket.SocketErrorCode == SocketError.TryAgain))
                {
                    return ChequeoSalud.Fallo("DNS pendiente");
                }
                return ChequeoSalud.Fallo(ex.Message);
            }
            catch (Exception ex)
            {
                return ChequeoSalud.Fallo(ex.Message);
            }
        }

        private async Task EsperarAsync(TimeSpan espera, CancellationToken token)
        {
            try { await Task.Delay(espera, token).ConfigureAwait(false); }
            catch (OperationCanceledException) { }
        }

        private void RegistrarFallo(string detalle)
        {
            lock (_sync) _ultimoFallo = detalle;
            try { FalloConexion?.Invoke(detalle); }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        private void InvocarUrl(string url)
        {
            try { UrlObtenida?.Invoke(url); }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        private void InvocarMuerto(string proveedor)
        {
            try { TunnelMuerto?.Invoke(proveedor); }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        private void InvocarReintento(int intento, int espera)
        {
            try { Reintentando?.Invoke(intento, espera); }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        private bool QuiereActivo()
        {
            lock (_sync) return _deseaActivo && !_disposeado;
        }

        private bool EstaEnCuarentena(string clave, DateTimeOffset ahora)
        {
            lock (_sync)
            {
                if (!_cuarentenas.TryGetValue(clave, out var hasta)) return false;
                if (hasta <= ahora)
                {
                    _cuarentenas.Remove(clave);
                    return false;
                }
                return true;
            }
        }

        private TimeSpan EsperaHastaFinCuarentena(IReadOnlyList<ProveedorTunel> candidatos, DateTimeOffset ahora)
        {
            TimeSpan minimo = TimeSpan.FromSeconds(30);
            lock (_sync)
            {
                foreach (var candidato in candidatos)
                {
                    if (!_cuarentenas.TryGetValue(candidato.Clave, out var hasta)) continue;
                    TimeSpan restante = hasta - ahora;
                    if (restante > TimeSpan.Zero && restante < minimo) minimo = restante;
                }
            }
            return minimo < TimeSpan.FromSeconds(1) ? TimeSpan.FromSeconds(1) : minimo;
        }

        private void Cuarentenar(string clave, TimeSpan? retryAfter)
        {
            TimeSpan duracion = retryAfter ?? TimeSpan.Zero;
            TimeSpan minimo = TimeSpan.FromMinutes(CuarentenaRateLimitMin);
            if (duracion < minimo) duracion = minimo;

            lock (_sync)
            {
                DateTimeOffset hasta = DateTimeOffset.UtcNow + duracion;
                if (!_cuarentenas.TryGetValue(clave, out var actual) || hasta > actual)
                    _cuarentenas[clave] = hasta;
            }
        }

        private void LimpiarCuarentena(string clave)
        {
            lock (_sync) _cuarentenas.Remove(clave);
        }

        private static bool EstaVivo(Process? proc)
        {
            if (proc is null) return false;
            try { return !proc.HasExited; }
            catch (InvalidOperationException) { return false; }
            catch (Exception ex) { VisorLog.FalloMudo(ex); return false; }
        }

        /// <summary>Mata un proceso de túnel sin liberar el objeto (lo libera su dueño).</summary>
        private static void MatarProcesoSeguro(Process? proc)
        {
            if (proc is null) return;
            try
            {
                if (!proc.HasExited)
                    proc.Kill(entireProcessTree: true);
            }
            catch (InvalidOperationException)
            {
                // El proceso ya no está asociado (terminó o lo mató otro hilo).
            }
            catch (Exception ex)
            {
                VisorLog.Error("P2PTunnelManager: error matando proceso", ex);
            }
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
                _urlPublica = null;
            }

            try { cts?.Cancel(); }
            catch (Exception ex) { VisorLog.Error("P2PTunnelManager: error cancelando CTS", ex); }
            MatarProcesoSeguro(proc);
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

        private enum EstadoSalud
        {
            Sana,
            Limite,
            Fallo
        }

        private readonly record struct ChequeoSalud(
            EstadoSalud Estado, string Detalle, TimeSpan? RetryAfter)
        {
            public bool EsSana => Estado == EstadoSalud.Sana;
            public bool EsLimite => Estado == EstadoSalud.Limite;
            public static ChequeoSalud Sana(string detalle) =>
                new(EstadoSalud.Sana, detalle, null);
            public static ChequeoSalud Limite(string detalle, TimeSpan? retryAfter) =>
                new(EstadoSalud.Limite, detalle, retryAfter);
            public static ChequeoSalud Fallo(string detalle) =>
                new(EstadoSalud.Fallo, detalle, null);
        }
    }
}
