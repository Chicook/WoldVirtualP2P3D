using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Seguridad.Blindaje;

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
    ///
    /// Superficie HTTP y modelo de credenciales (dos niveles):
    ///   · CREDENCIAL PUBLICA (token de API): va embebida en el HTML del portal,
    ///     que sirve cualquiera. Autoriza la superficie <c>/api/*</c> (informacion
    ///     de release) y la consulta de presencia. NO puede revelar material
    ///     secreto: el enlace de invitacion de sesion solo se entrega a quien
    ///     presenta la propia invitacion (<see cref="SesionSegura"/>).
    ///   · CREDENCIAL SECRETA (invitacion de sesion): gobierna el proxy WebSocket
    ///     (raiz del motor y <c>/chat</c>), el proxy de control <c>/p2p</c> y la
    ///     API del nodo P2P. Sin ella, copiar la URL del portal NO abre la sesion.
    ///   · Todas las comparaciones de credencial son fail-closed y en tiempo
    ///     constante; las rutas se validan contra travesia; los cuerpos se leen
    ///     con cota; y la superficie lleva cabeceras de seguridad y topes de tasa.
    /// </summary>
    /// <remarks>
    /// Spanish: WebNodo embebido en el visor C#. Dos niveles de credencial: la
    /// publica (token de API, embebido en el HTML) autoriza la superficie /api/* y
    /// la presencia, pero NO puede revelar el enlace de invitacion de sesion; la
    /// secreta (invitacion) gobierna el proxy WebSocket, el plano /p2p y la API P2P.
    /// Todas las comparaciones son fail-closed y en tiempo constante.
    /// 
    /// English: WebNodo embedded in the C# viewer. Two credential levels: the public
    /// one (API token, embedded in the HTML) authorizes the /api/* surface and the
    /// presence probe, but CANNOT reveal the session invitation link; the secret one
    /// (invitation) governs the WebSocket proxy, the /p2p plane and the P2P API.
    /// All comparisons are fail-closed and constant-time.
    /// </remarks>
    public class WebNodoService : IDisposable
    {
        private HttpListener? _listener;
        private TcpListener? _proxyListener;
        private int _internalPort;
        private int _proxyAtendiendo;
        private const int MaxClientesProxy = 64;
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
            set
            {
                if (string.Equals(_publicTunnelUrl, value, StringComparison.Ordinal)) return;
                _publicTunnelUrl = value;
                // Cada URL pública es un túnel nuevo: la señal firmada lleva su propio tunel_id.
                _tunelId = CriptoSegura.NuevoTokenHex();
                lock (_lock) { _senalCache = null; _senalCacheUrl = ""; }
                PublicarCanalLocal();
            }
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

        /// <summary>Proveedor dinámico de señal propia evaluado en cada GET /api/senal.</summary>
        public Func<string?>? ProveedorSenalJson { get; set; }

        /// <summary>Despachador en memoria de rutas DAO remotas autenticadas por invitación.</summary>
        public Func<string, string, JsonElement, object?>? ProcesadorDao { get; set; }

        /// <summary>Disparado cuando otro nodo publica su señal en este portal.</summary>
        public event Action<string?>? SenalRecibida;

        public static readonly int Port = ConfigRed.PuertoPortal;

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
                    try
                    {
                        if (File.Exists(temporal)) File.Delete(temporal);
                    }
                    catch (Exception ex)
                    {
                        VisorLog.Error("WebNodo: no se pudo borrar temporal en finally", ex);
                    }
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
                                     Version: info.Version ?? "");
                        lock (_releaseLock)
                            ReleaseActiva = SeleccionarRelease(ReleaseActiva, nueva, VersionInstalada);
                        EmitirReleasePortal();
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
        ///
        /// Solo admite el formato canónico (32 hexadecimales): un valor mal
        /// formado se rechaza y se conserva la credencial válida anterior.
        /// </summary>
        /// <remarks>
        /// Spanish: Credencial de la sesión P2P. Solo admite el formato canónico
        /// (32 hexadecimales); un valor mal formado se rechaza y se conserva la
        /// credencial válida anterior (fail-closed).
        /// 
        /// English: P2P session credential. Only accepts the canonical format
        /// (32 hex chars); a malformed value is rejected and the previous valid
        /// credential is kept (fail-closed).
        /// </remarks>
        public string TokenInvitacion
        {
            get => _tokenInvitacion;
            set
            {
                string? normalizado = SesionSegura.NormalizarTokenSesion(value);
                if (normalizado == null)
                {
                    if (!string.IsNullOrWhiteSpace(value))
                        SesionSegura.AuditarCredencialInvalida(
                            "WebNodo", "token_invitacion_mal_formado", $"longitud={value.Length}");
                    return;
                }
                _tokenInvitacion = normalizado;
            }
        }

        private string _tokenInvitacion = CriptoSegura.NuevoTokenHex();

        // Señal de túnel identificada (WVP-TUNEL-V1) y canal de confianza local.
        // La identidad y el secreto local se crean de forma perezosa: las pruebas
        // de lógica pura no tocan el perfil del usuario.
        private IdentidadNodo? _identidad;
        private IdentidadNodo Identidad => _identidad ??= IdentidadNodo.Compartida;
        private string _tunelId = CriptoSegura.NuevoTokenHex();
        private readonly string _secretoCanalLocal = CriptoSegura.NuevoTokenHex(32);
        private SenalTunelPublicada? _senalCache;
        private string _senalCacheUrl = "";

        /// <summary>Identificador público del nodo (SHA-256 de su clave pública ECDSA).</summary>
        public string NodoId => Identidad.NodoId;

        /// <summary>Huella corta de 16 hex que viaja en la baliza LAN.</summary>
        public string NodoIdCorto => Identidad.NodoIdCorto;

        /// <summary>Identificador del túnel vigente; cambia cuando cambia la URL pública.</summary>
        public string TunelId => _tunelId;

        /// <summary>
        /// Señal firmada del túnel activo o null si no hay URL pública. Otros visores
        /// verifican la firma para identificar el portal como nodo WoldVirtual.
        /// </summary>
        public SenalTunelPublicada? ObtenerSenalActual()
        {
            string? url = _publicTunnelUrl;
            if (string.IsNullOrWhiteSpace(url)) return null;
            lock (_lock)
            {
                if (_senalCache != null && _senalCacheUrl == url) return _senalCache;
                _senalCache = SenalTunelPublicada.Crear(url, _tunelId, Identidad);
                _senalCacheUrl = url;
                return _senalCache;
            }
        }

        private void PublicarCanalLocal()
        {
            // Con portal externo (p. ej. fallback.py) el dueño del listener es otro
            // proceso: su propio canal local manda y este no debe sobrescribirlo.
            if (_externo) return;
            try
            {
                CanalLocal.Publicar(new CanalLocalInfo
                {
                    Servicio = SenalTunel.Servicio,
                    Protocolo = SenalTunel.Protocolo,
                    NodoId = Identidad.NodoId,
                    TunelId = _tunelId,
                    Secreto = _secretoCanalLocal,
                    Puerto = ActivePort,
                    UrlPublica = _publicTunnelUrl ?? "",
                    Actualizado = DateTime.UtcNow.ToString("o")
                });
            }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        // La página y los estáticos NO se limitan: solo /api/* y /descargar.
        private static readonly HttpClient _httpControlP2P = new() { Timeout = TimeSpan.FromSeconds(8) };
        private static readonly RateLimiter _limiteApi = new();
        private static readonly RateLimiter _limiteDescarga = new();
        private static readonly RateLimiter _limiteApreturaLocal = new();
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
                                    string.IsNullOrWhiteSpace(version) ? ObtenerVersionEnsamblado() : version);
                        }
                    }
                }
            }
            catch { /* release.json corrupto o esquema desconocido: usar valores por defecto */ }

            return (ExeNameFallback, ExeUrlFallback, "—", ObtenerVersionEnsamblado());
        }

        private static string IndexHtml(string nombre) =>
            $@"<html lang=""es"">
