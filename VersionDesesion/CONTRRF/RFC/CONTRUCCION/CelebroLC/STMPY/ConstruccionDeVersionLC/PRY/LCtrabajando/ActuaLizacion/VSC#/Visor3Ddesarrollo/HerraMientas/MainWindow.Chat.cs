using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Visor3D.Chat;
using Visor3D.Services;

namespace Visor3D
{
    // Extraído de MainWindow.xaml.cs (R-05): chat de texto, voz y webcam,
    // presencia, amigos y mensajes privados. Movimiento mecánico sin cambios
    // de comportamiento; los campos compartidos siguen en el partial principal.
    public partial class MainWindow : Window
    {
        // ═══════════════════════════════════════════════════════════
        // CHAT DEL METAVERSO (texto + voz + webcam)
        // El anfitrión de la sesión retransmite; los invitados llegan a su
        // relay por el mismo túnel público del WebNodo (ruta /chat), así
        // que no hace falta un túnel adicional.
        // ═══════════════════════════════════════════════════════════

        private void IniciarChatSesion(string usuario, string uid)
        {
            DetenerChatSesion();

            _chatUsuario = ChatProtocol.CleanName(usuario);
            _chatUid = ChatProtocol.CleanUid(uid);
            if (_chatUid.Length == 0) _chatUid = ChatProtocol.BuildFallbackUid(_chatUsuario);
            try
            {
                _amigos = FriendsStore.Load(_chatUid);
            }
            catch (Exception ex)
            {
                _amigos = null;
                Log($"[Chat] No se pudo cargar la lista de amigos: {ex.Message}");
            }
            _chatActivo = true;
            _chatProximoIntento = DateTime.MinValue;

            _uidsEnLinea.Clear();
            _uidPorId.Clear();
            _reenviosAmistad.Clear();
            TxtMiCodigo.Text = ChatProtocol.BuildFriendCode(_chatUid);
            TxtEstadoAmigos.Text = "";
            RefrescarAmigos();

            try
            {
                _chatServer = new ChatRelayServer();
                _chatServer.Log += mensaje => Log($"[Chat] {mensaje}");
                if (_chatServer.Start(8920, 10))
                    Log($"[Chat] Relay local escuchando en el puerto {_chatServer.Port}.");
                else
                    Log("[Chat] No se pudo abrir el relay local; este visor solo podrá unirse como cliente.");
            }
            catch (Exception ex)
            {
                Log($"[Chat] Relay local no disponible: {ex.Message}");
                _chatServer = null;
            }

            App.WebNodo.ChatEnabled = _chatServer?.IsRunning == true;
            App.WebNodo.ChatLocalPort = _chatServer?.Port ?? 0;
            GuardarWebNodoRelay();

            _chatVoice = new ChatVoice();
            _chatVoice.MicFrame += OnMicrofonoChat;
            if (!_chatVoice.StartPlayback())
                Log($"[Chat] {_chatVoice.LastError}");

            _timerChat = new System.Windows.Threading.DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(2)
            };
            _timerChat.Tick += (s, e) => MantenerChatSesion();
            _timerChat.Start();

            ActualizarEstadoChat();
            _ = ConectarChatAsync();
        }

        private void DetenerChatSesion()
        {
            _chatActivo = false;

            foreach (var ventana in _ventanasPrivadas.Values.ToArray())
            {
                try { ventana.CerrarPorSesion(); } catch { }
            }
            _ventanasPrivadas.Clear();
            _privadosNoLeidos.Clear();
            _historialPrivado.Clear();
            _uidPorId.Clear();
            _uidsEnLinea.Clear();
            _reenviosAmistad.Clear();
            try { _amigos?.Guardar(); } catch { }
            _amigos = null;
            _chatUid = "";

            _timerChat?.Stop();
            _timerChat = null;

            var cliente = _chatClient;
            _chatClient = null;
            try { cliente?.Dispose(); } catch { }

            try { _chatWebcam?.Dispose(); } catch { }
            _chatWebcam = null;

            try { _chatVoice?.Dispose(); } catch { }
            _chatVoice = null;

            try { _chatServer?.Dispose(); } catch { }
            _chatServer = null;

            App.WebNodo.ChatEnabled = false;
            App.WebNodo.ChatLocalPort = 0;
            GuardarWebNodoRelay();

            _nombresChat.Clear();
            _tilesChat.Clear();
            _ultimoVideoChat.Clear();
            LimpiarTilesVideo(PanelVideos, MarcoCamLocal);
            ListaChat.Items.Clear();
            ImgCamLocal.Source = null;
            MarcoCamLocal.Visibility = Visibility.Collapsed;
            ActualizarFranjaVideos();
            BarraMic.Value = 0;

            _chatConectando = false;
            _chatNoLeidos = 0;
            _chatAbierto = false;
            PanelChat.Visibility = Visibility.Collapsed;
            ActualizarBotonChat();

            PanelAmigos.Visibility = Visibility.Collapsed;
            ListaAmigos.Children.Clear();
            ListaSolicitudes.Children.Clear();
            ListaEnSesion.Children.Clear();
            LblSolicitudes.Visibility = Visibility.Collapsed;
            LblEnSesion.Visibility = Visibility.Collapsed;
            TxtMiCodigo.Text = "—";
            TxtEstadoAmigos.Text = "";
            TxtCodigoAmigo.Clear();
            BtnAmigos.Content = "👥 Amigos";

            BtnChatMic.Content = "🎙 Voz";
            MarcarBotonChat(BtnChatMic, false);
            BtnChatCam.Content = "📷 Cámara";
            MarcarBotonChat(BtnChatCam, false);
            TxtChatEstado.Text = "Chat desconectado";
        }

