using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net.Http;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading;
using System.Threading.Tasks;
using System.Reflection;
using System.Management;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Effects;
using System.Windows.Media.Imaging;
using Microsoft.Win32;
using Visor3D.Chat;
using Visor3D.RedP2P;
using Visor3D.Seguridad;
using Visor3D.Services;
using Visor3D.Update;

namespace Visor3D
{
    public partial class MainWindow : Window
    {
        // Versión local, leída del propio ensamblado (definida en Visor3D.csproj <Version>).
        private static readonly string CurrentVersion = ObtenerVersionLocal();

        // Carpeta de datos del usuario en el perfil local del SO (%LocalAppData%\WoldVirtualP2P3D\).
        // Es estable entre versiones: AppExtractor sólo borra runtime\<versión>.
        private static readonly string TestUserDataDir = PerfilUsuario.BaseDir;

        private static readonly string CredentialsPath = PerfilUsuario.CredencialesPath;

        private static readonly string UserProfilePath = PerfilUsuario.PerfilPath;

        private GodotHwndHost? _godotHostMain;
        private RedP2PServicio? _p2pServicio;
        private Process? _tunnelProcess;
        private CancellationTokenSource? _ctsTunelWebNodo;
        private long _generacionTunel;
        private static readonly HttpClient HttpSondaTunel = new() { Timeout = TimeSpan.FromSeconds(2.5) };
        private readonly SemaphoreSlim _semaforoTunelWebNodo = new(1, 1);
        private string _ultimoErrorTunelPublico = "";
        private const string TunelWebNodoSlot = "webnodo";   // slot del PID persistido para el túnel del portal
        private string _urlAmigoPendiente = "";
        private string _ipsLanFallback = "";
        private string _urlPublica = "";
        private string _enlaceCompartible = "";
        private string _hostSesionUrl = "";
        private List<string> _nodosRedLan = new();
        private Dictionary<string, int> _puertosRedLan = new(StringComparer.OrdinalIgnoreCase);
        private int _indiceNodoSeleccionado = 0;
        private bool _consultaRedEnCurso;
        private string _hostInicial = "";
        private string _tokenInvitacion = "";
        private readonly DateTime _arranqueUtc = DateTime.UtcNow;
        private string _llaveHashActual = "";
        private int _rotacionesLlave;
        private ReleaseInfo? _updateInfo;
        private bool _descargandoActualizacion;
        private CancellationTokenSource? _ctsDescarga;
        private System.Windows.Threading.DispatcherTimer? _timerMigracion;
        private bool _reiniciandoConexion;
        private bool _cerrandoVentana;

        // ── Validación de conexión con túneles SSH (LucIA como host) ─────
        private System.Windows.Threading.DispatcherTimer? _timerValidacionTunel;
        private bool _validacionTunelEnCurso = false;
        private string _rutaDatosGodot = "";  // Ruta al directorio user:// activo de Godot
        private string _rutaProyectoIsla3D = ""; // Proyecto elegido por el creador
        private readonly SesionSemillaManager _sesionSemilla = new();
        private System.Windows.Threading.DispatcherTimer? _timerReplicaMundo;
        private string _huellaReplicaPublicada = "";
        private string _origenReplicaMundo = "";

        // ── Servidor Oficial Blockchain & Cuentas (STM_BKCH puerto 8545) ─
        private readonly ServidorBlockchainOficial _servidorBlockchain = new();
        private readonly object _candadoBlockchain = new();
        private Task<bool>? _tareaBlockchain;
        private readonly ServidorLucIAOficial _servidorLucia = new();
        private System.Diagnostics.Process? _webNodoHelper;
        private GodotHwndHost? _constructorHost;
        private System.Windows.Threading.DispatcherTimer? _timerLucia;
        private bool _iniciandoLucia;
        private System.Windows.Threading.DispatcherTimer? _timerBloquesDao;
        private int _bloquesDaoMostrados = -1;

        // Equipo sin nada de lo necesario: se abre el ciclo de registro completo
        // sin pasar por la pantalla de bienvenida (sólo una vez por ejecución).
        private bool _equipoVacio;
        private bool _registroAutoLanzado;

        // ── Chat del metaverso (texto + voz + webcam) ─────────────────
        private ChatRelayServer? _chatServer;
        private ChatClient? _chatClient;
        private ChatVoice? _chatVoice;
        private ChatWebcam? _chatWebcam;
        private System.Windows.Threading.DispatcherTimer? _timerChat;
        private string _chatUsuario = "";
        private bool _chatActivo;
        private bool _chatConectando;
        private bool _chatAbierto;
        private int _chatNoLeidos;
        private DateTime _chatProximoIntento = DateTime.MinValue;
        private readonly Dictionary<int, string> _nombresChat = new();
        private readonly Dictionary<int, (Border Marco, Image Imagen, TextBlock Nombre)> _tilesChat = new();
        private readonly Dictionary<int, DateTime> _ultimoVideoChat = new();

