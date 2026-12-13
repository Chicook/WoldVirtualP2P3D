using System;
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
using System.Text.RegularExpressions;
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
        private readonly SemaphoreSlim _semaforoTunelWebNodo = new(1, 1);
        private string _ultimoErrorTunelPublico = "";
        private bool _reiniciandoConexion;
        private bool _cerrandoVentana;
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

        // ── Validación de conexión con túneles SSH (LucIA como host) ─────
        private System.Windows.Threading.DispatcherTimer? _timerValidacionTunel;
        private bool _validacionTunelEnCurso = false;
        private string _rutaDatosGodot = "";  // Ruta al directorio user:// de Godot
        private string _rutaProyectoIsla3D = ""; // Proyecto elegido por el creador

        // ── Servidor Oficial Blockchain & Cuentas (STM_BKCH puerto 8545) ─
        private readonly ServidorBlockchainOficial _servidorBlockchain = new();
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
                _cerrandoVentana = true;
                DetenerChatSesion();
                _servidorBlockchain.Detener();
                _servidorLucia.Detener();
                try { _constructorHost?.StopGodot(); } catch { }
                _godotHostMain?.StopGodot();
                _p2pServicio?.Dispose();
                DetenerTunelWebNodo();
                _timerValidacionTunel?.Stop();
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

            // Determinar ruta de datos de Godot (user://) PRIMERO para que esté lista
#if GODOT_SOURCE_PREVIEW
            _rutaDatosGodot = Path.Combine(
                AppContext.BaseDirectory, "preview_userdata", "Godot", "app_userdata", "WoldVirtualP2P3D");
            Directory.CreateDirectory(_rutaDatosGodot);
