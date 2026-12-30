using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Layout;
using Visor3D.Chat;
using Visor3D.Linux;
using Visor3D.Services;

namespace Visor3D.Linux.Vistas
{
    public sealed partial class VentanaPrincipal
    {
        private readonly StackPanel _chatMensajes = Interfaz.Vertical(4);
        private readonly ScrollViewer _chatScroll = new()
        {
            Height = 260,
            HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
        };
        private readonly TextBlock _txtChatEstado = Interfaz.T("Chat desconectado.", 14, Interfaz.Suave, true);
        private readonly TextBlock _txtMiCodigo = Interfaz.T("—", 16, Interfaz.Acento, true);
        private readonly TextBlock _txtPrivado = Interfaz.Parrafo("Mensajes para todos los presentes.", Interfaz.Suave, 12);
        private readonly StackPanel _panelPresentes = Interfaz.Vertical(3);
        private readonly StackPanel _panelAmigos = Interfaz.Vertical(3);
        private readonly StackPanel _panelSolicitudes = Interfaz.Vertical(3);
        private readonly Dictionary<int, string> _presentes = new();
        private readonly Dictionary<int, bool> _estadoPares = new();

        private TextBox _chatEntrada = null!;
        private TextBox _chatCodigoAmigo = null!;
        private bool _chatConectando;
        private DateTime _chatProximoIntento = DateTime.MinValue;
        private string _chatPrivadoUid = "";
        private string _chatPrivadoNombre = "";

        private Control ConstruirChat()
        {
            _chatEntrada = Interfaz.Campo("Escribe un mensaje…", "", 560);
            _chatCodigoAmigo = Interfaz.Campo("Código de amigo (WPV-…)", "", 300);

            _chatScroll.Content = _chatMensajes;

            var sesion = Interfaz.Tarjeta(Interfaz.Vertical(
                8,
                Interfaz.T("Chat del metaverso", 17, Interfaz.Texto, true),
                Interfaz.Parrafo(
                    "Texto entre los visores conectados al mismo mundo. El anfitrión retransmite a través del " +
                    "túnel, así que no hace falta abrir puertos. Voz y webcam no están disponibles en Linux.",
                    Interfaz.Suave, 12),
                _txtChatEstado,
                Interfaz.Horizontal(10,
                    Interfaz.T("Tu código:", 13, Interfaz.Suave),
                    _txtMiCodigo,
                    Interfaz.Boton("Copiar", () => Copiar(ChatProtocol.BuildFriendCode(_uuid)))),
                _panelPresentes));

            var mensajes = Interfaz.Tarjeta(Interfaz.Vertical(
                8,
                _chatScroll,
                _txtPrivado,
                Interfaz.Horizontal(10,
                    _chatEntrada,
                    Interfaz.Boton("Enviar", EnviarMensaje, principal: true),
                    Interfaz.Boton("Volver a todos", () =>
                    {
                        _chatPrivadoUid = "";
                        _chatPrivadoNombre = "";
                        _txtPrivado.Text = "Mensajes para todos los presentes.";
                        _txtPrivado.Foreground = Interfaz.Suave;
                        RefrescarAmigos();
                    }))));

            var amigos = Interfaz.Tarjeta(Interfaz.Vertical(
                8,
                Interfaz.T("Amigos", 16, Interfaz.Texto, true),
                Interfaz.Parrafo(
                    "Cada cuenta tiene un código único. Añade el de tu amigo: la solicitud viaja por el chat " +
                    "y ambos podréis escribir en privado.", Interfaz.Suave, 12),
                Interfaz.Horizontal(10,
                    _chatCodigoAmigo,
                    Interfaz.Boton("Enviar solicitud", EnviarSolicitudAmistad)),
                Interfaz.T("Solicitudes recibidas", 14, Interfaz.Texto, true),
                _panelSolicitudes,
                Interfaz.T("Tus amigos", 14, Interfaz.Texto, true),
                _panelAmigos));

            return Interfaz.Vertical(12, sesion, mensajes, amigos);
        }