        // ── Amigos y mensajes privados ────────────────────────────────
        private string _chatUid = "";
        private FriendsStore? _amigos;
        private readonly Dictionary<int, string> _uidPorId = new();
        private readonly HashSet<string> _uidsEnLinea = new();
        private readonly HashSet<string> _reenviosAmistad = new();
        private readonly Dictionary<string, PrivateChatWindow> _ventanasPrivadas = new();
        private readonly Dictionary<string, int> _privadosNoLeidos = new();
        private readonly Dictionary<string, List<MensajePrivado>> _historialPrivado = new();

        public MainWindow(string? initialConnectionUrl = null, bool equipoVacio = false)
        {
            InitializeComponent();
            _equipoVacio = equipoVacio;
            if (!string.IsNullOrWhiteSpace(initialConnectionUrl))
            {
                // El enlace puede traer ?host=<anfitrión raíz> y la invitación de la
                // sesión. Todos los invitados deben converger en ese anfitrión.
                _urlAmigoPendiente = NormalizarUrlSesion(
                    initialConnectionUrl.Trim(), out string? raiz, out string? token);
                _hostSesionUrl = raiz ?? _urlAmigoPendiente;
                _hostInicial = _hostSesionUrl;
                AdoptarTokenInvitacion(token);
                System.Diagnostics.Debug.WriteLine(
                    $"[MainWindow] Enlace de sesión: {_urlAmigoPendiente} (raíz: {_hostSesionUrl}, invitación: {(string.IsNullOrEmpty(_tokenInvitacion) ? "—" : "sí")})");
                Console.WriteLine(
                    $"[MainWindow] Enlace de sesión: {_urlAmigoPendiente} (raíz: {_hostSesionUrl}, invitación: {(string.IsNullOrEmpty(_tokenInvitacion) ? "—" : "sí")})");
            }

            this.Loaded += OnLoaded;
            this.SizeChanged += (s, e) => AjustarBarraResponsive();
            this.Closing += (s, e) =>
            {
                DetenerChatSesion();
                _servidorBlockchain.Detener();
                _servidorLucia.Detener();
                try { _constructorHost?.StopGodot(); } catch { }
                _godotHostMain?.StopGodot();
                _sesionP2P?.Dispose();
                _sesionP2P = null;
                _p2pServicio?.Dispose();
                DetenerTunelWebNodo();
                _timerValidacionTunel?.Stop();
                _ctsIpcDao?.Cancel();
                _timerLucia?.Stop();
                _timerBloquesDao?.Stop();
                try { _webNodoHelper?.Kill(entireProcessTree: true); } catch { }
            };

            // Navegación de bienvenida oficial (Lucía 3D)
            BtnCrearCuenta.Click += OnCrearCuentaClicked;
            BtnOficinaLucia.Click += (s, e) => AbrirOficinaLucia();
            BtnOficinaAvatar.Click += (s, e) => AbrirOficinaConAvatar();
            BtnInvitarLucia.Click += (s, e) => InvitarLuciaIsla();
            BtnConstruir.Click += (s, e) => AbrirConstructorGodot();
            BtnUsarConstruccion.Click += (s, e) => UsarConstruccionEnIsla();
            BtnCerrarConstructor.Click += (s, e) => CerrarConstructorGodot();
            BtnImportarCuenta.Click += (s, e) => ImportarCuentaDialogo();
            BtnVolverLucia.Click += (s, e) => VolverALuciaRecepcion();
            BtnAcceder.Click += OnAccederClicked;
            BtnVolverBienvenida.Click += OnVolverBienvenidaClicked;
            BtnMigrarCuenta.Click += OnMigrarCuentaClicked;

            // Login
            BtnLogin.Click += OnLoginClicked;
            BtnCerrarSesion.Click += (s, e) =>
            {
                Visor3D.Seguridad.EstadoGlobal.Actualizar();
                CerrarSesionYVolverOficina();
            };

            // P2P Interacción
            BtnCopiarUrlP2P.Click += OnCopiarUrlP2PClicked;
            TxtUrlP2P.MouseLeftButtonDown += (s, e) => OnCopiarUrlP2PClicked(s, e);
            BtnConectarAmigo.Click += OnConectarAmigoClicked;
            BtnBuscarRed.Click += OnBuscarRedClicked;
            BtnUsarNodoRed.Click += OnUsarNodoRedClicked;

            // WebNodo — portal de descarga y conexión para amigos en el metaverso
            BtnWebNodo.Click += OnWebNodoClicked;

            // Chat del metaverso (texto, voz y webcam)
            BtnChatCerrar.Click += (s, e) => CerrarPanelChat();
            BtnChatEnviar.Click += (s, e) => EnviarMensajeChat();
            BtnChatMic.Click += (s, e) => AlternarMicrofonoChat();
            BtnChatCam.Click += (s, e) => AlternarCamaraChat();
            TxtChat.KeyDown += OnChatTextBoxKeyDown;
            BtnAmigos.Click += (s, e) => AlternarPanelAmigos();
            BtnCopiarCodigo.Click += (s, e) => CopiarCodigoAmigo();
            BtnAgregarAmigo.Click += (s, e) => EnviarSolicitudPorCodigo();
            TxtCodigoAmigo.KeyDown += OnCodigoAmigoKeyDown;

            // Si Godot se cae, se puede reincrustar sin cerrar el visor
            BtnReiniciar3D.Click += (s, e) => ReiniciarMotor3D();

            // El buzón IPC del DAO no debe depender de que el proceso Godot pueda
            // crear subdirectorios bajo AppData. Ambos lados comparten WVP_IPC_DIR.
            PrepararDirectorioIpc();

            // Determinar ruta de datos de Godot (user://) PRIMERO para que esté lista
#if GODOT_SOURCE_PREVIEW
            _rutaDatosGodot = Path.Combine(
                AppContext.BaseDirectory, "preview_userdata", "Godot", "app_userdata", "WoldVirtualP2P3D");
            Directory.CreateDirectory(_rutaDatosGodot);
#else
            _rutaDatosGodot = _sesionSemilla.UserDataActiva;
#endif

            // Vigilar si Godot migró el anfitrión (otro peer asumió la sesión)
            _timerMigracion = new System.Windows.Threading.DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(4)
            };
            _timerMigracion.Tick += (s, e) => ComprobarHostMigrado();
            _timerMigracion.Start();