#else
            _rutaDatosGodot = Directory.Exists(PerfilUsuario.GodotUserDataDir)
                ? PerfilUsuario.GodotUserDataDir
                : Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D"
                );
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
                Interval = TimeSpan.FromSeconds(1)  // Poll cada segundo
            };
            _timerValidacionTunel.Tick += (s, e) => PollSolicitudValidacionTunel();
            _timerValidacionTunel.Start();

            // Vigilar el cerebro de LucIA: si se cae (o lo cierra el .bat),
            // el visor lo vuelve a levantar solo.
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

            // Determinar ruta de datos de Godot (user://)
            _rutaDatosGodot = Directory.Exists(PerfilUsuario.GodotUserDataDir)
                ? PerfilUsuario.GodotUserDataDir
                : Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D"
                );

            // v2.9.8: el buzón IPC de la DAO necesita un lector desde el arranque.
            // Si no se inicia, ServicioConexionModular.gd escribe su .req y espera
            // 15 s sin respuesta: la DAO muestra "el servidor modular DAO no
            // respondió a tiempo" al pulsar Conectar.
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
            _ = IniciarServidorBlockchainAsync();
            _ = IniciarServidorLuciaAsync();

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
                if (ok)
                {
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
            }
            catch (Exception ex)
            {
                Log($"[Blockchain] Error en IniciarServidorBlockchainAsync: {ex.Message}");
            }
        }

        private async Task IniciarServidorLuciaAsync()
        {
            try
            {
                bool ok = await _servidorLucia.IniciarAsync();
                TxtEstadoLuciaTop.Text = ok ? "🧠 LucIA: 8765" : "🔴 LucIA: parada";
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
                    await IniciarServidorBlockchainAsync();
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
            if (string.IsNullOrWhiteSpace(detalle)) return "Cloudflare no publicó una URL.";

            var dns = Regex.Match(detalle,
                @"lookup\s+([^:\s]+):\s*no such host|no such host.*?lookup\s+([^:\s]+)",
                RegexOptions.IgnoreCase);
            if (dns.Success)
            {
                string host = !string.IsNullOrWhiteSpace(dns.Groups[1].Value)
                    ? dns.Groups[1].Value : dns.Groups[2].Value;
                return $"DNS no resuelve {host}; revisa Internet/DNS y vuelve a intentarlo.";
            }

            if (detalle.Contains("cloudflared.exe", StringComparison.OrdinalIgnoreCase) &&
                detalle.Contains("no se pudo localizar", StringComparison.OrdinalIgnoreCase))
                return "No se encuentra cloudflared.exe en la vista previa.";

            // La salida de cloudflared incluye avisos legales de varias líneas.
            // El detalle completo queda en el log; la interfaz solo enseña el error.
            string[] lineas = detalle.Split(new[] { " | ", Environment.NewLine, "\n" }, StringSplitOptions.RemoveEmptyEntries);
            string relevante = lineas.LastOrDefault(l =>
                l.Contains("error", StringComparison.OrdinalIgnoreCase) ||
                l.Contains("failed", StringComparison.OrdinalIgnoreCase) ||
                l.Contains("no se pudo", StringComparison.OrdinalIgnoreCase)) ?? detalle;
            return relevante.Length > 180 ? relevante[..177] + "…" : relevante.Trim();
        }

        /// <summary>
        /// El Quick Tunnel puede morir después de publicar una URL. Detecta esa
        /// caída, limpia el enlace viejo y vuelve a publicar WebNodo automáticamente.
        /// </summary>
        private void VigilarCaidaTunel(Process proceso)
        {
            proceso.EnableRaisingEvents = true;
            proceso.Exited += (_, _) =>
            {
                try
                {
                    Dispatcher.BeginInvoke(new Action(async () =>
                    {
                        if (!ReferenceEquals(_tunnelProcess, proceso)) return;

                        _tunnelProcess = null;
                        TunnelProcessRegistry.Olvidar(TunelWebNodoSlot);
                        App.WebNodo.PublicTunnelUrl = null;
                        _urlPublica = "";
                        _enlaceCompartible = "";
                        if (string.IsNullOrWhiteSpace(_urlAmigoPendiente)) _hostSesionUrl = "";
                        BtnWebNodo.Content = "🌐 WebNodo";
                        BtnWebNodo.ToolTip = "El túnel se desconectó; se está intentando reconectar.";
                        BtnWebNodo.ClearValue(System.Windows.Controls.Button.BackgroundProperty);
                        BtnWebNodo.ClearValue(System.Windows.Controls.Button.BorderBrushProperty);
                        TxtEstadoP2P.Text = "🔴 Túnel caído · reintentando conexión…";
                        VisorLog.Warn("[Tunel/Cloudflare] El proceso del túnel terminó; se invalida la invitación y se reintentará.");

                        if (_cerrandoVentana || _reiniciandoConexion) return;
                        await Task.Delay(TimeSpan.FromSeconds(2));
                        if (!_cerrandoVentana && !_reiniciandoConexion)
                            await EstablecerTunelEfimeroAsync();
                    }));
                }
                catch (Exception ex)
                {
                    VisorLog.Error("[Tunel/Cloudflare] No se pudo procesar la caída del túnel.", ex);
                }
            };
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
                Process? anterior = _tunnelProcess;
                if (anterior is { HasExited: false })
                {
                    try
                    {
                        anterior.Kill(entireProcessTree: true);
                        await anterior.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(3));
                    }
                    catch { }
                }

                DetenerTunelWebNodo();
                App.WebNodo.PublicTunnelUrl = null;
                _urlPublica = "";
                _enlaceCompartible = "";
                _ultimoErrorTunelPublico = "";
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    _hostSesionUrl = "";

                // El indicador «Reconectando túnel…» pertenece al túnel P2P
                // (puerto 7890), mientras que el enlace WebNodo es otro proceso.
                // Reiniciar ambos evita que el botón solo renueve media conexión.
                if (_p2pServicio != null)
                {
                    TxtEstadoP2P.Text = "🔄 Reiniciando túnel P2P y WebNodo…";
                    await _p2pServicio.ReiniciarTunelAsync();
                }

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
                    if (ComprobarPuertoLocalActivo(8911))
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
        private void EscribirResultadoValidacion(bool exito, string mensaje, bool tunnelOnly = false)
        {
            try
            {
                if (string.IsNullOrEmpty(_rutaDatosGodot))
                    return;

                string urlFinal = exito ? (App.WebNodo.PublicTunnelUrl ?? "") : "";
                string modoGlobal = !string.IsNullOrWhiteSpace(urlFinal) ? "online" : "local";
                bool esDegradado = exito && string.IsNullOrWhiteSpace(urlFinal);

                var rutaResultado = Path.Combine(_rutaDatosGodot, "validacion_resultado.json");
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
                        mundoWebSocketLocal = ComprobarPuertoLocalActivo(8911)
                    },
                    modo = modoGlobal,
                    degradado = esDegradado,
                    timestamp = DateTime.UtcNow.ToString("o")
                };

                var json = System.Text.Json.JsonSerializer.Serialize(datos, new System.Text.Json.JsonSerializerOptions
                {
                    WriteIndented = true
                });

                string temporalResultado = rutaResultado + ".tmp";
                File.WriteAllText(temporalResultado, json);
                try { File.Move(temporalResultado, rutaResultado, overwrite: true); }
                catch
                {
                    File.Copy(temporalResultado, rutaResultado, overwrite: true);
                    try { File.Delete(temporalResultado); } catch { }
                }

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