<head>
  <meta charset=""UTF-8""/>
  <meta name=""viewport"" content=""width=device-width, initial-scale=1.0""/>
  <title>Wold Virtual P2P 3D — WebNodo</title>
  <style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    body{{font-family:'Segoe UI',sans-serif;background:#070913;color:#f1f5f9;min-height:100vh;display:flex;flex-direction:column;align-items:center;overflow-x:hidden}}
    .cyber-grid{{position:fixed;inset:0;z-index:0;pointer-events:none;
      background-image:linear-gradient(rgba(0,217,255,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(0,217,255,0.04) 1px,transparent 1px);
      background-size:50px 50px;animation:gridDrift 28s linear infinite}}
    @keyframes gridDrift{{0%{{transform:translateY(0)}}100%{{transform:translateY(50px)}}}}
    .container{{position:relative;z-index:1;max-width:860px;width:100%;padding:40px 24px 80px;display:flex;flex-direction:column;align-items:center;gap:28px}}
    header{{text-align:center}}
    h1{{font-size:clamp(30px,5.5vw,54px);font-weight:900;line-height:1.12;
      background:linear-gradient(135deg,#ffffff 10%,#00d9ff 55%,#a855f7 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:12px}}
    .subtitle{{color:#94a3b8;font-size:16px;max-width:620px;margin:0 auto;line-height:1.5}}
    .portal-frame{{width:100%;border-radius:20px;overflow:hidden;background:#0d1224;
      border:1px solid rgba(0,217,255,0.3);box-shadow:0 12px 40px rgba(0,0,0,0.6)}}
    .portal-img{{width:100%;height:auto;display:block;max-height:440px;object-fit:cover}}
    .download-card{{width:100%;background:rgba(13,21,42,0.75);border:1px solid rgba(0,217,255,0.22);
      border-radius:20px;padding:34px;backdrop-filter:blur(16px);box-shadow:0 10px 40px rgba(0,0,0,0.45);
      display:flex;flex-direction:column;gap:24px}}
    .dl-header{{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:16px}}
    .dl-title-box h2{{font-size:22px;font-weight:700;color:#fff;margin-bottom:4px}}
    .dl-title-box p{{font-size:13.5px;color:#94a3b8}}
    .btn-download-hero{{width:100%;padding:18px 30px;
      background:linear-gradient(135deg,#00d9ff 0%,#0284c7 50%,#9333ea 100%);
      color:#fff;font-family:'Segoe UI',sans-serif;font-size:18px;font-weight:800;
      text-decoration:none;border:none;border-radius:14px;cursor:pointer;
      display:flex;align-items:center;justify-content:center;gap:12px;
      box-shadow:0 6px 30px rgba(0,217,255,0.4);transition:transform 0.15s,box-shadow 0.25s}}
    .btn-download-hero:hover{{transform:translateY(-2px);box-shadow:0 10px 40px rgba(0,217,255,0.6)}}
    .session-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;width:100%}}
    .info-box{{background:rgba(13,21,42,0.5);border:1px solid rgba(255,255,255,0.08);border-radius:12px;padding:14px 18px}}
    .info-box .label{{font-size:11px;text-transform:uppercase;letter-spacing:0.8px;color:#94a3b8;font-weight:600;margin-bottom:4px}}
    .info-box .val{{font-family:'Consolas','JetBrains Mono',monospace;font-size:13.5px;font-weight:600;color:#fff;word-break:break-all}}
    .copy-btn{{background:rgba(0,217,255,0.1);border:1px solid #00d9ff;color:#00d9ff;padding:8px 14px;
      border-radius:8px;font-size:12px;font-weight:700;cursor:pointer;display:inline-flex;align-items:center;gap:6px}}
    .copy-btn:hover{{background:rgba(0,217,255,0.2)}}
    footer{{font-size:12.5px;color:#94a3b8;text-align:center;line-height:1.6}}
  </style>
</head>
<body>
  <div class=""cyber-grid""></div>
  <div class=""container"">
    <header>
      <h1>Wold Virtual P2P 3D</h1>
      <p class=""subtitle"">Portal WebNodo — descarga directa del visor desde este nodo anfitrión.</p>
    </header>
    <div class=""portal-frame"">
      <img src=""/metaverso.jpg"" alt=""Portal Holográfico Metaverso 3D"" class=""portal-img""/>
    </div>
    <div class=""download-card"">
      <div class=""dl-header"">
        <div class=""dl-title-box"">
          <h2>Descargar Visor 3D</h2>
          <p>Ejecutable portable Windows 64-bit · Sin instalación requerida</p>
        </div>
        <button class=""copy-btn"" id=""btn-copy-link"" onclick=""copiarEnlace()""> Compartir WebNodo</button>
      </div>
      <a href=""/descargar"" class=""btn-download-hero"" id=""btn-descarga"">
        <span></span>
        <span id=""lbl-descarga"">Descargar {WebUtility.HtmlEncode(nombre)}</span>
      </a>
      <div class=""session-grid"">
        <div class=""info-box"">
          <div class=""label""> Nodo Anfitrión</div>
          <div class=""val"" id=""val-host"">P2P Host</div>
        </div>
        <div class=""info-box"">
          <div class=""label""> Compartir WebNodo — en LucIA DAO elige tu nick y conexión</div>
          <div class=""val"" id=""link-p2p"">{{TUNNEL_URL}}</div>
        </div>
      </div>
    </div>
    <footer>Wold Virtual P2P 3D — Red Descentralizada Peer-to-Peer — Sin Intermediarios</footer>
  </div>
  <script>
    const WT='{_apiToken}';
    function copiarEnlace(){{
      const url=document.getElementById('link-p2p').innerText.trim();
      navigator.clipboard.writeText(url).then(()=>{{
        const btn=document.getElementById('btn-copy-link');const orig=btn.innerHTML;
        btn.innerHTML='OK ¡Copiado!';setTimeout(()=>{{btn.innerHTML=orig;}},2500);
      }}).catch(()=>alert('Enlace: '+url));
    }}
    document.getElementById('link-p2p').innerText=window.location.href;
    fetch('/api/info?token='+WT).then(r=>r.json()).then(d=>{{
      if(d.disponible){{
        document.getElementById('lbl-descarga').innerText=`Descargar ${{d.nombre}} (${{d.tamano_mb}} MB)`;
        document.getElementById('btn-descarga').href=d.url_descarga;
      }}
    }}).catch(()=>{{}});
    fetch('/api/p2p-status?token='+WT).then(r=>r.json()).then(d=>{{
      // Si la página se abrió desde un enlace de invitación (?host=...&invitacion=...)
      // se conserva tal cual: es el enlace que hay que reenviar.
      if(!window.location.search && d.online && d.tunnel_url)
        document.getElementById('link-p2p').innerText=d.tunnel_url;
    }}).catch(()=>{{}});
  </script>
</body>
</html>";
        public void Start()
        {
            lock (_lock)
            {
                if (_disposed) return;
                if (IsRunning)
                {
                    _startError = null;
                    return;
                }

                _startError = null;
                RefrescarReleaseVigente();
                _cts = new CancellationTokenSource();

                // Si había recursos previos en estado inconsistente, limpiarlo
                try { _proxyListener?.Stop(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al detener proxy listener", ex); }
                _proxyListener = null;
                try { _listener?.Close(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al cerrar listener", ex); }
                _listener = null;

                // Intentar puertos en rango de portal de la instancia
                int puertoInicio = Visor3D.RedP2P.ConfigRed.PuertoPortalInstancia;
                int puertoFin = Visor3D.RedP2P.ConfigRed.PuertoPortalMaxInstancia;
                var candidatePorts = System.Linq.Enumerable.Range(puertoInicio, puertoFin - puertoInicio + 1).ToArray();
                Exception? lastEx = null;

                // Opción principal: Proxy TCP en candidatePort + HttpListener en internalPort
                // Esto reescribe la cabecera Host a "localhost:{internalPort}", lo que elimina
                // completamente el error "400 Bad Request - Invalid Hostname" de HTTP.sys en túneles Cloudflare/SSH.
                foreach (int port in candidatePorts)
                {
                    try
                    {
                        int intPort = port + Visor3D.RedP2P.ConfigRed.DesplazamientoProxyInterno;
                        var candidateHttp = new HttpListener();
                        candidateHttp.Prefixes.Add($"http://localhost:{intPort}/");
                        candidateHttp.Prefixes.Add($"http://127.0.0.1:{intPort}/");
                        candidateHttp.Start();

                        var candidateProxy = new TcpListener(IPAddress.Loopback, port);
                        candidateProxy.Start();

                        _internalPort = intPort;
                        _listener = candidateHttp;
                        _proxyListener = candidateProxy;
                        ActivePort = port;
                        lastEx = null;
                        break;
                    }
                    catch (Exception exProxy)
                    {
                        lastEx = exProxy;
                        try { _proxyListener?.Stop(); }
                        catch (Exception ex) { VisorLog.Error("WebNodo: error al detener proxy listener en fallback", ex); }
                        _proxyListener = null;
                        try { _listener?.Close(); }
                        catch (Exception ex) { VisorLog.Error("WebNodo: error al cerrar listener en fallback", ex); }
                        _listener = null;
                    }
                }

                // Fallback: Si no se pudo iniciar el proxy TCP, probar HttpListener directo
                if (_listener == null)
                {
                    foreach (int port in candidatePorts)
                    {
                        try
                        {
                            var candidate = new HttpListener();
                            candidate.Prefixes.Add($"http://localhost:{port}/");
                            candidate.Prefixes.Add($"http://127.0.0.1:{port}/");
                            candidate.Start();

                            _listener = candidate;
                            ActivePort = port;
                            lastEx = null;
                            break;
                        }
                        catch (Exception exDirect)
                        {
                            lastEx = exDirect;
                        }
                    }
                }

                if (_listener != null && _listener.IsListening)
                {
                    _thread = new Thread(ListenerLoop) { IsBackground = true };
                    _thread.Start(_cts.Token);
                    PublicarCanalLocal();

                    if (_proxyListener != null)
                    {
                        Task.Run(() => ProxyLoop(_cts.Token));
                        System.Diagnostics.Debug.WriteLine($"[WebNodo] Proxy TCP en puerto {ActivePort} -> HttpListener interno en {_internalPort}");
                    }
                    else
                    {
                        System.Diagnostics.Debug.WriteLine($"[WebNodo] HttpListener directo en puerto {ActivePort}");
                    }
                }
                else
                {
                    _startError = lastEx?.Message ?? "No se pudo enlazar ningún puerto local.";
                    System.Diagnostics.Debug.WriteLine($"[WebNodo] No se pudo iniciar: {_startError}");
                }
            }
        }

        public void Stop()
        {
            lock (_lock)
            {
                if (_disposed) return;
                try { _cts?.Cancel(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al cancelar CTS", ex); }
                try { _proxyListener?.Stop(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al detener proxy listener", ex); }
                _proxyListener = null;
                try { _listener?.Stop(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al detener listener", ex); }
                try { _listener?.Close(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error al cerrar listener", ex); }
                _listener = null;
            }
        }

        private async Task ProxyLoop(CancellationToken token)
        {
            while (!token.IsCancellationRequested)
            {
                try
                {
                    TcpListener? pl;
                    lock (_lock) { pl = _proxyListener; }
                    if (pl == null) break;

                    TcpClient client = await pl.AcceptTcpClientAsync(token).ConfigureAwait(false);
                    if (Interlocked.Increment(ref _proxyAtendiendo) > MaxClientesProxy)
                    {
                        Interlocked.Decrement(ref _proxyAtendiendo);
                        try { client.Close(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                        continue;
                    }
                    _ = Task.Run(async () =>
                    {
                        try { await HandleProxyClientAsync(client, token).ConfigureAwait(false); }
                        finally { Interlocked.Decrement(ref _proxyAtendiendo); }
                    }, token);
                }
                catch (ObjectDisposedException) { break; }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
                    System.Diagnostics.Debug.WriteLine($"[WebNodo-Proxy] Error accept: {ex.Message}");
                }
            }
        }

        private async Task HandleProxyClientAsync(TcpClient client, CancellationToken token)
        {
            using (client)
            {
                client.NoDelay = true;
                using var target = new TcpClient();
                try
                {
                    using var timeout = CancellationTokenSource.CreateLinkedTokenSource(token);
                    timeout.CancelAfter(TimeSpan.FromSeconds(15));
                    CancellationToken ct = timeout.Token;

                    await target.ConnectAsync(IPAddress.Loopback, _internalPort, ct).ConfigureAwait(false);
                    target.NoDelay = true;

                    using NetworkStream clientStream = client.GetStream();
                    using NetworkStream targetStream = target.GetStream();

                    byte[] buffer = new byte[8192];
                    int bytesRead = 0;
                    using var ms = new MemoryStream();
                    byte[] separator = new byte[] { 13, 10, 13, 10 };
                    int headerEndIdx = -1;

                    while (bytesRead <= LimitesEntrada.MaxCabeceraHttp)
                    {
                        int read = await clientStream.ReadAsync(buffer, 0, buffer.Length, ct).ConfigureAwait(false);
                        if (read <= 0) break;
                        ms.Write(buffer, 0, read);
                        bytesRead += read;

                        int limiteEscaneo = (int)Math.Min(ms.Length, LimitesEntrada.MaxCabeceraHttp + 4);
                        headerEndIdx = FindBytes(ms.GetBuffer(), limiteEscaneo, separator);
                        if (headerEndIdx >= 0) break;
                        if (bytesRead > LimitesEntrada.MaxCabeceraHttp) break;
                    }

                    if (ms.Length == 0) return;
                    if (headerEndIdx < 0 && bytesRead > LimitesEntrada.MaxCabeceraHttp) return;
                    byte[] requestBytes = ms.ToArray();
                    if (headerEndIdx < 0)
                    {
                        // Cabecera incompleta o excesiva: no se reenvía a ciegas.
                        AuditoriaBlindaje.Amenaza("WebNodo", "proxy_cabecera_invalida", $"bytes={requestBytes.Length}");
                        return;
                    }

                    string headersStr = Encoding.UTF8.GetString(requestBytes, 0, headerEndIdx);
                    var hostRegex = new Regex(@"\r\nHost:\s*[^\r\n]+", RegexOptions.IgnoreCase);

                    if (hostRegex.IsMatch(headersStr))
                    {
                        headersStr = hostRegex.Replace(headersStr, $"\r\nHost: {HostInterno}:{_internalPort}");
                    }
                    else
                    {
                        headersStr += $"\r\nHost: {HostInterno}:{_internalPort}";
                    }

                    byte[] headerBytes = Encoding.UTF8.GetBytes(headersStr);
                    await targetStream.WriteAsync(headerBytes, 0, headerBytes.Length, token).ConfigureAwait(false);
                    await targetStream.WriteAsync(separator, 0, separator.Length, token).ConfigureAwait(false);

                    int bodyOffset = headerEndIdx + separator.Length;
                    int bodyLength = requestBytes.Length - bodyOffset;
                    if (bodyLength > 0)
                    {
                        await targetStream.WriteAsync(requestBytes, bodyOffset, bodyLength, token).ConfigureAwait(false);
                    }

                    var clientToTarget = clientStream.CopyToAsync(targetStream, token);
                    var targetToClient = targetStream.CopyToAsync(clientStream, token);
                    await Task.WhenAll(clientToTarget, targetToClient).ConfigureAwait(false);
                }
                catch (Exception ex)
                {
                    VisorLog.Error("WebNodo: error en ProxyLoop", ex);
                }
            }
        }

        private static int FindBytes(byte[] src, byte[] pattern) =>
            FindBytes(src, src.Length, pattern);

        private static int FindBytes(byte[] src, int length, byte[] pattern)
        {
            if (length > src.Length) length = src.Length;
            for (int i = 0; i <= length - pattern.Length; i++)
            {
                bool match = true;
                for (int j = 0; j < pattern.Length; j++)
                {
                    if (src[i + j] != pattern[j])
                    {
                        match = false;
                        break;
                    }
                }
                if (match) return i;
            }
            return -1;
        }

        private void ListenerLoop(object? state)
        {
            var token = (CancellationToken)state!;
            while (!token.IsCancellationRequested)
            {
                HttpListener? l;
                lock (_lock) { l = _listener; }
                if (l == null || !l.IsListening) break;

                try
                {
                    var ctx = l.GetContext();
                    _ = Task.Run(() => ProcessRequest(ctx), token);
                }
                catch (HttpListenerException) { break; }
                catch (ObjectDisposedException) { break; }
                catch { break; }
            }
        }

        private static string ObtenIndexHtml(string nombre)
        {
            // 1. Probar desde disco
            var pathOnDisk = Path.Combine(AppContext.BaseDirectory, "webnodo", "public", "index.html");
            if (!File.Exists(pathOnDisk))
                pathOnDisk = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "webnodo", "public", "index.html");
            if (File.Exists(pathOnDisk))
            {
                try
                {
                    return File.ReadAllText(pathOnDisk, Encoding.UTF8);
                }
                catch (Exception ex)
                {
                    VisorLog.Error("WebNodo: error leyendo index.html de disco", ex);
                }
            }

            // 2. Probar recurso embebido en el ensamblado
            try
            {
                var asm = typeof(WebNodoService).Assembly;
                using var stream = asm.GetManifestResourceStream("Visor3D.webnodo.public.index.html");
                if (stream != null)
                {
                    using var reader = new StreamReader(stream, Encoding.UTF8);
                    return reader.ReadToEnd();
                }
            }
            catch (Exception ex)
            {
                VisorLog.Error("WebNodo: error leyendo index.html embebido", ex);
            }

            // 3. Fallback inline HTML
            return IndexHtml(nombre);
        }

        private static byte[]? ObtenMetaversoJpg()
        {
            // 1. Probar desde disco
            var pathOnDisk = Path.Combine(AppContext.BaseDirectory, "webnodo", "public", "metaverso.jpg");
            if (!File.Exists(pathOnDisk))
                pathOnDisk = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "webnodo", "public", "metaverso.jpg");
            if (File.Exists(pathOnDisk))
            {
                try
                {
                    return File.ReadAllBytes(pathOnDisk);
                }
                catch (Exception ex)
                {
                    VisorLog.Error("WebNodo: error leyendo metaverso.jpg de disco", ex);
                }
            }

            // 2. Probar recurso embebido
            try
            {
                var asm = typeof(WebNodoService).Assembly;
                using var stream = asm.GetManifestResourceStream("Visor3D.webnodo.public.metaverso.jpg");
                if (stream != null)
                {
                    using var ms = new MemoryStream();
                    stream.CopyTo(ms);
                    return ms.ToArray();
                }
            }
            catch (Exception ex)
            {
                VisorLog.Error("WebNodo: error leyendo metaverso.jpg embebido", ex);
            }

            return null;
        }

        private async Task ProcessRequest(HttpListenerContext ctx)
        {
            bool reservaDescarga = false;
            try
            {
                var req = ctx.Request;
                var res = ctx.Response;
                var path = req.Url?.AbsolutePath ?? "/";
                CabecerasSeguras.AplicarApi(res);
                // Marca de identificación del nodo en toda respuesta HTTP del portal.
                res.AddHeader("X-WVP-Servicio", SenalTunel.Servicio);
                res.AddHeader("X-WVP-Senal", SenalTunel.Marca);
                res.AddHeader("X-WVP-Nodo", NodoId);

                if (!UrlSegura.EsRutaWebPermitida(path))
                {
                    AuditoriaBlindaje.Amenaza("WebNodo", "ruta_invalida", path);
                    res.StatusCode = 400;
                    res.StatusDescription = "Bad Request";
                    res.Close();
                    return;
                }

                // IMPORTANTE: el handshake WebSocket del metaverso (Godot -> ws://localhost:8911)
                // llega a la ruta raíz. Debe comprobarse ANTES que el HTML del portal; de lo
                // contrario el upgrade se responde con HTML y el cliente nunca conecta.
                if (req.IsWebSocketRequest)
                {
                    // Sin la invitación de esta sesión no se reenvía nada al motor:
                    // copiar la URL del portal no abre una sesión de metaverso.
                    // SesionSegura es fail-closed: si TokenInvitacion estuviera vacío
                    // o mal formado, la comparación se deniega en lugar de aceptar.
                    string? invitacion = req.QueryString["invitacion"];
                    if (!SesionSegura.CredencialCoincide(TokenInvitacion, invitacion))
                    {
                        AuditoriaBlindaje.Amenaza("WebNodo", "ws_invitacion_invalida", $"{req.RemoteEndPoint} {path}");
                        VisorLog.Warn($"WS rechazado por invitación no válida desde {req.RemoteEndPoint} ({path})");
                        res.StatusCode = 403;
                        res.StatusDescription = "Invitación no válida";
                        res.Close();
                        return;
                    }

                    // /chat -> relay del chat; raíz -> motor Godot (8911).
                    string rutaWs = path;
                    if (rutaWs.Equals("/chat", StringComparison.OrdinalIgnoreCase))
                    {
                        if (!ChatEnabled || ChatLocalPort <= 0)
                        {
                            ctx.Response.StatusCode = 503;
                            ctx.Response.StatusDescription = "Chat no disponible";
                            ctx.Response.Close();
                            return;
                        }
                        string destinoChat = $"ws://localhost:{ChatLocalPort}/chat?invitacion={Uri.EscapeDataString(TokenInvitacion)}";
                        await ProxyWebSocketAsync(ctx, destinoChat);
                    }
                    else if (rutaWs == "/")
                    {
                        await ProxyWebSocketAsync(ctx, $"ws://localhost:{Visor3D.RedP2P.ConfigRed.PuertoMotorInstancia}");
                    }
                    else
                    {
                        res.StatusCode = 404;
                        res.StatusDescription = "Not Found";
                        res.Close();
                    }
                    return;
                }

                // Plano de control P2P (/p2p/*): los invitados solo conocen la URL
                // pública del portal, así que el control del nodo local se reenvía
                // aquí al API interna del puerto 7890. La invitación de sesión actúa
                // como credencial; sin ella no se expone ni el descubrimiento.
                if (path.Equals("/p2p", StringComparison.OrdinalIgnoreCase) ||
                    path.StartsWith("/p2p/", StringComparison.OrdinalIgnoreCase))
                {
                    string? invitacionControl = req.QueryString["invitacion"];
                    if (string.IsNullOrWhiteSpace(invitacionControl))
                        invitacionControl = req.Headers["X-WVP-Invitacion"];
                    if (!SesionSegura.CredencialCoincide(TokenInvitacion, invitacionControl))
                    {
                        AuditoriaBlindaje.Amenaza("WebNodo", "p2p_invitacion_invalida", $"{req.RemoteEndPoint} {path}");
                        res.StatusCode = 403;
                        res.StatusDescription = "Invitación no válida";
                        res.Close();
                        return;
                    }
                    await ProxyControlP2PAsync(ctx, path, invitacionControl!, TokenInvitacion);
                    return;
                }

                // Plano de control P2P (/p2p/*): los invitados solo conocen la URL
                // pública del portal, así que el control del nodo local se reenvía
                // aquí al API interna del puerto 7890. La invitación de sesión actúa
                // como credencial; sin ella no se expone ni el descubrimiento.
                if (path.Equals("/p2p", StringComparison.OrdinalIgnoreCase) ||
                    path.StartsWith("/p2p/", StringComparison.OrdinalIgnoreCase))
                {
                    string? invitacionControl = req.QueryString["invitacion"];
                    if (string.IsNullOrWhiteSpace(invitacionControl))
                        invitacionControl = req.Headers["X-WVP-Invitacion"];
                    if (!string.Equals(invitacionControl, TokenInvitacion, StringComparison.Ordinal))
                    {
                        res.StatusCode = 403;
                        res.StatusDescription = "Invitación no válida";
                        res.Close();
                        return;
                    }
                    await ProxyControlP2PAsync(ctx, path);
                    return;
                }

                // /api/* exige el token de esta sesión (evita llamadas cruzadas desde webs ajenas).
                // Excepción: /api/p2p-status es la señal de presencia que otro visor consulta
                // antes de entrar. Solo devuelve si el nodo está en línea y su propio túnel,
                // que su página ya publica; no expone la API de descarga ni la invitación
                // salvo que el llamador acredite el token de sesión o una invitación válida.
                bool consultaPresencia = path.Equals("/api/p2p-status", StringComparison.OrdinalIgnoreCase)
                    || (path.Equals("/api/senal", StringComparison.OrdinalIgnoreCase) && req.HttpMethod == "GET");
                bool esSenalPost = path.Equals("/api/senal", StringComparison.OrdinalIgnoreCase)
                    && req.HttpMethod == "POST";
                bool esRutaDao = path.Equals("/api/session/connect", StringComparison.OrdinalIgnoreCase)
                    || path.Equals("/api/dao/register", StringComparison.OrdinalIgnoreCase)
                    || path.Equals("/api/dao/heartbeat", StringComparison.OrdinalIgnoreCase)
                    || path.Equals("/api/dao/members", StringComparison.OrdinalIgnoreCase);
                if (esRutaDao || esSenalPost)
                {
                    // Rutas de la cadena/DAO: las llama otro visor, no la página del portal.
                    // Se autentican por la invitación de la sesión (query o cabecera) o por
                    // el token local de la API; ambos con comparación en tiempo constante.
                    string? invReq = req.QueryString["invitacion"];
                    if (string.IsNullOrWhiteSpace(invReq))
                        invReq = req.Headers["X-WVP-Invitacion"];
                    bool autorizadoInv = SesionSegura.CredencialCoincide(TokenInvitacion, invReq);
                    bool autorizadoToken = SesionSegura.CredencialCoincide(_apiToken, req.QueryString["token"]);
                    if ((esRutaDao && ProcesadorDao == null) || (!autorizadoInv && !autorizadoToken))
                    {
                        AuditoriaBlindaje.Amenaza("WebNodo", "dao_no_autorizado", $"{req.RemoteEndPoint} {path}");
                        res.StatusCode = 403;
                        var prohibidoDao = Encoding.UTF8.GetBytes("{\"error\":\"forbidden\"}");
                        res.ContentType = "application/json";
                        res.ContentLength64 = prohibidoDao.Length;
                        await res.OutputStream.WriteAsync(prohibidoDao, 0, prohibidoDao.Length);
                        return;
                    }
                }
                else if (!consultaPresencia &&
                    path.StartsWith("/api/", StringComparison.OrdinalIgnoreCase) &&
                    !SesionSegura.CredencialCoincide(_apiToken, req.QueryString["token"]))
                {
                    AuditoriaBlindaje.Amenaza("WebNodo", "api_token_invalido", $"{req.RemoteEndPoint} {path}");
                    res.StatusCode = 403;
                    var prohibido = Encoding.UTF8.GetBytes("{\"error\":\"forbidden\"}");
                    res.ContentType = "application/json";
                    res.ContentLength64 = prohibido.Length;
                    await res.OutputStream.WriteAsync(prohibido, 0, prohibido.Length);
                    return;
                }

                // La página y los estáticos no se limitan nunca: solo la API y las descargas.
                string ipCliente = ObtenerIpCliente(req);

                if (path.StartsWith("/api/", StringComparison.OrdinalIgnoreCase) &&
                    !_limiteApi.Permitir(ipCliente, 120, TimeSpan.FromMinutes(1)))
                {
                    VisorLog.Warn($"429 en {path} para {ipCliente}");
                    await Responder429Async(res, 30);
                    return;
                }

                bool esDescarga = path == "/descargar" || path.StartsWith("/descargar/");
                if (esDescarga)
                {
                    if (!_limiteDescarga.Permitir(ipCliente, 3, TimeSpan.FromMinutes(1)) ||
                        !_descargaUnica.Wait(0))
                    {
                        VisorLog.Warn($"429 en descarga para {ipCliente}");
                        await Responder429Async(res, 60);
                        return;
                    }
                    reservaDescarga = true;
                }

                if (path == "/" || path == "/index.html" || esDescarga ||
                    path.StartsWith("/api/", StringComparison.OrdinalIgnoreCase))
                    RefrescarReleaseVigente();
                var release = SnapshotRelease();

                if (path == "/" || path == "/index.html")
                {
                    CabecerasSeguras.AplicarPortal(res, esRespuestaHtml: true);
                    res.ContentType = "text/html; charset=utf-8";
                    var tunnel = string.IsNullOrWhiteSpace(_publicTunnelUrl)
                        ? $"http://localhost:{ActivePort}/"
                        : _publicTunnelUrl;
                    var html = ObtenIndexHtml(release.Name);
                    html = html.Replace("{{TUNNEL_URL}}", tunnel);
                    html = html.Replace("{{API_TOKEN}}", _apiToken);
                    if (!string.IsNullOrWhiteSpace(_publicTunnelUrl))
                    {
                        html = html.Replace("http://localhost:3030/", tunnel);
                        html = html.Replace($"http://localhost:{ActivePort}/", tunnel);
                        html = html.Replace($"http://127.0.0.1:{ActivePort}/", tunnel);
                    }
                    var bytes = Encoding.UTF8.GetBytes(html);
                    res.ContentLength64 = bytes.Length;
                    await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                }
                else if (path == "/metaverso.jpg")
                {
                    var bytes = ObtenMetaversoJpg();
                    if (bytes != null && bytes.Length > 0)
                    {
                        res.ContentType = "image/jpeg";
                        res.ContentLength64 = bytes.Length;
                        await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                    }
                    else
                    {
                        res.StatusCode = 404;
                        res.StatusDescription = "Not Found";
                    }
                }
                else if (path == "/descargar" || path.StartsWith("/descargar/"))
                {
                    VisorLog.Info($"WebNodo: descarga solicitada desde {req.RemoteEndPoint} ({release.Name})");

                    // Solo la misma versión puede entregar bytes locales; tras OTA el
                    // fichero puede conservar el nombre antiguo sin cambiar esta regla.
                    string? origen = EsVersionInstalada(release.Version, VersionInstalada)
                        ? BinarioEnEjecucion() : null;

                    if (origen != null)
                    {
                        string nombreDescarga = RutasSeguras.SanearNombreArchivo(release.Name, "Visor3D.exe");
                        res.ContentType = "application/octet-stream";
                        res.AddHeader("Content-Disposition", $"attachment; filename=\"{nombreDescarga}\"");
                        using var fs = File.OpenRead(origen);
                        res.ContentLength64 = fs.Length;
                        await fs.CopyToAsync(res.OutputStream);
                    }
                    else
                    {
                        if (UrlSegura.EsUrlHttpsPublica(release.Url, out Uri? uriDestino) && uriDestino != null)
                            res.Redirect(uriDestino.AbsoluteUri);
                        else if (!string.IsNullOrWhiteSpace(release.Url))
                        {
                            AuditoriaBlindaje.Amenaza("WebNodo", "redirect_url_invalida", release.Url);
                            res.StatusCode = 503;
                        }
                        else res.StatusCode = 503;
                    }
                }
                else if (path == "/api/info")
                {
                    var binarioLocal = EsVersionInstalada(release.Version, VersionInstalada)
                        ? BinarioEnEjecucion() : null;
                    var payload = new
                    {
                        disponible = !string.IsNullOrWhiteSpace(release.Url) || binarioLocal != null,
                        nombre = release.Name,
                        version = release.Version,
                        version_instalada = VersionInstalada,
                        tamano_mb = binarioLocal != null
                            ? (new FileInfo(binarioLocal).Length / 1048576.0).ToString("0.0", CultureInfo.InvariantCulture)
                            : release.SizeMb,
                        url_descarga = "/descargar"
                    };
                    var bytes = JsonSerializer.SerializeToUtf8Bytes(payload);
                    res.ContentType = "application/json; charset=utf-8";
                    res.ContentLength64 = bytes.Length;
                    await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                }
                else if (path == "/api/senal" && req.HttpMethod == "POST")
                {
                    // Cualquier nodo de la cadena publica aquí su señal. El motor
                    // verifica firma y TTL antes de incorporarla: el portal solo transporta.
                    try
                    {
                        string cuerpoSenal = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoApi, CancellationToken.None).ConfigureAwait(false);
                        using var docSenal = LimitesEntrada.ParsearJson(cuerpoSenal, LimitesEntrada.MaxCuerpoApi);
                        if (!LimitesEntrada.EsObjetoJson(docSenal.RootElement))
                        {
                            var error = Encoding.UTF8.GetBytes("{\"error\":\"senal invalida\"}");
                            res.StatusCode = 400;
                            res.ContentType = "application/json; charset=utf-8";
                            res.ContentLength64 = error.Length;
                            await res.OutputStream.WriteAsync(error, 0, error.Length);
                        }
                        else
                        {
                            SenalRecibida?.Invoke(cuerpoSenal);
                            var ok = Encoding.UTF8.GetBytes("{\"status\":\"ok\"}");
                            res.ContentType = "application/json; charset=utf-8";
                            res.ContentLength64 = ok.Length;
                            await res.OutputStream.WriteAsync(ok, 0, ok.Length);
                        }
                    }
                    catch (EntradaInvalidaException exLimite)
                    {
                        AuditoriaBlindaje.Amenaza("WebNodo", "senal_cuerpo_invalido", exLimite.Message);
                        res.StatusCode = 413;
                    }
                }
                else if (path == "/api/senal")
                {
                    // Lectura pública: es la señal viva que otro visor consulta antes de
                    // entrar. Nunca contiene la invitación privada (ConstruirSenal la
                    // publica en null); aun así se acota el tamaño servido.
                    string senalViva = ProveedorSenalJson?.Invoke() ?? SenalJson ?? "{}";
                    if (Encoding.UTF8.GetByteCount(senalViva) > LimitesEntrada.MaxCuerpoApi)
                        senalViva = "{}";
                    var bytesSenal = Encoding.UTF8.GetBytes(senalViva);
                    res.ContentType = "application/json; charset=utf-8";
                    res.ContentLength64 = bytesSenal.Length;
                    await res.OutputStream.WriteAsync(bytesSenal, 0, bytesSenal.Length);
                }
                else if (esRutaDao && ProcesadorDao != null)
                {
                    string cuerpoStr = "";
                    if (req.HasEntityBody)
                    {
                        try
                        {
                            cuerpoStr = await LimitesEntrada.LeerTextoAsync(
                                req.InputStream, LimitesEntrada.MaxCuerpoApi, CancellationToken.None).ConfigureAwait(false);
                        }
                        catch (EntradaInvalidaException exLimite)
                        {
                            AuditoriaBlindaje.Amenaza("WebNodo", "dao_cuerpo_invalido", exLimite.Message);
                            res.StatusCode = 413;
                            return;
                        }
                    }
                    var bodyRemoto = InyectarMarcaRemota(cuerpoStr);
                    object? respuestaDao = ProcesadorDao(req.HttpMethod.ToUpperInvariant(), path, bodyRemoto);
                    if (respuestaDao == null)
                    {
                        res.StatusCode = 404;
                        var err = Encoding.UTF8.GetBytes("{\"error\":\"not_found\"}");
                        res.ContentType = "application/json; charset=utf-8";
                        res.ContentLength64 = err.Length;
                        await res.OutputStream.WriteAsync(err, 0, err.Length);
                    }
                    else
                    {
                        var bytes = JsonSerializer.SerializeToUtf8Bytes(respuestaDao);
                        res.ContentType = "application/json; charset=utf-8";
                        res.ContentLength64 = bytes.Length;
                        await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                    }
                }
                else if (path == "/api/p2p-status")
                {
                    var tunnel = string.IsNullOrWhiteSpace(_publicTunnelUrl) ? "" : _publicTunnelUrl;
                    string? hostRaiz = req.QueryString["host"];
                    string? invitacionRecibida = req.QueryString["invitacion"];
                    string? tokenRecibido = req.QueryString["token"];
                    var estado = ConstruirEstadoP2P(tunnel, hostRaiz, invitacionRecibida, tokenRecibido, TokenInvitacion, _apiToken);
                    var senal = ObtenerSenalActual();
                    object? senalPublica = senal?.AObjetoPublico();
                    var payload = new
                    {
                        online = estado.Online,
                        tunnel_url = estado.TunnelUrl,
                        invitacion_url = estado.InvitacionUrl,
                        timestamp = estado.Timestamp,
                        servicio = SenalTunel.Servicio,
                        protocolo = SenalTunel.Protocolo,
                        nodo_id = NodoId,
                        senal = senalPublica
                    };
                    var bytes = JsonSerializer.SerializeToUtf8Bytes(payload);
                    res.ContentType = "application/json; charset=utf-8";
                    res.ContentLength64 = bytes.Length;
                    await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                }
                else if (esRutaDao && ProcesadorDao != null)
                {
                    string cuerpoStr = "";
                    if (req.HasEntityBody)
                    {
                        using var lectorDao = new StreamReader(req.InputStream, Encoding.UTF8);
                        cuerpoStr = await lectorDao.ReadToEndAsync();
                    }
                    var bodyRemoto = InyectarMarcaRemota(cuerpoStr);
                    object? respuestaDao = ProcesadorDao(req.HttpMethod.ToUpperInvariant(), path, bodyRemoto);
                    if (respuestaDao == null)
                    {
                        res.StatusCode = 404;
                        var err = Encoding.UTF8.GetBytes("{\"error\":\"not_found\"}");
                        res.ContentType = "application/json; charset=utf-8";
                        res.ContentLength64 = err.Length;
                        await res.OutputStream.WriteAsync(err, 0, err.Length);
                    }
                    else
                    {
                        var bytes = JsonSerializer.SerializeToUtf8Bytes(respuestaDao);
                        res.ContentType = "application/json; charset=utf-8";
                        res.ContentLength64 = bytes.Length;
                        await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
                    }
                }
                else
                {
                    res.StatusCode = 404;
                    res.StatusDescription = "Not Found";
                }
            }
            catch
            {
                VisorLog.Error("WebNodo: error procesando la petición", ex);
                try { ctx.Response.StatusCode = 500; }
                catch (Exception exStatusCode) { VisorLog.Error("WebNodo: error estableciendo StatusCode 500", exStatusCode); }
            }
            finally
            {
                if (reservaDescarga)
                {
                    try { _descargaUnica.Release(); }
                    catch (Exception ex) { VisorLog.Error("WebNodo: error liberando semáforo de descarga", ex); }
                }
                try { ctx.Response.OutputStream.Close(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error cerrando OutputStream", ex); }
            }
        }

        private static bool EsTokenInvitacion(string? token) => CriptoSegura.EsTokenHex(token);

        /// <summary>
        /// Construye el estado P2P que publica <c>/api/p2p-status</c>.
        ///
        /// Jerarquía de credenciales (fail-closed):
        ///   · <c>online</c>       → señal de presencia; no requiere credencial.
        ///   · <c>tunnel_url</c>  → lo revela la credencial PÚBLICA de la API
        ///                          (embebida en el propio HTML del portal) o la
        ///                          invitación de sesión.
        ///   · <c>invitacion_url</c> → lo revela EXCLUSIVAMENTE la invitación de
        ///                          sesión. El token público de la API no sirve aquí:
        ///                          está en la página que sirve cualquiera, y el
        ///                          token de invitación gobierna el proxy WebSocket,
        ///                          el plano de control /p2p y la API del nodo P2P.
        /// </summary>
        /// <remarks>
        /// Spanish: Construye el estado P2P que publica <c>/api/p2p-status</c>.
        /// La credencial pública de la API (embebida en el HTML del portal) NO puede
        /// revelar el token de invitación de sesión: solo la invitación válida lo hace.
        /// 
        /// English: Builds the P2P state published by <c>/api/p2p-status</c>.
        /// The public API credential (embedded in the portal HTML) CANNOT reveal the
        /// session invitation token: only a valid invitation does.
        /// </remarks>
        internal static (bool Online, string TunnelUrl, string InvitacionUrl, string Timestamp) ConstruirEstadoP2P(
            string? tunnel, string? hostRaiz, string? invitacionRecibida, string? tokenRecibido,
            string? tokenInvitacion, string? apiToken)
        {
            bool online = !string.IsNullOrWhiteSpace(tunnel);
            string tunnelUrl = tunnel?.Trim() ?? "";

            // Credencial publica: sirve para la superficie /api/*, no para material
            // secreto. Se valida para dejar rastro de intentos con credenciales
            // invalidas, aunque no condicione la respuesta.
            bool credencialApi = SesionSegura.CredencialCoincide(apiToken, tokenRecibido);
            if (!credencialApi && !string.IsNullOrWhiteSpace(tokenRecibido))
                AuditoriaBlindaje.Amenaza("WebNodo", "api_token_invalido_consulta_estado", "p2p-status");

            // Credencial secreta: la invitacion de sesion de esta sesion.
            bool invitacionValida = SesionSegura.CredencialCoincide(tokenInvitacion, invitacionRecibida);

            // El tunel NO es un secreto: es la direccion publica del portal, ya
            // visible en la pagina que sirve el propio portal y en el enlace que
            // se comparte. Ocultarlo dejaba sin URL al HUD del mundo, que la
            // consulta sin credencial para pintar el boton "WebNodo".
            // Lo que SI es secreto es el token de invitacion: eso solo se
            // entrega a quien presenta una invitacion valida.
            string tunnelVisible = tunnelUrl;

            string invitacion = "";
            if (online && invitacionValida)
            {
                string token = tokenInvitacion!;
                invitacion = ConstruirEnlaceInvitacion(tunnelUrl, hostRaiz, token);
            }
            return (online, tunnelVisible, invitacion, DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture));
        }

        private static string ConstruirEnlaceInvitacion(string tunnel, string? hostRaiz, string token)
        {
            if (string.IsNullOrWhiteSpace(tunnel) || !CriptoSegura.EsTokenHex(token)) return "";
            if (!UrlSegura.EsUrlHttpValida(tunnel, out Uri? tunnelUri) || tunnelUri == null) return "";
            var enlace = new StringBuilder(tunnel.TrimEnd('/', '?', '&'));
            char separador = '?';
            if (UrlSegura.EsUrlHttpValida(hostRaiz, out Uri? hostUri) && hostUri != null &&
                !string.Equals(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/'),
                    tunnel.TrimEnd('/'), StringComparison.OrdinalIgnoreCase))
            {
                enlace.Append(separador).Append("host=")
                    .Append(Uri.EscapeDataString(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/')));
                separador = '&';
            }
            enlace.Append(separador).Append("invitacion=").Append(Uri.EscapeDataString(token));
            return enlace.ToString();
        }

        private static readonly HashSet<string> SubrutasControlPermitidas = new(StringComparer.OrdinalIgnoreCase)
        {
            "/", "/ping", "/info", "/peer", "/presencia", "/salida", "/estado"
        };

        /// <summary>
        /// Construye el estado de presencia P2P que consume <c>/api/p2p-status</c>.
        /// La URL del túnel es información pública (el HUD la necesita para pintar
        /// el botón «WebNodo»); el enlace de invitación a la sesión es secreto y
        /// <b>solo</b> se emite cuando el llamador presenta la propia invitación de
        /// sesión válida. El token de API es público (viaja en el HTML que sirve el
        /// portal), de modo que presentarlo NO puede revelar el secreto de sesión.
        /// Fail-closed: sin túnel o sin invitación de sesión válida, queda vacía.
        /// </summary>
        /// <param name="tokenRecibido">Credencial de API presentada por el llamador.
        /// Se acepta por contrato, pero <b>no</b> habilita la invitación: el token de
        /// API es público y no puede gobernar el proxy WebSocket ni el plano P2P.</param>
        /// <param name="apiToken">Token de API del portal (público). Se conserva para
        /// que la prueba de separación de secretos demuestre que presentarlo no filtra
        /// la invitación.</param>
        internal static (bool Online, string TunnelUrl, string InvitacionUrl, string Timestamp) ConstruirEstadoP2P(
            string? tunnel, string? hostRaiz, string? invitacionRecibida, string? tokenRecibido,
            string? tokenInvitacion, string? apiToken)
        {
            bool online = !string.IsNullOrWhiteSpace(tunnel);
            string tunnelUrl = tunnel?.Trim() ?? "";

            // La frontera de secreto es la propia invitación de sesión. Ni el token
            // de API (público) ni la mera presencia en línea habilitan el enlace.
            bool invitacionValida = CriptoSegura.EsTokenHex(invitacionRecibida) &&
                                    CriptoSegura.IgualesTiempoConstante(invitacionRecibida, tokenInvitacion ?? "");
            string invitacion = "";
            if (online && invitacionValida)
                invitacion = ConstruirEnlaceInvitacion(tunnelUrl, hostRaiz, invitacionRecibida!);

            return (online, tunnelUrl, invitacion, DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture));
        }

        /// <summary>
        /// Construye el enlace público de invitación a la sesión a partir del túnel
        /// y, opcionalmente, del host raíz de la DAO. Solo se emite con un token
        /// canónico; cualquier otro extremo (URL o token) inválido devuelve cadena
        /// vacía (fail-closed).
        /// </summary>
        private static string ConstruirEnlaceInvitacion(string tunnel, string? hostRaiz, string token)
        {
            if (string.IsNullOrWhiteSpace(tunnel) || !CriptoSegura.EsTokenHex(token)) return "";
            if (!UrlSegura.EsUrlHttpValida(tunnel, out Uri? tunnelUri) || tunnelUri == null) return "";
            var enlace = new StringBuilder(tunnel.TrimEnd('/', '?', '&'));
            char separador = '?';
            if (UrlSegura.EsUrlHttpValida(hostRaiz, out Uri? hostUri) && hostUri != null &&
                !string.Equals(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/'),
                    tunnel.TrimEnd('/'), StringComparison.OrdinalIgnoreCase))
            {
                enlace.Append(separador).Append("host=")
                    .Append(Uri.EscapeDataString(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/')));
                separador = '&';
            }
            enlace.Append(separador).Append("invitacion=").Append(Uri.EscapeDataString(token));
            return enlace.ToString();
        }

        // Subrutas del plano de control P2P que el reverse proxy acepta reenviar.
        private static readonly HashSet<string> SubrutasControlPermitidas = new(StringComparer.OrdinalIgnoreCase)
        {
            "/", "/ping", "/info", "/peer", "/presencia", "/salida", "/estado"
        };

        /// <summary>
        /// Reverse proxy HTTP mínimo hacia el plano de control P2P interno. Solo
        /// transporta JSON; los upgrades WebSocket se gestionan en la rama anterior.
        /// </summary>
        private async Task ProxyControlP2PAsync(HttpListenerContext ctx, string path, string invitacionRecibida, string tokenSesion)
        {
            var req = ctx.Request;
            var res = ctx.Response;
            string subruta = path.Length <= 4 ? "/" : path.Substring(4);
            if (!subruta.StartsWith("/", StringComparison.Ordinal)) subruta = "/" + subruta;
            if (subruta.Length > 1) subruta = subruta.TrimEnd('/');

            string metodo = req.HttpMethod ?? "";
            if (!metodo.Equals("GET", StringComparison.OrdinalIgnoreCase) &&
                !metodo.Equals("POST", StringComparison.OrdinalIgnoreCase))
            {
                res.StatusCode = 405;
                res.StatusDescription = "Method Not Allowed";
                return;
            }
            if (!SubrutasControlPermitidas.Contains(subruta) ||
                !UrlSegura.EsRutaWebPermitida(subruta) ||
                (req.Url?.Query?.Length ?? 0) > LimitesEntrada.MaxUrl)
            {
                AuditoriaBlindaje.Amenaza("WebNodo", "p2p_subruta_invalida", subruta);
                res.StatusCode = 400;
                res.StatusDescription = "Bad Request";
                return;
            }

            string consulta = req.Url?.Query ?? "";
            int puertoControl = 7890;
            if (int.TryParse(Environment.GetEnvironmentVariable("WVP_P2P_CONTROL_PORT"), out int configurado) &&
                configurado > 0 && configurado <= 65535)
                puertoControl = configurado;
            string destino = $"http://127.0.0.1:{puertoControl}{subruta}{consulta}";

            try
            {
                using var mensaje = new HttpRequestMessage(new HttpMethod(metodo), destino);
                // La invitación llega validada desde el portal; se reenvía siempre al nodo local
                // para que su API P2P pueda exigir su propia credencial de sesión.
                mensaje.Headers.TryAddWithoutValidation(UrlSegura.CabeceraInvitacion,
                    string.IsNullOrWhiteSpace(tokenSesion) ? invitacionRecibida : tokenSesion);
                if (!MetodoHttpSinCuerpo(metodo))
                {
                    byte[] cuerpo = await LimitesEntrada.LeerBytesAsync(
                        req.InputStream, LimitesEntrada.MaxCuerpoControlP2P, CancellationToken.None);
                    mensaje.Content = new ByteArrayContent(cuerpo);
                    if (!string.IsNullOrWhiteSpace(req.ContentType))
                        mensaje.Content.Headers.TryAddWithoutValidation("Content-Type", req.ContentType);
                }

                using var remota = await _httpControlP2P.SendAsync(mensaje, HttpCompletionOption.ResponseContentRead);
                byte[] bytes = await LimitesEntrada.LeerRespuestaBytesAsync(
                    remota.Content, LimitesEntrada.MaxRespuestaProxy);
                res.StatusCode = (int)remota.StatusCode;
                res.ContentType = remota.Content.Headers.ContentType?.ToString() ?? "application/json; charset=utf-8";
                res.ContentLength64 = bytes.Length;
                await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
            }
            catch (EntradaInvalidaException ex)
            {
                AuditoriaBlindaje.Amenaza("WebNodo", "p2p_cuerpo_excesivo", ex.Message);
                res.StatusCode = 413;
                res.StatusDescription = "Payload Too Large";
            }
            catch (Exception ex)
            {
                VisorLog.Error("WebNodo: plano de control P2P no disponible", ex);
                res.StatusCode = 503;
                var bytes = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new { error = "control_p2p_no_disponible" }));
                res.ContentType = "application/json; charset=utf-8";
                res.ContentLength64 = bytes.Length;
                await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
            }
        }

        private static bool MetodoHttpSinCuerpo(string metodo) =>
            metodo.Equals("GET", StringComparison.OrdinalIgnoreCase) ||
            metodo.Equals("HEAD", StringComparison.OrdinalIgnoreCase) ||
            metodo.Equals("DELETE", StringComparison.OrdinalIgnoreCase);

        /// <summary>
        /// Reverse proxy HTTP mínimo hacia el plano de control P2P interno. Solo
        /// transporta JSON; los upgrades WebSocket se gestionan en la rama anterior.
        /// </summary>
        private static async Task ProxyControlP2PAsync(HttpListenerContext ctx, string path)
        {
            var req = ctx.Request;
            var res = ctx.Response;
            string subruta = path.Length <= 4 ? "/" : path.Substring(4);
            if (!subruta.StartsWith("/", StringComparison.Ordinal)) subruta = "/" + subruta;
            string consulta = req.Url?.Query ?? "";
            int puertoControl = 7890;
            if (int.TryParse(Environment.GetEnvironmentVariable("WVP_P2P_CONTROL_PORT"), out int configurado) && configurado > 0)
                puertoControl = configurado;
            string destino = $"http://127.0.0.1:{puertoControl}{subruta}{consulta}";

            try
            {
                using var mensaje = new HttpRequestMessage(new HttpMethod(req.HttpMethod), destino);
                if (!MetodoHttpSinCuerpo(req.HttpMethod))
                {
                    byte[] cuerpo;
                    using (var ms = new MemoryStream())
                    {
                        await req.InputStream.CopyToAsync(ms);
                        cuerpo = ms.ToArray();
                    }
                    mensaje.Content = new ByteArrayContent(cuerpo);
                    if (!string.IsNullOrWhiteSpace(req.ContentType))
                        mensaje.Content.Headers.TryAddWithoutValidation("Content-Type", req.ContentType);
                }

                using var remota = await _httpControlP2P.SendAsync(mensaje, HttpCompletionOption.ResponseContentRead);
                byte[] bytes = await remota.Content.ReadAsByteArrayAsync();
                res.StatusCode = (int)remota.StatusCode;
                res.ContentType = remota.Content.Headers.ContentType?.ToString() ?? "application/json; charset=utf-8";
                res.ContentLength64 = bytes.Length;
                await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
            }
            catch (Exception ex)
            {
                res.StatusCode = 503;
                var bytes = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new { error = "control_p2p_no_disponible", detalle = ex.Message }));
                res.ContentType = "application/json; charset=utf-8";
                res.ContentLength64 = bytes.Length;
                await res.OutputStream.WriteAsync(bytes, 0, bytes.Length);
            }
        }

        /// <summary>
        /// IP real del cliente. Detrás del túnel la conexión llega de loopback, así que
        /// se usa CF-Connecting-IP / X-Forwarded-For solo en ese caso.
        /// </summary>
        /// <summary>
        /// Marca el cuerpo de una llamada DAO remota con <c>remoto=true</c> para que
        /// el despachador en memoria distinga las operaciones del propio usuario de
        /// las que llegan por la malla. Un JSON inválido se sustituye por el objeto
        /// vacío marcado (fail-closed: nunca se interpreta como local).
        /// </summary>
        private static JsonElement InyectarMarcaRemota(string cuerpoJson)
        {
            var dict = new Dictionary<string, object?>(StringComparer.Ordinal);
            if (!string.IsNullOrWhiteSpace(cuerpoJson))
            {
                try
                {
                    using var doc = JsonDocument.Parse(cuerpoJson);
                    if (doc.RootElement.ValueKind == JsonValueKind.Object)
                    {
                        foreach (var prop in doc.RootElement.EnumerateObject())
                            dict[prop.Name] = prop.Value.Clone();
                    }
                }
                catch (JsonException) { /* intencional: cuerpo JSON inválido se sustituye por objeto con marca remota */ }
            }
            dict["remoto"] = true;
            return JsonSerializer.SerializeToElement(dict);
        }

        private static string ObtenerIpCliente(HttpListenerRequest req)
        {
            try
            {
                var remoto = req.RemoteEndPoint?.Address;
                if (remoto != null && IPAddress.IsLoopback(remoto))
                {
                    string? cf = req.Headers["CF-Connecting-IP"];
                    if (!string.IsNullOrWhiteSpace(cf)) return cf.Trim();

                    string? xff = req.Headers["X-Forwarded-For"];
                    if (!string.IsNullOrWhiteSpace(xff)) return xff.Split(',')[0].Trim();
                }
                return remoto?.ToString() ?? "desconocida";
            }
            catch
            {
                return "desconocida";
            }
        }

        private static async Task Responder429Async(HttpListenerResponse res, int segundos)
        {
            try
            {
                res.StatusCode = 429;
                res.Headers["Retry-After"] = segundos.ToString();
                var cuerpo = Encoding.UTF8.GetBytes("{\"error\":\"rate_limited\"}");
                res.ContentType = "application/json";
                res.ContentLength64 = cuerpo.Length;
                await res.OutputStream.WriteAsync(cuerpo, 0, cuerpo.Length);
            }
            catch (Exception ex)
            {
                VisorLog.Error("WebNodo: error en rate limiting", ex);
            }
        }

        private async Task ProxyWebSocketAsync(HttpListenerContext ctx, string destino)
        {
            try
            {
                var wsContext = await ctx.AcceptWebSocketAsync(null);
                var clientWs = wsContext.WebSocket;

                using var ctsProxy = CancellationTokenSource.CreateLinkedTokenSource(CancellationToken.None);
                ctsProxy.CancelAfter(TimeSpan.FromMinutes(30));
                using var serverWs = new System.Net.WebSockets.ClientWebSocket();
                await serverWs.ConnectAsync(new Uri(destino), ctsProxy.Token);

                const long MaxMensajeWs = 4L * 1024 * 1024;
                var clientToRemote = Task.Run(async () =>
                {
                    byte[] buffer = new byte[8192];
                    long acumulado = 0;
                    while (clientWs.State == System.Net.WebSockets.WebSocketState.Open && serverWs.State == System.Net.WebSockets.WebSocketState.Open)
                    {
                        var res = await clientWs.ReceiveAsync(new ArraySegment<byte>(buffer), ctsProxy.Token);
                        if (res.MessageType == System.Net.WebSockets.WebSocketMessageType.Close) break;
                        acumulado = res.EndOfMessage ? 0 : acumulado + res.Count;
                        if (acumulado > MaxMensajeWs) break;
                        await serverWs.SendAsync(new ArraySegment<byte>(buffer, 0, res.Count), res.MessageType, res.EndOfMessage, ctsProxy.Token);
                    }
                });

                var remoteToClient = Task.Run(async () =>
                {
                    byte[] buffer = new byte[8192];
                    long acumulado = 0;
                    while (clientWs.State == System.Net.WebSockets.WebSocketState.Open && serverWs.State == System.Net.WebSockets.WebSocketState.Open)
                    {
                        var res = await serverWs.ReceiveAsync(new ArraySegment<byte>(buffer), ctsProxy.Token);
                        if (res.MessageType == System.Net.WebSockets.WebSocketMessageType.Close) break;
                        acumulado = res.EndOfMessage ? 0 : acumulado + res.Count;
                        if (acumulado > MaxMensajeWs) break;
                        await clientWs.SendAsync(new ArraySegment<byte>(buffer, 0, res.Count), res.MessageType, res.EndOfMessage, ctsProxy.Token);
                    }
                });

                await Task.WhenAny(clientToRemote, remoteToClient);
                ctsProxy.Cancel();
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[WebNodo-WSProxy] Error: {ex.Message}");
            }
            finally
            {
                ctx.Response.Close();
            }
        }

        public void Dispose()
        {
            lock (_lock)
            {
                if (_disposed) return;
                Stop();
                try { _cts?.Dispose(); }
                catch (Exception ex) { VisorLog.Error("WebNodo: error disposing CTS", ex); }
                _disposed = true;
            }
        }
    }
}