            // Vigilar solicitudes de validación de túnel SSH desde LucIA (Godot)
            _timerValidacionTunel = new System.Windows.Threading.DispatcherTimer
            {
                Interval = TimeSpan.FromMilliseconds(250)  // Poll cada 250 ms
            };
            _timerValidacionTunel.Tick += (s, e) =>
            {
                PollSolicitudValidacionTunel();
                PollIpcDao();   // v2.9.4: responder llamadas IPC del ServicioConexionModular
            };
            _timerValidacionTunel.Start();

            // v2.9.4: Iniciar bucle en segundo plano para respuesta IPC ultrarrápida (100 ms)
            IniciarBucleIpcDao();

            // Vigilar el cerebro de LucIA: si se cae (o lo cierra el .bat),
            // el visor lo vuelve a levantar solo.
            _timerLucia = new System.Windows.Threading.DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(6)
            };
            _timerLucia.Tick += async (s, e) =>
            {
                if (_iniciandoLucia) return;
                _iniciandoLucia = true;
                try { await IniciarServidorLuciaAsync(); }
                finally { _iniciandoLucia = false; }
            };
            _timerLucia.Start();

            // Determinar ruta de datos de Godot (user://)
            _rutaDatosGodot = Directory.Exists(PerfilUsuario.GodotUserDataDir)
                ? PerfilUsuario.GodotUserDataDir
                : Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D"
                );

            // La cadena local que ve el usuario son los bloques de las cuatro
            // estaciones DAO que el onboarding escribe en user://cuenta.json.
            // Godot termina ese registro después de cargar esta ventana, así que
            // el contador se refresca mientras la ventana está abierta.
            _timerBloquesDao = new System.Windows.Threading.DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(1)
            };
            _timerBloquesDao.Tick += (s, e) => ActualizarContadorBloquesDao();
            _timerBloquesDao.Start();
            ActualizarContadorBloquesDao();

            IniciarBucleIpcDao();
        }

        /// <summary>
        /// Prepara el buzón de archivos que comparten Godot y el servidor modular DAO.
        /// Se prefiere <c>WVP_IPC_DIR</c> ya configurado; si no existe, se usa una
        /// carpeta escribible del runtime y, como último recurso, una temporal.
        /// </summary>
        private static string? PrepararDirectorioIpc()
        {
            string? configurado = Environment.GetEnvironmentVariable("WVP_IPC_DIR");
            if (!string.IsNullOrWhiteSpace(configurado))
            {
                try
                {
                    Directory.CreateDirectory(configurado);
                    Directory.CreateDirectory(Path.Combine(configurado, "requests"));
                    Directory.CreateDirectory(Path.Combine(configurado, "responses"));
                }
                catch (Exception ex)
                {
                    VisorLog.Info($"[IPC] No se pudo preparar WVP_IPC_DIR='{configurado}': {ex.Message}");
                }
                return configurado;
            }

            string[] candidatos =
            {
                Path.Combine(AppExtractor.RuntimeDir, "ipc"),
                Path.Combine(Path.GetTempPath(), "WoldVirtualP2P3D", "ipc")
            };

            foreach (string candidato in candidatos)
            {
                try
                {
                    Directory.CreateDirectory(candidato);
                    Directory.CreateDirectory(Path.Combine(candidato, "requests"));
                    Directory.CreateDirectory(Path.Combine(candidato, "responses"));
                    Environment.SetEnvironmentVariable("WVP_IPC_DIR", candidato);
                    VisorLog.Info($"[IPC] Buzón DAO preparado en {candidato}");
                    return candidato;
                }
                catch (Exception ex)
                {
                    VisorLog.Info($"[IPC] No se pudo preparar el buzón '{candidato}': {ex.Message}");
                }
            }

            VisorLog.Info("[IPC] No se encontró una carpeta escribible para el buzón DAO.");
            return null;
        }

        public void AbrirInvitacion(string enlace)
        {
            string destino = NormalizarUrlSesion(enlace, out string? raiz, out string? token);
            if (!EsTokenInvitacion(token) || string.IsNullOrWhiteSpace(destino))
            {
                MessageBox.Show(
                    "El enlace no contiene una invitación válida de Wold Virtual.",
                    "Invitación no válida", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            string hostSesion = !string.IsNullOrWhiteSpace(raiz) ? raiz : destino;
            if (!Uri.TryCreate(hostSesion, UriKind.Absolute, out var uriHost) ||
                (uriHost.Scheme != Uri.UriSchemeHttp && uriHost.Scheme != Uri.UriSchemeHttps))
            {
                MessageBox.Show(
                    "La invitación no contiene una dirección web válida para el anfitrión Lucía.",
                    "Invitación no válida", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            DetenerChatSesion();
            _chatActivo = false;
            _hostSesionUrl = hostSesion.TrimEnd('/');
            _hostInicial = _hostSesionUrl;
            _urlAmigoPendiente = _hostSesionUrl;
            AdoptarTokenInvitacion(token);
            TxtUrlAmigo.Text = _urlAmigoPendiente;
            TxtEstadoP2P.Text = "🔗 Invitación recibida. Conectando con Lucía anfitriona…";
            TxtSesionUsuario.Text = "Sesión invitada de Lucía";

            if (_godotHostMain != null)
                ReiniciarMotor3D();
            else
                EntrarAlMetaverso();
        }

        private async void OnLoaded(object sender, RoutedEventArgs e)
        {
            // Lo primero: quitar la pantalla antigua antes de cualquier await.
            PanelBienvenida.Visibility = Visibility.Collapsed;
            BarraInferiorLogin.Visibility = Visibility.Collapsed;
            PanelMundo3D.Visibility = Visibility.Visible;

            // HttpListener debe crearse en un hilo MTA; en el hilo STA de WPF
            // devuelve "Controlador no válido" y WebNodo no abre.
            if (!App.WebNodo.IsRunning)
                await Task.Run(() => App.WebNodo.Start());
            if (!App.WebNodo.IsRunning)
                await IniciarWebNodoExternoAsync();
            BtnWebNodo.Content = App.WebNodo.IsRunning ? "🌐 WebNodo" : "🌐 WebNodo (Error)";
            BtnWebNodo.ToolTip = App.WebNodo.IsRunning
                ? $"WebNodo local: http://localhost:{App.WebNodo.ActivePort}/"
                : $"WebNodo no disponible: {App.WebNodo.StartError ?? "sin detalle"}";
            VisorLog.Info(App.WebNodo.IsRunning
                ? $"[WebNodo] Portal listo en http://localhost:{App.WebNodo.ActivePort}/"
                : $"[WebNodo] No se pudo abrir: {App.WebNodo.StartError ?? "sin detalle"}");

            ActualizarEstadoCuentaUI();
            _ = IniciarBlockchainUnaVezAsync();
            _ = IniciarServidorLuciaAsync();
            // ── v2.9.4: mostrar el banner inmediatamente (⏳ generando…) y lanzar túnel ──
            Dispatcher.Invoke(() => MostrarDireccionAnfitrion());
            _ = EstablecerTunelEfimeroAsync();

            // Arranque directo en el despacho: no mostrar la antigua ventana
            // de bienvenida ni siquiera durante un frame.
            PanelBienvenida.Visibility = Visibility.Collapsed;
            BarraInferiorLogin.Visibility = Visibility.Collapsed;
            PanelMundo3D.Visibility = Visibility.Visible;
            // Si veníamos de un enlace de invitación, se restaura el anfitrión raíz.
            if (!string.IsNullOrEmpty(_hostInicial)) _hostSesionUrl = _hostInicial;
            if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
            {
                TxtUrlAmigo.Text = _urlAmigoPendiente;
                TxtEstadoP2P.Text = $"🔗 Destino amigo fijado: {_urlAmigoPendiente}";
            }

            // Iniciar búsqueda de actualizaciones en segundo plano
            _ = Task.Run(CheckUpdatesAsync);

            // La ventana ya está en pie: el recolector puede purgar los runtimes
            // anteriores en el próximo arranque.
            RuntimeCleaner.MarcarArranqueCorrecto();

            // Un perfil oficial completo entra como jugador, con su avatar, en
            // el vestíbulo común de la DAO. Los perfiles nuevos siguen llegando
            // a la recepción interactiva de LucIA.
            bool perfilDaoListo = PerfilUsuario.TieneCuentaOficial && TieneAvatarGuardadoValido();
            bool recepcionSolicitada = File.Exists(Path.Combine(_rutaDatosGodot, "abrir_recepcion.flag"));
            _ = Dispatcher.BeginInvoke(new Action(() =>
            {
#if GODOT_SOURCE_PREVIEW
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente)) EntrarAlMetaverso();
                else if (perfilDaoListo && !recepcionSolicitada) EntrarAlMetaverso();
                else AbrirOficinaLucia();
#else
                if (perfilDaoListo && !recepcionSolicitada) EntrarAlMetaverso();
                else AbrirOficinaLucia();
#endif
            }));
        }

        private bool TieneAvatarGuardadoValido()
        {
            try
            {
                string ruta = Path.Combine(PerfilUsuario.GodotUserDataDir, "registro.cfg");
                if (!File.Exists(ruta)) return false;
                string nick = "";
                string escena = "";
                bool enJugador = false;
                foreach (string linea in File.ReadLines(ruta))
                {
                    string texto = linea.Trim();
                    if (texto.StartsWith("[", StringComparison.Ordinal) && texto.EndsWith("]", StringComparison.Ordinal))
                    {
                        enJugador = texto.Equals("[jugador]", StringComparison.OrdinalIgnoreCase);
                        continue;
                    }
                    if (!enJugador) continue;
                    int separador = texto.IndexOf('=');
                    if (separador < 0) continue;
                    string clave = texto[..separador].Trim();
                    string valor = texto[(separador + 1)..].Trim().Trim('"');
                    if (clave.Equals("nick", StringComparison.OrdinalIgnoreCase)) nick = valor;
                    else if (clave.Equals("avatar_scene", StringComparison.OrdinalIgnoreCase)) escena = valor;
                }
                if (nick.Length == 0 || !escena.StartsWith("res://avatares/", StringComparison.Ordinal)) return false;
                string nombre = Path.GetFileNameWithoutExtension(escena);
                string[] ids = { "AVH1", "AVH2", "AVH3", "AVH4", "AVMJ1", "AVMJ2", "AVMJ3", "AVMJ4" };
                if (!ids.Contains(nombre, StringComparer.OrdinalIgnoreCase)) return false;
                string proyecto = GodotConfig.GetProjectPath();
                return File.Exists(Path.Combine(proyecto, "avatares", nombre + ".tscn"));
            }
            catch (Exception ex)
            {
                Log($"[DAO] No se pudo validar el avatar guardado: {ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// Subrutina de arranque: en la versión oficial, la anfitriona Lucía 3D
        /// gestiona la bienvenida y el registro inmutable en el metaverso.
        /// </summary>
        private void AbrirRegistroInicial()
        {
            if (_registroAutoLanzado || PerfilUsuario.TieneIdentidad) return;
            _registroAutoLanzado = true;

            Log("[cuenta] Equipo sin cuenta previa: la anfitriona Lucía 3D asume la bienvenida y registro en el metaverso.");
            ActualizarEstadoCuentaUI();
        }

        private void Log(string message)
        {
            VisorLog.Info(message);
            try
            {
                string logDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WoldVirtualP2P3D");
                if (!Directory.Exists(logDir)) Directory.CreateDirectory(logDir);
                string logPath = Path.Combine(logDir, "update_debug.log");
                
                File.AppendAllText(logPath, $"[{DateTime.Now:HH:mm:ss}] {message}{Environment.NewLine}");
                Console.WriteLine($"[Updater] {message}");
            }
            catch { }
        }

        /// <summary>
        /// Lee la versión local del propio ensamblado (definida en el .csproj).
        /// Se usa <c>AssemblyInformationalVersion</c> porque respeta el formato
        /// del tag de GitHub (p. ej. "0.0.013").
        /// </summary>
        private static string ObtenerVersionLocal()
        {
            try
            {
                var asm = Assembly.GetExecutingAssembly();
                var info = asm.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
                if (!string.IsNullOrWhiteSpace(info))
                {
                    int plus = info.IndexOf('+');       // descarta metadatos "+<sha>"
                    return plus >= 0 ? info.Substring(0, plus) : info;
                }

                var v = asm.GetName().Version;
                if (v != null) return $"{v.Major}.{v.Minor}.{v.Build}";
            }
            catch { }
            return "0.0.0";
        }

        private void FinalizarSesionSemillaYReplicas()
        {
            try { _timerReplicaMundo?.Stop(); } catch { }
            try
            {
                var sincronizar = _p2pServicio?.SincronizarAhoraAsync();
                if (sincronizar != null)
                    Task.WhenAny(sincronizar, Task.Delay(1200)).GetAwaiter().GetResult();
            }
            catch { }

#if !GODOT_SOURCE_PREVIEW
            if (_sesionSemilla.SesionActiva)
            {
                bool finalizada = _sesionSemilla.FinalizarSesion();
                if (!finalizada)
                    Log($"[Semilla] No se pudo regenerar la carpeta semilla: {_sesionSemilla.UltimoError ?? "error desconocido"}");
            }
#endif
#if GODOT_SOURCE_PREVIEW
            _rutaDatosGodot = Path.Combine(
                AppContext.BaseDirectory, "preview_userdata", "Godot", "app_userdata", "WoldVirtualP2P3D");
#else
            _rutaDatosGodot = _sesionSemilla.UserDataActiva;
#endif
            _huellaReplicaPublicada = "";
        }

        public void MostrarPantallaBienvenida()
        {
            DetenerChatSesion();

            _godotHostMain?.StopGodot();
            try { FinalizarSesionSemillaYReplicas(); } catch { }
            ContenedorGodotMain.Children.Clear();
            _godotHostMain = null;

            _p2pServicio?.Dispose();
            _p2pServicio = null;
            DetenerTunelWebNodo();
            BannerP2P.Visibility = Visibility.Collapsed;
            TxtUrlP2P.Text = "";
            _urlPublica = "";
            _enlaceCompartible = "";
            _hostSesionUrl = "";
            _llaveHashActual = "";
            TxtSesionLlave.Text = "Llave: ---";
            TxtSesionLlave.ToolTip = null;

            // Limpiar URL del tunel en el WebNodo al cerrar sesión
            App.WebNodo.PublicTunnelUrl = null;
            BtnWebNodo.Content = "🌐 WebNodo";
            BtnWebNodo.ClearValue(System.Windows.Controls.Button.BackgroundProperty);
            BtnWebNodo.ClearValue(System.Windows.Controls.Button.BorderBrushProperty);
            BtnWebNodo.ToolTip = "Abre el portal de descarga del visor (WebNodo) para compartirlo con tus amigos";

            PanelBienvenida.Visibility = Visibility.Visible;
            PanelMundo3D.Visibility = Visibility.Collapsed;
            BarraInferiorLogin.Visibility = Visibility.Collapsed;

            // En el sistema oficial con Lucía 3D, el botón principal siempre está visible
            // para entrar al metaverso o registrarse con la anfitriona.
            BtnCrearCuenta.Visibility = Visibility.Visible;

            ActualizarEstadoCuentaUI();

            string nombreGuardado = PerfilUsuario.TieneIdentidad ? PerfilUsuario.NombreGuardado() : "";
            if (!string.IsNullOrEmpty(nombreGuardado)) TxtLoginUser.Text = nombreGuardado;

            // Antes de registrarse o entrar: ¿hay alguien en la red P2P?
            _ = ActualizarEstadoRedAsync();
        }

        public void ActivarModoLogin(string username = "")
        {
            _godotHostMain?.StopGodot();
            try { FinalizarSesionSemillaYReplicas(); } catch { }
            ContenedorGodotMain.Children.Clear();
            _godotHostMain = null;

            PanelBienvenida.Visibility = Visibility.Collapsed;
            PanelMundo3D.Visibility = Visibility.Collapsed;
            BarraInferiorLogin.Visibility = Visibility.Visible;

            if (!string.IsNullOrEmpty(username))
            {
                TxtLoginUser.Text = username;
                TxtLoginPass.Clear();
                TxtLoginPass.Focus();
            }
            else
            {
                TxtLoginUser.Focus();
            }
        }

        private void OnCrearCuentaClicked(object sender, RoutedEventArgs e)
        {
            EntrarAlMetaverso();
        }

        // --- Actualizacion Oficial: Lucia 3D y Servidor Blockchain

        /// <summary>
        /// Comparte una sola inicialización entre el arranque y la entrada al
        /// mundo; si la anterior falló, el siguiente intento vuelve a probar.
        /// </summary>
        private Task<bool> IniciarBlockchainUnaVezAsync()
        {
            lock (_candadoBlockchain)
            {
                if (_tareaBlockchain is { IsCompleted: false }) return _tareaBlockchain;
                if (_tareaBlockchain is { Status: TaskStatus.RanToCompletion } t && t.Result
                    && _servidorBlockchain.EstaEnLinea) return t;
                _tareaBlockchain = IniciarServidorBlockchainAsync();
                return _tareaBlockchain;
            }
        }

        private async Task<bool> IniciarServidorBlockchainAsync()
        {
            try
            {
                TxtEstadoServidorBlockchain.Text = "⚡ Servidor Blockchain Oficial: Comprobando puerto 8545...";
                IndicadorServidorLed.Fill = new SolidColorBrush(Color.FromRgb(245, 158, 11));

                bool ok = await _servidorBlockchain.IniciarAsync();
                // Segunda opinión antes de pintar: si el puerto responde, está en línea
                // aunque la ruta del script no se haya podido resolver.
                if (!ok)
                    ok = await _servidorBlockchain.ConsultarSaludAsync();
                if (ok)
                {
                    // El contador de la barra superior es el de las estaciones DAO
                    // (cuenta.json). Este aviso solo describe el servicio oficial.
                    TxtEstadoServidorBlockchain.Text = "⚡ Servidor Blockchain Oficial: Puerto 8545 ACTIVO";
                    IndicadorServidorLed.Fill = new SolidColorBrush(Color.FromRgb(16, 185, 129));
                }
                else
                {
                    string err = _servidorBlockchain.UltimoError ?? "Desconectado";
                    TxtEstadoServidorBlockchain.Text = $"⚠️ Servidor Blockchain Oficial: {err}";
                    IndicadorServidorLed.Fill = new SolidColorBrush(Color.FromRgb(239, 68, 68));
                }
                return ok;
            }
            catch (Exception ex)
            {
                Log($"[Blockchain] Error en IniciarServidorBlockchainAsync: {ex.Message}");
                return false;
            }
        }

        private int ContarBloquesDaoLocales()
        {
            foreach (string ruta in RutasCuentaDaoCandidatas())
            {
                try
                {
                    if (!File.Exists(ruta)) continue;
                    using var flujo = new FileStream(
                        ruta, FileMode.Open, FileAccess.Read,
                        FileShare.ReadWrite | FileShare.Delete);
                    using var documento = JsonDocument.Parse(flujo);
                    if (documento.RootElement.TryGetProperty("bloques_dao", out var bloques)
                        && bloques.ValueKind == JsonValueKind.Array)
                    {
                        return bloques.GetArrayLength();
                    }
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
                catch (JsonException) { }
            }
            return 0;
        }

        private IEnumerable<string> RutasCuentaDaoCandidatas()
        {
            var rutas = new List<string>();
            void Agregar(string? ruta)
            {
                if (string.IsNullOrWhiteSpace(ruta)) return;
                string completa = Path.GetFullPath(ruta);
                if (!rutas.Contains(completa, StringComparer.OrdinalIgnoreCase))
                    rutas.Add(completa);
            }

            if (!string.IsNullOrWhiteSpace(_rutaDatosGodot))
                Agregar(Path.Combine(_rutaDatosGodot, "cuenta.json"));
            Agregar(PerfilUsuario.CuentaJsonPath);
            Agregar(Path.Combine(_sesionSemilla.UserDataActiva, "cuenta.json"));
            Agregar(Path.Combine(PerfilUsuario.BaseDir, "cuenta.json"));
            return rutas;
        }

        /// <summary>
        /// Refleja en la barra superior el registro DAO: 0 bloques antes del
        /// onboarding y 4 cuando se sellan las cuatro estaciones. El servidor
        /// 8545 sigue siendo el servicio oficial de cuentas y su cadena no se
        /// muestra aquí para no mezclar ambos contadores.
        /// </summary>
        private void ActualizarContadorBloquesDao()
        {
            int bloques = ContarBloquesDaoLocales();
            if (bloques == _bloquesDaoMostrados) return;
            _bloquesDaoMostrados = bloques;
            TxtEstadoBlockchainTop.Text = $"⛓ Blockchain local: {bloques} bloques";
            BordeEstadoBlockchainTop.Background = new SolidColorBrush(
                bloques > 0 ? Color.FromRgb(6, 78, 59) : Color.FromRgb(30, 58, 138));
        }

        private async Task IniciarServidorLuciaAsync()
        {
            try
            {
                bool ok = await _servidorLucia.IniciarAsync();
                TxtEstadoLuciaTop.Text = ok ? "LucIA: conectada" :
                    (_servidorLucia.UltimoError?.Contains("Ollama", StringComparison.OrdinalIgnoreCase) == true
                        ? "LucIA: revisar Ollama/modelo" : "LucIA: error de arranque");
                TxtEstadoLuciaTop.ToolTip = ok
                    ? "Cerebro de LucIA escuchando en 127.0.0.1:8765"
                    : (_servidorLucia.UltimoError ?? "No se pudo arrancar LucIA");
                BordeEstadoLuciaTop.Background = new SolidColorBrush(
                    ok ? Color.FromRgb(59, 7, 100) : Color.FromRgb(127, 29, 29));
                if (!ok)
                    Log($"[LucIA] El cerebro no arrancó: {_servidorLucia.UltimoError ?? "desconocido"}");
            }
            catch (Exception ex)
            {
                Log($"[LucIA] Error al iniciar el cerebro: {ex.Message}");
            }
        }

        private void ActualizarEstadoCuentaUI()
        {
            bool tieneCuentaOficial = PerfilUsuario.TieneCuentaOficial;
            if (tieneCuentaOficial)
            {
                var cuenta = PerfilUsuario.ObtenerCuentaOficial();
                string usuario = !string.IsNullOrWhiteSpace(cuenta.Nick) ? cuenta.Nick : "Oficial";
                string hash = cuenta.CuentaHash ?? "";
                string hashCorto = hash.Length > 12 ? hash.Substring(0, 12) + "…" : hash;

                TxtEstadoCuentaOficial.Text = $"✓ Cuenta Oficial Activa: {usuario}";
                TxtEstadoCuentaOficial.Foreground = new SolidColorBrush(Color.FromRgb(52, 211, 153));
                TxtDetalleCuentaOficial.Text = $"Bloque: {hashCorto} | Registro inmutable en blockchain local/P2P.";

                BtnCrearCuenta.ToolTip = $"Entrar al metaverso con la cuenta oficial '{usuario}'";
                BtnCrearCuenta.Content = "✦ Entrar al Metaverso con Lucía 3D ✦";
            }
            else if (PerfilUsuario.TieneIdentidad)
            {
                string usuario = PerfilUsuario.NombreGuardado();
                TxtEstadoCuentaOficial.Text = $"✓ Perfil Local: {usuario}";
                TxtEstadoCuentaOficial.Foreground = new SolidColorBrush(Color.FromRgb(96, 165, 250));
                TxtDetalleCuentaOficial.Text = "Puedes entrar directamente o sincronizar tu cuenta con Lucía 3D en la blockchain.";
                BtnCrearCuenta.Content = "✦ Entrar al Metaverso con Lucía 3D ✦";
            }
            else
            {
                TxtEstadoCuentaOficial.Text = "✦ Sin Cuenta Registrada en este PC";
                TxtEstadoCuentaOficial.Foreground = new SolidColorBrush(Color.FromRgb(147, 197, 253));
                TxtDetalleCuentaOficial.Text = "Lucía 3D te recibirá en el metaverso para crear tu cuenta en un bloque inmutable (sin contraseñas).";
                BtnCrearCuenta.Content = "✦ Registrarse y Entrar con Lucía 3D ✦";
            }
        }

        private async void EntrarAlMetaverso()
        {
            try
            {
                if (!_servidorBlockchain.EstaEnLinea
                    || !(await _servidorBlockchain.ConsultarSaludAsync()))
                {
                    TxtEstadoP2P.Text = "⚡ Encendiendo servidor blockchain oficial...";
                    await IniciarBlockchainUnaVezAsync();
                }

                BarraInferiorLogin.Visibility = Visibility.Collapsed;
                PanelBienvenida.Visibility = Visibility.Collapsed;
                PanelMundo3D.Visibility = Visibility.Visible;

                string usuario = "Visitante";
                if (PerfilUsuario.TieneCuentaOficial)
                {
                    var cta = PerfilUsuario.ObtenerCuentaOficial();
                    if (!string.IsNullOrWhiteSpace(cta.Nick))
                    {
                        usuario = cta.Nick;
                        string hashCorto = cta.CuentaHash.Length > 10 ? cta.CuentaHash.Substring(0, 10) : cta.CuentaHash;
                        TxtSesionUsuario.Text = $"Cuenta: {usuario} ({hashCorto})";
                    }
                }
                else if (PerfilUsuario.TieneIdentidad)
                {
                    usuario = PerfilUsuario.NombreGuardado();
                    TxtSesionUsuario.Text = $"Usuario: {usuario}";
                }
                else
                {
                    TxtSesionUsuario.Text = "Anfitriona: Lucía 3D (Recepción)";
                }

                AjustarBarraResponsive();

                IniciarGodotMain();
                _ = EstablecerTunelEfimeroAsync();
                string uuid = ObtenerUuidDelPerfil(usuario);
                _origenReplicaMundo = !string.IsNullOrWhiteSpace(uuid) ? uuid : usuario;
                IniciarP2P(usuario);
                IniciarChatSesion(usuario, uuid);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error al entrar al Metaverso:\n{ex.Message}",
                    "Error al Iniciar Metaverso", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private void AbrirOficinaLucia()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                if (!Directory.Exists(ruta)) Directory.CreateDirectory(ruta);
                File.WriteAllText(Path.Combine(ruta, "abrir_recepcion.flag"), "1");
                Log("[Lucía 3D] Flag abrir_recepcion.flag activado para recepción de Lucía 3D.");
            }
            catch (Exception ex)
            {
                Log($"[Lucía 3D] Error al escribir flag de recepción: {ex.Message}");
            }

            _ = EstablecerTunelEfimeroAsync();

            if (_godotHostMain != null)
            {
                ReiniciarMotor3D();
            }
            else
            {
                EntrarAlMetaverso();
            }
        }

        private void VolverALuciaRecepcion()
        {
            AbrirOficinaLucia();
        }

    }
}
