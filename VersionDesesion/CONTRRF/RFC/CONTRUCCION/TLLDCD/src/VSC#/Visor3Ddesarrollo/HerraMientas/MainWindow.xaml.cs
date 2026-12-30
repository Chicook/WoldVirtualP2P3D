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
        private P2PTunnelManager? _tunelWebNodo;
        private readonly SemaphoreSlim _semaforoTunelWebNodo = new(1, 1);
        private string _ultimoErrorTunelPublico = "";
        private bool _reiniciandoConexion;
        private bool _cerrandoVentana;
        private static string TunelWebNodoSlot => ConfigRed.IndiceInstancia > 0
            ? $"webnodo-{ConfigRed.IndiceInstancia}"
            : "webnodo";   // slot del PID persistido para el túnel único del portal
        private string _urlAmigoPendiente = "";
        private string _ipsLanFallback = "";
        private string _urlPublica = "";
        private string _enlaceCompartible = "";
        private string _hostSesionUrl = "";
        private List<string> _nodosRedLan = new();
        private Dictionary<string, int> _puertosRedLan = new(StringComparer.OrdinalIgnoreCase);
        private Dictionary<string, int> _puertosApiRedLan = new(StringComparer.OrdinalIgnoreCase);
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
                try { FinalizarSesionSemillaYReplicas(); } catch { }
                _p2pServicio?.Dispose();
                DetenerTunelWebNodo();
                _timerValidacionTunel?.Stop();
                _ctsIpcDao?.Cancel();
                _timerLucia?.Stop();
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
            BtnChat.Click += (s, e) => AlternarPanelChat();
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

            // Copiar diagnóstico al portapapeles
            BtnDiagnostico.Click += OnDiagnosticoClicked;

            // Determinar ruta de datos de Godot (user://) PRIMERO para que esté lista
#if GODOT_SOURCE_PREVIEW
            string? instPreview = Environment.GetEnvironmentVariable("WVP_INSTANCE_ID")?.Trim();
            string previewRoot = string.IsNullOrEmpty(instPreview)
                ? "preview_userdata"
                : "preview_userdata_" + instPreview;
            _rutaDatosGodot = Path.Combine(
                AppContext.BaseDirectory, previewRoot, "Godot", "app_userdata", "WoldVirtualP2P3D");
            Directory.CreateDirectory(_rutaDatosGodot);