        private void IniciarChat()
        {
            if (!_dentro) return;

            DetenerChat();

            try
            {
                _amigos = FriendsStore.Load(_uuid);
            }
            catch (Exception ex)
            {
                _amigos = null;
                VisorLog.Warn($"[chat] No se pudo cargar la lista de amigos: {ex.Message}");
            }

            try
            {
                _relay = new ChatRelayServer();
                _relay.Log += mensaje => VisorLog.Info($"[chat] {mensaje}");
                bool ok = _relay.Start(Visor3D.RedP2P.ConfigRed.PuertoChat, Visor3D.RedP2P.ConfigRed.RangoChat);
                VisorLog.Info(ok
                    ? $"[chat] Relay local escuchando en el puerto {_relay.Port}."
                    : "[chat] Sin relay local: este visor sólo podrá unirse como invitado.");
            }
            catch (Exception ex)
            {
                _relay = null;
                VisorLog.Warn($"[chat] Relay local no disponible: {ex.Message}");
            }

            _portal.ChatEnabled = _relay?.IsRunning == true;
            _portal.ChatLocalPort = _relay?.IsRunning == true ? _relay!.Port : 0;

            _txtMiCodigo.Text = ChatProtocol.BuildFriendCode(_uuid);
            _txtChatEstado.Text = "Conectando al chat…";
            _txtChatEstado.Foreground = Interfaz.Aviso;
            _chatProximoIntento = DateTime.MinValue;

            RefrescarAmigos();
            _ = ConectarChatAsync();
        }

        private void DetenerChat()
        {
            try { _amigos?.Guardar(); } catch { /* intencional: guardado de amigos; best-effort */ }
            _amigos = null;

            var cliente = _chat;
            _chat = null;
            try { cliente?.Dispose(); } catch { /* intencional: dispose del cliente; defensivo */ }

            try { _relay?.Dispose(); } catch { /* intencional: dispose del relay; defensivo */ }
            _relay = null;

            _portal.ChatEnabled = false;
            _portal.ChatLocalPort = 0;

            _presentes.Clear();
            _estadoPares.Clear();
            _chatPrivadoUid = "";
            _chatPrivadoNombre = "";
            _chatConectando = false;

            _chatMensajes.Children.Clear();
            _panelPresentes.Children.Clear();
            _panelAmigos.Children.Clear();
            _panelSolicitudes.Children.Clear();
            _txtMiCodigo.Text = "—";
            _txtChatEstado.Text = "Chat desconectado.";
            _txtChatEstado.Foreground = Interfaz.Suave;
            _txtPrivado.Text = "Mensajes para todos los presentes.";
            _txtPrivado.Foreground = Interfaz.Suave;
        }

        /// <summary>
        /// Mantiene el chat conectado: si se cae la conexión, reintenta cada 5 s.
        /// Lo llama el latido de la ventana.
        /// </summary>
        private void MantenerChatSesion()
        {
            if (!_dentro) return;
            if (_chat is { IsConnected: true }) return;
            if (DateTime.UtcNow < _chatProximoIntento) return;
            _ = ConectarChatAsync();
        }

        private string ResolverEndpointChat()
        {
            int puertoLocal = _relay?.Port ?? Visor3D.RedP2P.ConfigRed.PuertoChat;
            string destino = (_destino ?? "").Trim();
            if (destino.Length == 0) return $"ws://127.0.0.1:{puertoLocal}/chat";

            if (Uri.TryCreate(destino, UriKind.Absolute, out Uri? uri) &&
                (uri.Scheme == Uri.UriSchemeHttp || uri.Scheme == Uri.UriSchemeHttps))
            {
                string esquema = uri.Scheme == Uri.UriSchemeHttps ? "wss" : "ws";
                string token = LanzadorMundo.ExtraerInvitacion(destino);
                string consulta = token.Length == 0 ? "" : $"?invitacion={Uri.EscapeDataString(token)}";
                return $"{esquema}://{uri.Authority}/chat{consulta}";
            }

            // IP de la red local: el relay del anfitrión escucha en 8920.
            if (LanzadorMundo.TryParsearDestino(destino, out string host, out _))
                return $"ws://{host}:8920/chat";

            return $"ws://127.0.0.1:{puertoLocal}/chat";
        }

