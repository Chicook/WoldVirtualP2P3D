using System;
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
using System.Linq;
using Visor3D.RedP2P;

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
    /// </summary>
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

        /// <summary>True si hay un t├║mel SSH reverso activo hacia internet.</summary>
        public bool IsTunnelActive => _tunnelProcess != null && !_tunnelProcess.HasExited;

        // ÔöÇÔöÇ Campos privados ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private HttpListener             _listener;
        private CancellationTokenSource? _cts;
        private readonly string          _repoPath;
        private static readonly HttpClient _http = Visor3D.Services.HttpClientFactory.Crear();

        private IpfsManager?             _ipfsManager;
        private IpfsPublisher?           _ipfsPublisher;
        private Process?                 _tunnelProcess;   // Proceso SSH del túnel reverso activo
        // Slot del registro de PID persistido (permite barrer huérfanos de este túnel tras un crash).
        private const string             TunelSlot = "webnodo-p2p";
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
            catch (Exception ex)
            {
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
                try { _proxyListener.Stop(); } catch { /* intencional: parada del proxy best-effort */ }
                _proxyListener = null;
            }

            // Matar t├║mel SSH ÔÇö cuando muere, la URL p├║blica deja de funcionar (dise├▒o intencional)
            if (_tunnelProcess != null)
            {
                // Mata el árbol del proceso y olvida su PID persistido (efimeridad).
                TunnelProcessRegistry.MatarYOlvidar(TunelSlot, _tunnelProcess);
                _tunnelProcess = null;
            }

            if (_listener?.IsListening == true)
                try { _listener.Stop(); _listener.Close(); } catch { /* intencional: cierre del listener best-effort */ }

            if (_ipfsManager != null)
            {
                try { _ipfsManager.StopDaemon(); _ipfsManager.Dispose(); } catch { /* intencional: parada/limpieza de IPFS best-effort */ }
                _ipfsManager = null;
            }

            if (File.Exists(ZipPath))
                try { File.Delete(ZipPath); } catch { /* intencional: borrado del zip temporal best-effort */ }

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
                LogStatus("­ƒîì ┬íNodo visible! URL activa mientras est├®s conectado.");

                // IPFS en paralelo para seeding DHT adicional (no bloquea)
                _ = Task.Run(() => RunIpfsBackgroundAsync(_cts?.Token ?? default));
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
            // Barrer restos de un intento anterior que no pudo limpiarse (crash / cierre forzado).
            TunnelProcessRegistry.BarrerHuerfano(TunelSlot);

            LogStatus("­ƒöî Estableciendo t├║nel p├║blico PC-a-PC...");

            // ÔöÇÔöÇ Opci├│n 1: cloudflared (HTTPS sin advertencia de seguridad) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            string? cfExe = await FindOrDownloadCloudflaredAsync(token);
            if (cfExe != null)
            {
                LogStatus("   ÔåÆ Cloudflare Quick Tunnel (sin advertencia)...");
                string? cfUrl = await TryRunProcessTunnelAsync(
                    cfExe,
                    string.Format(CatalogoProveedoresTunel.ArgsCloudflare, Port),
                    CatalogoProveedoresTunel.PatronCloudflare,
                    CatalogoProveedoresTunel.TimeoutCloudflareMs, token);
                if (!string.IsNullOrEmpty(cfUrl))
                {
                    LogStatus($"­ƒîì T├║nel activo ÔÇö Cloudflare: {cfUrl}");
                    return cfUrl;
                }
                LogStatus("   Ôå│ cloudflared sin respuesta. Probando SSH...");
            }


            // ÔöÇÔöÇ Opciones 2-4: SSH reverso (Serveo, localhost.run) ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            // Proveedores SSH desde el catálogo único: sin duplicar argumentos, patrones ni timeouts.
            var candidates = CatalogoProveedoresTunel.ObtenerCandidatos()
                .Where(c => !c.EsCloudflare && !string.IsNullOrWhiteSpace(c.Ejecutable))
                .Select(c => new
                {
                    Name = c.Nombre,
                    Exe = c.Ejecutable!,
                    Args = string.Format(c.PlantillaArgs, Port),
                    Pat = c.PatronUrl,
                    Timeout = c.TimeoutMs
                })
                .ToArray();

            foreach (var c in candidates)
            {
                if (token.IsCancellationRequested) return null;
                LogStatus($"   ÔåÆ {c.Name}...");

                string? url = await TryRunProcessTunnelAsync(c.Exe, c.Args, c.Pat, c.Timeout, token);
                if (!string.IsNullOrEmpty(url))
                {
                    LogStatus($"­ƒîì T├║nel activo ÔÇö {c.Name}: {url}");
                    return url;
                }
            }

            LogStatus("ÔÜá´©Å T├║nel no disponible.");
            return null;
        }

        // ÔöÇÔöÇ Buscar (y descargar si no existe) cloudflared ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
        private async Task<string?> FindOrDownloadCloudflaredAsync(CancellationToken token)
        {
            // Catálogo único: búsqueda en las ubicaciones habituales (evita copias divergentes de la lista).
            string? catalogo = CatalogoProveedoresTunel.ResolverCloudflared();
            if (catalogo is not null) return catalogo;

            string localApp  = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string appBase   = AppDomain.CurrentDomain.BaseDirectory;

            // Ruta local donde lo descargamos si no est├í instalado
            string localCf = Path.Combine(appBase, "cloudflared.exe");

            string[] locations =
            {
                "cloudflared",       // En el PATH del sistema
                localCf,
                Path.Combine(localApp, "Programs", "cloudflared", "cloudflared.exe"),
                Path.Combine(progFiles, "Cloudflare", "cloudflared.exe"),
                @"C:\ProgramData\chocolatey\bin\cloudflared.exe",
                Path.Combine(localApp, "Microsoft", "WinGet", "Links", "cloudflared.exe"),
            };

            // ÔöÇÔöÇ 1. Buscar en el sistema ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            foreach (var loc in locations)
            {
                try
                {
                    using var test = Process.Start(new ProcessStartInfo
                    {
                        FileName               = loc,
                        Arguments              = "--version",
                        UseShellExecute        = false,
                        RedirectStandardOutput = true,
                        RedirectStandardError  = true,
                        CreateNoWindow         = true
                    });
                    if (test != null && test.WaitForExit(3000) && test.ExitCode == 0)
                    {
                        Debug.WriteLine($"[Cloudflared] Encontrado: {loc}");
                        return loc;
                    }
                }
                catch { /* intencional: candidato no ejecutable; se prueba el siguiente */ }
            }

            // ÔöÇÔöÇ 2. No encontrado ÔåÆ descargar autom├íticamente ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
            LogStatus("Ô¼ç´©Å Descargando cloudflared (t├║nel sin advertencia)...");
            try