#else
            _rutaDatosGodot = PerfilUsuario.GodotUserDataDir;
            Directory.CreateDirectory(_rutaDatosGodot);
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
            if (Environment.GetEnvironmentVariable("WVP_DISABLE_LUCIA") != "1")
            {
                _timerLucia = new System.Windows.Threading.DispatcherTimer
                {
                    Interval = TimeSpan.FromSeconds(6)
                };
                _timerLucia.Tick += async (s, e) =>
                {
                    if (_iniciandoLucia || _servidorLucia.EstaListo()) return;
                    _iniciandoLucia = true;
                    try { await IniciarServidorLuciaAsync(); }
                    finally { _iniciandoLucia = false; }
                };
                _timerLucia.Start();
            }

            // v2.9.8: el buzón IPC de la DAO necesita un lector desde el arranque.
            // Si no se inicia, ServicioConexionModular.gd escribe su .req y espera
            // 15 s sin respuesta: la DAO muestra "el servidor modular DAO no
            // respondió a tiempo" al pulsar Conectar.
            App.WebNodo.ProcesadorDao = ProcesarLlamadaDao;
            IniciarBucleIpcDao();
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

            // La nueva experiencia empieza siempre en la oficina de LucIA:
            // recepción, registro, conexión de túnel y avatares viven allí.
            _ = Dispatcher.BeginInvoke(new Action(AbrirOficinaLucia));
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

        private async Task IniciarServidorBlockchainAsync()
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
                    // Subrutina de persistencia: la blockchain local debe quedar
                    // encendida. Si el script se cae por un error propio, el
                    // supervisor lo vuelve a levantar; ademas el proceso se
                    // lanzo desacoplado del visor y sobrevive a su cierre.
                    _servidorBlockchain.IniciarSupervisor();
                    TxtEstadoServidorBlockchain.Text = $"⚡ Servidor Blockchain Oficial: Puerto 8545 ACTIVO ({_servidorBlockchain.TotalBloques} bloques)";
                    IndicadorServidorLed.Fill = new SolidColorBrush(Color.FromRgb(16, 185, 129));
                    TxtEstadoBlockchainTop.Text = $"⚡ Blockchain: 8545 ({_servidorBlockchain.TotalBloques} blk)";
                    BordeEstadoBlockchainTop.Background = new SolidColorBrush(Color.FromRgb(6, 78, 59));
                }
                else
                {
                    string err = _servidorBlockchain.UltimoError ?? "Desconectado";
                    TxtEstadoServidorBlockchain.Text = $"⚠️ Servidor Blockchain Oficial: {err}";
                    IndicadorServidorLed.Fill = new SolidColorBrush(Color.FromRgb(239, 68, 68));
                    TxtEstadoBlockchainTop.Text = "⚠️ Blockchain: Offline";
                    BordeEstadoBlockchainTop.Background = new SolidColorBrush(Color.FromRgb(127, 29, 29));
                }
                return ok;
            }
            catch (Exception ex)
            {
                Log($"[Blockchain] Error en IniciarServidorBlockchainAsync: {ex.Message}");
                return false;
            }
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
                if (!_servidorBlockchain.EstaEnLinea)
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
                IniciarP2P(usuario);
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

        private static string ResumirErrorTunel(string detalle)
        {
            if (!App.WebNodo.IsRunning)
                await Task.Run(() => App.WebNodo.Start(), token);
            if (!App.WebNodo.IsRunning)
                await IniciarWebNodoExternoAsync();
            if (!App.WebNodo.IsRunning)
                return (false, 0, App.WebNodo.StartError ?? "WebNodo no pudo iniciar.");

            int puerto = App.WebNodo.ActivePort;
            string urlLocal = $"http://127.0.0.1:{puerto}/api/p2p-status";
            for (int i = 0; i < 4; i++)
            {
                if (token.IsCancellationRequested) return (false, puerto, "Cancelado.");
                if (await RespondePortalHttpAsync(urlLocal, token))
                    return (true, puerto, "");
                await Task.Delay(250, token);
            }
            return (false, puerto, $"WebNodo no responde en 127.0.0.1:{puerto}.");
        }

        internal static async Task<bool> RespondePortalHttpAsync(string url, CancellationToken token)
        {
            try
            {
                using var cts = CancellationTokenSource.CreateLinkedTokenSource(token);
                cts.CancelAfter(2200);
                using var resp = await HttpSondaTunel.GetAsync(url, cts.Token).ConfigureAwait(false);
                if (!resp.IsSuccessStatusCode) return false;
                string body = await resp.Content.ReadAsStringAsync(cts.Token).ConfigureAwait(false);
                return body.Contains("\"online\"", StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return false;
            }
        }

        private async Task<bool> ValidarTunelRecienCreadoAsync(
            string pubUrl, int webPort, Process proc, CancellationToken token)
        {
            if (token.IsCancellationRequested || proc.HasExited) return false;

            string sondaPublica = $"{pubUrl.TrimEnd('/')}/api/p2p-status";
            string sondaLocal = $"http://127.0.0.1:{webPort}/api/p2p-status";
            bool falloHttpExplicito = false;

            // Absorbe la propagación inicial de DNS/edge en *.trycloudflare.com antes de anunciar la URL.
            for (int intento = 0; intento < 6; intento++)
            {
                if (token.IsCancellationRequested || proc.HasExited) return false;
                try
                {
                    using var cts = CancellationTokenSource.CreateLinkedTokenSource(token);
                    cts.CancelAfter(2200);
                    using var resp = await HttpSondaTunel.GetAsync(sondaPublica, cts.Token).ConfigureAwait(false);
                    if (resp.IsSuccessStatusCode)
                    {
                        string body = await resp.Content.ReadAsStringAsync(cts.Token).ConfigureAwait(false);
                        if (body.Contains("\"online\"", StringComparison.OrdinalIgnoreCase))
                            return true;
                    }
                    if ((int)resp.StatusCode is 404 or 502)
                        falloHttpExplicito = true;
                }
                catch (OperationCanceledException) when (token.IsCancellationRequested)
                {
                    return false;
                }
                catch
                {
                    // DNS aún propagando o resolución hairpin local lenta.
                }

                await Task.Delay(750, token).ConfigureAwait(false);
            }

            if (token.IsCancellationRequested || proc.HasExited || falloHttpExplicito)
                return false;

            // Si el proceso sigue vivo y el origen local responde, un resolver DNS local lento
            // no debe inutilizar el túnel que sí es enroutable desde el exterior.
            return await RespondePortalHttpAsync(sondaLocal, token).ConfigureAwait(false);
        }

        private bool ActivarTunelVerificado(
            Process proc, string pubUrl, string textoEstado, string prefijoTooltip, CancellationToken token)
        {
            if (token.IsCancellationRequested || proc.HasExited)
            {
                MatarProcesoSilencioso(proc);
                return false;
            }

            _tunnelProcess = proc;
            TunnelProcessRegistry.Persistir(TunelWebNodoSlot, proc.Id);
            Dispatcher.Invoke(() =>
            {
                TxtEstadoP2P.Text = textoEstado;
                App.WebNodo.PublicTunnelUrl = pubUrl;
                GuardarP2PSessionConfig();
                MostrarEnlacePublico(pubUrl);
                BtnWebNodo.Content = "🌐 WebNodo (Online)";
                BtnWebNodo.ToolTip = $"{prefijoTooltip}:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                    System.Windows.Media.Color.FromRgb(6, 78, 59));
                BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                    System.Windows.Media.Color.FromRgb(34, 197, 94));
                try { Clipboard.SetText(pubUrl); } catch { }
            });
            EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {pubUrl}");
            VigilarCaidaTunelWebNodo(proc, token);
            return true;
        }

        private void VigilarCaidaTunelWebNodo(Process proc, CancellationToken token)
        {
            _ = Task.Run(async () =>
            {
                try
                {
                    await proc.WaitForExitAsync(token).ConfigureAwait(false);
                    if (token.IsCancellationRequested || !ReferenceEquals(_tunnelProcess, proc))
                        return;

                    _tunnelProcess = null;
                    App.WebNodo.PublicTunnelUrl = null;
                    Dispatcher.Invoke(() =>
                        TxtEstadoP2P.Text = "🔄 Túnel público interrumpido; reconectando…");
                    await Task.Delay(3000, token).ConfigureAwait(false);
                    if (!token.IsCancellationRequested)
                        await EstablecerTunelEfimeroAsync().ConfigureAwait(false);
                }
                catch (OperationCanceledException) { }
                catch { }
            });
        }

        private static void MatarProcesoSilencioso(Process? proc)
        {
            try
            {
                if (proc != null && !proc.HasExited)
                    proc.Kill(entireProcessTree: true);
            }
            catch { }
            try { proc?.Dispose(); } catch { }
        }

        /// <summary>
        /// El Quick Tunnel puede morir después de publicar una URL. Detecta esa
        /// caída, limpia el enlace viejo y vuelve a publicar WebNodo automáticamente.
        /// </summary>
        private void OnTunelWebNodoCaido(string host)
        {
            Dispatcher.BeginInvoke(new Action(() =>
            {
                if (_cerrandoVentana) return;
                App.WebNodo.PublicTunnelUrl = null;
                _urlPublica = "";
                _enlaceCompartible = "";
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente)) _hostSesionUrl = "";
                BtnWebNodo.Content = "🌐 WebNodo";
                BtnWebNodo.ToolTip = $"El túnel ({host}) se desconectó; reintentando…";
                BtnWebNodo.ClearValue(System.Windows.Controls.Button.BackgroundProperty);
                BtnWebNodo.ClearValue(System.Windows.Controls.Button.BorderBrushProperty);
                TxtEstadoP2P.Text = $"🔄 Túnel ({host}) caído · reintentando…";
                VisorLog.Warn($"[Tunel] Túnel ({host}) caído; P2PTunnelManager reintentará con backoff.");
            }));
        }

        private async Task ReiniciarConexionAsync()
        {
            if (_reiniciandoConexion) return;

            _reiniciandoConexion = true;
            BtnSecciones_ReiniciarConexion.IsEnabled = false;
            BtnSecciones_ReiniciarConexion.Content = "⟳ Reiniciando…";
            TxtEstadoP2P.Text = "🔄 Reiniciando conexión pública…";
            VisorLog.Info("[Tunel/Cloudflare] Reinicio solicitado desde el menú Secciones.");

            try
            {
                DetenerTunelWebNodo();
                App.WebNodo.PublicTunnelUrl = null;
                _urlPublica = "";
                _enlaceCompartible = "";
                _ultimoErrorTunelPublico = "";
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    _hostSesionUrl = "";

                await EstablecerTunelEfimeroAsync();

                if (!string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl) &&
                    !string.IsNullOrWhiteSpace(_enlaceCompartible))
                {
                    bool copiado = CopiarAlPortapapeles(_enlaceCompartible);
                    TxtEstadoP2P.Text = copiado
                        ? "🌍 Conexión renovada · invitación copiada"
                        : "🌍 Conexión renovada";
                    BtnSecciones_ReiniciarConexion.ToolTip = copiado
                        ? "Conexión renovada. El nuevo enlace de invitación está en el portapapeles."
                        : "Conexión renovada. No se pudo copiar la invitación al portapapeles.";
                    VisorLog.Info("[Tunel/Cloudflare] Conexión reiniciada correctamente.");
                }
                else if (!string.IsNullOrWhiteSpace(_ultimoErrorTunelPublico))
                {
                    TxtEstadoP2P.Text = $"🔴 No se pudo reiniciar: {_ultimoErrorTunelPublico}";
                    BtnSecciones_ReiniciarConexion.ToolTip = $"No se pudo renovar la conexión: {_ultimoErrorTunelPublico}";
                    VisorLog.Warn($"[Tunel/Cloudflare] El reinicio no generó invitación: {_ultimoErrorTunelPublico}");
                }
                else
                {
                    TxtEstadoP2P.Text = "🔴 No se obtuvo una URL pública; revisa cloudflared y WebNodo.";
                    BtnSecciones_ReiniciarConexion.ToolTip = _ultimoErrorTunelPublico;
                    VisorLog.Warn("[Tunel/Cloudflare] Reinicio completado sin URL pública ni detalle del proveedor.");
                }
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                TxtEstadoP2P.Text = $"🔴 Error al reiniciar conexión: {ex.Message}";
                VisorLog.Error("[Tunel/Cloudflare] Error al reiniciar conexión.", ex);
            }
            finally
            {
                BtnSecciones_ReiniciarConexion.IsEnabled = true;
                BtnSecciones_ReiniciarConexion.Content = "⟳ Reiniciar conexión";
                _reiniciandoConexion = false;
            }
        }

        /// <summary>
        /// Comprueba el transporte del mundo anfitrión existente para la recepción.
        /// No inicia otro túnel, otra Lucía ni otra DAO.
        /// </summary>
        private async Task ValidarSesionInternaAsync()
        {
            try
            {
                var limite = DateTime.UtcNow + TimeSpan.FromSeconds(20);
                bool mundoDisponible = false;
                while (DateTime.UtcNow < limite)
                {
                    if (_cerrandoVentana) break;
                    if (ComprobarPuertoLocalActivo(ConfigRed.PuertoMotorInstancia))
                    {
                        mundoDisponible = true;
                        break;
                    }
                    await Task.Delay(250);
                }

                if (!mundoDisponible)
                {
                    EscribirResultadoValidacion(false,
                        "Lucía y la DAO siguen abiertas, pero el mundo P2P anfitrión aún no escucha en 8911.");
                    Dispatcher.Invoke(() => TxtEstadoP2P.Text = "DAO lista; mundo P2P aún iniciando");
                    return;
                }

                string url = !string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl)
                    ? App.WebNodo.PublicTunnelUrl
                    : (_urlPublica ?? "");
                _urlPublica = url;
                EscribirResultadoValidacion(true, "Sesión interna de la DAO anfitriona disponible.");
                Dispatcher.Invoke(() => TxtEstadoP2P.Text = "Lucía y DAO únicas listas; mundo P2P activo");
            }
            catch (Exception ex)
            {
                EscribirResultadoValidacion(false, $"No se pudo validar la sesión interna: {ex.Message}");
                Dispatcher.Invoke(() => TxtEstadoP2P.Text = "No se pudo validar el mundo P2P");
            }
            finally
            {
                _validacionTunelEnCurso = false;
            }
        }

        /// <summary>
        /// ES: Escribe el resultado de la validación en validacion_resultado.json para que Godot lo lea.
        /// EN: Writes the validation result to validacion_resultado.json for Godot to read.
        /// </summary>
        private void EscribirResultadoValidacion(bool exito, string mensaje)
        {
            try
            {
                if (string.IsNullOrEmpty(_rutaDatosGodot))
                    return;

                string urlFinal = exito ? (App.WebNodo.PublicTunnelUrl ?? "") : "";
                string modoGlobal = !string.IsNullOrWhiteSpace(urlFinal) ? "online" : "local";
                bool esDegradado = exito && string.IsNullOrWhiteSpace(urlFinal);

                var rutaResultado = Path.Combine(_rutaDatosGodot, "validacion_resultado.json");
                string urlFinal = !string.IsNullOrWhiteSpace(_urlPublica)
                    ? _urlPublica
                    : (App.WebNodo.PublicTunnelUrl ?? (_p2pServicio != null ? _p2pServicio.UrlPublicaPropia : null) ?? "");
                string enlaceFinal = !string.IsNullOrWhiteSpace(_enlaceCompartible)
                    ? _enlaceCompartible
                    : (!string.IsNullOrWhiteSpace(urlFinal) ? EnlaceInvitacion(urlFinal) : "");

                var datos = new
                {
                    exito = exito,
                    mensaje = mensaje,
                    url = urlFinal,
                    // El enlace no se muestra ni se copia; peerUrl y token viajan
                    // al proceso Godot local por este IPC para su recepción.
                    enlace = "",
                    tunnel_only = tunnelOnly,
                    transporte = new
                    {
                        webNodoOnline = !string.IsNullOrWhiteSpace(urlFinal),
                        invitacionInterna = true,
                        peerUrl = !string.IsNullOrWhiteSpace(_hostSesionUrl) ? _hostSesionUrl : urlFinal,
                        invitacion = TokenSesionP2P,
                        p2pTunnelOnline = _p2pServicio?.TunnelActivo ?? false,
                        mundoWebSocketLocal = ComprobarPuertoLocalActivo(ConfigRed.PuertoMotorInstancia)
                    },
                    modo = modoGlobal,
                    degradado = esDegradado,
                    timestamp = DateTime.UtcNow.ToString("o")
                };

                var json = System.Text.Json.JsonSerializer.Serialize(datos, new System.Text.Json.JsonSerializerOptions
                {
                    WriteIndented = true
                });

                File.WriteAllText(rutaResultado, json);

                // Compatibilidad v2.9.3: escribir también user://tunel_lucia_url.json
                // para que LuciaRecepcion.gd reciba la URL del túnel en vivo
                var rutaTunelLucia = Path.Combine(_rutaDatosGodot, "tunel_lucia_url.json");
                string pubUrl = urlFinal;
                var datosTunel = new
                {
                    exito = exito,
                    url = pubUrl,
                    mensaje = mensaje,
                    timestamp = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                };
                var jsonTunel = System.Text.Json.JsonSerializer.Serialize(datosTunel, new System.Text.Json.JsonSerializerOptions
                {
                    WriteIndented = true
                });
                string tempTunel = rutaTunelLucia + ".tmp";
                File.WriteAllText(tempTunel, jsonTunel);
                try
                {
                    File.Move(tempTunel, rutaTunelLucia, overwrite: true);
                }
                catch
                {
                    File.Copy(tempTunel, rutaTunelLucia, overwrite: true);
                    try { File.Delete(tempTunel); } catch { }
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[EscribirResultado] Error: {ex.Message}");
            }
        }

        public static bool TryParseConnectionTarget(string input, out string host, out int port)
            => ConfigRed.ProbarDestino(input, out host, out port);

        private static bool ComprobarPuertoLocalActivo(int puerto)
        {
            try
            {
                using var cliente = new System.Net.Sockets.TcpClient();
                var conexion = cliente.ConnectAsync("127.0.0.1", puerto);
                return conexion.Wait(TimeSpan.FromMilliseconds(350)) && cliente.Connected;
            }
            catch
            {
                return false;
            }
        }
    }
}