        private async Task ConectarChatAsync()
        {
            if (!_dentro || _chatConectando) return;

            string endpoint = ResolverEndpointChat();
            var actual = _chat;
            if (actual is { IsConnected: true } &&
                string.Equals(actual.EndPoint, endpoint, StringComparison.OrdinalIgnoreCase))
                return;

            _chatConectando = true;
            try
            {
                if (actual != null)
                {
                    _chat = null;
                    try { actual.Dispose(); } catch { /* intencional: dispose del cliente previo; defensivo */ }
                }

                _presentes.Clear();
                _estadoPares.Clear();
                RefrescarPresentes();

                var cliente = new ChatClient(_nick, _uuid);
                SuscribirEventosChat(cliente);
                _chat = cliente;

                VisorLog.Info($"[chat] Conectando a {endpoint}…");
                bool ok = await cliente.ConnectAsync(endpoint).ConfigureAwait(false);
                if (!ok)
                {
                    if (ReferenceEquals(_chat, cliente)) _chat = null;
                    try { cliente.Dispose(); } catch { /* intencional: dispose tras fallo de conexión; defensivo */ }
                    _chatProximoIntento = DateTime.UtcNow.AddSeconds(5);
                    EnUi(() =>
                    {
                        _txtChatEstado.Text = "Sin conexión con el anfitrión del chat; reintentando…";
                        _txtChatEstado.Foreground = Interfaz.Mal;
                    });
                    return;
                }

                _chatProximoIntento = DateTime.MinValue;
            }
            catch (Exception ex)
            {
                VisorLog.Warn($"[chat] Error al conectar: {ex.Message}");
                _chatProximoIntento = DateTime.UtcNow.AddSeconds(5);
            }
            finally
            {
                _chatConectando = false;
            }
        }

        private void SuscribirEventosChat(ChatClient cliente)
        {
            cliente.Connected += _ => EnUi(() =>
            {
                _txtChatEstado.Text = "Chat conectado.";
                _txtChatEstado.Foreground = Interfaz.Bien;
                AnadirMensajeSistema("Conectado al chat del metaverso.");
            });

            cliente.Disconnected += motivo => EnUi(() =>
            {
                _presentes.Clear();
                _estadoPares.Clear();
                RefrescarPresentes();
                _txtChatEstado.Text = "Chat desconectado; reintentando…";
                _txtChatEstado.Foreground = Interfaz.Mal;
                AnadirMensajeSistema($"Chat desconectado ({motivo}).");
                _chatProximoIntento = DateTime.UtcNow.AddSeconds(5);
            });

            cliente.TextReceived += (id, nombre, texto) => EnUi(() =>
            {
                bool propio = id == (_chat?.MyId ?? -1);
                AnadirMensajeChat(propio ? "Tú" : ChatProtocol.CleanName(nombre), texto,
                    propio ? Interfaz.Bien : Interfaz.Acento);
            });

            cliente.DirectMessageReceived += (uid, nombre, texto, _) => EnUi(() =>
            {
                if (_amigos != null && !_amigos.EsAmigo(uid))
                {
                    AnadirMensajeSistema($"{ChatProtocol.CleanName(nombre)} te escribió en privado; añádelo como amigo para responder.");
                    if (_amigos.TieneEntrante(uid)) return;
                    _amigos.AgregarEntrante(uid, nombre);
                    _amigos.Guardar();
                    RefrescarAmigos();
                    return;
                }

                AnadirMensajeChat($"{ChatProtocol.CleanName(nombre)} (privado)", texto, Interfaz.Aviso);
            });

            cliente.DirectMessageFailed += (_, motivo) => EnUi(() =>
                AnadirMensajeSistema($"No se pudo enviar el privado: {motivo}"));

