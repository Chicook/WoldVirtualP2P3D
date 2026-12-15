using System;
using Visor3D.Services;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Collections.Generic;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D.Services.P2PIPFS
{
    /// <summary>
    /// Nodo P2P del Visor WoldVirtual.
    ///
    /// Flujo P2P (t├║mel SSH prioritario):
    ///   1. GenerateRepositoryZip()  ÔåÆ Comprime el visor completo a disco temporal (~330 MB)
    ///   2. T├║mel SSH Reverso       ÔåÆ Expone el servidor local (puerto 8082) a internet via serveo.net/localhost.run
    ///                                 URL activa SOLO mientras el avatar est├® conectado. Al apagar: URL desaparece.
    ///   3. IPFS en background       ÔåÆ Kubo anuncia el contenido en el DHT para seeding P2P adicional
    ///   4. Fallback CDN             ÔåÆ Pixeldrain/GoFile/Transfer.sh si SSH e IPFS fallan ambos
    ///
    /// Postura de seguridad:
    ///   · La descarga de cloudflared se valida como ejecutable PE (cabecera MZ),
    ///     con tope minimo y maximo de tamano y destino sin puntos de reparseo.
    ///   · El proxy del gateway IPFS solo admite GET/HEAD, valida la ruta
    ///     (<see cref="UrlSegura"/>) y NO abre CORS: el nodo no sirve contenido de
    ///     terceros a scripts de otros origenes.
    ///   · El proxy TCP local reescribe la cabecera Host, solo admite GET/HEAD,
    ///     acota la cabecera HTTP y la URL, y descarta cabeceras smuggling
    ///     (<c>Host</c>, <c>Content-Length</c>, <c>Transfer-Encoding</c>).
    ///   · Tope de clientes simultaneos y timeout de sesion en el proxy TCP.
    /// </summary>
    /// <remarks>
    /// Spanish: Nodo P2P del visor. Valida la descarga de cloudflared como PE, el
    /// proxy IPFS solo admite GET/HEAD sin CORS, y el proxy TCP reescribe el Host
    /// descartando cabeceras smuggling, con topes de clientes y timeout.
    /// 
    /// English: Viewer's P2P node. Validates the cloudflared download as a PE, the
    /// IPFS proxy only allows GET/HEAD without CORS, and the TCP proxy rewrites the
    /// Host header dropping smuggling headers, with client caps and a timeout.
    /// </remarks>
    public class P2PWebNode
    {
        // ÔöÇÔöÇ Propiedades p├║blicas ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        public string NodeId       { get; private set; }
        public string SimulatedUrl { get; private set; }
        public int    Port         { get; private set; } = 8082;
        public string LocalUrl     { get; private set; }
        public string ZipPath      { get; private set; }

        public bool IsZipping { get; private set; } = false;
        public bool ZipReady  { get; private set; } = false;

        public string? ZipPublicUrl { get; private set; }   // URL del ZIP en IPFS o CDN
        public string? GatewayUrl   { get; private set; }   // URL final (Landing en IPFS / CDN)
        public bool    IsOnIpfs     { get; private set; } = false;  // Indica si est├í publicado en red p├║blica/IPFS
        public string? RealCid      => _ipfsPublisher?.LastCid;   // CID para MainWindow

        /// <summary>URL del gateway local en puerto 8082 para acceder a cualquier CID IPFS.</summary>
        public string LocalIpfsGatewayUrl => $"http://127.0.0.1:{Port}/ipfs/";

        /// <summary>True si hay un túnel SSH reverso activo hacia internet.</summary>
        public bool IsTunnelActive => _tunnelProcess != null && !_tunnelProcess.HasExited;

        /// <summary>True si el túnel activo corre en modo degradado (SSH gratuito) vs Cloudflare.</summary>
        public bool IsDegradedMode { get; private set; }

        /// <summary>Disparado cuando el watchdog detecta que el túnel cayó (T2-03).</summary>
        public event Action? OnTunnelDied;

        /// <summary>Disparado cuando el watchdog reestablece exitosamente el túnel (T2-03).</summary>
        public event Action<string>? OnTunnelReconnected;

        // ÔöÇÔöÇ Campos privados ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private HttpListener             _listener;
        private CancellationTokenSource? _cts;
        private readonly string          _repoPath;
        private static readonly HttpClient _http = HttpClientesVisor.Obtener(TimeSpan.FromMinutes(20));
        private static readonly HttpClient _httpGateway = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromMinutes(5));
        private const long MaxCloudflaredBytes = 200L * 1024 * 1024;
        private const long MinCloudflaredBytes = 512L * 1024;
        private int _proxyAtendiendo;

        private IpfsManager?             _ipfsManager;
        private IpfsPublisher?           _ipfsPublisher;
        private Process?                 _tunnelProcess;   // Proceso SSH del t├║mel reverso activo
        private int                      _internalPort;
        private TcpListener?             _proxyListener;   // Proxy TCP local para reescribir Host header

        public event Action<string>? OnStatusChanged;

        // ÔöÇÔöÇ Constructor ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        public P2PWebNode(string username, string repoPath)
        {
            _repoPath = repoPath;

            NodeId       = P2PNodeIdFactory.Create(username);
            SimulatedUrl = $"www.{NodeId}.woldvirtual";

            Port          = TcpPortFinder.FindAvailablePort(8082);
            _internalPort = TcpPortFinder.FindAvailablePort(Port + 1);
            LocalUrl      = $"http://127.0.0.1:{Port}/";

            string tempDir = Path.Combine(Path.GetTempPath(), "WoldVirtualP2P");
            Directory.CreateDirectory(tempDir);
            ZipPath = Path.Combine(tempDir, $"WoldVirtualVisor_{NodeId}.zip");

            _listener = new HttpListener();
            _listener.Prefixes.Add($"http://127.0.0.1:{_internalPort}/");
            _listener.Prefixes.Add($"http://localhost:{_internalPort}/");

            // TimeOut global generoso para archivos grandes
            _http.Timeout = TimeSpan.FromMinutes(20);
        }

        // ÔöÇÔöÇ Inicio ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        public void Start()
        {
            _cts = new CancellationTokenSource();
            _listener.Start();
            Task.Run(() => ListenLoop(_cts.Token));

            // Iniciar proxy TCP para reescribir Host header (evita HTTP 400 por Host de Serveo)
            try
            {
                _proxyListener = new TcpListener(IPAddress.Loopback, Port);
                _proxyListener.Start();
                Task.Run(() => ProxyLoop(_cts.Token));
            }
            catch(Exception ex){
                Debug.WriteLine($"[Proxy-Start] Error: {ex.Message}");
                LogStatus($"ÔÜá´©Å Error iniciando proxy local: {ex.Message}");
            }

            Task.Run(() => RunMainFlowAsync());
            LogStatus("­ƒôª Comprimiendo visor...");
        }

        // ÔöÇÔöÇ Parada ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        public void Stop()
        {
            _cts?.Cancel();
            _cts?.Dispose();
            _cts = null;

            // Detener proxy TCP
            if (_proxyListener != null)
            {
                try { _proxyListener.Stop(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                _proxyListener = null;
            }

            // Matar túnel SSH — cuando muere, la URL pública deja de funcionar y se limpia el PID
            if (_tunnelProcess != null)
            {
                try { _tunnelProcess.Kill(entireProcessTree: true); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                try { _tunnelProcess.Dispose(); }                    catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                Visor3D.RedP2P.TunnelProcessRegistry.MatarYOlvidar("webnodo", _tunnelProcess);
                _tunnelProcess = null;
            }

            if (_listener?.IsListening == true)
                try { _listener.Stop(); _listener.Close(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

            if (_ipfsManager != null)
            {
                try { _ipfsManager.StopDaemon(); _ipfsManager.Dispose(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                _ipfsManager = null;
            }

            if (File.Exists(ZipPath))
                try { File.Delete(ZipPath); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

            LogStatus("ÔÅ╣ Nodo P2P apagado.");
        }

        // ÔöÇÔöÇ Flujo principal: T├║mel SSH (prioritario) ÔåÆ IPFS/CDN (background) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task RunMainFlowAsync()
        {
            // Paso 1 ÔÇö Generar ZIP
            GenerateRepositoryZip();
            if (!ZipReady)
            {
                LogStatus("ÔØî Error generando ZIP. Solo enlace local disponible.");
                GatewayUrl = LocalUrl;
                return;
            }

            double mb = GetFileSizeMB(ZipPath);
            LogStatus($"Ô£à ZIP listo ({mb:F1} MB). Estableciendo presencia en red...");

            // Paso 2 ÔÇö T├║mel SSH reverso (PC-a-PC, visible mientras conectado, desaparece al cerrar)
            string? tunnelUrl = await TryEstablishTunnelAsync(_cts?.Token ?? default);
            if (!string.IsNullOrEmpty(tunnelUrl))
            {
                ZipPublicUrl = $"{tunnelUrl}/visor.zip";
                GatewayUrl   = tunnelUrl;
                IsOnIpfs     = false;
                LogStatus("🌐 ¡Nodo visible! URL activa mientras estés conectado.");

                // IPFS en paralelo para seeding DHT adicional (no bloquea)
                _ = Task.Run(() => RunIpfsBackgroundAsync(_cts?.Token ?? default));

                // Watchdog del túnel WebNodo: monitorizar proceso y relanzar automáticamente si cae (T2-03)
                _ = Task.Run(() => RunWebNodeTunnelWatchdogAsync(_cts?.Token ?? default));
                return;
            }

            // Paso 3 ÔÇö SSH no disponible: intentar IPFS + CDN
            LogStatus("ÔÜá´©Å T├║mel SSH no disponible. Intentando IPFS + CDN...");
            await RunIpfsBackgroundAsync(_cts?.Token ?? default);
        }

        // ÔöÇÔöÇ T├║nel P├║blico ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        /// <summary>
        /// Prioridad:
        ///   1. Cloudflare Quick Tunnel (cloudflared) ÔåÆ HTTPS, SIN p├ígina de advertencia Ô£à
        ///   2. Serveo.net HTTP (port 80)              ÔåÆ HTTPS con p├ígina de advertencia ÔÜá´©Å
        ///   3. Serveo.net port 443                   ÔåÆ HTTPS con p├ígina de advertencia ÔÜá´©Å
        ///   4. localhost.run                          ÔåÆ HTTPS con p├ígina de advertencia ÔÜá´©Å
        /// </summary>
        private async Task<string?> TryEstablishTunnelAsync(CancellationToken token)
        {
            LogStatus("­ƒöî Estableciendo t├║nel p├║blico PC-a-PC...");

            // ÔöÇÔöÇ Opci├│n 1: cloudflared (HTTPS sin advertencia de seguridad) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            string? cfExe = await FindOrDownloadCloudflaredAsync(token);
            if (cfExe != null)
            {
                LogStatus("   ÔåÆ Cloudflare Quick Tunnel (sin advertencia)...");
                string? cfUrl = await TryRunProcessTunnelAsync(
                    cfExe,
                    $"tunnel --url http://127.0.0.1:{Port} --no-autoupdate",
                    @"https://[\w\-]+\.trycloudflare\.com",
                    35000, token);
                if (!string.IsNullOrEmpty(cfUrl))
                {
                    IsDegradedMode = false;
                    LogStatus($"🌐 Túnel activo — Cloudflare: {cfUrl}");
                    Visor3D.RedP2P.TunnelLogger.Escribir("webnodo", $"Túnel Cloudflare activo: {cfUrl} [Cloudflare Túnel]");
                    return cfUrl;
                }
                LogStatus("   │ cloudflared sin respuesta. Probando SSH...");
            }


            // ÔöÇÔöÇ Opciones 2-4: SSH reverso (Serveo, localhost.run) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            string sshExe = @"C:\Windows\System32\OpenSSH\ssh.exe";
            if (!File.Exists(sshExe)) sshExe = "ssh";

            var candidates = new[]
            {
                new {
                    Name = "serveo.net",
                    Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ConnectTimeout=15 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:{Port} serveo.net",
                    Pat  = @"https://(?!console\b)[\w\-]+\.serveo\.net|https://[\w\-]+\.serveousercontent\.com"
                },
                new {
                    Name = "serveo.net:443",
                    Args = $"-p 443 -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ConnectTimeout=15 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:{Port} serveo.net",
                    Pat  = @"https://(?!console\b)[\w\-]+\.serveo\.net|https://[\w\-]+\.serveousercontent\.com"
                },
                new {
                    Name = "localhost.run",
                    Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ConnectTimeout=15 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:{Port} nokey@localhost.run",
                    Pat  = @"https://[\w\-]+\.lhr\.life"
                }
            };

            foreach (var c in candidates)
            {
                if (token.IsCancellationRequested) return null;
                LogStatus($"   ÔåÆ {c.Name}...");

                string? url = await TryRunProcessTunnelAsync(sshExe, c.Args, c.Pat, 23000, token);
                if (!string.IsNullOrEmpty(url))
                {
                    IsDegradedMode = true;
                    LogStatus($"🌐 Túnel activo (Modo degradado SSH) — {c.Name}: {url}");
                    Visor3D.RedP2P.TunnelLogger.Escribir("webnodo", $"Túnel SSH activo ({c.Name}): {url} [Modo degradado (SSH gratuito)]", "WARN");
                    return url;
                }
            }

            LogStatus("ÔÜá´©Å T├║nel no disponible.");
            return null;
        }

        // ÔöÇÔöÇ Buscar (y descargar si no existe) cloudflared ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> FindOrDownloadCloudflaredAsync(CancellationToken token)
        {
            string localApp  = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string binDir    = Path.Combine(localApp, "WoldVirtualP2P3D", "bin");
            try { Directory.CreateDirectory(binDir); } catch { }

            // Ruta canónica en LocalAppData (T2-01: nunca escribir en la carpeta del repositorio)
            string localCf = Path.Combine(binDir, "cloudflared.exe");

            var locations = new List<string>();

            // Resolver "cloudflared" del PATH a rutas absolutas (evita ejecutar un
            // binario arbitrario del directorio de trabajo actual).
            try
            {
                string? pathEnv = Environment.GetEnvironmentVariable("PATH");
                if (!string.IsNullOrEmpty(pathEnv))
                {
                    foreach (string dir in pathEnv.Split(Path.PathSeparator, StringSplitOptions.RemoveEmptyEntries))
                    {
                        string candidato = Path.Combine(dir.Trim().Trim('"'), "cloudflared.exe");
                        if (File.Exists(candidato)) locations.Add(Path.GetFullPath(candidato));
                    }
                }
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

            locations.Add(localCf);
            locations.Add(Path.Combine(localApp, "Programs", "cloudflared", "cloudflared.exe"));
            locations.Add(Path.Combine(progFiles, "Cloudflare", "cloudflared.exe"));
            locations.Add(@"C:\ProgramData\chocolatey\bin\cloudflared.exe");
            locations.Add(Path.Combine(localApp, "Microsoft", "WinGet", "Links", "cloudflared.exe"));

            // 1. Buscar en el sistema
            var vistos = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string loc in locations)
            {
                if (string.IsNullOrWhiteSpace(loc) || !Path.IsPathFullyQualified(loc)) continue;
                string full;
                try { full = Path.GetFullPath(loc); } catch { continue; }
                if (!vistos.Add(full) || !File.Exists(full)) continue;
                if (RutasSeguras.TienePuntoReparseo(full)) continue;

                try
                {
                    var psiTest = ProcesoSeguro.Crear(
                        full, new[] { "--version" }, redirigirSalida: true, redirigirError: true);
                    using var test = Process.Start(psiTest);
                    if (test != null)
                    {
                        var lectura = test.StandardOutput.ReadToEndAsync();
                        var lecturaErr = test.StandardError.ReadToEndAsync();
                        if (test.WaitForExit(3000) && test.ExitCode == 0)
                        {
                            Debug.WriteLine($"[Cloudflared] Encontrado: {full}");
                            return full;
                        }
                        try { test.Kill(entireProcessTree: true); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                    }
                }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }

            // 2. No encontrado -> descargar automáticamente
            if (RutasSeguras.TienePuntoReparseo(binDir))
            {
                LogStatus("Directorio de binarios con punto de reparseo; descarga rechazada.");
                return null;
            }

            string temporal = localCf + ".download-" + Guid.NewGuid().ToString("N");
            LogStatus("Descargando cloudflared (tunel sin advertencia)...");
            try
            {
                const string cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe";
                using var dl = HttpClientesVisor.Obtener(
                    TimeSpan.FromMinutes(3), userAgent: "WoldVirtualP2P/1.0");

                using var resp = await dl.GetAsync(cfUrl, HttpCompletionOption.ResponseHeadersRead, token);
                if (!resp.IsSuccessStatusCode)
                {
                    LogStatus($"Descarga de cloudflared fallo: HTTP {(int)resp.StatusCode}");
                    return null;
                }

                long? anunciado = resp.Content.Headers.ContentLength;
                if (anunciado.HasValue && (anunciado.Value < MinCloudflaredBytes || anunciado.Value > MaxCloudflaredBytes))
                {
                    LogStatus("Tamano anunciado de cloudflared fuera de limites; descarga rechazada.");
                    return null;
                }

                long recibido = 0;
                byte[]? primeros = null;
                await using (var origen = await resp.Content.ReadAsStreamAsync(token))
                await using (var fs = new FileStream(temporal, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    byte[] buffer = new byte[81920];
                    int leidos;
                    while ((leidos = await origen.ReadAsync(buffer.AsMemory(0, buffer.Length), token)) > 0)
                    {
                        if (primeros == null && leidos >= 2)
                            primeros = new[] { buffer[0], buffer[1] };
                        recibido += leidos;
                        if (recibido > MaxCloudflaredBytes)
                            throw new InvalidDataException("La descarga de cloudflared supera el tamano maximo permitido.");
                        await fs.WriteAsync(buffer.AsMemory(0, leidos), token);
                    }
                    await fs.FlushAsync(token);
                }

                if (primeros == null || primeros[0] != (byte)'M' || primeros[1] != (byte)'Z' ||
                    recibido < MinCloudflaredBytes)
                    throw new InvalidDataException("El binario descargado de cloudflared no es un ejecutable PE valido.");

                if (RutasSeguras.TienePuntoReparseo(localCf))
                    throw new InvalidDataException("El destino de cloudflared contiene un punto de reparseo.");

                File.Move(temporal, localCf, overwrite: true);
                LogStatus("cloudflared descargado correctamente.");
                Debug.WriteLine($"[Cloudflared] Descargado en: {localCf}");
                return localCf;
            }
            catch(Exception ex){
                LogStatus($"No se pudo descargar cloudflared: {ex.Message}");
                Debug.WriteLine($"[Cloudflared-DL] {ex}");
            }
            finally
            {
                try { if (File.Exists(temporal)) File.Delete(temporal); }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }

            return null;
        }

        private async Task<string?> TryRunProcessTunnelAsync(
            string exe, string args, string urlPattern, int timeoutMs, CancellationToken token)
        {
            Visor3D.RedP2P.TunnelProcessRegistry.BarrerHuerfano("webnodo");
            var result = await EphemeralTunnelRunner.StartAsync(exe, args, urlPattern, timeoutMs, token);
            if (result == null) return null;

            _tunnelProcess = result.Process;
            Visor3D.RedP2P.TunnelProcessRegistry.Persistir("webnodo", result.Process.Id);
            Visor3D.RedP2P.TunnelLogger.Escribir("webnodo", $"Proceso de túnel iniciado (PID {result.Process.Id}): {result.Url}");
            return result.Url;
        }

        // ── Watchdog del túnel WebNodo (T2-03) ──────────────────────
        private async Task RunWebNodeTunnelWatchdogAsync(CancellationToken token)
        {
            int intento = 0;
            while (!token.IsCancellationRequested)
            {
                var proc = _tunnelProcess;
                if (proc != null && !proc.HasExited)
                {
                    try
                    {
                        await proc.WaitForExitAsync(token).ConfigureAwait(false);
                    }
                    catch (OperationCanceledException) { break; }
                }

                if (token.IsCancellationRequested) break;

                Visor3D.RedP2P.TunnelLogger.Escribir("webnodo", "Túnel WebNodo caído. Iniciando reconexión automática...", "WARN");
                LogStatus("⚠️ Túnel WebNodo caído. Reconectando...");
                OnTunnelDied?.Invoke();

                intento++;
                int espera = Math.Min(30, 5 * (int)Math.Pow(2, Math.Min(intento - 1, 3)));
                try
                {
                    await Task.Delay(TimeSpan.FromSeconds(espera), token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }

                if (token.IsCancellationRequested) break;

                string? nuevaUrl = await TryEstablishTunnelAsync(token).ConfigureAwait(false);
                if (!string.IsNullOrEmpty(nuevaUrl))
                {
                    intento = 0;
                    ZipPublicUrl = $"{nuevaUrl}/visor.zip";
                    GatewayUrl = nuevaUrl;
                    Visor3D.RedP2P.TunnelLogger.Escribir("webnodo", $"Túnel WebNodo reestablecido: {nuevaUrl}");
                    LogStatus($"🌐 Túnel reconectado: {nuevaUrl}");
                    OnTunnelReconnected?.Invoke(nuevaUrl);
                }
            }
        }


        // ÔöÇÔöÇ IPFS + CDN (ejecutado en background o como fallback si SSH falla) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task RunIpfsBackgroundAsync(CancellationToken token)
        {
            _ipfsManager   = new IpfsManager();
            _ipfsManager.OnStatusChanged += msg => LogStatus(msg);
            _ipfsPublisher = new IpfsPublisher(_ipfsManager);

            bool ipfsReady = false;
            try   { ipfsReady = await _ipfsManager.EnsureReadyAsync(token); }
            catch(Exception ex){ LogStatus($"ÔÜá´©Å IPFS: {ex.Message}"); }

            if (ipfsReady && _ipfsPublisher != null)
            {
                LogStatus("­ƒÜÇ [IPFS BG] Publicando ZIP en la red IPFS...");
                string? zipCid = await _ipfsPublisher.PublishAndPinAsync(ZipPath, token);

                if (!string.IsNullOrEmpty(zipCid))
                {
                    string tempDir = Path.Combine(Path.GetTempPath(), $"WVHtml_{NodeId}");
                    Directory.CreateDirectory(tempDir);
                    File.WriteAllText(Path.Combine(tempDir, "index.html"),
                        GetLandingHtml($"/ipfs/{zipCid}", isIpfsHosted: true, zipCid: zipCid),
                        Encoding.UTF8);

                    string? landingCid = await _ipfsPublisher.PublishDirectoryAsync(tempDir, token);
                    try { Directory.Delete(tempDir, true); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

                    if (!string.IsNullOrEmpty(landingCid))
                    {
                        // Solo actualizar GatewayUrl si el t├║mel no est├í activo
                        if (string.IsNullOrEmpty(GatewayUrl) || GatewayUrl == LocalUrl)
                        {
                            string bestGw = await SelectBestGatewayUrlAsync(landingCid);
                            int    idx    = bestGw.IndexOf("/ipfs/");
                            string pfx    = idx > 0 ? bestGw.Substring(0, idx + 6) : "https://ipfs.io/ipfs/";
                            ZipPublicUrl  = $"{pfx}{zipCid}";
                            GatewayUrl    = bestGw;
                            IsOnIpfs      = true;
                            LogStatus("Ô£à [IPFS] Enlace IPFS listo. C├│pialo y comp├írtelo.");
                        }
                        else
                        {
                            LogStatus($"­ƒôî [IPFS BG] Seeding DHT activo ÔÇö CID landing: {landingCid}");
                        }
                        PreloadCidsOnPublicGateways(landingCid, zipCid);
                        return;
                    }
                }
            }

            // CDN fallback (solo si no hay t├║nel ni IPFS)
            if (!string.IsNullOrEmpty(GatewayUrl) && GatewayUrl != LocalUrl) return;

            LogStatus("ÔÜá´©Å IPFS no disponible. Intentando CDN...");
            string? cdnUrl = await TryUploadZipAsync();
            if (!string.IsNullOrEmpty(cdnUrl))
            {
                ZipPublicUrl = cdnUrl;
                GatewayUrl   = cdnUrl;
                IsOnIpfs     = true;
                LogStatus("Ô£à Enlace CDN listo. C├│pialo y comp├írtelo.");
            }
            else
            {
                GatewayUrl = LocalUrl;
                LogStatus($"ÔÜá´©Å Solo enlace local activo: {LocalUrl}");
            }
        }

        // ÔöÇÔöÇ Selecci├│n din├ímica de la mejor pasarela p├║blica (evita bloqueos DNS de ISPs) ÔöÇÔöÇ
        private async Task<string> SelectBestGatewayUrlAsync(string landingCid)
        {
            string[] candidateGateways = {
                "https://4everland.io/ipfs/",
                "https://w3s.link/ipfs/",
                "https://ipfs.eth.aragon.network/ipfs/",
                "https://cf-ipfs.com/ipfs/",
                "https://storry.tv/ipfs/",
                "https://ipfs.io/ipfs/",
                "https://cloudflare-ipfs.com/ipfs/",
                "https://dweb.link/ipfs/"
            };

            LogStatus("­ƒöì Verificando pasarelas IPFS libres de bloqueo ISP...");

            using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(6));
            using var httpClient = HttpClientesVisor.Obtener(
                TimeSpan.FromSeconds(4),
                userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36");

            var testTasks = new List<Task<(string gw, bool reachable)>>();

            foreach (var gw in candidateGateways)
            {
                testTasks.Add(Task.Run(async () =>
                {
                    try
                    {
                        // Extraer el dominio ra├¡z para hacer la petici├│n r├ípida y evitar DHT lookup
                        string rootUrl = gw;
                        int ipfsIdx = gw.IndexOf("/ipfs/");
                        if (ipfsIdx > 0)
                        {
                            rootUrl = gw.Substring(0, ipfsIdx + 1);
                        }

                        using var req = new HttpRequestMessage(HttpMethod.Head, rootUrl);
                        using var resp = await httpClient.SendAsync(req, cts.Token);
                        return (gw, true);
                    }
                    catch(Exception ex){
                        Debug.WriteLine($"[GatewayTest] {gw} bloqueado o inactivo: {ex.Message}");
                        return (gw, false);
                    }
                }));
            }

            var results = await Task.WhenAll(testTasks);

            foreach (var res in results)
            {
                if (res.reachable)
                {
                    LogStatus($"Ô£¿ Pasarela ├│ptima detectada: {res.gw}");
                    return $"{res.gw}{landingCid}";
                }
            }

            // Si todas fallan o el usuario no tiene internet, usar el gateway local
            LogStatus("ÔÜá´©Å No se detect├│ ninguna pasarela p├║blica activa. Usando pasarela local Kubo.");
            return $"http://127.0.0.1:8080/ipfs/{landingCid}";
        }

        // ÔöÇÔöÇ Precarga Activa de Pasarelas IPFS ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private void PreloadCidsOnPublicGateways(string landingCid, string zipCid)
        {
            string[] gateways = {
                "https://ipfs.io/ipfs/",
                "https://dweb.link/ipfs/",
                "https://gateway.pinata.cloud/ipfs/",
                "https://w3s.link/ipfs/"
            };

            Task.Run(async () =>
            {
                using var client = HttpClientesVisor.Obtener(
                    TimeSpan.FromSeconds(25),
                    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36");

                LogStatus("­ƒôí Enrutando contenido con pasarelas IPFS p├║blicas...");
                
                var tasks = new List<Task>();

                foreach (var gw in gateways)
                {
                    // 1. Forzar precarga de la Landing Page (descarga el peque├▒o archivo index.html)
                    tasks.Add(Task.Run(async () =>
                    {
                        try
                        {
                            var resp = await client.GetAsync($"{gw}{landingCid}");
                            Debug.WriteLine($"[Preload-Landing] {gw} ÔåÆ {(int)resp.StatusCode}");
                        }
                        catch(Exception ex){
                            Debug.WriteLine($"[Preload-Landing-Error] {gw} ÔåÆ {ex.Message}");
                        }
                    }));

                    // 2. Forzar b├║squeda de proveedor del archivo ZIP (HEAD request)
                    // Esto obliga a la pasarela a consultar el DHT e indexar el archivo grande sin descargar los 300MB completos
                    tasks.Add(Task.Run(async () =>
                    {
                        try
                        {
                            using var req = new HttpRequestMessage(HttpMethod.Head, $"{gw}{zipCid}");
                            var resp = await client.SendAsync(req);
                            Debug.WriteLine($"[Preload-Zip] {gw} ÔåÆ {(int)resp.StatusCode}");
                        }
                        catch(Exception ex){
                            Debug.WriteLine($"[Preload-Zip-Error] {gw} ÔåÆ {ex.Message}");
                        }
                    }));
                }

                await Task.WhenAll(tasks);
                LogStatus("Ô£à Pasarelas IPFS enlazadas con ├®xito.");
            });
        }

        // ÔöÇÔöÇ Cadena de servicios de upload (Fallback) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> TryUploadZipAsync()
        {
            string fn = $"WoldVirtualVisor_{NodeId}.zip";

            // ÔöÇÔöÇ 1. Pixeldrain (enlace directo, sin l├¡mite de tama├▒o, muy fiable) ÔöÇÔöÇ
            LogStatus("­ƒôñ Subiendo a Pixeldrain...");
            string? url = await UploadToPixeldrainAsync(ZipPath, fn);
            if (!string.IsNullOrEmpty(url)) return url;

            // ÔöÇÔöÇ 2. GoFile.io (sin l├¡mite, gran fiabilidad, retorna p├ígina de descarga) ÔöÇ
            LogStatus("­ƒôñ Pixeldrain fall├│. Intentando GoFile.io...");
            url = await UploadToGoFileAsync(ZipPath, fn);
            if (!string.IsNullOrEmpty(url)) return url;

            // ÔöÇÔöÇ 3. Transfer.sh (14 d├¡as, hasta 10 GB, enlace directo) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            LogStatus("­ƒôñ GoFile fall├│. Intentando Transfer.sh...");
            url = await UploadToTransferShAsync(ZipPath, fn);
            if (!string.IsNullOrEmpty(url)) return url;

            // ÔöÇÔöÇ 4. 0x0.st (an├│nimo, hasta 512 MB) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            LogStatus("­ƒôñ Transfer.sh fall├│. Intentando 0x0.st...");
            url = await UploadTo0x0Async(ZipPath, fn);
            if (!string.IsNullOrEmpty(url)) return url;

            return null;
        }

        // ÔöÇÔöÇ pixeldrain.com ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> UploadToPixeldrainAsync(string filePath, string fileName)
        {
            try
            {
                using var req  = new HttpRequestMessage(HttpMethod.Post, "https://pixeldrain.com/api/file");
                using var form = new MultipartFormDataContent();
                form.Add(new StringContent(fileName), "name");

                using var fs      = File.OpenRead(filePath);
                var       content = new StreamContent(fs);
                content.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/zip");
                form.Add(content, "file", fileName);
                req.Content = form;

                var resp = await _http.SendAsync(req);
                string body = await HttpClientesVisor.LeerTextoAcotado(
                    _http, resp, LimitesEntrada.MaxCuerpoApi);
                Debug.WriteLine($"[Pixeldrain] HTTP {(int)resp.StatusCode} ÔåÆ {body}");

                if (resp.IsSuccessStatusCode)
                {
                    using var doc = LimitesEntrada.ParsearJson(body);
                    if (doc.RootElement.TryGetProperty("id", out var idEl))
                    {
                        string id = idEl.GetString() ?? "";
                        if (!string.IsNullOrEmpty(id))
                            return $"https://pixeldrain.com/api/file/{id}?download";
                    }
                }
            }
            catch(Exception ex){ Debug.WriteLine($"[Pixeldrain] Error: {ex.Message}"); }
            return null;
        }

        // ÔöÇÔöÇ gofile.io ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> UploadToGoFileAsync(string filePath, string fileName)
        {
            try
            {
                string server = "store1";
                try
                {
                    var srvResp = await HttpClientesVisor.ObtenerTextoAcotado(
                        _http, "https://api.gofile.io/servers", LimitesEntrada.MaxCuerpoApi);
                    using var srvDoc = LimitesEntrada.ParsearJson(srvResp);
                    var data = srvDoc.RootElement.GetProperty("data");
                    if (data.TryGetProperty("servers", out var servers) && servers.GetArrayLength() > 0)
                    {
                        server = servers[0].GetProperty("name").GetString() ?? server;
                    }
                }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

                Debug.WriteLine($"[GoFile] Usando servidor: {server}");

                using var form = new MultipartFormDataContent();
                using var fs   = File.OpenRead(filePath);
                var content    = new StreamContent(fs);
                content.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/zip");
                form.Add(content, "file", fileName);

                var resp = await _http.PostAsync($"https://{server}.gofile.io/contents/uploadfile", form);
                string body = await HttpClientesVisor.LeerTextoAcotado(
                    _http, resp, LimitesEntrada.MaxCuerpoApi);
                Debug.WriteLine($"[GoFile] HTTP {(int)resp.StatusCode} ÔåÆ {body[..Math.Min(200,body.Length)]}");

                if (resp.IsSuccessStatusCode)
                {
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("status", out var st) && st.GetString() == "ok")
                    {
                        var d = doc.RootElement.GetProperty("data");
                        if (d.TryGetProperty("downloadPage", out var dp))
                        {
                            string page = dp.GetString() ?? "";
                            if (!string.IsNullOrEmpty(page)) return page;
                        }
                    }
                }
            }
            catch(Exception ex){ Debug.WriteLine($"[GoFile] Error: {ex.Message}"); }
            return null;
        }

        // ÔöÇÔöÇ transfer.sh ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> UploadToTransferShAsync(string filePath, string fileName)
        {
            try
            {
                using var req  = new HttpRequestMessage(HttpMethod.Put, $"https://transfer.sh/{Uri.EscapeDataString(fileName)}");
                req.Headers.Add("Max-Downloads", "500");
                req.Headers.Add("Max-Days", "14");

                using var fs = File.OpenRead(filePath);
                req.Content  = new StreamContent(fs);
                req.Content.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/zip");

                var resp = await _http.SendAsync(req);
                string result = (await HttpClientesVisor.LeerTextoAcotado(
                    _http, resp, LimitesEntrada.MaxCuerpoApi)).Trim();
                Debug.WriteLine($"[Transfer.sh] HTTP {(int)resp.StatusCode} ÔåÆ {result}");

                if (resp.IsSuccessStatusCode && (result.StartsWith("https://") || result.StartsWith("http://")))
                    return result;
            }
            catch(Exception ex){ Debug.WriteLine($"[Transfer.sh] Error: {ex.Message}"); }
            return null;
        }

        // ÔöÇÔöÇ 0x0.st ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> UploadTo0x0Async(string filePath, string fileName)
        {
            try
            {
                using var form = new MultipartFormDataContent();
                using var fs   = File.OpenRead(filePath);
                var content    = new StreamContent(fs);
                content.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/zip");
                form.Add(content, "file", fileName);

                using var req = new HttpRequestMessage(HttpMethod.Post, "https://0x0.st");
                req.Headers.UserAgent.ParseAdd("WoldVirtualP2P/1.0");
                req.Content = form;

                var resp = await _http.SendAsync(req);
                string result = (await HttpClientesVisor.LeerTextoAcotado(
                    _http, resp, LimitesEntrada.MaxCuerpoApi)).Trim();
                Debug.WriteLine($"[0x0.st] HTTP {(int)resp.StatusCode} ÔåÆ {result}");

                if (resp.IsSuccessStatusCode && (result.StartsWith("https://") || result.StartsWith("http://")))
                    return result;
            }
            catch(Exception ex){ Debug.WriteLine($"[0x0.st] Error: {ex.Message}"); }
            return null;
        }

        // ÔöÇÔöÇ Servidor HTTP local: landing + ZIP + IPFS gateway proxy ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task ListenLoop(CancellationToken token)
        {
            while (!token.IsCancellationRequested && _listener.IsListening)
            {
                try
                {
                    var ctx     = await _listener.GetContextAsync();
                    // Preservar la ruta original (no .ToLower()) porque los CIDs son case-sensitive
                    string path = ctx.Request.Url?.AbsolutePath ?? "/";
                    string pLow = path.ToLowerInvariant();

                    if      (pLow == "/visor.zip")         await ServeZipAsync(ctx.Response);
                    else if (pLow == "/status")             await ServeStatusAsync(ctx.Response);
                    else if (pLow.StartsWith("/ipfs/") ||
                             pLow.StartsWith("/ipns/"))     await ServeIpfsProxyAsync(ctx.Request, ctx.Response, token);
                    else                                    await ServeLandingAsync(ctx.Response);

                    try { ctx.Response.OutputStream.Close(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                }
                catch(ObjectDisposedException){ break; }
                catch(Exception ex){ Debug.WriteLine($"[HTTP] {ex.Message}"); }
            }
        }

        // Gateway IPFS local: proxy transparente hacia Kubo:8080 (solo GET/HEAD, ruta validada).
        // Se elimina CORS abierto: el nodo no expone contenido de terceros a scripts de otros orígenes.
        private async Task ServeIpfsProxyAsync(HttpListenerRequest req, HttpListenerResponse r, CancellationToken ct)
        {
            bool esHead = string.Equals(req.HttpMethod, "HEAD", StringComparison.OrdinalIgnoreCase);
            if (!esHead && !string.Equals(req.HttpMethod, "GET", StringComparison.Ordinal))
            {
                await EscribirTextoAsync(r, 405, "Método no permitido.");
                return;
            }

            string? originalPath = req.Url?.AbsolutePath;
            string query = req.Url?.Query ?? "";
            if (string.IsNullOrEmpty(originalPath) ||
                originalPath.Length > LimitesEntrada.MaxRutaWeb ||
                !UrlSegura.EsRutaWebPermitida(originalPath) ||
                query.Length > LimitesEntrada.MaxUrl ||
                ContieneControl(query) ||
                !(originalPath.StartsWith("/ipfs/", StringComparison.Ordinal) ||
                  originalPath.StartsWith("/ipns/", StringComparison.Ordinal)) ||
                originalPath.Length <= 6)
            {
                await EscribirTextoAsync(r, 400, "Ruta IPFS inválida.");
                return;
            }

            string kuboUrl = $"{IpfsManager.GatewayUrl}{originalPath}{query}";
            Debug.WriteLine($"[IPFS-Proxy] {originalPath} -> {kuboUrl}");

            try
            {
                using var proxyReq = new HttpRequestMessage(esHead ? HttpMethod.Head : HttpMethod.Get, kuboUrl);
                // Forzar streaming para no cargar 330 MB en RAM.
                using var proxyResp = await _httpGateway.SendAsync(
                    proxyReq, HttpCompletionOption.ResponseHeadersRead, ct);

                r.StatusCode = (int)proxyResp.StatusCode;

                string ctUpstream = proxyResp.Content.Headers.ContentType?.ToString()
                                    ?? "application/octet-stream";
                r.ContentType = ctUpstream.Length <= 200 ? ctUpstream : "application/octet-stream";

                string? disposicion = proxyResp.Content.Headers.ContentDisposition?.ToString();
                if (!string.IsNullOrEmpty(disposicion) &&
                    disposicion.Length <= 1024 && !ContieneControl(disposicion))
                    r.AddHeader("Content-Disposition", disposicion);

                r.AddHeader("X-Content-Type-Options", "nosniff");
                r.AddHeader("X-Frame-Options", "DENY");
                r.AddHeader("Referrer-Policy", "no-referrer");
                r.AddHeader("Cache-Control", "no-store");

                if (proxyResp.Content.Headers.ContentLength.HasValue)
                    r.ContentLength64 = proxyResp.Content.Headers.ContentLength.Value;

                if (!esHead)
                {
                    await using var upstreamStream = await proxyResp.Content.ReadAsStreamAsync(ct);
                    await upstreamStream.CopyToAsync(r.OutputStream, ct);
                }
            }
            catch(OperationCanceledException){ }
            catch(Exception ex){
                Debug.WriteLine($"[IPFS-Proxy] Error: {ex.Message}");
                await EscribirTextoAsync(r, 502, "Contenido IPFS no disponible temporalmente.");
            }
        }

        private async Task EscribirTextoAsync(HttpListenerResponse r, int status, string mensaje)
        {
            try
            {
                CabecerasSeguras.AplicarApi(r);
                byte[] msg = Encoding.UTF8.GetBytes(mensaje);
                r.StatusCode = status;
                r.ContentType = "text/plain; charset=UTF-8";
                r.ContentLength64 = msg.Length;
                await r.OutputStream.WriteAsync(msg, 0, msg.Length);
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
        }

        private async Task ServeZipAsync(HttpListenerResponse r)
        {
            if (!ZipReady || !File.Exists(ZipPath))
            {
                byte[] msg = Encoding.UTF8.GetBytes("ZIP generandose, espera unos segundos.");
                CabecerasSeguras.AplicarApi(r);
                r.StatusCode = 503; r.ContentType = "text/plain; charset=UTF-8";
                r.ContentLength64 = msg.Length;
                await r.OutputStream.WriteAsync(msg, 0, msg.Length);
                return;
            }

            CabecerasSeguras.AplicarApi(r);
            string nombreZip = RutasSeguras.SanearNombreArchivo(
                $"WoldVirtual_Visor_{NodeId}.zip", "WoldVirtual_Visor.zip");
            r.StatusCode  = 200;
            r.ContentType = "application/zip";
            r.AddHeader("Content-Disposition", $"attachment; filename=\"{nombreZip}\"");
            await using var fs = File.OpenRead(ZipPath);
            r.ContentLength64 = fs.Length;
            await fs.CopyToAsync(r.OutputStream);
        }

        private async Task ServeStatusAsync(HttpListenerResponse r)
        {
            string json = JsonSerializer.Serialize(new
            {
                zipReady = ZipReady,
                isOnIpfs = IsOnIpfs,
                publicUrl = ZipPublicUrl ?? "",
                gatewayUrl = GatewayUrl ?? "",
                localUrl = LocalUrl
            });
            byte[] buf = Encoding.UTF8.GetBytes(json);
            CabecerasSeguras.AplicarApi(r);
            r.StatusCode = 200; r.ContentType = "application/json; charset=UTF-8";
            r.ContentLength64 = buf.Length;
            await r.OutputStream.WriteAsync(buf, 0, buf.Length);
        }

        private async Task ServeLandingAsync(HttpListenerResponse r)
        {
            string dl;
            bool   isIpfs  = false;
            string? zipCid = null;

            if (ZipReady)
            {
                dl = "/visor.zip";
            }
            else if (!string.IsNullOrEmpty(ZipPublicUrl))
            {
                dl     = ZipPublicUrl;
                isIpfs = IsOnIpfs && ZipPublicUrl.Contains("/ipfs/");
                if (isIpfs)
                {
                    int ls = ZipPublicUrl.LastIndexOf('/');
                    if (ls >= 0) zipCid = ZipPublicUrl.Substring(ls + 1);
                }
            }
            else
            {
                dl = "#";
            }

            byte[] buf = Encoding.UTF8.GetBytes(GetLandingHtml(dl, isIpfs, zipCid));
            CabecerasSeguras.AplicarPortal(r, esRespuestaHtml: true);
            r.StatusCode = 200; r.ContentType = "text/html; charset=UTF-8";
            r.ContentLength64 = buf.Length;
            await r.OutputStream.WriteAsync(buf, 0, buf.Length);
        }

        private static bool ContieneControl(string texto)
        {
            foreach (char c in texto)
            {
                if (c == '\0' || c == '\r' || c == '\n' || (char.IsControl(c) && c != '\t'))
                    return true;
            }
            return false;
        }

        private static string SanearUrlLanding(string? url)
        {
            if (string.IsNullOrWhiteSpace(url)) return "#";
            string u = url.Trim();
            if (u == "#") return "#";
            if (u.StartsWith("/", StringComparison.Ordinal) && !u.StartsWith("//", StringComparison.Ordinal))
                return u.Length <= LimitesEntrada.MaxRutaWeb && UrlSegura.EsRutaWebPermitida(u) ? u : "#";
            return UrlSegura.EsUrlHttpValida(u, out _) ? u : "#";
        }

        private void GenerateRepositoryZip()
        {
            if (IsZipping) return;
            IsZipping = true; ZipReady = false;
            try
            {
                if (File.Exists(ZipPath)) File.Delete(ZipPath);
                using var zip     = new FileStream(ZipPath, FileMode.Create);
                using var archive = new ZipArchive(zip, ZipArchiveMode.Create);
                AddDirectoryToZip(archive, _repoPath, _repoPath);
                ZipReady = true;
            }
            catch(Exception ex){
                LogStatus($"Error al comprimir: {ex.Message}");
                Debug.WriteLine($"[ZIP] {ex}");
            }
            finally { IsZipping = false; }
        }

        private void AddDirectoryToZip(ZipArchive archive, string sourceDir, string rootDir)
        {
            foreach (string file in Directory.GetFiles(sourceDir))
            {
                string ext  = Path.GetExtension(file).ToLower();
                if (ext is ".zip" or ".tmp" or ".log") continue;
                if (Path.GetFileName(file).ToLower() is "vram_status.json") continue;

                string rel = Path.GetRelativePath(rootDir, file);
                try { archive.CreateEntryFromFile(file, rel); }
                catch(Exception ex){ Debug.WriteLine($"[ZIP-skip] {rel}: {ex.Message}"); }
            }
            foreach (string dir in Directory.GetDirectories(sourceDir))
            {
                string d = Path.GetFileName(dir).ToLower();
                // Excluir solo lo estrictamente necesario para reducir tama├▒o
                if (d is ".git" or ".gemini" or ".ipfs-woldvirtual" or ".godot"
                       or "peers" or "logs" or "temp" or "tmp" or "wcvcoinmtb") continue;
                AddDirectoryToZip(archive, dir, rootDir);
            }
        }

        // ÔöÇÔöÇ Landing page HTML ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private string GetLandingHtml(string downloadUrl, bool isIpfsHosted = false, string? zipCid = null)
        {
            downloadUrl = SanearUrlLanding(downloadUrl);
            zipCid = string.IsNullOrWhiteSpace(zipCid) ? null : zipCid.Trim();
            string nodeIdHtml = WebUtility.HtmlEncode(NodeId ?? "");
            string urlHtml = WebUtility.HtmlEncode(downloadUrl);
            string cidHtml = WebUtility.HtmlEncode(zipCid ?? "");
            bool   hasLink     = !string.IsNullOrEmpty(downloadUrl) && downloadUrl != "#";
            // Es "p├║blico" si la URL es absoluta Y externa, O si es relativa pero hay t├║mel activo
            bool   isPublic    = hasLink && (
                                    (downloadUrl.StartsWith("https://") || downloadUrl.StartsWith("http://")) &&
                                    !downloadUrl.StartsWith("http://127")
                                 ) || (downloadUrl.StartsWith("/") && IsTunnelActive);

            string btnClass    = hasLink ? "" : "disabled";
            string statusColor = isPublic ? "#00ff8c" : "#FBB824";
            string statusMsg   = isPublic
                ? (IsTunnelActive && downloadUrl.StartsWith("/")
                    ? "Ô£à Nodo activo. Descarga directa desde tu PC."
                    : isIpfsHosted ? "Ô£à Descarga descentralizada IPFS disponible." : "Ô£à Descarga directa disponible.")
                : (ZipReady ? "ÔÜá´©Å Solo red local. Subiendo a servidor..." : "ÔÅ│ Generando ZIP...");

            string service = isPublic
                ? (IsTunnelActive && downloadUrl.StartsWith("/") ? "T├║mel SSH Directo (PC-a-PC)"
                   : isIpfsHosted ? "Red IPFS (P2P)"
                   : downloadUrl.Contains("pixeldrain") ? "Pixeldrain"
                   : downloadUrl.Contains("gofile")   ? "GoFile.io"
                   : downloadUrl.Contains("transfer")  ? "Transfer.sh"
                   : downloadUrl.Contains("0x0")       ? "0x0.st"
                   : "CDN")
                : "servidor local";

            string extraIpfsBox = "";
            if (isIpfsHosted && !string.IsNullOrEmpty(zipCid))
            {
                extraIpfsBox = $@"
  <div class=""info-box"" style=""margin-top: 14px; border-color: rgba(0,255,140,0.3);"">
    <span class=""lbl"" style=""color: #00ff8c;"">CID del Visor (IPFS)</span>
    <span class=""val"" style=""color: #fff; font-family: monospace; font-size: 11px;"">{cidHtml}</span>
  </div>";
            }

            return $@"<!DOCTYPE html>
<html lang=""es"">
<head>
<meta charset=""UTF-8"">
<meta name=""viewport"" content=""width=device-width,initial-scale=1"">
<title>Invitaci├│n ÔÇö Wold Virtual P2P 3D</title>
<link href=""https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap"" rel=""stylesheet"">
<style>
:root{{--bg:#060913;--card:rgba(17,22,37,.8);--cyan:#66FCF1;--teal:#45A29E;--green:#00ff8c;--text:#C5C6C7;--white:#FFF;}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:var(--bg);color:var(--text);font-family:'Outfit',sans-serif;min-height:100vh;display:flex;align-items:center;justify-content:center}}
body::before{{content:'';position:fixed;inset:0;background-image:linear-gradient(rgba(102,252,241,.03)1px,transparent 1px),linear-gradient(90deg,rgba(102,252,241,.03)1px,transparent 1px);background-size:30px 30px;pointer-events:none}}
.card{{width:90%;max-width:560px;background:var(--card);border:1px solid var(--teal);border-top:3px solid var(--cyan);border-radius:18px;padding:44px;backdrop-filter:blur(14px);box-shadow:0 8px 40px rgba(0,0,0,.4),0 0 24px rgba(102,252,241,.12);text-align:center}}
.icon{{font-size:54px;margin-bottom:12px;filter:drop-shadow(0 0 12px var(--cyan))}}
h1{{font-size:28px;font-weight:800;color:var(--white);letter-spacing:2px;text-transform:uppercase;text-shadow:0 0 14px rgba(102,252,241,.4)}}
.sub{{color:var(--cyan);font-size:12px;font-weight:600;letter-spacing:3px;text-transform:uppercase;margin:6px 0 28px}}
.info-box{{background:rgba(6,9,19,.85);border:1px dashed rgba(102,252,241,.3);border-radius:10px;padding:16px;margin-bottom:22px;text-align:left}}
.lbl{{font-size:10px;text-transform:uppercase;letter-spacing:2px;color:var(--teal);display:block;margin-bottom:4px}}
.val{{font-size:14px;font-weight:600;color:var(--green);word-break:break-all}}
p.desc{{font-size:14px;line-height:1.7;margin-bottom:28px}}
a.btn{{display:block;background:transparent;color:var(--cyan);border:2px solid var(--cyan);padding:15px 24px;font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:2px;border-radius:10px;text-decoration:none;transition:all .25s ease;box-shadow:0 0 10px rgba(102,252,241,.08)}}
a.btn:hover:not(.disabled){{background:var(--cyan);color:var(--bg);box-shadow:0 0 28px rgba(102,252,241,.45);transform:translateY(-2px)}}
a.btn.disabled{{border-color:#334;color:#556;pointer-events:none;cursor:not-allowed}}
.status{{margin-top:14px;font-size:12px;color:{statusColor}}}
.footer{{margin-top:32px;font-size:10px;color:rgba(197,198,199,.3);text-transform:uppercase;letter-spacing:1px}}
</style>
</head>
<body>
<div class=""card"">
  <div class=""icon"">­ƒîÉ</div>
  <h1>Wold Virtual 3D</h1>
  <div class=""sub"">P2P Network ÔÇö Nodo Activo</div>
  <div class=""info-box"">
    <span class=""lbl"">ID del Nodo</span>
    <span class=""val"">{nodeIdHtml}</span>
  </div>
  <p class=""desc"">
    Has sido invitado al metaverso 3D descentralizado.<br>
    Descarga el visor, descompr├¡melo y ejec├║talo para unirte.
  </p>
  <a href=""{urlHtml}"" class=""btn {btnClass}"" download>
    Ô¼ç Descargar Visor (.ZIP)
  </a>
  <div class=""status"">{statusMsg}</div>
  {extraIpfsBox}
  <div class=""footer"">Servido v├¡a {service} ┬À WoldVirtual P2P ┬À C#</div>
</div>
{(isPublic ? "" : "<script>setTimeout(()=>location.reload(),8000);</script>")}
</body>
</html>";
        }

        // ÔöÇÔöÇ Utilidades ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private double GetFileSizeMB(string path)
        {
            try { return new FileInfo(path).Length / 1_048_576.0; } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return 0; }
        }

        private int FindAvailablePort(int start)
        {
            return TcpPortFinder.FindAvailablePort(start);
        }

        // ÔöÇÔöÇ Proxy TCP Local (Reescritura de Cabecera Host) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task ProxyLoop(CancellationToken token)
        {
            const int MaxClientesProxy = 64;
            while (!token.IsCancellationRequested)
            {
                try
                {
                    TcpClient client = await _proxyListener!.AcceptTcpClientAsync(token);
                    int actuales = Interlocked.Increment(ref _proxyAtendiendo);
                    if (actuales > MaxClientesProxy)
                    {
                        Interlocked.Decrement(ref _proxyAtendiendo);
                        try { client.Close(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                        continue;
                    }
                    _ = Task.Run(async () =>
                    {
                        try { await HandleProxyClientAsync(client, token); }
                        finally { Interlocked.Decrement(ref _proxyAtendiendo); }
                    }, token);
                }
                catch(ObjectDisposedException){ break; }
                catch(OperationCanceledException){ break; }
                catch(Exception ex){
                    Debug.WriteLine($"[Proxy] Error de aceptaci├│n: {ex.Message}");
                }
            }
        }

        private async Task HandleProxyClientAsync(TcpClient client, CancellationToken token)
        {
            using (client)
            {
                client.NoDelay = true;
                using TcpClient target = new TcpClient();
                try
                {
                    await target.ConnectAsync(IPAddress.Loopback, _internalPort, token);
                    target.NoDelay = true;

                    using NetworkStream clientStream = client.GetStream();
                    using NetworkStream targetStream = target.GetStream();

                    using var timeout = CancellationTokenSource.CreateLinkedTokenSource(token);
                    timeout.CancelAfter(TimeSpan.FromSeconds(15));
                    CancellationToken ct = timeout.Token;

                    byte[] buffer = new byte[4096];
                    using MemoryStream ms = new MemoryStream();
                    int headerEnd = -1;
                    int escaneado = 0;

                    // Leer cabeceras HTTP con cota estricta (m├íximo MaxCabeceraHttp).
                    while (ms.Length <= LimitesEntrada.MaxCabeceraHttp)
                    {
                        int read = await clientStream.ReadAsync(buffer.AsMemory(0, buffer.Length), ct);
                        if (read <= 0) break;
                        ms.Write(buffer, 0, read);

                        byte[] datos = ms.GetBuffer();
                        int largo = (int)ms.Length;
                        int inicio = Math.Max(0, escaneado - 3);
                        for (int i = inicio; i <= largo - 4; i++)
                        {
                            if (datos[i] == 13 && datos[i + 1] == 10 &&
                                datos[i + 2] == 13 && datos[i + 3] == 10)
                            {
                                headerEnd = i;
                                break;
                            }
                        }
                        if (headerEnd >= 0) break;
                        escaneado = largo;
                    }

                    if (headerEnd < 0)
                    {
                        // Cabecera incompleta o demasiado grande: cerrar sin reenviar nada.
                        return;
                    }

                    byte[] requestBytes = ms.GetBuffer();
                    int totalLeido = (int)ms.Length;
                    string headersStr = Encoding.UTF8.GetString(requestBytes, 0, headerEnd);
                    if (headersStr.IndexOf('\0') >= 0) return;

                    string[] lineas = headersStr.Split("\r\n");
                    if (lineas.Length == 0) return;
                    string[] peticion = lineas[0].Split(' ');
                    if (peticion.Length != 3) return;
                    string metodo = peticion[0];
                    if (!metodo.Equals("GET", StringComparison.Ordinal) &&
                        !metodo.Equals("HEAD", StringComparison.Ordinal)) return;
                    if (!peticion[2].StartsWith("HTTP/1.1", StringComparison.OrdinalIgnoreCase) &&
                        !peticion[2].StartsWith("HTTP/1.0", StringComparison.OrdinalIgnoreCase)) return;

                    string objetivo = peticion[1];
                    if (objetivo.Length > LimitesEntrada.MaxUrl ||
                        !objetivo.StartsWith("/", StringComparison.Ordinal) ||
                        objetivo.StartsWith("//", StringComparison.Ordinal))
                        return;
                    int interrogacion = objetivo.IndexOf('?');
                    string rutaObjetivo = interrogacion >= 0 ? objetivo[..interrogacion] : objetivo;
                    if (!UrlSegura.EsRutaWebPermitida(rutaObjetivo)) return;
                    if (interrogacion >= 0 && ContieneControl(objetivo[interrogacion..])) return;

                    var salida = new StringBuilder();
                    salida.Append(lineas[0]).Append("\r\n");
                    for (int i = 1; i < lineas.Length; i++)
                    {
                        string linea = lineas[i];
                        if (linea.Length == 0) continue;
                        if (linea.Length > 4096 || ContieneControl(linea)) return;
                        int sep = linea.IndexOf(':');
                        if (sep <= 0) return;
                        string nombre = linea[..sep].Trim();
                        if (nombre.Length == 0) return;
                        if (nombre.Equals("Host", StringComparison.OrdinalIgnoreCase) ||
                            nombre.Equals("Content-Length", StringComparison.OrdinalIgnoreCase) ||
                            nombre.Equals("Transfer-Encoding", StringComparison.OrdinalIgnoreCase))
                            continue;
                        salida.Append(linea).Append("\r\n");
                    }
                    salida.Append("Host: localhost:").Append(_internalPort).Append("\r\n\r\n");

                    byte[] headerBytes = Encoding.UTF8.GetBytes(salida.ToString());
                    await targetStream.WriteAsync(headerBytes, 0, headerBytes.Length, ct);

                    // Bytes del cuerpo le├¡dos de forma anticipada (p. ej. siguiente petici├│n en pipelining).
                    int bodyOffset = headerEnd + 4;
                    int bodyLength = totalLeido - bodyOffset;
                    if (bodyLength > 0)
                    {
                        await targetStream.WriteAsync(requestBytes.AsMemory(bodyOffset, bodyLength), ct);
                    }

                    await Task.WhenAll(
                        clientStream.CopyToAsync(targetStream, token),
                        targetStream.CopyToAsync(clientStream, token));
                }
                catch(Exception ex){
                    Debug.WriteLine($"[Proxy-Session] Error de comunicaci├│n: {ex.Message}");
                }
            }
        }

        private void LogStatus(string msg) => OnStatusChanged?.Invoke(msg);
    }
}

