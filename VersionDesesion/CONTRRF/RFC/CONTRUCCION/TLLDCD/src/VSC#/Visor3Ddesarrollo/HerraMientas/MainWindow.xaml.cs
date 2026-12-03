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

        // ── Validación de conexión con túneles SSH (LucIA como host) ─────
        private System.Windows.Threading.DispatcherTimer? _timerValidacionTunel;
        private bool _validacionTunelEnCurso = false;
        private string _rutaDatosGodot = "";  // Ruta al directorio user:// de Godot
        private string _rutaProyectoIsla3D = ""; // Proyecto elegido por el creador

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
                if (_tareaBlockchain is { Status: TaskStatus.RanToCompletion } t && t.Result) return t;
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
                _ = EstablecerTunelEfimeroAsync();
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

        /// <summary>
        /// Abre Godot como ventana de construcción. El plugin inferior guarda la
        /// escena y el visor la coloca en la isla del jugador.
        /// </summary>
        private void AbrirConstructorGodot()
        {
            try
            {
                if (_constructorHost != null)
                {
                    PanelConstructorEditor.Visibility = Visibility.Visible;
                    ContenedorGodotMain.Visibility = Visibility.Collapsed;
                    return;
                }

                string godot = GodotConfig.GetGodotExePath();
                string plantilla = AppExtractor.ConstructorTemplateDir;
                if (!Directory.Exists(plantilla))
                    plantilla = Path.Combine(AppContext.BaseDirectory, "ConstructorGodot");
                string? srcActivo = GodotConfig.SrcActivo();
                if (!Directory.Exists(plantilla) && srcActivo != null)
                    plantilla = Path.Combine(srcActivo, "VSC#", "Visor3Ddesarrollo", "ConstructorGodot");
                if (!File.Exists(godot) || !File.Exists(Path.Combine(plantilla, "project.godot")))
                {
                    MessageBox.Show("No se encontró Godot o el proyecto vacío de construcción.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                string proyecto = RutaIsla3DEscribible();
                if (string.IsNullOrEmpty(proyecto))
                {
                    MessageBox.Show("No se encontró una carpeta escribible para ISLA3D.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }
                Directory.CreateDirectory(proyecto);
                if (!File.Exists(Path.Combine(proyecto, "project.godot")))
                    CopiarPlantillaConstructor(plantilla, proyecto);
                Directory.CreateDirectory(Path.Combine(proyecto, "ISLA3D"));
                _rutaProyectoIsla3D = proyecto;

                ContenedorGodotMain.Visibility = Visibility.Collapsed;
                PanelConstructorEditor.Visibility = Visibility.Visible;
                _constructorHost = new GodotHwndHost(godot, proyecto, "", "", null, editorMode: true);
                _constructorHost.GodotExited += (_, _) => Dispatcher.BeginInvoke(new Action(CerrarConstructorGodot));
                ContenedorEditor.Child = _constructorHost;
            }
            catch (Exception ex)
            {
                MessageBox.Show($"No se pudo abrir el constructor dentro del visor:\n{ex.Message}",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        private string? PedirUbicacionIsla3D()
        {
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            string inicial = !string.IsNullOrEmpty(_rutaProyectoIsla3D)
                ? Path.GetDirectoryName(_rutaProyectoIsla3D)!
                : Path.Combine(docs, "WoldVirtualP2P3D");
            if (!Directory.Exists(inicial))
                inicial = docs;

            var dlg = new Window
            {
                Title = "Guardar carpeta ISLA3D",
                Width = 680,
                Height = 245,
                Owner = this,
                WindowStartupLocation = WindowStartupLocation.CenterOwner,
                ResizeMode = ResizeMode.NoResize,
                Background = new SolidColorBrush(Color.FromRgb(10, 15, 26)),
            };

            var grid = new Grid { Margin = new Thickness(18) };
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            grid.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });

            var texto = new TextBlock
            {
                Text = "Se creará una carpeta llamada ISLA3D.\nElige dónde guardarla y pulsa Guardar.",
                Foreground = new SolidColorBrush(Color.FromRgb(220, 235, 255)),
                FontSize = 13,
                TextWrapping = TextWrapping.Wrap,
                Margin = new Thickness(0, 0, 0, 12),
            };
            Grid.SetRow(texto, 0);
            grid.Children.Add(texto);

            var fila = new Grid { Margin = new Thickness(0, 0, 0, 14) };
            fila.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            fila.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            var ruta = new TextBox
            {
                Text = inicial,
                Height = 32,
                FontSize = 12,
                VerticalContentAlignment = VerticalAlignment.Center,
                Background = new SolidColorBrush(Color.FromRgb(19, 28, 44)),
                Foreground = new SolidColorBrush(Color.FromRgb(220, 235, 255)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(45, 90, 140)),
                Padding = new Thickness(8, 4, 8, 4),
            };
            Grid.SetColumn(ruta, 0);
            fila.Children.Add(ruta);

            var examinar = new Button
            {
                Content = "Examinar…",
                Width = 110,
                Height = 32,
                Margin = new Thickness(8, 0, 0, 0),
                Foreground = new SolidColorBrush(Color.FromRgb(180, 230, 255)),
                Background = new SolidColorBrush(Color.FromRgb(15, 35, 55)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(45, 120, 170)),
            };
            examinar.Click += (_, _) =>
            {
                var dialogo = new OpenFolderDialog
                {
                    Title = "Elige dónde guardar la carpeta ISLA3D",
                    InitialDirectory = Directory.Exists(ruta.Text) ? ruta.Text : inicial,
                };
                if (dialogo.ShowDialog() == true)
                    ruta.Text = dialogo.FolderName;
            };
            Grid.SetColumn(examinar, 1);
            fila.Children.Add(examinar);
            Grid.SetRow(fila, 1);
            grid.Children.Add(fila);

            var aviso = new TextBlock
            {
                Text = "La carpeta se llamará ISLA3D dentro de la ubicación elegida.",
                Foreground = new SolidColorBrush(Color.FromRgb(148, 163, 184)),
                FontSize = 11,
                Margin = new Thickness(0, 0, 0, 12),
            };
            Grid.SetRow(aviso, 2);
            grid.Children.Add(aviso);

            var botones = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                HorizontalAlignment = HorizontalAlignment.Right,
            };
            var guardar = new Button
            {
                Content = "Guardar",
                Width = 110,
                Height = 32,
                Margin = new Thickness(0, 0, 8, 0),
                Foreground = new SolidColorBrush(Color.FromRgb(5, 46, 22)),
                Background = new SolidColorBrush(Color.FromRgb(52, 211, 153)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(16, 185, 129)),
                FontWeight = FontWeights.Bold,
            };
            var cancelar = new Button
            {
                Content = "Cancelar",
                Width = 100,
                Height = 32,
                Foreground = new SolidColorBrush(Color.FromRgb(203, 213, 225)),
                Background = new SolidColorBrush(Color.FromRgb(30, 41, 59)),
                BorderBrush = new SolidColorBrush(Color.FromRgb(71, 85, 105)),
            };
            string? resultado = null;
            guardar.Click += (_, _) =>
            {
                string baseElegida = ruta.Text.Trim();
                if (string.IsNullOrWhiteSpace(baseElegida))
                    return;
                try
                {
                    // Comprobar permiso real antes de cerrar el diálogo.
                    Directory.CreateDirectory(baseElegida);
                    string prueba = Path.Combine(baseElegida, $".wvp_write_{Guid.NewGuid():N}.tmp");
                    File.WriteAllText(prueba, "ok");
                    File.Delete(prueba);
                }
                catch (Exception ex)
                {
                    string alternativa = RutaIsla3DEscribible();
                    if (!string.IsNullOrEmpty(alternativa))
                    {
                        resultado = alternativa;
                        MessageBox.Show(
                            $"Windows no permite escribir en:\n{baseElegida}\n\n" +
                            $"Se guardará ISLA3D en una carpeta permitida:\n{alternativa}",
                            "Construcción", MessageBoxButton.OK, MessageBoxImage.Information);
                        dlg.Close();
                        return;
                    }
                    MessageBox.Show(
                        $"Windows no permite escribir en:\n{baseElegida}\n\n{ex.Message}\n\n" +
                        "Elige otra ubicación, por ejemplo Documentos o una carpeta de E:\\.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }
                resultado = string.Equals(Path.GetFileName(baseElegida), "ISLA3D", StringComparison.OrdinalIgnoreCase)
                    ? baseElegida
                    : Path.Combine(baseElegida, "ISLA3D");
                dlg.Close();
            };
            cancelar.Click += (_, _) => dlg.Close();
            botones.Children.Add(guardar);
            botones.Children.Add(cancelar);
            Grid.SetRow(botones, 3);
            grid.Children.Add(botones);

            dlg.Content = grid;
            dlg.ShowDialog();
            return resultado;
        }

        private static bool PuedeEscribir(string ruta)
        {
            try
            {
                Directory.CreateDirectory(ruta);
                string prueba = Path.Combine(ruta, $".wvp_write_{Guid.NewGuid():N}.tmp");
                File.WriteAllText(prueba, "ok");
                File.Delete(prueba);
                return true;
            }
            catch
            {
                return false;
            }
        }

        private static string RutaIsla3DEscribible()
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            string[] candidatas =
            {
                Path.Combine(AppContext.BaseDirectory, "ISLA3D"),
                Path.Combine(local, "WoldVirtualP2P3D", "ISLA3D"),
                Path.Combine(docs, "WoldVirtualP2P3D", "ISLA3D"),
            };
            foreach (string candidata in candidatas)
            {
                if (PuedeEscribir(candidata))
                    return candidata;
            }
            return "";
        }

        private static void CopiarPlantillaConstructor(string origen, string destino)
        {
            Directory.CreateDirectory(destino);
            foreach (string archivo in Directory.GetFiles(origen))
            {
                string nombre = Path.GetFileName(archivo);
                if (nombre.EndsWith(".tmp", StringComparison.OrdinalIgnoreCase))
                    continue;
                string destinoArchivo = Path.Combine(destino, nombre);
                if (!File.Exists(destinoArchivo))
                    File.Copy(archivo, destinoArchivo);
            }
            foreach (string carpeta in Directory.GetDirectories(origen))
            {
                string nombre = Path.GetFileName(carpeta);
                if (nombre.Equals(".godot", StringComparison.OrdinalIgnoreCase) ||
                    nombre.Equals("ISLA3D", StringComparison.OrdinalIgnoreCase) ||
                    nombre.Equals("importado", StringComparison.OrdinalIgnoreCase))
                    continue;
                CopiarPlantillaConstructor(carpeta, Path.Combine(destino, nombre));
            }
        }

        private async void UsarConstruccionEnIsla()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot)
                    ? _rutaDatosGodot
                    : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                string flag = Path.Combine(ruta, "construccion_lista.flag");
                string solicitud = Path.Combine(ruta, "construccion_guardar.solicitud");

                // El plugin ya no autoguarda (evita parpadeos al editar shaders),
                // así que hay que pedirle la escena siempre. Exigir antes que
                // isla_construida.tscn existiera bloqueaba el primer guardado.
                try { File.Delete(flag); } catch { }
                File.WriteAllText(solicitud, "1");

                bool listo = false;
                for (int i = 0; i < 75; i++)
                {
                    await Task.Delay(200);
                    if (File.Exists(flag)) { listo = true; break; }
                }
                if (!listo)
                {
                    MessageBox.Show("Godot no confirmó el guardado. Comprueba que el constructor sigue abierto y vuelve a pulsar.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                // El flag contiene la ruta user:// de la escena recién guardada.
                string guardada = "";
                try { guardada = File.ReadAllText(flag).Trim(); } catch { }
                const string prefijoUser = "user://";
                if (guardada.StartsWith(prefijoUser, StringComparison.OrdinalIgnoreCase))
                    guardada = Path.Combine(ruta, guardada.Substring(prefijoUser.Length));
                if (string.IsNullOrEmpty(guardada))
                    guardada = Path.Combine(ruta, "isla_construida.tscn");
                if (!File.Exists(guardada))
                {
                    MessageBox.Show("Godot confirmó el guardado, pero la escena no aparece en disco. Vuelve a intentarlo.",
                        "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                MessageBox.Show("La construcción se añadirá a tu isla. Si estás en la oficina, entra al mundo.",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Information);
                // Al cerrar el constructor se vuelve al mundo y se ve la pieza.
                CerrarConstructorGodot();
            }
            catch (Exception ex)
            {
                MessageBox.Show($"No se pudo aplicar la construcción:\n{ex.Message}",
                    "Construcción", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        private void CerrarConstructorGodot()
        {
            try { _constructorHost?.StopGodot(); } catch { }
            _constructorHost = null;
            ContenedorEditor.Child = null;
            PanelConstructorEditor.Visibility = Visibility.Collapsed;
            ContenedorGodotMain.Visibility = Visibility.Visible;
            try { _godotHostMain?.ActivateGodotFocus(); } catch { }
        }

        /// <summary>
        /// Abre la oficina de LucIA mostrando también el avatar del jugador.
        /// </summary>
        private void AbrirOficinaConAvatar()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                File.WriteAllText(Path.Combine(ruta, "abrir_oficina_avatar.flag"), "1");
                Log("[Lucía 3D] Oficina con avatar solicitada.");
            }
            catch (Exception ex)
            {
                Log($"[Lucía 3D] No se pudo marcar la oficina con avatar: {ex.Message}");
            }
            AbrirOficinaLucia();
        }

        /// <summary>
        /// Lleva a LucIA a la isla del jugador. Godot lee el flag al entrar.
        /// </summary>
        private void InvitarLuciaIsla()
        {
            try
            {
                string ruta = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                Directory.CreateDirectory(ruta);
                File.WriteAllText(Path.Combine(ruta, "invitar_lucia.flag"), "1");
                Log("[Lucía 3D] Invitación a la isla solicitada.");
            }
            catch (Exception ex)
            {
                Log($"[Lucía 3D] No se pudo marcar la invitación: {ex.Message}");
            }
            if (_godotHostMain != null) ReiniciarMotor3D();
            else EntrarAlMetaverso();
        }

        private void OnBuscarRedClicked(object sender, RoutedEventArgs e)
        {
            // El motor puede seguir cerrando y liberar el 8912 tarde: se reintenta.
            _ = ActualizarEstadoRedAsync();
        }

        /// <summary>Si el nodo lo detectó la baliza LAN, deja el destino listo para entrar.</summary>
        private void OnUsarNodoRedClicked(object sender, RoutedEventArgs e)
        {
            if (_nodosRedLan.Count == 0) return;
            if (_indiceNodoSeleccionado >= _nodosRedLan.Count) _indiceNodoSeleccionado = 0;
            string ip = _nodosRedLan[_indiceNodoSeleccionado];
            int puerto = _puertosRedLan.TryGetValue(ip, out int p) ? p : DescubrimientoP2P.PuertoGodot;

            ActivarModoLogin();
            TxtUrlAmigo.Text = $"{ip}:{puerto}";
            TxtEstadoRed.Text = _nodosRedLan.Count > 1
                ? $"🔗 Nodo seleccionado ({_indiceNodoSeleccionado + 1}/{_nodosRedLan.Count}): {ip}:{puerto}"
                : $"🔗 Nodo seleccionado: {ip}:{puerto}";
            TxtDetalleRed.Text = "Pulsa «Conectar» para comprobarlo y después inicia sesión.";
            TxtLoginUser.Focus();

            if (_nodosRedLan.Count > 1)
            {
                _indiceNodoSeleccionado = (_indiceNodoSeleccionado + 1) % _nodosRedLan.Count;
            }
        }

        /// <summary>
        /// Refleja en la pantalla previa si el metaverso está vacío u ocupado.
        /// Prioriza la baliza LAN (anfitrión con el mismo puerto UDP que usa Godot)
        /// y, si no hay nadie en la red local, consulta el portal del enlace de
        /// invitación. No abre el WebSocket del juego.
        ///
        /// Se incluye la propia máquina (<c>incluirPropio: true</c>): si un nodo
        /// quedó activo en ESTE equipo (sesión anterior en curso, otra
        /// instalación/versión del visor), su baliza llega con la IP local y, sin
        /// este ajuste, se descartaba y la pantalla mostraba «Metaverso vacío».
        /// </summary>
        private async Task ActualizarEstadoRedAsync()
        {
            if (_consultaRedEnCurso) return;
            _consultaRedEnCurso = true;
            string? errorLan = null;
            try
            {
                TxtEstadoRed.Text = "Buscando nodos en tu red…";
                TxtDetalleRed.Text = "Escuchando la baliza del metaverso (UDP 8912).";
                BtnBuscarRed.IsEnabled = false;
                BtnUsarNodoRed.Visibility = Visibility.Collapsed;

                var lan = await DescubrimientoP2P.BuscarEnLanAsync(incluirPropio: true);
                _nodosRedLan = lan.Nodos;
                _puertosRedLan = lan.Puertos;
                _indiceNodoSeleccionado = 0;
                errorLan = lan.Error;

                string enlace = !string.IsNullOrWhiteSpace(_hostInicial) ? _hostInicial : _urlAmigoPendiente;
                bool enlaceResponde = _nodosRedLan.Count == 0 && !string.IsNullOrWhiteSpace(enlace)
                    && await DescubrimientoP2P.ConsultarNodoAsync(enlace);

                if (_nodosRedLan.Count > 0)
                {
                    TxtEstadoRed.Text = _nodosRedLan.Count == 1
                        ? "● Metaverso ocupado: 1 nodo en tu red"
                        : $"● Metaverso ocupado: {_nodosRedLan.Count} nodos en tu red";
                    TxtDetalleRed.Text =
                        $"{string.Join(", ", _nodosRedLan)} · Pulsa «Usar este nodo» o pega su enlace al entrar.";
                    BtnUsarNodoRed.Visibility = Visibility.Visible;
                }
                else if (enlaceResponde)
                {
                    TxtEstadoRed.Text = "● El nodo de tu enlace está en línea";
                    TxtDetalleRed.Text =
                        $"{enlace} responde. Pulsa «Acceder», comprueba el enlace y luego inicia sesión.";
                }
                else
                {
                    TxtEstadoRed.Text = "○ Metaverso vacío: serás el primero";
                    TxtDetalleRed.Text = errorLan
                        ?? "No se detectaron nodos. Al entrar se creará la sesión y podrás copiar tu enlace para invitar.";
                }
            }
            catch (Exception ex)
            {
                TxtEstadoRed.Text = "○ Metaverso vacío: serás el primero";
                TxtDetalleRed.Text = $"No se pudo completar la búsqueda: {ex.Message}";
            }
            finally
            {
                _consultaRedEnCurso = false;
                BtnBuscarRed.IsEnabled = true;
            }
        }

        private void IniciarGodotMain()
        {
            if (_godotHostMain != null) return;
            // Pequeño retraso para asegurar que el panel ya tiene tamaño real
            Dispatcher.InvokeAsync(async () =>
            {
                try
                {
                    string godotExe   = GodotConfig.GetGodotExePath();
                    string projectDir = GodotConfig.GetProjectPath();
                    string scenePath  = GodotConfig.GetScenePath();
                    string mainPack   = GodotConfig.GetMainPackPath();

                    // ── v2.9.4: si el árbol de desarrollo activo existe, cargamos SIEMPRE desde fuente
                    // para que los cambios en los scripts GDScript surtan efecto (nunca el wvp3d.pck viejo).
                    string? srcActivo = GodotConfig.SrcActivo();
                    string srcProjectDir = string.IsNullOrWhiteSpace(srcActivo)
                        ? ""
                        : System.IO.Path.Combine(srcActivo, "MTBGT", "WoldVirtualP2P3D");
                    if (!string.IsNullOrWhiteSpace(srcProjectDir)
                        && System.IO.File.Exists(System.IO.Path.Combine(srcProjectDir, "project.godot")))
                    {
                        projectDir = srcProjectDir;
                        mainPack   = "";   // nunca cargar el PCK empaquetado en versiones anteriores
                        // Buscar el Godot del árbol de desarrollo (si está disponible)
                        string? godotSrc = System.IO.Path.Combine(srcActivo!, "..", "Servidor3D", "Godot_v4.7.2-stable_win64.exe");
                        if (!System.IO.File.Exists(godotSrc))
                            godotSrc = System.IO.Path.Combine(srcActivo!, "VSC#", "Servidor3D", "Godot_v4.7.2-stable_win64.exe");
                        if (System.IO.File.Exists(godotSrc ?? ""))
                            godotExe = godotSrc!;
                        string? envGodot = System.Environment.GetEnvironmentVariable("WVP_GODOT_EXE");
                        if (!string.IsNullOrWhiteSpace(envGodot) && System.IO.File.Exists(envGodot))
                            godotExe = envGodot;
                    }

#if GODOT_SOURCE_PREVIEW
                    // Esta configuración solo se usa en la vista previa de
                    // desarrollo. Carga el árbol Godot activo, nunca un PCK
                    // antiguo empacado dentro de una actualización publicada.
                    if (!string.IsNullOrWhiteSpace(srcActivo))
                        projectDir = System.IO.Path.Combine(srcActivo, "MTBGT", "WoldVirtualP2P3D");
                    mainPack = "";
                    string? godotPreview = Environment.GetEnvironmentVariable("WVP_GODOT_EXE");
                    if (!string.IsNullOrWhiteSpace(godotPreview) && File.Exists(godotPreview))
                        godotExe = godotPreview;
                    else
                    {
                        string godotFuente = Path.Combine(
                            Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                            "Desktop", "AreaDeTrabajo", "Godot_v4.7.2-stable_win64.exe");
                        if (File.Exists(godotFuente)) godotExe = godotFuente;
                    }
#endif

                    // Guardar p2p_session.json para que Godot siempre lo tenga accesible
                    GuardarP2PSessionConfig();

                    // Cuota por ubicación (F9): dejar la firma SMTPLC en user:// antes
                    // de que Godot arranque, para que su recepción la envíe en el alta.
                    await GuardarUbicacionSmtplcAsync();

                    // La escena principal SIEMPRE es res://WoldVirtual3DP2P.tscn.
                    // Esta escena ya integra la Sede de la DAO (IslaUnicaLucIA) y el mundo P2P
                    // (ISLA3Dblock / ChunkManager). En ella todos los vecinos se ven en la DAO
                    // y pueden moverse entre la DAO y sus islas sin desconexión.
                    scenePath = GodotConfig.GetScenePath();

                    string userArgs = "--dao-lobby";
#if GODOT_SOURCE_PREVIEW
                    userArgs += " --dao-preview";
#endif
                    string rolLog = "";
                    if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    {
                        // Todos los invitados convergen en el anfitrión raíz. Un enlace
                        // reenviado por un invitado es `<portal del invitado>?host=<raíz>`;
                        // conectarse al portal del invitado no funciona (su 8911 no
                        // escucha) y dejaría al tercer usuario fuera de la sesión.
                        string destino = !string.IsNullOrWhiteSpace(_hostSesionUrl)
                            ? _hostSesionUrl
                            : _urlAmigoPendiente;
                        // El túnel exige la invitación de la sesión en el handshake WebSocket.
                        string peerUrl = UrlTunelConInvitacion(destino);
                        if (TryParseConnectionTarget(destino, out string targetHost, out int targetPort))
                        {
                            // Inyectar rol explícito de cliente hacia el destino remoto
                            userArgs += $" --client --ip={targetHost} --port={targetPort} --peer-url=\"{peerUrl}\"";
                            rolLog = $"[Visor3D -> Godot] Rol: CLIENTE_REMOTO -> {targetHost}:{targetPort} (peer-url={peerUrl})";
                            if (!destino.Equals(_urlAmigoPendiente, StringComparison.OrdinalIgnoreCase))
                            {
                                rolLog += $" | raíz de la sesión; el enlace apuntaba a {_urlAmigoPendiente}";
                            }
                            Console.WriteLine($"[Visor3D -> Godot] Parámetros inyectados: {userArgs}");
                            System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Parámetros inyectados: {userArgs}");

                            if (!EsIpLiteral(targetHost))
                            {
                                // Ya no hay ENet: el motor usa WebSocket sobre el túnel (TCP 8911),
                                // así que un nombre de host es un destino válido.
                                Console.WriteLine($"[Visor3D -> Godot] Destino por túnel/URL: {targetHost}:{targetPort} (WebSocket TCP 8911).");
                                System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Destino por túnel/URL: {targetHost}:{targetPort} (WebSocket TCP 8911).");
                            }
                        }
                        else
                        {
                            userArgs += $" --peer-url=\"{peerUrl}\"";
                            rolLog = $"[Visor3D -> Godot] Rol: CLIENTE_REMOTO (URL sin parsear: {peerUrl})";
                            Console.WriteLine($"[Visor3D -> Godot] Parámetros inyectados (URL sin parsear): {userArgs}");
                            System.Diagnostics.Debug.WriteLine($"[Visor3D -> Godot] Parámetros inyectados (URL sin parsear): {userArgs}");
                        }
                    }
                    else
                    {
                        rolLog = "[Visor3D -> Godot] Rol: SERVIDOR_LOCAL / modo local por defecto (sin destino remoto).";
                        Console.WriteLine("[Visor3D -> Godot] Sin destino remoto previo. Modo autónomo/local por defecto.");
                        System.Diagnostics.Debug.WriteLine("[Visor3D -> Godot] Sin destino remoto previo. Modo autónomo/local por defecto.");

                        // Somos el anfitrión (LucIA): mostrar IP LAN y levantar túnel efímero público automáticamente
                        MostrarDireccionAnfitrion();
                        _ = EstablecerTunelEfimeroAsync();
                    }
                    Console.WriteLine(rolLog);
                    System.Diagnostics.Debug.WriteLine(rolLog);

                    _godotHostMain = new GodotHwndHost(godotExe, projectDir, scenePath, userArgs, mainPack);
                    _godotHostMain.GodotExited += OnGodotExited;
                    ContenedorGodotMain.Children.Clear();
                    ContenedorGodotMain.Children.Add(_godotHostMain);
                    BtnReiniciar3D.Visibility = Visibility.Collapsed;
                }
                catch (Exception ex)
                {
                    MessageBox.Show($"No se pudo incrustar la escena 3D:\n{ex.Message}",
                                    "Aviso", MessageBoxButton.OK, MessageBoxImage.Warning);
                }
            }, System.Windows.Threading.DispatcherPriority.Loaded);
        }

        /// <summary>El proceso de Godot terminó por su cuenta: avisar y ofrecer reinicio.</summary>
        private void OnGodotExited(object? sender, EventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                BtnReiniciar3D.Visibility = Visibility.Visible;
                TxtEstadoP2P.Text = "⚠️ Motor 3D detenido";
                BordeEstadoP2P.Background = new SolidColorBrush(Color.FromRgb(120, 53, 15));
                Log("[Godot] El proceso del motor 3D terminó.");
            });
        }

        /// <summary>Reincrusta Godot sin cerrar el visor (tras un cierre inesperado).</summary>
        private void ReiniciarMotor3D()
        {
            try { _godotHostMain?.StopGodot(); } catch { }
            ContenedorGodotMain.Children.Clear();
            _godotHostMain = null;
            BtnReiniciar3D.Visibility = Visibility.Collapsed;
            TxtEstadoP2P.Text = "🔄 Reiniciando motor 3D…";
            _ = EstablecerTunelEfimeroAsync();
            IniciarGodotMain();
        }

        /// <summary>Copia al portapapeles versión, estado, rutas y las últimas líneas del log.</summary>
        private async void OnDiagnosticoClicked(object sender, RoutedEventArgs e)
        {
            try
            {
                var sb = new StringBuilder();
                sb.AppendLine($"Wold Virtual P2P 3D v{CurrentVersion}");
                sb.AppendLine($"Windows: {Environment.OSVersion}");
                sb.AppendLine($"Runtime: {AppExtractor.RuntimeDir}");
                sb.AppendLine($"PCK: {File.Exists(AppExtractor.PckPath)} ({TamanoMb(AppExtractor.PckPath)} MB)");
                sb.AppendLine($"Godot: {File.Exists(AppExtractor.GodotExePath)}");
                sb.AppendLine($"Estado: {TxtEstadoP2P.Text}");
                sb.AppendLine($"Logs: {VisorLog.Carpeta}");
                sb.AppendLine("---- log (últimas 40 líneas) ----");
                sb.AppendLine(VisorLog.Cola(40));

                if (!CopiarAlPortapapeles(sb.ToString())) return;

                string previo = TxtEstadoP2P.Text;
                TxtEstadoP2P.Text = "🩺 Diagnóstico copiado";
                await Task.Delay(3000);
                if (TxtEstadoP2P.Text.StartsWith("🩺")) TxtEstadoP2P.Text = previo;
            }
            catch (Exception ex)
            {
                VisorLog.Error("No se pudo copiar el diagnóstico", ex);
            }
        }

        private static string TamanoMb(string path)
        {
            try
            {
                return File.Exists(path)
                    ? (new FileInfo(path).Length / 1048576.0).ToString("0.0")
                    : "0";
            }
            catch { return "?"; }
        }

        /// <summary>
        /// Godot escribe user://session_host.txt cuando migra el anfitrión.
        /// Se relee para actualizar el enlace de invitación sin reiniciar.
        /// </summary>
        private void ComprobarHostMigrado()
        {
            try
            {
                string path = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D", "session_host.txt");
                if (!File.Exists(path)) return;

                // session_host.txt sólo lo escribe el anfitrión LOCAL, y su túnel
                // efímero muere al cerrar el proceso. Un archivo anterior a este
                // arranque es de una sesión pasada: no debe convertirnos en
                // clientes de un destino que ya no existe.
                if (File.GetLastWriteTimeUtc(path) < _arranqueUtc) return;

                string nuevo = File.ReadAllText(path).Trim();
                if (string.IsNullOrWhiteSpace(nuevo)) return;
                if (nuevo.Equals(_hostSesionUrl, StringComparison.OrdinalIgnoreCase)) return;
                // Si el archivo apunta a nuestro propio portal, somos el anfitrión.
                if (!string.IsNullOrEmpty(_urlPublica) &&
                    nuevo.Equals(_urlPublica, StringComparison.OrdinalIgnoreCase)) return;

                _hostSesionUrl = nuevo;
                // Sólo se actualiza el enlace de invitación. _urlAmigoPendiente no se
                // toca: eso decide el rol con el que arranca Godot y un anfitrión no
                // debe arrancar como cliente de su propio túnel.
                if (!string.IsNullOrEmpty(_urlPublica))
                    _enlaceCompartible = EnlaceInvitacion(_urlPublica);
                AjustarBarraResponsive();
                TxtUrlP2P.ToolTip = $"Anfitrión actual de la sesión:\n{nuevo}\n\nTu portal: {_urlPublica}";
                Log($"[Migracion] Nuevo anfitrión de sesión: {nuevo}");
            }
            catch { }
        }

        /// <summary>
        /// Normaliza un enlace de invitación: devuelve la URL base y, si trae
        /// <c>?host=</c>, el anfitrión raíz; con <c>?invitacion=</c>, la credencial
        /// de la sesión que exige el proxy WebSocket del anfitrión.
        /// </summary>
        public static string NormalizarUrlSesion(
            string url, out string? hostRaiz, out string? tokenInvitacion)
        {
            hostRaiz = null;
            tokenInvitacion = null;
            string limpia = (url ?? "").Trim().Trim('"', '\'');

            if (!Uri.TryCreate(limpia, UriKind.Absolute, out Uri? uri))
                return limpia;

            string query = uri.Query.TrimStart('?');
            foreach (string parte in query.Split('&', StringSplitOptions.RemoveEmptyEntries))
            {
                int igual = parte.IndexOf('=');
                if (igual <= 0) continue;

                string clave = Uri.UnescapeDataString(parte[..igual]);
                string valor = Uri.UnescapeDataString(parte[(igual + 1)..]).Trim();

                if (clave.Equals("host", StringComparison.OrdinalIgnoreCase))
                {
                    if (Uri.TryCreate(valor, UriKind.Absolute, out _))
                        hostRaiz = valor.TrimEnd('/');
                }
                else if (clave.Equals("invitacion", StringComparison.OrdinalIgnoreCase) &&
                         EsTokenInvitacion(valor))
                {
                    tokenInvitacion = valor;
                }
            }

            return uri.GetLeftPart(UriPartial.Path).TrimEnd('/');
        }

        /// <summary>Token de sesión P2P: 32 caracteres hexadecimales.</summary>
        public static bool EsTokenInvitacion(string? valor)
        {
            if (valor == null || valor.Length != 32) return false;
            foreach (char c in valor)
            {
                bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
                if (!hex) return false;
            }
            return true;
        }

        /// <summary>
        /// Un invitado adopta la invitación del anfitrión raíz: así su propio
        /// WebNodo la exige si le toca re-alojar la sesión tras una migración.
        /// </summary>
        private void AdoptarTokenInvitacion(string? token)
        {
            if (!EsTokenInvitacion(token)) return;
            _tokenInvitacion = token!;
            App.WebNodo.TokenInvitacion = token!;
        }

        /// <summary>
        /// Invitación vigente: la adoptada del anfitrión raíz o, si este visor
        /// abre la sesión, la que generó su propio WebNodo.
        /// </summary>
        private string TokenSesionP2P => !string.IsNullOrWhiteSpace(_tokenInvitacion)
            ? _tokenInvitacion
            : App.WebNodo.TokenInvitacion;

        /// <summary>Portal compartible con anfitrión raíz e invitación de la sesión.</summary>
        private string EnlaceInvitacion(string baseUrl)
        {
            string token = TokenSesionP2P;
            var sb = new StringBuilder(baseUrl);
            char sep = baseUrl.Contains('?') ? '&' : '?';
            if (!string.IsNullOrWhiteSpace(_hostSesionUrl) &&
                !_hostSesionUrl.Equals(baseUrl, StringComparison.OrdinalIgnoreCase))
            {
                sb.Append(sep).Append("host=").Append(Uri.EscapeDataString(_hostSesionUrl));
                sep = '&';
            }
            if (!string.IsNullOrWhiteSpace(token))
                sb.Append(sep).Append("invitacion=").Append(Uri.EscapeDataString(token));
            return sb.ToString();
        }

        /// <summary>
        /// Destino de túnel para Godot con la invitación. Las IP de LAN van
        /// directas al 8911 y no pasan por el proxy, así que se dejan intactas.
        /// </summary>
        private string UrlTunelConInvitacion(string url)
        {
            string token = TokenSesionP2P;
            if (string.IsNullOrWhiteSpace(token)) return url;
            if (!Uri.TryCreate(url, UriKind.Absolute, out Uri? uri) ||
                (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps))
            {
                return url;
            }

            string baseUrl = url.TrimEnd('/');
            string sep = baseUrl.Contains('?') ? "&" : "/?";
            return $"{baseUrl}{sep}invitacion={Uri.EscapeDataString(token)}";
        }

        public static bool TryParseConnectionTarget(string input, out string host, out int port)
        {
            host = "";
            port = 8911; // WebSocket del motor Godot (TCP)
            if (string.IsNullOrWhiteSpace(input)) return false;

            string s = input.Trim().Trim('"', '\'');
            if (s.StartsWith("http://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(7);
            else if (s.StartsWith("https://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(8);
            else if (s.StartsWith("woldvirtual://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(14);

            int slashIdx = s.IndexOf('/');
            if (slashIdx >= 0) s = s.Substring(0, slashIdx);

            int colonIdx = s.LastIndexOf(':');
            if (colonIdx >= 0 && colonIdx < s.Length - 1)
            {
                string portPart = s.Substring(colonIdx + 1);
                if (int.TryParse(portPart, out int parsedPort))
                {
                    // Si el puerto recibido es el del WebNodo HTTP (3030-3040) o de la API P2P (7890),
                    // el tráfico del motor Godot viaja por WebSocket (TCP 8911) del anfitrión.
                    if ((parsedPort >= 3030 && parsedPort <= 3040) || parsedPort == 7890 || parsedPort == 80 || parsedPort == 443)
                    {
                        port = 8911;
                    }
                    else
                    {
                        port = parsedPort;
                    }
                }
                s = s.Substring(0, colonIdx);
            }

            host = s.Trim();
            return !string.IsNullOrEmpty(host);
        }

        /// <summary>
        /// True si el texto es una dirección IPv4 literal (p. ej. 192.168.1.10).
        /// Permite distinguir una IP directa de un nombre de host de túnel HTTP.
        /// </summary>
        public static bool EsIpLiteral(string texto)
        {
            if (string.IsNullOrWhiteSpace(texto)) return false;
            string[] partes = texto.Trim().Split('.');
            if (partes.Length != 4) return false;
            foreach (string p in partes)
            {
                if (!byte.TryParse(p, out _)) return false;
            }
            return true;
        }

        /// <summary>
        /// Al entrar como anfitrión, el banner queda a la espera del endpoint público del
        /// túnel efímero (SSH/Cloudflare), que se genera de forma asíncrona tras el login.
        /// La IP LAN privada (192.168.x.x) NO se muestra como enlace principal porque no es
        /// accesible desde fuera de la red local: queda solo como alternativa en el tooltip.
        /// </summary>
        private void MostrarDireccionAnfitrion()
        {
            var ips = IpsLanCompartibles();
            _ipsLanFallback = string.Join(", ", ips.Select(ip => ip + ":8911"));

            TxtUrlP2P.Text = "⏳ Generando enlace público…";
            TxtUrlP2P.ToolTip = string.IsNullOrEmpty(_ipsLanFallback)
                ? "El enlace público efímero se está generando…"
                : $"Enlace público en preparación…\n(Alternativa en la misma red local: {_ipsLanFallback})";
            BtnCopiarUrlP2P.Content = "📋 Copiar enlace";
            // ── v2.9.4: el banner siempre es visible para que el usuario vea el estado del túnel ──
            BannerP2P.Visibility = Visibility.Visible;

            Console.WriteLine(string.IsNullOrEmpty(_ipsLanFallback)
                ? "[Visor3D] ANFITRIÓN: generando túnel público (sin IPs LAN alternativas)."
                : $"[Visor3D] ANFITRIÓN: túnel público en preparación. Fallback LAN: {_ipsLanFallback}");
        }

        /// <summary>
        /// Refleja en el banner el endpoint público/efímero del túnel activo (en lugar de la
        /// IP privada LAN). El botón «Copiar enlace» pasa a copiar la URL completa del túnel.
        /// </summary>
        private void MostrarEnlacePublico(string url)
        {
            if (string.IsNullOrWhiteSpace(url)) return;

            _urlPublica = url;
            if (string.IsNullOrEmpty(_hostSesionUrl)) _hostSesionUrl = url;   // soy el anfitrión raíz

            // El enlace que se comparte lleva el anfitrión raíz y la invitación de
            // la sesión: sin ese token el proxy WebSocket del anfitrión no admite.
            _enlaceCompartible = EnlaceInvitacion(url);

            AjustarBarraResponsive();
            TxtUrlP2P.ToolTip =
                $"Enlace de la sesión:\n{_enlaceCompartible}\n\n" +
                $"Tu portal: {url}\nAnfitrión raíz: {_hostSesionUrl}";
            BtnCopiarUrlP2P.Content = "📋 Copiar enlace";
            // ── v2.9.4: mostrar el banner con la URL activa del túnel ──
            BannerP2P.Visibility = Visibility.Visible;
        }

        /// <summary>
        /// La barra debe caber en la ventana por defecto (1120 px). En anchos ajustados
        /// la llave se acorta y el enlace pasa a modo compacto; la URL completa sigue en
        /// el tooltip y se copia igual (se guarda en <see cref="_urlPublica"/>).
        /// </summary>
        private void AjustarBarraResponsive()
        {
            bool amplio = ActualWidth >= 1360;

            TxtEtiquetaEnlace.Visibility = amplio ? Visibility.Visible : Visibility.Collapsed;
            string enlace = !string.IsNullOrEmpty(_enlaceCompartible) ? _enlaceCompartible : _urlPublica;
            if (!string.IsNullOrEmpty(enlace))
                TxtUrlP2P.Text = enlace;

            if (!string.IsNullOrEmpty(_llaveHashActual))
            {
                string corto = _llaveHashActual.Length >= 8 ? _llaveHashActual[..8] : _llaveHashActual;
                TxtSesionLlave.Text = amplio
                    ? $"Llave: {corto}… (#{_rotacionesLlave})"
                    : $"🔑 {corto}…";
                TxtSesionLlave.ToolTip = $"Hash actual: {_llaveHashActual}\nRotación #{_rotacionesLlave}";
            }
        }

        /// <summary>IPv4 de la máquina excluyendo loopback (127.) y APIPA (169.254.).</summary>
        private static System.Collections.Generic.List<string> IpsLanCompartibles()
        {
            var resultado = new System.Collections.Generic.List<string>();
            try
            {
                foreach (var ni in NetworkInterface.GetAllNetworkInterfaces())
                {
                    if (ni.OperationalStatus != OperationalStatus.Up) continue;
                    if (ni.NetworkInterfaceType == NetworkInterfaceType.Loopback) continue;
                    foreach (var ua in ni.GetIPProperties().UnicastAddresses)
                    {
                        if (ua.Address.AddressFamily != AddressFamily.InterNetwork) continue;
                        string ip = ua.Address.ToString();
                        if (ip.StartsWith("127.") || ip.StartsWith("169.254.")) continue;
                        if (!resultado.Contains(ip)) resultado.Add(ip);
                    }
                }
            }
            catch { }
            return resultado;
        }

        private string GuardarWebNodoRelay()
        {
            string dir = Path.Combine(TestUserDataDir, "user");
            Directory.CreateDirectory(dir);
            string ruta = Path.Combine(dir, "webnodo_relay.json");
            string temporal = ruta + "." + Guid.NewGuid().ToString("N") + ".tmp";
            try
            {
                File.WriteAllBytes(temporal, JsonSerializer.SerializeToUtf8Bytes(new
                {
                    invitacion = App.WebNodo.TokenInvitacion,
                    chat_enabled = App.WebNodo.ChatEnabled,
                    chat_port = App.WebNodo.ChatLocalPort
                }));
                File.Move(temporal, ruta, true);
            }
            catch (UnauthorizedAccessException ex)
            {
                System.Diagnostics.Debug.WriteLine($"[WebNodo] No se pudo guardar el estado del relay: {ex.Message}");
            }
            catch (IOException ex)
            {
                System.Diagnostics.Debug.WriteLine($"[WebNodo] No se pudo guardar el estado del relay: {ex.Message}");
            }
            finally
            {
                try { if (File.Exists(temporal)) File.Delete(temporal); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            return ruta;
        }

        private void GuardarP2PSessionConfig()
        {
            try
            {
                GuardarWebNodoRelay();
                bool hasTarget = TryParseConnectionTarget(_urlAmigoPendiente, out string targetHost, out int targetPort);
                bool esClienteRemoto = hasTarget && targetHost != "127.0.0.1" && targetHost != "localhost" && !string.IsNullOrEmpty(targetHost);
                // misma raíz que la línea de órdenes del motor, para que el fichero de
                // sesión no vuelva a apuntar al portal del invitado que compartió el enlace
                string peerUrl = !string.IsNullOrWhiteSpace(_hostSesionUrl) ? _hostSesionUrl : (_urlAmigoPendiente ?? "");
                var sessionData = new
                {
                    peerUrl,
                    invitacion = TokenSesionP2P,
                    remoteIp = hasTarget ? targetHost : "",
                    remotePort = hasTarget ? targetPort : 8911,
                    esCliente = esClienteRemoto,
                    rolEfectivo = esClienteRemoto ? "cliente_remoto" : "servidor_local",
                    hostResuelto = esClienteRemoto ? targetHost : "127.0.0.1",
                    myTunnelUrl = App.WebNodo.PublicTunnelUrl ?? "",
                    puertoLocal = 7890,
                    puertoGodot = 8911,
                    esPrimerUsuario = !hasTarget,
                    timestamp = DateTime.UtcNow.ToString("o")
                };

                string json = JsonSerializer.Serialize(sessionData, new JsonSerializerOptions { WriteIndented = true });
                string dir = Path.Combine(TestUserDataDir, "user");
                if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
                File.WriteAllText(Path.Combine(dir, "p2p_session.json"), json, Encoding.UTF8);

                // También en la carpeta del proyecto Godot user:// si aplica
                string godotUserDir = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D");
                if (!Directory.Exists(godotUserDir)) Directory.CreateDirectory(godotUserDir);
                File.WriteAllText(Path.Combine(godotUserDir, "p2p_session.json"), json, Encoding.UTF8);

                // También en la raíz del proyecto para redundancia
                try
                {
                    string pDir = GodotConfig.GetProjectPath();
                    if (Directory.Exists(pDir))
                    {
                        File.WriteAllText(Path.Combine(pDir, "p2p_session.json"), json, Encoding.UTF8);
                    }
                }
                catch { }

                Console.WriteLine($"[Visor3D] p2p_session.json generado: target={targetHost}:{targetPort}, esCliente={sessionData.esCliente}");
                System.Diagnostics.Debug.WriteLine($"[Visor3D] p2p_session.json generado: target={targetHost}:{targetPort}, esCliente={sessionData.esCliente}");
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[Visor3D] Error guardando p2p_session.json: {ex.Message}");
            }
        }

        /// <summary>
        /// Cierra el circuito de la cuota por ubicación (F9): captura la firma física
        /// SMTPLC (gateway ARP + Wi-Fi ambiental + subred WAN) y deja su hash en
        /// user://ubicacion_smtplc.json para que la recepción de LucIA (Godot) lo envíe
        /// en el POST /alta-cuenta. Se escribe antes de lanzar el motor. Nunca viaja la
        /// ubicación cruda: solo el LocationClusterHash ya hasheado (64 hex).
        /// </summary>
        private async Task GuardarUbicacionSmtplcAsync()
        {
            try
            {
                // La IP pública es lo único remoto; acotamos para no frenar el arranque
                // sin conexión (CaptureAsync cae a 127.0.0.1 / SUBNET_LOCAL si falla).
                using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(5));
                var firma = await Task.Run(() => Visor3D.Seguridad.SMTPLC.LocationFingerprinter.CaptureAsync(cts.Token));
                string hash = firma.LocationClusterHash;
                if (string.IsNullOrWhiteSpace(hash)) return;

                string json = JsonSerializer.Serialize(new
                {
                    ubicacion_hash = hash,
                    capturado_utc = DateTime.UtcNow.ToString("o")
                }, new JsonSerializerOptions { WriteIndented = true });

                string dirUsuario = Path.Combine(TestUserDataDir, "user");
                Directory.CreateDirectory(dirUsuario);
                File.WriteAllText(Path.Combine(dirUsuario, "ubicacion_smtplc.json"), json, Encoding.UTF8);

                string dirGodot = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D");
                Directory.CreateDirectory(dirGodot);
                File.WriteAllText(Path.Combine(dirGodot, "ubicacion_smtplc.json"), json, Encoding.UTF8);

                System.Diagnostics.Debug.WriteLine($"[Visor3D] ubicacion_smtplc.json generado: {hash[..Math.Min(16, hash.Length)]}...");
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[Visor3D] Error guardando ubicacion_smtplc.json: {ex.Message}");
            }
        }

        private async void IniciarP2P(string user)
        {
            try
            {
                _p2pServicio = new RedP2PServicio(user);

                _p2pServicio.UrlTunnelLista += url =>
                {
                    // Este es el túnel de la API P2P local (puerto 7890). El enlace público que
                    // se comparte con los amigos es el del túnel WebNodo (ver EstablecerTunelEfimeroAsync),
                    // que es el que transporta el tráfico del metaverso por WebSocket.
                    Dispatcher.Invoke(() =>
                    {
                        GuardarP2PSessionConfig();
                        TxtEstadoP2P.Text = "🟢 Red P2P Online";
                        BordeEstadoP2P.Background = new System.Windows.Media.SolidColorBrush(
                            System.Windows.Media.Color.FromRgb(6, 78, 59));
                    });
                };

                // Reconexión automática del túnel: informar en la barra de estado.
                _p2pServicio.TunelCaido += host =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        TxtEstadoP2P.Text = $"🔄 Túnel ({host}) caído; probando el siguiente proveedor…";
                        BordeEstadoP2P.Background = new System.Windows.Media.SolidColorBrush(
                            System.Windows.Media.Color.FromRgb(120, 53, 15));
                    });
                };

                _p2pServicio.FalloTunel += detalle =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        TxtEstadoP2P.Text = $"⚠ {detalle}";
                        BordeEstadoP2P.Background = new System.Windows.Media.SolidColorBrush(
                            System.Windows.Media.Color.FromRgb(120, 53, 15));
                    });
                };

                _p2pServicio.TunelReintentando += (intento, espera) =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        string? fallo = _p2pServicio.UltimoFalloTunel;
                        TxtEstadoP2P.Text = string.IsNullOrWhiteSpace(fallo)
                            ? $"🔄 Reconectando túnel… (intento {intento}, en {espera}s)"
                            : $"🔄 {fallo} · reintento {intento} en {espera}s";
                    });
                };

                _p2pServicio.NuevoPar += peer =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        TxtEstadoP2P.Text = $"🟢 Amigo Conectado: {peer}";
                    });
                };

                await _p2pServicio.IniciarAsync();

                // El anfitrión abre un túnel efímero propio. Un usuario registrado que
                // llega desde una invitación reutiliza el túnel activo de Lucía y no crea
                // un segundo endpoint para la misma sesión.
                if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    _ = EstablecerTunelEfimeroAsync();

                // Si había URL de invitación, preparar el enlace al anfitrión raíz.
                if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                {
                    bool ok = await _p2pServicio.ConectarConParAsync(_urlAmigoPendiente);
                    Dispatcher.Invoke(() =>
                    {
                        if (ok)
                        {
                            TxtEstadoP2P.Text = $"🟢 Enlazado con amigo";
                        }
                    });
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[P2P] Error al iniciar: {ex.Message}");
            }
        }

        private void OnCopiarUrlP2PClicked(object sender, RoutedEventArgs e)
        {
            string enlace = !string.IsNullOrWhiteSpace(_enlaceCompartible)
                ? _enlaceCompartible
                : (!string.IsNullOrWhiteSpace(_urlPublica) ? _urlPublica : TxtUrlP2P.Text.Trim());
            if (string.IsNullOrWhiteSpace(enlace)) return;

            // Evitar copiar el texto de estado mientras el túnel aún no está listo.
            if (!enlace.StartsWith("http", StringComparison.OrdinalIgnoreCase))
            {
                MessageBox.Show(
                    "El enlace público aún se está generando. Espera unos segundos e inténtalo de nuevo.",
                    "Enlace en preparación",
                    MessageBoxButton.OK,
                    MessageBoxImage.Information);
                return;
            }

            if (!CopiarAlPortapapeles(enlace))
            {
                MessageBox.Show(
                    $"El portapapeles está ocupado por otra aplicación. Copia el enlace manualmente:\n\n{enlace}",
                    "Portapapeles ocupado",
                    MessageBoxButton.OK,
                    MessageBoxImage.Warning);
                return;
            }

            MessageBox.Show(
                $"¡Enlace público copiado al portapapeles!\n\n{enlace}\n\n" +
                "Compártelo con tu amigo (por WhatsApp u otro medio) para que pueda unirse a tu mundo desde cualquier red.",
                "Enlace P2P Copiado",
                MessageBoxButton.OK,
                MessageBoxImage.Information);
        }

        /// <summary>
        /// Copia texto al portapapeles con reintentos. En Windows el portapapeles puede estar
        /// bloqueado momentáneamente por otra aplicación (COMException / ExternalException),
        /// por lo que un único intento puede fallar de forma espuria.
        /// </summary>
        private static bool CopiarAlPortapapeles(string texto)
        {
            for (int intento = 0; intento < 5; intento++)
            {
                try
                {
                    Clipboard.SetText(texto);
                    return true;
                }
                catch
                {
                    // Método estático y síncrono: Clipboard.SetText exige el hilo STA
                    // del UI, así que no se puede convertir en await sin romper STA.
                    Thread.Sleep(60);
                }
            }
            return false;
        }

        private async void OnConectarAmigoClicked(object sender, RoutedEventArgs e)
        {
            // LucIA es la anfitriona y resuelve el destino de la sesión: ya no se pega
            // un enlace de invitación. Conectar valida que ese destino es alcanzable.
            string destino = ResolverDestinoConexion();
            if (string.IsNullOrWhiteSpace(destino))
            {
                MessageBox.Show(
                    "LucIA aún no ha resuelto el destino de la sesión.\nInicia sesión para que el motor arranque la red P2P y vuelve a validar.",
                    "Sin destino de sesión", MessageBoxButton.OK, MessageBoxImage.Warning);
                return;
            }

            TxtUrlAmigo.Text = destino;
            BtnConectarAmigo.Content = "⏳ Validando...";
            BtnConectarAmigo.IsEnabled = false;

            bool responde = await DescubrimientoP2P.SondearAsync(destino);
            BtnConectarAmigo.Content = "🔗 Validar conexión";
            BtnConectarAmigo.IsEnabled = true;

            if (responde)
            {
                MessageBox.Show(
                    "✔ Conexión validada: la sesión de LucIA responde.\nYa puedes iniciar sesión para entrar al mundo.",
                    "Conexión validada", MessageBoxButton.OK, MessageBoxImage.Information);
            }
            else
            {
                MessageBox.Show(
                    "No se pudo validar la conexión con el destino de la sesión.\nAsegúrate de que LucIA esté en línea y el túnel esté activo.",
                    "Sin conexión", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        /// <summary>
        /// Resuelve el destino de la sesión sin pedir al usuario que pegue un enlace:
        /// lo fija LucIA (el motor escribe p2p_session.json con peerUrl/hostResuelto)
        /// o, en su defecto, el túnel efímero propio (soy el anfitrión raíz).
        /// </summary>
        private string ResolverDestinoConexion()
        {
            if (!string.IsNullOrWhiteSpace(_hostSesionUrl))
                return _hostSesionUrl;
            if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                return _urlAmigoPendiente;

            foreach (var ruta in RutasP2PSession())
            {
                try
                {
                    if (!File.Exists(ruta)) continue;
                    using var doc = JsonDocument.Parse(File.ReadAllText(ruta));
                    var root = doc.RootElement;
                    string? candidato = null;
                    if (root.TryGetProperty("peerUrl", out var p) && !string.IsNullOrWhiteSpace(p.GetString()))
                        candidato = p.GetString();
                    else if (root.TryGetProperty("hostResuelto", out var h) && !string.IsNullOrWhiteSpace(h.GetString()))
                        candidato = h.GetString();
                    if (!string.IsNullOrWhiteSpace(candidato))
                    {
                        _hostSesionUrl = candidato!;
                        return candidato!;
                    }
                }
                catch { /* archivo de sesión ilegible o aún no escrito */ }
            }

            // Última opción: mi propio túnel efímero (soy el anfitrión raíz).
            return _urlPublica;
        }

        private IEnumerable<string> RutasP2PSession()
        {
            yield return Path.Combine(TestUserDataDir, "user", "p2p_session.json");
            yield return Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                "Godot", "app_userdata", "WoldVirtualP2P3D", "p2p_session.json");
        }

        private async Task<bool> IniciarWebNodoExternoAsync()
        {
            try
            {
                if (_webNodoHelper != null && !_webNodoHelper.HasExited)
                    return App.WebNodo.IsRunning;

                string exe = Environment.ProcessPath ?? "";
                if (string.IsNullOrWhiteSpace(exe) || !File.Exists(exe))
                    return false;

                string script = Path.Combine(AppContext.BaseDirectory, "webnodo", "fallback.py");
                string? srcActivo = GodotConfig.SrcActivo();
                if (!File.Exists(script) && srcActivo != null)
                    script = Path.Combine(srcActivo, "VSC#", "Visor3Ddesarrollo", "webnodo", "fallback.py");
                string python = GodotConfig.GetPythonExePath() ?? "";
                string pythonw = Path.Combine(Path.GetDirectoryName(python) ?? "", "pythonw.exe");
                if (File.Exists(pythonw)) python = pythonw;
                if (!File.Exists(python) || !File.Exists(script))
                    return false;

                string dirUsuario = Path.Combine(TestUserDataDir, "user");
                Directory.CreateDirectory(dirUsuario);
                string releasePortal = Path.Combine(dirUsuario, "webnodo_release.json");
                string sesion = Path.Combine(dirUsuario, "p2p_session.json");
                WebNodoService.GuardarReleasePortal(releasePortal);
                string relay = GuardarWebNodoRelay();

                _webNodoHelper = Process.Start(new ProcessStartInfo
                {
                    FileName = python,
                    Arguments = $"\"{script}\" --puerto 3030 --exe \"{exe}\" --release \"{releasePortal}\" --sesion \"{sesion}\" --relay \"{relay}\"",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                });

                for (int i = 0; i < 20; i++)
                {
                    await Task.Delay(300);
                    try
                    {
                        using var cliente = new TcpClient();
                        var tarea = cliente.ConnectAsync("127.0.0.1", 3030);
                        if (tarea.Wait(300) && cliente.Connected)
                        {
                            App.WebNodo.MarcarExterno(3030);
                            VisorLog.Info("[WebNodo] Portal auxiliar listo en http://localhost:3030/");
                            return true;
                        }
                    }
                    catch { }
                    if (_webNodoHelper != null && _webNodoHelper.HasExited) break;
                }
            }
            catch (Exception ex)
            {
                VisorLog.Info($"[WebNodo] No se pudo abrir el portal auxiliar: {ex.Message}");
            }
            return false;
        }

        private async void OnWebNodoClicked(object sender, RoutedEventArgs e)
        {            try
            {
                // Arrancar el servidor WebNodo embebido si no está corriendo
                if (!App.WebNodo.IsRunning)
                {
                    await Task.Run(() => App.WebNodo.Start());
                }
                if (!App.WebNodo.IsRunning)
                {
                    await IniciarWebNodoExternoAsync();
                }

                // Si el servidor no pudo iniciar, avisar al usuario
                if (!App.WebNodo.IsRunning)
                {
                    string err = App.WebNodo.StartError ?? "Error desconocido al enlazar el servidor local.";
                    MessageBox.Show($"WebNodo no pudo iniciarse en el puerto local ({App.WebNodo.ActivePort}):\n{err}",
                                    "WebNodo", MessageBoxButton.OK, MessageBoxImage.Warning);
                    return;
                }

                // Si ya hay túnel público efímero listo (ej. https://xxx.trycloudflare.com/)
                if (!string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl))
                {
                    string publicUrl = App.WebNodo.PublicTunnelUrl;
                    try { Clipboard.SetText(publicUrl); } catch { }

                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(publicUrl)
                    {
                        UseShellExecute = true
                    });

                    MessageBox.Show(
                        $"🌍 ¡Portal WebNodo Efímero de Sesión en línea!\n\n" +
                        $"URL Pública:\n{publicUrl}\n\n" +
                        $"✅ Enlace copiado al portapapeles.\n" +
                        $"Compártelo con cualquier amigo para que descargue el visor y se una a tu sesión en el metaverso 3D.",
                        "WebNodo Público Efímero",
                        MessageBoxButton.OK,
                        MessageBoxImage.Information);
                    return;
                }

                // Si aún no ha terminado de conectar el túnel público, abrir local y avisar
                string localUrl = $"http://localhost:{App.WebNodo.ActivePort}/";
                System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(localUrl)
                {
                    UseShellExecute = true
                });

                // Asegurar que el túnel efímero se esté generando
                _ = EstablecerTunelEfimeroAsync();

                MessageBox.Show(
                    $"🌐 Portal WebNodo abierto localmente en:\n{localUrl}\n\n" +
                    $"⏳ El túnel público efímero Cloudflare se está conectando en segundo plano...\n" +
                    $"En unos segundos el botón cambiará a '🌐 WebNodo (Online)' y la URL pública quedará lista y copiada al portapapeles.",
                    "WebNodo — Conectando túnel efímero",
                    MessageBoxButton.OK,
                    MessageBoxImage.Information);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"No se pudo abrir el portal WebNodo:\n{ex.Message}",
                                "WebNodo", MessageBoxButton.OK, MessageBoxImage.Warning);
            }
        }

        // ═══════════════════════════════════════════════════════════
        // TÚNEL PÚBLICO EFÍMERO para WebNodo (cloudflared → SSH reverso)
        // ═══════════════════════════════════════════════════════════
        private async Task EstablecerTunelEfimeroAsync()
        {
            await _semaforoTunelWebNodo.WaitAsync();
            try
            {
                await EstablecerTunelEfimeroCoreAsync();
            }
            finally
            {
                _semaforoTunelWebNodo.Release();
            }
        }

        private async Task EstablecerTunelEfimeroCoreAsync()
        {
            _ultimoErrorTunelPublico = "";
            var fallosProveedor = new ConcurrentDictionary<string, string>(StringComparer.OrdinalIgnoreCase);

            // Idempotente: si ya hay un túnel activo con URL, no volver a levantarlo
            if (_tunnelProcess != null && !_tunnelProcess.HasExited && !string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl))
            {
                string pubUrl = App.WebNodo.PublicTunnelUrl;
                _urlPublica = pubUrl;
                _enlaceCompartible = EnlaceInvitacion(pubUrl);
                Dispatcher.Invoke(() =>
                {
                    TxtEstadoP2P.Text = "🌍 Túnel público activo";
                    GuardarP2PSessionConfig();
                    MostrarEnlacePublico(pubUrl);
                    BtnWebNodo.Content = "🌐 WebNodo (Online)";
                    BtnWebNodo.ToolTip = $"WebNodo público activo:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                    BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                        System.Windows.Media.Color.FromRgb(6, 78, 59));
                    BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                        System.Windows.Media.Color.FromRgb(34, 197, 94));
                    try { Clipboard.SetText(pubUrl); } catch { }
                });
                EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {pubUrl}");
                return;
            }

            try
            {
                // Barrido defensivo: si una ejecución anterior murió sin limpiar (p. ej. el
                // usuario "finalizó la tarea" desde el Administrador de tareas), aquí matamos
                // el cloudflared/ssh huérfano antes de crear uno nuevo.
                TunnelProcessRegistry.BarrerHuerfano(TunelWebNodoSlot);

                // Asegurar que WebNodo está activo antes de levantar el túnel
                if (!App.WebNodo.IsRunning)
                {
                    App.WebNodo.Start();
                }

                int webPort = App.WebNodo.ActivePort;
                string proveedorDeseado = Environment.GetEnvironmentVariable("WVP_TUNNEL_PROVIDER") ?? "";

                // Opción 1: cloudflared (si no se forzó "ssh")
                string? cfExe = proveedorDeseado.Equals("ssh", StringComparison.OrdinalIgnoreCase)
                    ? null
                    : await BuscarODescargarCloudflaredAsync(CancellationToken.None);
                if (cfExe != null)
                {
                    System.Diagnostics.Debug.WriteLine($"[Tunel] Probando cloudflared en puerto {webPort}...");
                    var res = await TryRunProcessTunnelAsync(
                        cfExe,
                        $"tunnel --url http://127.0.0.1:{webPort} --http-host-header 127.0.0.1:{webPort} --no-autoupdate",
                        @"https://[\w\-]+\.trycloudflare\.com",
                        12000,
                        CancellationToken.None,
                        detalle => fallosProveedor["Cloudflare"] = detalle);
                    if (res != null && !string.IsNullOrEmpty(res.Url))
                    {
                        _tunnelProcess = res.Process;
                        TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
                        string pubUrl = res.Url;
                        Dispatcher.Invoke(() =>
                        {
                            TxtEstadoP2P.Text = "🌍 Túnel público activo";
                            App.WebNodo.PublicTunnelUrl = pubUrl;
                            GuardarP2PSessionConfig(); // Refrescar config con la URL del túnel
                            MostrarEnlacePublico(pubUrl);
                            BtnWebNodo.Content = "🌐 WebNodo (Online)";
                            BtnWebNodo.ToolTip = $"WebNodo público activo:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                            BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(6, 78, 59));
                            BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(34, 197, 94));
                            try { Clipboard.SetText(pubUrl); } catch { }
                        });
                        EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {pubUrl}");
                        return;
                    }
                }
                else
                {
                    fallosProveedor["Cloudflare"] = "No se pudo localizar o ejecutar cloudflared.exe.";
                }

                // Opción 2: SSH reverso (serveo.net / localhost.run)
                string sshExe = @"C:\Windows\System32\OpenSSH\ssh.exe";
                if (!File.Exists(sshExe)) sshExe = "ssh";

                var candidates = new[]
                {
                    new { Name = "localhost.run", Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ConnectTimeout=15 -R 80:127.0.0.1:{webPort} nokey@localhost.run", Pat = @"https://[\w\-]+\.lhr\.life" },
                    new { Name = "serveo.net", Args = $"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 -o ConnectTimeout=15 -R 80:127.0.0.1:{webPort} serveo.net", Pat = @"https://[\w\-]+\.serveo\.net" }
                };

                foreach (var c in candidates)
                {
                    System.Diagnostics.Debug.WriteLine($"[Tunel] Probando {c.Name} en puerto {webPort}...");
                    var res = await TryRunProcessTunnelAsync(
                        sshExe, c.Args, c.Pat, 23000, CancellationToken.None,
                        detalle => fallosProveedor[c.Name] = detalle);
                    if (res != null && !string.IsNullOrEmpty(res.Url))
                    {
                        _tunnelProcess = res.Process;
                        TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
                        string pubUrl = res.Url;
                        Dispatcher.Invoke(() =>
                        {
                            TxtEstadoP2P.Text = $"🌍 Túnel público ({c.Name})";
                            App.WebNodo.PublicTunnelUrl = pubUrl;
                            GuardarP2PSessionConfig(); // Refrescar config con la URL del túnel
                            MostrarEnlacePublico(pubUrl);
                            BtnWebNodo.Content = "🌐 WebNodo (Online)";
                            BtnWebNodo.ToolTip = $"WebNodo público ({c.Name}):\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                            BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(6, 78, 59));
                            BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                                System.Windows.Media.Color.FromRgb(34, 197, 94));
                            try { Clipboard.SetText(pubUrl); } catch { }
                        });
                        EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {pubUrl}");
                        return;
                    }
                }

                Dispatcher.Invoke(() =>
                {
                    string detalle = fallosProveedor.IsEmpty
                        ? "No se recibió respuesta de cloudflared ni de los proveedores SSH."
                        : string.Join(" · ", fallosProveedor.Select(kv => $"{kv.Key}: {kv.Value}"));
                    _ultimoErrorTunelPublico = detalle;
                    TxtEstadoP2P.Text = $"🔴 Túnel no disponible: {detalle}";
                });
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                System.Diagnostics.Debug.WriteLine($"[Tunel] Error: {ex.Message}");
            }
        }

        /// <summary>
        /// Detiene de forma forzosa y limpia el proceso del túnel del portal (cloudflared/ssh):
        /// mata todo su árbol de procesos y olvida su PID persistido. Idempotente.
        /// </summary>
        private void DetenerTunelWebNodo()
        {
            TunnelProcessRegistry.MatarYOlvidar(TunelWebNodoSlot, _tunnelProcess);
            _tunnelProcess = null;
        }

        private async Task<Visor3D.Services.P2PIPFS.EphemeralTunnelResult?> TryRunProcessTunnelAsync(
            string exe, string args, string urlPattern, int timeoutMs, CancellationToken token,
            Action<string>? onDiagnostic = null)
        {
            return await Visor3D.Services.P2PIPFS.EphemeralTunnelRunner.StartAsync(
                exe, args, urlPattern, timeoutMs, token, onDiagnostic);
        }

        private async Task<string?> BuscarODescargarCloudflaredAsync(CancellationToken token)
        {
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string appBase = AppDomain.CurrentDomain.BaseDirectory;
            string localAppDataWold = Path.Combine(localApp, "WoldVirtualP2P3D");
            string tempDir = Path.GetTempPath();
            string? cloudflaredConfigurado = Environment.GetEnvironmentVariable("CLOUDFLARED_EXE");

            string[] candidateLocations = {
                cloudflaredConfigurado ?? "",
                "cloudflared",
                Path.Combine(appBase, "cloudflared.exe"),
                Path.Combine(localAppDataWold, "cloudflared.exe"),
                Path.Combine(tempDir, "cloudflared.exe"),
                Path.Combine(localApp, "Programs", "cloudflared", "cloudflared.exe"),
                Path.Combine(progFiles, "Cloudflare", "cloudflared.exe"),
                @"C:\ProgramData\chocolatey\bin\cloudflared.exe",
                Path.Combine(localApp, "Microsoft", "WinGet", "Links", "cloudflared.exe")
            };

            foreach (var loc in candidateLocations)
            {
                try
                {
                    if (loc == "cloudflared" || File.Exists(loc))
                    {
                        using var test = Process.Start(new ProcessStartInfo
                        {
                            FileName = loc,
                            Arguments = "--version",
                            UseShellExecute = false,
                            RedirectStandardOutput = true,
                            RedirectStandardError = true,
                            CreateNoWindow = true
                        });
                        if (test != null && test.WaitForExit(3000) && test.ExitCode == 0)
                            return loc;
                    }
                }
                catch { }
            }

            // Descargar cloudflared si no está instalado (a LocalAppData para asegurar permisos de escritura)
            try
            {
                Directory.CreateDirectory(localAppDataWold);
                string downloadTarget = Path.Combine(localAppDataWold, "cloudflared.exe");

                const string cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe";
                using var dl = HttpClientesVisor.Obtener(
                    TimeSpan.FromMinutes(3), userAgent: "WoldVirtualP2P/1.0");
                using var resp = await dl.GetAsync(cfUrl, HttpCompletionOption.ResponseHeadersRead, token);
                if (resp.IsSuccessStatusCode)
                {
                    await using var fs = File.Create(downloadTarget);
                    await resp.Content.CopyToAsync(fs, token);
                    return downloadTarget;
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[Cloudflare-Download] {ex.Message}");
            }

            return null;
        }

        /// <summary>
        /// Polling para detectar solicitudes de validación de túnel SSH desde LucIA (Godot).
        /// Cuando Godot crea tunel_solicitud.json, se muestra diálogo de confirmación al usuario.
        /// </summary>
        private void PollSolicitudValidacionTunel()
        {
            if (_validacionTunelEnCurso || string.IsNullOrEmpty(_rutaDatosGodot))
                return;

            var rutaSolicitud = Path.Combine(_rutaDatosGodot, "tunel_solicitud.json");
            if (!File.Exists(rutaSolicitud))
                return;

            try
            {
                var json = File.ReadAllText(rutaSolicitud);
                var datos = System.Text.Json.JsonDocument.Parse(json);
                var accion = datos.RootElement.GetProperty("accion").GetString();

                if (accion == "iniciar_tunel_ssh")
                {
                    _validacionTunelEnCurso = true;
                    File.Delete(rutaSolicitud);  // Eliminar solicitud procesada

                    // Mostrar diálogo de confirmación manual
                    Dispatcher.Invoke(() => MostrarDialogoConfirmacionTunel());
                }
                else if (accion == "conectar")
                {
                    // Botón «CONECTAR» de la oficina de LucIA: valida la conexión
                    // y levanta el túnel sin diálogo adicional.
                    _validacionTunelEnCurso = true;
                    File.Delete(rutaSolicitud);
                    Dispatcher.Invoke(() => TxtEstadoP2P.Text = "🔗 Validando conexión con LucIA…");
                    Dispatcher.BeginInvoke(new Action(() => { _ = ConectarOficinaAsync(); }));
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[PollValidacion] Error: {ex.Message}");
            }
        }

        // ══════════════════════════════════════════════════════════════════
        // IPC DAO — procesa las llamadas de ServicioConexionModular.gd
        // El Godot escribe .req en wvp-ipc/requests/ y espera .res en
        // wvp-ipc/responses/. El visor actúa como servidor DAO en memoria.
        // ══════════════════════════════════════════════════════════════════

        // Sesión DAO en memoria: nick → {id, nick, avatar, lastSeen}
        private readonly System.Collections.Concurrent.ConcurrentDictionary<string, System.Text.Json.JsonElement>
            _daoDaoMiembros = new(StringComparer.OrdinalIgnoreCase);
        private readonly System.Collections.Concurrent.ConcurrentDictionary<string, string>
            _daoTokens = new(StringComparer.OrdinalIgnoreCase);    // token → nick
        private CancellationTokenSource? _ctsIpcDao;

        /// <summary>
        /// v2.9.4: Inicia el bucle en segundo plano para procesar llamadas IPC de Godot en 100 ms.
        /// </summary>
        private void IniciarBucleIpcDao()
        {
            if (_ctsIpcDao != null) return;
            _ctsIpcDao = new CancellationTokenSource();
            var token = _ctsIpcDao.Token;
            Task.Run(async () =>
            {
                while (!token.IsCancellationRequested)
                {
                    try
                    {
                        PollIpcDao();
                    }
                    catch { }
                    try { await Task.Delay(100, token); } catch { }
                }
            }, token);
        }

        /// <summary>
        /// v2.9.4: Polling del buzón IPC que usa ServicioConexionModular.gd.
        /// Lee cada .req, despacha la acción DAO en memoria y escribe la .res.
        /// </summary>
        private void PollIpcDao()
        {
            try
            {
                // Calcular raíz IPC del mismo modo que el GDScript:
                // $WVP_IPC_DIR o <godot_userdata>/wvp-ipc
                string ipcDir = Environment.GetEnvironmentVariable("WVP_IPC_DIR") ?? "";
                if (string.IsNullOrWhiteSpace(ipcDir))
                {
                    string rutaGodot = !string.IsNullOrEmpty(_rutaDatosGodot) ? _rutaDatosGodot : PerfilUsuario.GodotUserDataDir;
                    if (!string.IsNullOrEmpty(rutaGodot))
                        ipcDir = Path.Combine(rutaGodot, "wvp-ipc");
                }
                if (string.IsNullOrWhiteSpace(ipcDir)) return;

                string reqDir = Path.Combine(ipcDir, "requests");
                string resDir = Path.Combine(ipcDir, "responses");
                if (!Directory.Exists(reqDir)) return;
                Directory.CreateDirectory(resDir);

                foreach (string reqFile in Directory.GetFiles(reqDir, "*.req"))
                {
                    try
                    {
                        string json = File.ReadAllText(reqFile);
                        var doc = System.Text.Json.JsonDocument.Parse(json);
                        string id     = doc.RootElement.TryGetProperty("id",     out var jId)     ? jId.GetString() ?? "" : "";
                        string method = doc.RootElement.TryGetProperty("method", out var jMethod) ? jMethod.GetString() ?? "" : "";
                        string path   = doc.RootElement.TryGetProperty("path",   out var jPath)   ? jPath.GetString() ?? "" : "";
                        var    body   = doc.RootElement.TryGetProperty("body",   out var jBody)   ? jBody : default;

                        // Eliminar la petición antes de procesarla para no procesarla dos veces
                        try { File.Delete(reqFile); } catch { }

                        object? responseBody = ProcesarLlamadaDao(method, path, body);
                        int     status       = responseBody != null ? 200 : 404;

                        string resJson = System.Text.Json.JsonSerializer.Serialize(new
                        {
                            id,
                            status,
                            body = responseBody ?? (object)new { error = "Ruta DAO no reconocida." }
                        });

                        string resFile = Path.Combine(resDir, id + ".res");
                        string tmpFile = resFile + ".tmp";
                        File.WriteAllText(tmpFile, resJson);
                        try
                        {
                            File.Move(tmpFile, resFile, overwrite: true);
                        }
                        catch
                        {
                            File.Copy(tmpFile, resFile, overwrite: true);
                            try { File.Delete(tmpFile); } catch { }
                        }
                    }
                    catch (Exception exReq)
                    {
                        System.Diagnostics.Debug.WriteLine($"[IpcDao] Error procesando {reqFile}: {exReq.Message}");
                        try { File.Delete(reqFile); } catch { }
                    }
                }
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[IpcDao] Error general: {ex.Message}");
            }
        }

        /// <summary>
        /// Despacha una llamada IPC del ServicioConexionModular y devuelve el body de respuesta.
        /// </summary>
        private object? ProcesarLlamadaDao(string method, string path, System.Text.Json.JsonElement body)
        {
            // POST /api/session/connect  → genera token, registra nick básico
            if (method == "POST" && path == "/api/session/connect")
            {
                string nick = body.ValueKind != System.Text.Json.JsonValueKind.Undefined
                    ? (body.TryGetProperty("nick", out var jn) ? jn.GetString() ?? "Vecino" : "Vecino")
                    : "Vecino";
                string token = Guid.NewGuid().ToString("N");
                _daoTokens[token] = nick;
                // Pre-registrar el miembro con la URL del túnel activo
                string url = _urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "";
                _daoDaoMiembros[nick] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                    System.Text.Json.JsonSerializer.Serialize(new
                    {
                        id    = Guid.NewGuid().ToString("N")[..8],
                        nick,
                        avatar = "",
                        url,
                        lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                    }));
                Console.WriteLine($"[IpcDao] Sesión conectada: nick={nick} token={token[..8]}…");
                return new { token, nick, url };
            }

            // POST /api/dao/register  → registra avatar y confirma miembro
            if (method == "POST" && path == "/api/dao/register")
            {
                string token  = body.TryGetProperty("token",  out var jt) ? jt.GetString() ?? "" : "";
                string nick   = body.TryGetProperty("nick",   out var jn) ? jn.GetString() ?? "" : "";
                string avatar = body.TryGetProperty("avatar", out var ja) ? ja.GetString() ?? "" : "";
                if (!_daoTokens.TryGetValue(token, out string? nickToken))
                    nickToken = nick;
                string url = _urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "";
                var miembro = new
                {
                    id       = Guid.NewGuid().ToString("N")[..8],
                    nick     = nickToken,
                    avatar,
                    url,
                    lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                };
                _daoDaoMiembros[nickToken] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                    System.Text.Json.JsonSerializer.Serialize(miembro));
                Console.WriteLine($"[IpcDao] Miembro registrado: {nickToken} avatar={avatar}");
                Dispatcher.InvokeAsync(() =>
                {
                    TxtEstadoP2P.Text = $"🟢 DAO: {_daoDaoMiembros.Count} vecino(s) en línea";
                });
                return new { miembro };
            }

            // GET /api/dao/members  → lista todos los miembros activos
            if (method == "GET" && path == "/api/dao/members")
            {
                long ahora = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
                // Expirar miembros sin heartbeat en más de 60 segundos
                foreach (var kv in _daoDaoMiembros)
                {
                    if (kv.Value.TryGetProperty("lastSeen", out var ls) &&
                        ahora - ls.GetInt64() > 60)
                        _daoDaoMiembros.TryRemove(kv.Key, out _);
                }
                return _daoDaoMiembros.Values.ToArray();
            }

            // POST /api/dao/heartbeat  → renueva presencia
            if (method == "POST" && path == "/api/dao/heartbeat")
            {
                string id = body.TryGetProperty("id", out var ji) ? ji.GetString() ?? "" : "";
                // Actualizar lastSeen del miembro con ese id
                foreach (var kv in _daoDaoMiembros.ToArray())
                {
                    if (kv.Value.TryGetProperty("id", out var kId) && kId.GetString() == id)
                    {
                        string nick   = kv.Value.TryGetProperty("nick",   out var kn) ? kn.GetString() ?? "" : kv.Key;
                        string avatar = kv.Value.TryGetProperty("avatar", out var ka) ? ka.GetString() ?? "" : "";
                        string url    = _urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "";
                        _daoDaoMiembros[kv.Key] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                            System.Text.Json.JsonSerializer.Serialize(new { id, nick, avatar, url, lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds() }));
                        break;
                    }
                }
                return new { ok = true };
            }

            return null;
        }

        /// <summary>
        /// Muestra diálogo de confirmación al usuario antes de iniciar el túnel SSH.
        /// </summary>
        private void MostrarDialogoConfirmacionTunel()
        {
            var resultado = MessageBox.Show(
                "LucIA solicita validar tu conexión mediante un túnel SSH efímero.\n\n" +
                "Esto permitirá que otros usuarios se conecten a tu sesión de forma segura.\n\n" +
                "¿Deseas iniciar el túnel SSH?",
                "Validación de conexión - LucIA",
                MessageBoxButton.YesNo,
                MessageBoxImage.Question
            );

            if (resultado == MessageBoxResult.Yes)
            {
                Task.Run(async () => await IniciarTunelSSHManual());
            }
            else
            {
                // Usuario rechazó: escribir resultado de error
                EscribirResultadoValidacion(false, "Usuario rechazó el túnel SSH");
                _validacionTunelEnCurso = false;
            }
        }

        /// <summary>
        /// Conexión solicitada desde el botón CONECTAR de la oficina de LucIA.
        /// Levanta el túnel efímero de WebNodo y devuelve el resultado a Godot.
        /// </summary>
        private async Task ConectarOficinaAsync()
        {
            try
            {
                await EstablecerTunelEfimeroAsync();
                string url = !string.IsNullOrWhiteSpace(_urlPublica)
                    ? _urlPublica
                    : (App.WebNodo.PublicTunnelUrl ?? (_p2pServicio != null ? _p2pServicio.UrlPublicaPropia : null) ?? "");
                bool ok = !string.IsNullOrWhiteSpace(url);
                _urlPublica = url;
                _enlaceCompartible = EnlaceInvitacion(url);
                string mensaje = ok
                    ? $"Túnel WebNodo activo: {url}"
                    : $"No se pudo activar el túnel WebNodo. {_ultimoErrorTunelPublico}".Trim();
                EscribirResultadoValidacion(ok, mensaje);
                Dispatcher.Invoke(() =>
                {
                    TxtEstadoP2P.Text = ok ? $"🟢 Conectado · {url}" : $"🔴 {mensaje}";
                    if (ok) MostrarEnlacePublico(url);
                });
            }
            catch (Exception ex)
            {
                EscribirResultadoValidacion(false, $"Error al conectar: {ex.Message}");
            }
            finally
            {
                _validacionTunelEnCurso = false;
            }
        }

        /// <summary>
        /// Inicia el túnel SSH efímero usando P2PTunnelManager.
        /// </summary>
        private async Task IniciarTunelSSHManual()
        {
            try
            {
                // Iniciar el servicio P2P si no está activo
                if (_p2pServicio == null)
                {
                    _p2pServicio = new RedP2P.RedP2PServicio("LucIA-Host", 7890);
                    await _p2pServicio.IniciarAsync();
                }

                // Esperar a que el túnel esté activo
                var timeout = TimeSpan.FromSeconds(30);
                var inicio = DateTime.UtcNow;

                while (_p2pServicio.TunnelActivo == false && DateTime.UtcNow - inicio < timeout)
                {
                    await Task.Delay(500);
                }

                if (_p2pServicio.TunnelActivo)
                {
                    // Escribir resultado exitoso
                    EscribirResultadoValidacion(true, "Túnel SSH iniciado correctamente");
                    Dispatcher.Invoke(() =>
                    {
                        TxtEstadoP2P.Text = $"🟢 Túnel SSH activo: {_p2pServicio.UrlPublicaPropia}";
                    });
                }
                else
                {
                    EscribirResultadoValidacion(false, "Timeout: no se pudo establecer el túnel SSH");
                }
            }
            catch (Exception ex)
            {
                EscribirResultadoValidacion(false, $"Error al iniciar túnel: {ex.Message}");
            }
            finally
            {
                _validacionTunelEnCurso = false;
            }
        }

        /// <summary>
        /// Escribe el resultado de la validación en validacion_resultado.json para que Godot lo lea.
        /// </summary>
        private void EscribirResultadoValidacion(bool exito, string mensaje)
        {
            try
            {
                if (string.IsNullOrEmpty(_rutaDatosGodot))
                    return;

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
                    enlace = enlaceFinal,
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
    }
}
