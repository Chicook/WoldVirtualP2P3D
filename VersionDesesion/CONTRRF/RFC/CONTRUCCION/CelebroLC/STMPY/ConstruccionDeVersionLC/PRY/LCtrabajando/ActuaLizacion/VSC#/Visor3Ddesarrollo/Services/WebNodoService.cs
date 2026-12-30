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

        public int ActivePort { get; private set; } = Visor3D.RedP2P.ConfigRed.PuertoPortalInstancia;

        // Seteado desde MainWindow cuando el tunel P2P esta activo
        public string? PublicTunnelUrl
        {
            get => _publicTunnelUrl;
            set => _publicTunnelUrl = value;
        }

        /// <summary>Puerto local del relay de chat; /chat se proxya aquí.</summary>
        public int ChatLocalPort { get; set; } = Visor3D.RedP2P.ConfigRed.PuertoChatInstancia;

        /// <summary>False hasta que el relay de chat está escuchando.</summary>
        public bool ChatEnabled { get; set; }

        /// <summary>
        /// Señal de invitación propia, en JSON (plan DevDAO, fase F0.3). Se sirve
        /// en el endpoint público <c>/api/senal</c> para que otro visor la ingiera
        /// al conectarse y la re-emita a sus pares.
        /// </summary>
        public string? SenalJson { get; set; }

        /// <summary>Proveedor dinámico de señal propia evaluado en cada GET /api/senal y /api/p2p-status.</summary>
        public Func<string?>? ProveedorSenalJson { get; set; }

        /// <summary>Despachador en memoria de rutas DAO remotas autenticadas por invitación.</summary>
        public Func<string, string, JsonElement, object?>? ProcesadorDao { get; set; }

        /// <summary>URL pública del túnel del motor (8911), la que abre el mundo 3D.</summary>
        public string? UrlMundo { get; set; }

        /// <summary>Disparado cuando otro nodo publica su señal en este portal.</summary>
        public event Action<string?>? SenalRecibida;

        public static readonly int Port = Visor3D.RedP2P.ConfigRed.PuertoPortal;

        // El proxy conecta a IPAddress.Loopback, así que reescribe el Host a esa
        // misma IP: el HttpListener gestionado de .NET en Linux empareja el prefijo
        // por la IP del endpoint y el Host de forma literal, y con «localhost»
        // (que allí resuelve a ::1) devuelve 404 en lugar de atender la petición.
        private const string HostInterno = "127.0.0.1";

        private static string ObtenerVersionEnsamblado()
        {
            var info = typeof(WebNodoService).Assembly
                .GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
            if (string.IsNullOrWhiteSpace(info))
                return typeof(WebNodoService).Assembly.GetName().Version?.ToString() ?? "0.0.0";
            int plus = info.IndexOf('+');
            return (plus >= 0 ? info.Substring(0, plus) : info).Trim();
        }

        private static string ExeNameFallback =>
            (Assembly.GetEntryAssembly()?.GetName().Name ?? typeof(WebNodoService).Assembly.GetName().Name ?? "Visor3D") + ".exe";
        // Sin un asset publicado conocido no se inventa una URL de release.
        private static string ExeUrlFallback => "";

        private static bool ParseVersion(string text, out Version? version) =>
            Version.TryParse(text.Trim().TrimStart('v', 'V'), out version);

        internal static bool EsVersionInstalada(string anunciada, string instalada) =>
            ParseVersion(anunciada, out var a) && ParseVersion(instalada, out var i) && a == i;

        internal static (string Name, string Url, string SizeMb, string Version) SeleccionarRelease(
            (string Name, string Url, string SizeMb, string Version) actual,
            (string Name, string Url, string SizeMb, string Version) remota, string instalada)
        {
            if (!ParseVersion(instalada, out var i) || !ParseVersion(remota.Version, out var r) || r < i ||
                string.IsNullOrWhiteSpace(remota.Name) || string.IsNullOrWhiteSpace(remota.Url)) return actual;
            if (ParseVersion(actual.Version, out var a) && r < a) return actual;
            return remota;
        }

        internal static (string Name, string Url, string SizeMb, string Version) NormalizarReleaseLocal(
            (string Name, string Url, string SizeMb, string Version) local) =>
            ParseVersion(local.Version, out var l) && ParseVersion(VersionInstalada, out var i) && l >= i
                ? local : (ExeNameFallback, ExeUrlFallback, "—", VersionInstalada);

        private static (string Name, string Url, string SizeMb, string Version) SnapshotRelease()
        {
            lock (_releaseLock) return ReleaseActiva;
        }

        private static readonly object _portalLock = new object();
        private static string? _rutaReleasePortal;

        /// <summary>Publica únicamente el anuncio y el token API para el portal auxiliar.</summary>
        public static void GuardarReleasePortal(string ruta)
        {
            lock (_portalLock)
            {
                _rutaReleasePortal = Path.GetFullPath(ruta);
                EmitirReleasePortal();
            }
        }

        private static void EmitirReleasePortal()
        {
            lock (_portalLock)
            {
                if (_rutaReleasePortal == null) return;
                var release = SnapshotRelease(); // El cerrojo de release se libera antes de escribir.
                string temporal = _rutaReleasePortal + "." + Guid.NewGuid().ToString("N") + ".tmp";
                try
                {
                    var payload = new
                    {
                        nombre = release.Name,
                        url = release.Url,
                        version = release.Version,
                        tamano_mb = release.SizeMb,
                        version_instalada = VersionInstalada,
                        api_token = _apiToken
                    };
                    File.WriteAllBytes(temporal, JsonSerializer.SerializeToUtf8Bytes(payload));
                    File.Move(temporal, _rutaReleasePortal, true);
                }
                catch (Exception ex)
                {
                    VisorLog.Info($"WebNodo: no se pudo publicar el anuncio auxiliar: {ex.Message}");
                }
                finally
                {
                    try { if (File.Exists(temporal)) File.Delete(temporal); } catch { /* intencional: borrado del temporal; limpieza best-effort */ }
                }
            }
        }

        // Valor de arranque: el release.json empaquetado junto al .exe. En cuanto el
        // nodo arranca, RefrescarReleaseVigente() lo sustituye por la release vigente
        // real consultada a GitHub.
        private static readonly (string Name, string Url, string SizeMb, string Version) ReleaseLocal = NormalizarReleaseLocal(LeerReleaseLocal());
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