        /// <summary>
        /// Decide a qué relay conectar: el local si este visor es el anfitrión
        /// de la sesión, o el del anfitrión a través de su URL pública
        /// (<c>wss://host/chat</c>, que el WebNodo enruta al relay).
        /// </summary>
        private string ResolverEndpointChat()
        {
            int puertoLocal = _chatServer?.Port ?? 8920;
            if (EsAnfitrionChat()) return $"ws://127.0.0.1:{puertoLocal}/chat";

            string anfitrion = !string.IsNullOrWhiteSpace(_hostSesionUrl)
                ? _hostSesionUrl
                : _urlAmigoPendiente;
            if (string.IsNullOrWhiteSpace(anfitrion))
                return $"ws://127.0.0.1:{puertoLocal}/chat";

            if (Uri.TryCreate(anfitrion, UriKind.Absolute, out Uri? uri) &&
                (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps))
            {
                string esquema = uri.Scheme == Uri.UriSchemeHttps ? "wss" : "ws";
                string token = TokenSesionP2P;
                string consulta = string.IsNullOrWhiteSpace(token)
                    ? ""
                    : $"?invitacion={Uri.EscapeDataString(token)}";
                return $"{esquema}://{uri.Authority}/chat{consulta}";
            }

            // IP o host:puerto de la red local: el relay del anfitrión escucha en 8920.
            if (TryParseConnectionTarget(anfitrion, out string host, out _))
                return $"ws://{host}:8920/chat";

            return $"ws://127.0.0.1:{puertoLocal}/chat";
        }

        /// <summary>
        /// True si este visor es el anfitrión raíz de la sesión: quien no recibió
        /// enlace de invitación, o quien Godot marcó como nuevo anfitrión tras una
        /// migración (su portal coincide con el último session_host.txt).
        /// </summary>
        private bool EsAnfitrionChat()
        {
            if (string.IsNullOrWhiteSpace(_urlAmigoPendiente)) return true;
            if (!string.IsNullOrWhiteSpace(_urlPublica) &&
                _hostSesionUrl.Equals(_urlPublica, StringComparison.OrdinalIgnoreCase))
                return true;

            try
            {
                string path = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D", "session_host.txt");
                if (!File.Exists(path) || File.GetLastWriteTimeUtc(path) < _arranqueUtc) return false;

                string actual = File.ReadAllText(path).Trim();
                return !string.IsNullOrWhiteSpace(_urlPublica) &&
                       actual.Equals(_urlPublica, StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return false;
            }
        }

        private async Task ConectarChatAsync()
        {
            if (!_chatActivo || _chatConectando) return;

            string endpoint = ResolverEndpointChat();
            var actual = _chatClient;
            if (actual != null && actual.IsConnected &&
                string.Equals(actual.EndPoint, endpoint, StringComparison.OrdinalIgnoreCase))
                return;

            _chatConectando = true;
            try
            {
                if (actual != null)
                {
                    _chatClient = null;
                    try { actual.Dispose(); } catch { }
                }

                // La presencia se limpia antes de crear el cliente: el saludo
                // `welcome` puede encolar `PeerJoined` antes que `Connected`, y
                // limpiar después borraría a los pares ya conectados.
                _uidPorId.Clear();
                _uidsEnLinea.Clear();
                _reenviosAmistad.Clear();
                ActualizarEstadoVentanasPrivadas();
                RefrescarAmigos();

                Log($"[Chat] Conectando a {endpoint}…");
                var cliente = new ChatClient(_chatUsuario, _chatUid);
                SuscribirEventosChat(cliente);
                _chatClient = cliente;

                bool ok = await cliente.ConnectAsync(endpoint);
                if (!ok)
                {
                    if (ReferenceEquals(_chatClient, cliente)) _chatClient = null;
                    try { cliente.Dispose(); } catch { }
                    _chatProximoIntento = DateTime.UtcNow.AddSeconds(5);
                    TxtChatEstado.Text = $"🔴 Sin conexión con el anfitrión del chat. Reintentando…";
                    return;
                }

                _chatProximoIntento = DateTime.MinValue;
                await cliente.SendStateAsync(_chatVoice?.IsMicOn == true, _chatWebcam?.IsRunning == true);
            }
            catch (Exception ex)
            {
                Log($"[Chat] Error al conectar: {ex.Message}");
                _chatProximoIntento = DateTime.UtcNow.AddSeconds(5);
            }
            finally
            {
                _chatConectando = false;
            }
        }

        private void SuscribirEventosChat(ChatClient cliente)
        {
            cliente.Connected += uri => Dispatcher.BeginInvoke(new Action(() =>
            {
                AgregarMensajeSistemaChat("Conectado al chat del metaverso.");
                ActualizarEstadoChat();
            }));

            cliente.Disconnected += motivo => Dispatcher.BeginInvoke(new Action(() =>
            {
                _chatVoice?.Reset();
                _uidPorId.Clear();
                _uidsEnLinea.Clear();
                _reenviosAmistad.Clear();
                ActualizarEstadoVentanasPrivadas();
                RefrescarAmigos();
                AgregarMensajeSistemaChat($"Chat desconectado ({motivo}). Reintentando…");
