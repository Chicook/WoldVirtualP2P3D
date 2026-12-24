using System;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Services
{
    /// <summary>
    /// WebNodo embebido en el visor C# (sin Node.js).
    /// Sirve en http://localhost:3030/:
    ///   GET /           -> portal de descarga (index.html)
    ///   GET /metaverso.jpg -> imagen del portal
    ///   GET /descargar  -> redirige al release de GitHub
    ///   GET /api/info  -> JSON con info del .exe disponible
    ///   GET /api/p2p-status -> estado de la sesion P2P (si esta activa)
    /// </summary>
    public class WebNodoService : IDisposable
    {
        private HttpListener? _listener;
        private TcpListener? _proxyListener;
        private int _internalPort;
        private CancellationTokenSource? _cts;
        private Thread? _thread;
        private bool _disposed;
        private bool _externo;
        private string? _publicTunnelUrl;
        private string? _startError;
        private readonly object _lock = new object();

        public bool IsRunning
        {
            get
            {
                lock (_lock)
                {
                    return _externo || (_listener != null && _listener.IsListening);
                }
            }
        }

        public string? StartError => _startError;

        /// <summary>
        /// El portal corre en un proceso auxiliar (HttpListener falla en el hilo
        /// STA de WPF). El puerto sigue siendo el mismo para túneles y botones.
        /// </summary>
        public void MarcarExterno(int puerto)
        {
            _externo = true;
            ActivePort = puerto;
            _startError = null;
        }

        public int ActivePort { get; private set; } = 3030;

        // Seteado desde MainWindow cuando el tunel P2P esta activo
        public string? PublicTunnelUrl
        {
            get => _publicTunnelUrl;
            set => _publicTunnelUrl = value;
        }

        /// <summary>Puerto local del relay de chat; /chat se proxya aquí.</summary>
        public int ChatLocalPort { get; set; } = 8920;

        /// <summary>False hasta que el relay de chat está escuchando.</summary>
        public bool ChatEnabled { get; set; }

        public static readonly int Port = 3030;

        // El proxy conecta a IPAddress.Loopback, así que reescribe el Host a esa
        // misma IP: el HttpListener gestionado de .NET en Linux empareja el prefijo
        // por la IP del endpoint y el Host de forma literal, y con «localhost»
        // (que allí resuelve a ::1) devuelve 404 en lugar de atender la petición.
        private const string HostInterno = "127.0.0.1";

        private static string ObtenerVersionEnsamblado()
        {
            var info = typeof(WebNodoService).Assembly
                .GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
            if (string.IsNullOrWhiteSpace(info)) return "2.8.0";
            int plus = info.IndexOf('+');
            return (plus >= 0 ? info.Substring(0, plus) : info).Trim();
        }

        private static string ExeNameFallback => $"DMWoldVirtualP2P3Dv{ObtenerVersionEnsamblado()}.exe";
        private static string ExeUrlFallback =>
            $"https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v{ObtenerVersionEnsamblado()}/{ExeNameFallback}";

        // Valor de arranque: el release.json empaquetado junto al .exe. En cuanto el
        // nodo arranca, RefrescarReleaseVigente() lo sustituye por la release vigente
        // real consultada a GitHub.
        private static readonly (string Name, string Url, string SizeMb, string Version) ReleaseLocal = LeerReleaseLocal();
        private static (string Name, string Url, string SizeMb, string Version) ReleaseActiva = ReleaseLocal;
        private static readonly object _releaseLock = new object();

        /// <summary>Consultas a GitHub por sesión antes de rendirse.</summary>
        private const int IntentosRelease = 3;

        /// <summary>Espera entre intentos; crece con cada reintento.</summary>
        private static readonly TimeSpan EsperaReintentoBase = TimeSpan.FromSeconds(5);

        /// <summary>
        /// Intervalo mínimo entre consultas a GitHub. Antes el anuncio se congelaba
        /// toda la vida del proceso; ahora se re-consulta por sesión sin llegar a
        /// agotar el límite de la API al abrir el portal varias veces.
        /// </summary>
        private static readonly TimeSpan IntervaloRefresco = TimeSpan.FromMinutes(5);

        private static DateTime _ultimaConsulta = DateTime.MinValue;
        private static bool _consultaEnCurso;

        internal static string ExeName { get { lock (_releaseLock) return ReleaseActiva.Name; } }
        internal static string ExeUrl { get { lock (_releaseLock) return ReleaseActiva.Url; } }
        internal static string ExeSizeMb { get { lock (_releaseLock) return ReleaseActiva.SizeMb; } }
        internal static string ExeVersion { get { lock (_releaseLock) return ReleaseActiva.Version; } }

        /// <summary>Versión del ensamblado en ejecución (la realmente instalada).</summary>
        internal static string VersionInstalada => ObtenerVersionEnsamblado();

        /// <summary>Token de sesión; la autoprueba lo necesita para llamar a /api/*.</summary>
        internal static string ApiToken => _apiToken;

        /// <summary>Binario del visor que este proceso ejecuta (o null si no se halla).</summary>
        internal static string? RutaBinarioEnEjecucion => BinarioEnEjecucion();

        /// <summary>
        /// Costura de prueba: lee un <c>release.json</c> concreto sin depender de la
        /// ruta de instalación. La usa <c>--webnodo-selftest</c> para validar de forma
        /// determinista el esquema publicado (<c>{ assets[] }</c>).
        /// </summary>
        internal static (string Name, string Url, string SizeMb, string Version)
            LeerReleaseParaPrueba(string ruta) => LeerReleaseLocal(ruta);

        /// <summary>
        /// Costura de prueba: fija el anuncio del portal y marca la consulta remota
        /// como reciente, de modo que <c>Start()</c> no dispare una consulta a GitHub
        /// a mitad de la autoprueba.
        /// </summary>
        internal static void SembrarReleaseParaPrueba(string nombre, string url, string sizeMb, string version)
        {
            lock (_releaseLock)
            {
                ReleaseActiva = (nombre, url, sizeMb, version);
                _ultimaConsulta = DateTime.UtcNow;
            }
        }

        /// <summary>
        /// Ruta del binario que este proceso está ejecutando: el apphost si se arrancó
        /// directamente, o el <c>.exe</c> junto al ensamblado. Se compara contra el
        /// nombre del ensamblado de entrada, no contra el nombre anunciado, porque tras
        /// un OTA el fichero en disco CONSERVA el nombre antiguo mientras el interior ya
        /// es la versión nueva. Devuelve null si no se encuentra (p. ej. sin apphost).
        /// </summary>
        private static string? BinarioEnEjecucion()
        {
            string? entrada = Assembly.GetEntryAssembly()?.GetName()?.Name;
            if (string.IsNullOrWhiteSpace(entrada)) return null;

            string self = Environment.ProcessPath ?? "";
            if (string.Equals(Path.GetFileNameWithoutExtension(self), entrada, StringComparison.OrdinalIgnoreCase) &&
                File.Exists(self))
                return self;

            string vecino = Path.Combine(AppContext.BaseDirectory, entrada + ".exe");
            return File.Exists(vecino) ? vecino : null;
        }

        /// <summary>
        /// Refresca la release vigente consultando GitHub con el MISMO criterio que
        /// el botón de actualización (UpdateChecker). Sin esto, el portal seguiría
        /// anunciando el binario empaquetado con el visor aunque el OTA ya instaló
        /// uno más nuevo.
        /// Se re-consulta por sesión (con un intervalo mínimo entre consultas) en
        /// lugar de una sola vez por proceso: el anuncio deja de congelarse hasta
        /// reiniciar el visor.
        /// </summary>
        public static void RefrescarReleaseVigente(bool forzar = false)
        {
            lock (_releaseLock)
            {
                if (_consultaEnCurso) return;
                if (!forzar && DateTime.UtcNow - _ultimaConsulta < IntervaloRefresco) return;
                _consultaEnCurso = true;
                _ultimaConsulta = DateTime.UtcNow;
            }

            _ = Task.Run(RefrescarReleaseAsync);
        }

        private static async Task RefrescarReleaseAsync()
        {
            try
            {
                for (int intento = 1; intento <= IntentosRelease; intento++)
                {
                    try
                    {
                        var info = await new Visor3D.Update.UpdateChecker().GetLatestReleaseAsync();
                        if (info == null || string.IsNullOrWhiteSpace(info.AssetName) ||
                            string.IsNullOrWhiteSpace(info.AssetUrl))
                        {
                            VisorLog.Info("WebNodo: GitHub no informa de release vigente; se mantiene la local.");
                            return;
                        }

                        string mb = info.AssetSize > 0
                            ? (info.AssetSize / 1048576.0).ToString("0.0", CultureInfo.InvariantCulture)
                            : "—";
                        var nueva = (Name: info.AssetName!, Url: info.AssetUrl!, SizeMb: mb,
                                     Version: string.IsNullOrWhiteSpace(info.Version)
                                              ? ObtenerVersionEnsamblado() : info.Version!);
                        lock (_releaseLock) ReleaseActiva = nueva;
                        VisorLog.Info($"WebNodo: release vigente → {nueva.Name} ({nueva.SizeMb} MB, v{nueva.Version})");
                        return;
                    }
                    catch (Exception ex)
                    {
                        if (intento < IntentosRelease)
                        {
                            var espera = TimeSpan.FromSeconds(EsperaReintentoBase.TotalSeconds * intento);
                            VisorLog.Info($"WebNodo: consulta de release falló (intento {intento}/{IntentosRelease}: {ex.Message}); reintento en {espera.TotalSeconds:0} s.");
                            await Task.Delay(espera);
                            continue;
                        }

                        VisorLog.Info($"WebNodo: no se pudo leer la release vigente tras {IntentosRelease} intentos ({ex.Message}); se mantiene la local.");
                    }
                }
            }
            finally
            {
                // Se libera el cerrojo de consulta para que un Start() posterior
                // (reinicio del portal) o el próximo intervalo vuelvan a intentarlo.
                lock (_releaseLock) _consultaEnCurso = false;
            }
        }

        // Token por sesión para /api/*: la página lo recibe embebido y lo envía en cada llamada.
        private static readonly string _apiToken =
            Convert.ToHexString(RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();

        /// <summary>
        /// Credencial de la sesión P2P. El proxy WebSocket (motor y chat) solo
        /// reenvía handshakes que la traen en <c>?invitacion=</c>, de modo que
        /// conocer la URL del portal no basta para entrar en el mundo. Un invitado
        /// adopta el token del anfitrión raíz para poder re-alojar tras una migración.
        /// </summary>
        public string TokenInvitacion { get; set; } =
            Convert.ToHexString(RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();

        // La página y los estáticos NO se limitan: solo /api/* y /descargar.
        private static readonly RateLimiter _limiteApi = new();
        private static readonly RateLimiter _limiteDescarga = new();
        private readonly SemaphoreSlim _descargaUnica = new(1, 1);

        private static (string Name, string Url, string SizeMb, string Version) LeerReleaseLocal(string? ruta = null)
        {
            try
            {
                string path = ruta ?? Path.Combine(AppContext.BaseDirectory, "release.json");
                if (File.Exists(path))
                {
                    using var doc = JsonDocument.Parse(File.ReadAllText(path));
                    var root = doc.RootElement;

                    // Esquema publicado por el pipeline: { tag_name, name, version, assets[] }.
                    string version = root.TryGetProperty("version", out var v) && v.ValueKind == JsonValueKind.String
                        ? (v.GetString() ?? "").Trim()
                        : "";
                    if (string.IsNullOrWhiteSpace(version) &&
                        root.TryGetProperty("tag_name", out var t) && t.ValueKind == JsonValueKind.String)
                        version = (t.GetString() ?? "").Trim().TrimStart('v', 'V');

                    if (root.TryGetProperty("assets", out var assets) && assets.ValueKind == JsonValueKind.Array)
                    {
                        foreach (var asset in assets.EnumerateArray())
                        {
                            string? nombre = asset.TryGetProperty("name", out var n) ? n.GetString() : null;
                            if (string.IsNullOrWhiteSpace(nombre) ||
                                !nombre!.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
                                continue;

                            string? url = asset.TryGetProperty("url", out var u) ? u.GetString() : null;
                            double mb = 0;
                            if (asset.TryGetProperty("size", out var s) && s.TryGetDouble(out var bytes))
                                mb = bytes / 1048576.0;

                            return (nombre!,
                                    string.IsNullOrWhiteSpace(url) ? ExeUrlFallback : url!,
                                    mb > 0 ? mb.ToString("0.0", CultureInfo.InvariantCulture) : "—",
