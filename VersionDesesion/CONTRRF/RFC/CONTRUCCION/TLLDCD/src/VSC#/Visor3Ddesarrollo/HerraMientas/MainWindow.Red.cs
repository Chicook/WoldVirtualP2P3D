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
using System.Text.RegularExpressions;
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
using Visor3D.RedP2P.Tuneles;
using Visor3D.Seguridad;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;
using Visor3D.Update;

namespace Visor3D
{
    // Extraído de MainWindow.xaml.cs (R-05): red P2P, portal WebNodo, túneles
    // públicos, tokens de invitación, IPC de la DAO y validación de túneles.
    // Movimiento mecánico sin cambios de comportamiento.
    public partial class MainWindow : Window
    {
        private const int SaludTunelIntervaloSeg = 20;
        private const int SaludTunelFallosMax = 3;
        private const int SaludTunelAvisoDnsSeg = 60;
        private readonly RotadorTuneles _rotadorTunelWebNodo = new();
        private CancellationTokenSource? _ctsVigilanciaTunelWebNodo;
        private int _intentosReconexionTunelWebNodo;

        /// <summary>Backoff acotado con jitter para reconectar el WebNodo tras una caída.</summary>
        internal static TimeSpan EsperaReconexionTunelWebNodo(int intento)
        {
            if (intento < 1) intento = 1;
            double seg = Math.Min(30, 2 * Math.Pow(2, Math.Min(intento - 1, 5)));
            return CatalogoProveedoresTunel.ConJitter(TimeSpan.FromSeconds(seg));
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
                _puertosApiRedLan = lan.PuertosApi;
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
                string limpio = NormalizarUrlSesion(nuevo, out _, out _);
                if (string.IsNullOrWhiteSpace(limpio)) return;

                // Godot anuncia aquí al anfitrión de la sesión. Si el anuncio es este
                // mismo equipo (nuestro túnel público) tras migrar o reiniciar el
                // túnel, el anfitrión raíz somos nosotros: el enlace deja de apuntar
                // al anfitrión anterior. Si es una IP LAN propia (o loopback) se
                // ignora: un anfitrión local no puede migrar a cliente de sí mismo
                // o se queda sin isla.
                if (EsTunelPublicoPropio(limpio, _urlPublica))
                {
                    if (!_urlPublica.Equals(_hostSesionUrl, StringComparison.OrdinalIgnoreCase))
                    {
                        _hostSesionUrl = _urlPublica;
                        _enlaceCompartible = EnlaceInvitacion(_urlPublica);
                        AjustarBarraResponsive();
                        TxtUrlP2P.ToolTip = $"Anfitrión actual de la sesión:\n{_urlPublica}\n\nTu portal: {_urlPublica}";
                        Log($"[Migracion] Este nodo es el anfitrión de la sesión: {_urlPublica}");
                    }
                    return;
                }
                if (EsHostLocalPropio(limpio, _urlPublica)) return;
                if (limpio.Equals(_hostSesionUrl, StringComparison.OrdinalIgnoreCase)) return;

                _hostSesionUrl = limpio;
                // Sólo se actualiza el enlace de invitación. _urlAmigoPendiente no se
                // toca: eso decide el rol con el que arranca Godot y un anfitrión no
                // debe arrancar como cliente de su propio túnel.
                if (!string.IsNullOrEmpty(_urlPublica))
                    _enlaceCompartible = EnlaceInvitacion(_urlPublica);
                AjustarBarraResponsive();
                TxtUrlP2P.ToolTip = $"Anfitrión actual de la sesión:\n{limpio}\n\nTu portal: {_urlPublica}";
                Log($"[Migracion] Nuevo anfitrión de sesión: {limpio}");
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

        /// <summary>
        /// Detecta un cambio de anfitrión en <c>session_host.txt</c> y si este nodo
        /// es el nuevo anfitrión (su portal coincide con el host anunciado).
        /// </summary>
        internal static (bool Cambio, bool SoyNuevoAnfitrion, string NuevoHost) EvaluarMigracionHost(
            string? contenidoArchivo, string? hostSesionActual, string? urlPublicaPropia)
        {
            string limpio = NormalizarUrlSesion(contenidoArchivo ?? "", out _, out _);
            if (string.IsNullOrWhiteSpace(limpio)) return (false, false, "");

            string actualLimpio = NormalizarUrlSesion(hostSesionActual ?? "", out _, out _);
            if (limpio.Equals(actualLimpio, StringComparison.OrdinalIgnoreCase))
                return (false, false, limpio);

            string propiaLimpia = NormalizarUrlSesion(urlPublicaPropia ?? "", out _, out _);
            bool soyNuevoAnfitrion = !string.IsNullOrEmpty(propiaLimpia) &&
                                     limpio.Equals(propiaLimpia, StringComparison.OrdinalIgnoreCase);
            return (true, soyNuevoAnfitrion, limpio);
        }

        internal static string ConstruirEnlaceInvitacion(string baseUrl, string? hostSesionUrl, string? token)
        {
            string baseLimpia = (baseUrl ?? "").Trim().TrimEnd('/');
            if (string.IsNullOrWhiteSpace(baseLimpia)) return "";
            string hostLimpio = (hostSesionUrl ?? "").Trim().TrimEnd('/');
            var sb = new StringBuilder(baseLimpia);
            char sep = baseLimpia.Contains('?') ? '&' : '?';
            if (!string.IsNullOrWhiteSpace(hostLimpio) &&
                !hostLimpio.Equals(baseLimpia, StringComparison.OrdinalIgnoreCase))
            {
                sb.Append(sep).Append("host=").Append(Uri.EscapeDataString(hostLimpio));
                sep = '&';
            }
            if (!string.IsNullOrWhiteSpace(token))
                sb.Append(sep).Append("invitacion=").Append(Uri.EscapeDataString(token));
            return sb.ToString();
        }

        /// <summary>Sonda el portal HTTP con cota de tiempo y bytes; exige 2xx.</summary>
        internal static async Task<bool> RespondePortalHttpAsync(string url, CancellationToken token)
        {
            try
            {
                if (!UrlSegura.EsUrlHttpValida(url, out Uri? uri) || uri is null) return false;
                using var cts = CancellationTokenSource.CreateLinkedTokenSource(token);
                cts.CancelAfter(2200);
                using var http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(3));
                using var resp = await http.GetAsync(uri, HttpCompletionOption.ResponseHeadersRead, cts.Token)
                    .ConfigureAwait(false);
                if (!resp.IsSuccessStatusCode) return false;
                string body = await LimitesEntrada.LeerRespuestaAsync(resp.Content, 64 * 1024, cts.Token)
                    .ConfigureAwait(false);
                return body.Contains("\"online\"", StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return false;
            }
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

        /// <summary>
        /// Destino HTTP de la señal/control para un destino de sesión. Un destino LAN
        /// (<c>ip:puerto</c> de la baliza) apunta al WebSocket del mundo: la señal y el
        /// control se piden por HTTP a la API P2P del anfitrión (puerto <c>_API_</c> de
        /// la baliza, o el desplazado desde el puerto del mundo si no lo anuncia).
        /// </summary>
        private string UrlSenalDeDestino(string destino)
        {
            if (string.IsNullOrWhiteSpace(destino)) return destino;
            if (destino.Contains("://")) return destino;
            if (!TryParseConnectionTarget(destino, out string host, out int puertoMundo)) return destino;
            int puertoApi = _puertosApiRedLan.TryGetValue(host, out int pa)
                ? pa
                : ConfigRed.PuertoApiDesdePuertoMundo(puertoMundo);
            return $"http://{host}:{puertoApi}";
        }

        public static bool TryParseConnectionTarget(string input, out string host, out int port)
        {
            host = "";
            port = 8911; // WebSocket del motor Godot (TCP)
            if (string.IsNullOrWhiteSpace(input)) return false;

            string s = input.Trim().Trim('"', '\'');
            if (s.StartsWith("http://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(7);
            else if (s.StartsWith("https://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(8);
            else if (s.StartsWith("wss://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(6);
            else if (s.StartsWith("ws://", StringComparison.OrdinalIgnoreCase)) s = s.Substring(5);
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

        /// <summary>True si el host es loopback (127.x, localhost, ::1): nunca es un par remoto.</summary>
        internal static bool EsLoopback(string? host)
        {
            string h = (host ?? "").Trim().Trim('"', '\'');
            if (h.Length == 0) return false;
            return h.Equals("localhost", StringComparison.OrdinalIgnoreCase) ||
                   h.Equals("::1", StringComparison.OrdinalIgnoreCase) ||
                   h.Equals("0.0.0.0", StringComparison.OrdinalIgnoreCase) ||
                   h.StartsWith("127.", StringComparison.Ordinal);
        }

        /// <summary>
        /// True si el host es el de nuestro propio túnel público: tras una migración o un
        /// reinicio del túnel, este nodo ES el anfitrión raíz y no un cliente de sí mismo.
        /// </summary>
        internal static bool EsTunelPublicoPropio(string? host, string? urlPublicaPropia)
        {
            if (string.IsNullOrWhiteSpace(host) || string.IsNullOrWhiteSpace(urlPublicaPropia)) return false;
            if (!TryParseConnectionTarget(urlPublicaPropia, out string hostPropio, out _) ||
                string.IsNullOrEmpty(hostPropio))
                return false;
            string h = host.Trim();
            if (TryParseConnectionTarget(h, out string parseado, out _) && !string.IsNullOrEmpty(parseado))
                h = parseado;
            return h.Equals(hostPropio, StringComparison.OrdinalIgnoreCase);
        }

        /// <summary>
        /// True si el valor (URL, host o ip:puerto) apunta a esta misma máquina: loopback,
        /// una IP LAN propia o nuestro túnel público. Lo que un anfitrión local anuncia
        /// sobre sí mismo nunca es una migración ni un destino remoto.
        /// </summary>
        internal static bool EsHostLocalPropio(string? valor, string? urlPublicaPropia, IEnumerable<string>? ipsPropias = null)
        {
            if (string.IsNullOrWhiteSpace(valor)) return false;
            string host = valor.Trim();
            if (TryParseConnectionTarget(host, out string parseado, out _) && !string.IsNullOrEmpty(parseado))
                host = parseado;
            if (EsLoopback(host)) return true;
            if (EsTunelPublicoPropio(host, urlPublicaPropia)) return true;
            foreach (string ip in ipsPropias ?? IpsLanCompartibles())
            {
                if (!string.IsNullOrWhiteSpace(ip) && host.Equals(ip.Trim(), StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        /// <summary>
        /// Decide el destino que se escribe en <c>p2p_session.json</c> para que Godot
        /// resuelva su rol. Sin invitación explícita este visor es el anfitrión local y
        /// nunca se escribe un destino que lo convierta en cliente (de su propia IP LAN
        /// o de su propio túnel): Godot no degrada a servidor un cliente explícito y el
        /// mundo se quedaría sin isla. Con invitación el destino es remoto, salvo
        /// loopback o nuestro propio túnel público (nodo promovido a anfitrión).
        /// </summary>
        internal static (string PeerUrl, string RemoteIp, int RemotePort, bool EsClienteRemoto) ResolverDestinoSesion(
            string? hostSesionUrl, string? urlAmigoPendiente, string? urlPublicaPropia)
        {
            const int puertoPorDefecto = 8911;
            string invitacion = (urlAmigoPendiente ?? "").Trim();
            if (invitacion.Length == 0) return ("", "", puertoPorDefecto, false);

            string peerUrl = !string.IsNullOrWhiteSpace(hostSesionUrl)
                ? hostSesionUrl.Trim()
                : invitacion;
            if (!TryParseConnectionTarget(peerUrl, out string host, out int port) || string.IsNullOrEmpty(host))
                return ("", "", puertoPorDefecto, false);
            if (EsLoopback(host) || EsTunelPublicoPropio(host, urlPublicaPropia))
                return ("", "", puertoPorDefecto, false);
            return (peerUrl, host, port, true);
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
            // La invitación ya no se muestra en la barra superior; queda disponible
            // al regenerarla desde el menú de opciones.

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

            if (BannerP2P != null)
                BannerP2P.Visibility = Visibility.Visible;

            AjustarBarraResponsive();
            TxtUrlP2P.ToolTip =
                $"Enlace de la sesión:\n{_enlaceCompartible}\n\n" +
                $"Tu portal: {url}\nAnfitrión raíz: {_hostSesionUrl}";
            BtnCopiarUrlP2P.Content = "📋 Copiar enlace";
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
                // Persistir el destino raíz resuelto, no el portal del invitado que
                // pudo reenviar la invitación. Todos los clientes vuelven a Lucía.
                // Un anfitrión local nunca se escribe como cliente de su propia IP o
                // túnel: Godot no degrada a servidor un cliente explícito y se quedaría
                // sin isla (la isla "desaparecía" al reiniciar el motor).
                var destinoSesion = ResolverDestinoSesion(_hostSesionUrl, _urlAmigoPendiente, _urlPublica);
                string peerUrl = destinoSesion.PeerUrl;
                string targetHost = destinoSesion.RemoteIp;
                int targetPort = destinoSesion.RemotePort;
                bool esClienteRemoto = destinoSesion.EsClienteRemoto;
                // misma raíz que la línea de órdenes del motor, para que el fichero de
                // sesión no vuelva a apuntar al portal del invitado que compartió el enlace
                var sessionData = new
                {
                    peerUrl,
                    invitacion = TokenSesionP2P,
                    remoteIp = esClienteRemoto ? targetHost : "",
                    remotePort = targetPort,
                    esCliente = esClienteRemoto,
                    rolEfectivo = esClienteRemoto ? "cliente_remoto" : "servidor_local",
                    hostResuelto = esClienteRemoto ? targetHost : "127.0.0.1",
                    myTunnelUrl = App.WebNodo.PublicTunnelUrl ?? "",
                    // Identidad de nodo y señal firmada del túnel (WVP-TUNEL-V1):
                    // el motor la lee junto con la invitación para anunciarse con
                    // la misma identidad verificable que publica el portal.
                    servicio = SenalTunel.Servicio,
                    protocolo = SenalTunel.Protocolo,
                    nodoId = App.WebNodo.NodoId,
                    nodoIdCorto = App.WebNodo.NodoIdCorto,
                    tunelId = App.WebNodo.TunelId,
                    senal = App.WebNodo.ObtenerSenalActual()?.AObjetoPublico(),
                    puertoLocal = 7890,
                    puertoGodot = 8911,
                    esPrimerUsuario = !esClienteRemoto,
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
                        // Este túnel auxiliar publica la API P2P (7890). El enlace
                        // para entrar al mundo viaja por WebNodo; no reemplazar su
                        // estado cuando el proveedor auxiliar SSH falla.
                        if (!string.IsNullOrWhiteSpace(App.WebNodo?.PublicTunnelUrl)) return;
                        TxtEstadoP2P.Text = $"🔄 Túnel ({host}) caído; probando el siguiente proveedor…";
                        BordeEstadoP2P.Background = new System.Windows.Media.SolidColorBrush(
                            System.Windows.Media.Color.FromRgb(120, 53, 15));
                    });
                };

                _p2pServicio.FalloTunel += detalle =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        if (!string.IsNullOrWhiteSpace(App.WebNodo?.PublicTunnelUrl)) return;
                        TxtEstadoP2P.Text = $"⚠ {detalle}";
                        BordeEstadoP2P.Background = new System.Windows.Media.SolidColorBrush(
                            System.Windows.Media.Color.FromRgb(120, 53, 15));
                    });
                };

                _p2pServicio.TunelReintentando += (intento, espera) =>
                {
                    Dispatcher.Invoke(() =>
                    {
                        if (!string.IsNullOrWhiteSpace(App.WebNodo?.PublicTunnelUrl)) return;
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

                // Levantar túnel público efímero para WebNodo (cloudflared / SSH)
                _ = EstablecerTunelEfimeroAsync();

                // Si había URL de amigo ingresada en el login, conectarse automáticamente
                if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                {
                    string destinoSenal = UrlSenalDeDestino(_urlAmigoPendiente);
                    // En la misma máquina el portal exige el token de invitación: si
                    // aún no lo tenemos, se pide por el apretón de manos local firmado
                    // (secreto local + firma ECDSA del servidor) en lugar de copiar enlaces.
                    if (string.IsNullOrWhiteSpace(_tokenInvitacion))
                    {
                        var adoptado = await CanalLocal.AutenticarAsync(destinoSenal);
                        if (adoptado != null)
                        {
                            // AutenticarAsync ya verificó que el servidor presenta el
                            // nodo_id y tunel_id del canal local; se confirma que la
                            // invitación servida es válida antes de adoptarla.
                            if (SesionSegura.EsTokenSesionValido(adoptado.Invitacion))
                                Dispatcher.Invoke(() =>
                                {
                                    AdoptarTokenInvitacion(adoptado.Invitacion);
                                    GuardarP2PSessionConfig();
                                });
                        }
                    }

                    bool ok = await _p2pServicio.ConectarConParAsync(UrlSenalDeDestino(_urlAmigoPendiente));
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

            if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
            {
                MessageBox.Show(
                    "La conexión de Lucía se gestiona dentro de la sesión. No hace falta copiar un enlace de invitación.",
                    "Sesión interna activa",
                    MessageBoxButton.OK,
                    MessageBoxImage.Information);
                return;
            }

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
                {
                    VisorLog.Warn("[WebNodo] No se puede preparar el portal auxiliar: no se localizó el ejecutable anfitrión.");
                    return false;
                }

                string script = Path.Combine(AppContext.BaseDirectory, "webnodo", "fallback.py");
                string? srcActivo = GodotConfig.SrcActivo();
                if (!File.Exists(script) && srcActivo != null)
                    script = Path.Combine(srcActivo, "VSC#", "Visor3Ddesarrollo", "webnodo", "fallback.py");
                string python = GodotConfig.GetPythonExePath() ?? "";
                if (!File.Exists(python) || !File.Exists(script))
                {
                    VisorLog.Warn($"[WebNodo] Portal auxiliar no iniciado: Python='{python}', script='{script}'.");
                    return false;
                }

                string dirUsuario = Path.Combine(TestUserDataDir, "user");
                Directory.CreateDirectory(dirUsuario);
                string releasePortal = Path.Combine(dirUsuario, "webnodo_release.json");
                string sesion = Path.Combine(dirUsuario, "p2p_session.json");
                WebNodoService.GuardarReleasePortal(releasePortal);
                string relay = GuardarWebNodoRelay();

                var inicio = new ProcessStartInfo
                {
                    FileName = python,
                    Arguments = $"\"{script}\" --puerto 3030 --exe \"{exe}\"",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                };
                _webNodoHelper = new Process { StartInfo = inicio, EnableRaisingEvents = true };
                _webNodoHelper.OutputDataReceived += (_, e) =>
                {
                    if (!string.IsNullOrWhiteSpace(e.Data)) VisorLog.Info($"[WebNodo/Python] {e.Data}");
                };
                _webNodoHelper.ErrorDataReceived += (_, e) =>
                {
                    if (!string.IsNullOrWhiteSpace(e.Data)) VisorLog.Warn($"[WebNodo/Python] {e.Data}");
                };
                if (!_webNodoHelper.Start())
                {
                    VisorLog.Warn("[WebNodo] Python no pudo iniciar el portal auxiliar.");
                    return false;
                }
                _webNodoHelper.BeginOutputReadLine();
                _webNodoHelper.BeginErrorReadLine();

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
                    if (_webNodoHelper.HasExited)
                    {
                        VisorLog.Warn($"[WebNodo] El portal auxiliar terminó al arrancar (código {_webNodoHelper.ExitCode}).");
                        break;
                    }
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
                });
                return;
            }

            try
            {
                VisorLog.Info("[Tunel/Cloudflare] Iniciando publicación del WebNodo; respaldo SSH del catálogo disponible.");
                Console.WriteLine("[Tunel/Cloudflare] Iniciando publicación del WebNodo.");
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
                // Cloudflare Quick Tunnel es el proveedor preferido; si no publica
                // una URL que sirva de verdad el portal, se prueba el respaldo SSH
                // del catálogo único (mismas opciones endurecidas que el resto).
                string? cfExe = await BuscarODescargarCloudflaredAsync(CancellationToken.None);
                if (cfExe != null)
                {
                    if (_rotadorTunelWebNodo.EnCuarentena(CatalogoProveedoresTunel.ClaveCloudflare))
                    {
                        fallosProveedor["Cloudflare"] = "Proveedor en cuarentena tras fallos recientes.";
                        VisorLog.Warn("[Tunel/Cloudflare] Saltando Cloudflare: en cuarentena.");
                    }
                    else
                    {
                        VisorLog.Info($"[Tunel/Cloudflare] Ejecutando '{cfExe}' para el puerto local {webPort}.");
                        System.Diagnostics.Debug.WriteLine($"[Tunel] Probando cloudflared en puerto {webPort}...");
                        var res = await TryRunProcessTunnelAsync(
                            cfExe,
                            $"tunnel --url http://127.0.0.1:{webPort} --http-host-header 127.0.0.1:{webPort} --no-autoupdate",
                            @"https://[\w\-]+\.trycloudflare\.com",
                            12000,
                            CancellationToken.None,
                            detalle =>
                            {
                                fallosProveedor["Cloudflare"] = detalle;
                                VisorLog.Warn($"[Tunel/Cloudflare] {detalle}");
                                Console.WriteLine($"[Tunel/Cloudflare] {detalle}");
                            });
                        if (res != null && !string.IsNullOrEmpty(res.Url))
                        {
                            if (await UrlPublicaSirvePortalAsync(res.Url, res.Process))
                            {
                                ActivarTunelWebNodo(res, "Cloudflare", CatalogoProveedoresTunel.ClaveCloudflare);
                                return;
                            }
                            fallosProveedor["Cloudflare"] = $"URL pública no accesible: {res.Url}";
                            VisorLog.Warn($"[Tunel/Cloudflare] {fallosProveedor["Cloudflare"]}");
                            DetenerProcesoTunel(res.Process);
                        }
                        string causaCf = fallosProveedor.TryGetValue("Cloudflare", out string? detalleCf)
                            ? detalleCf
                            : "Cloudflare no publicó una URL válida.";
                        _rotadorTunelWebNodo.RegistrarFallo(CatalogoProveedoresTunel.ClaveCloudflare, causaCf);
                    }
                }
                else
                {
                    fallosProveedor["Cloudflare"] = "No se pudo localizar o ejecutar cloudflared.exe.";
                    VisorLog.Warn("[Tunel/Cloudflare] No se pudo localizar o ejecutar cloudflared.exe.");
                }

                // Respaldo SSH: 127.0.0.1 literal porque el portal escucha en IPv4
                // (localhost puede resolver a ::1 y devolver 502).
                foreach (var candidato in CatalogoProveedoresTunel.ObtenerCandidatos())
                {
                    if (candidato.EsCloudflare || string.IsNullOrWhiteSpace(candidato.Ejecutable))
                        continue;
                    if (_rotadorTunelWebNodo.EnCuarentena(candidato.Clave))
                    {
                        fallosProveedor[candidato.Nombre] = "Proveedor en cuarentena tras fallos recientes.";
                        continue;
                    }

                    string argsSsh = string.Format(candidato.PlantillaArgs, webPort)
                        .Replace("localhost:", "127.0.0.1:");
                    VisorLog.Info($"[Tunel/{candidato.Nombre}] Probando proveedor de respaldo...");
                    var resSsh = await TryRunProcessTunnelAsync(
                        candidato.Ejecutable,
                        argsSsh,
                        candidato.PatronUrl,
                        candidato.TimeoutMs,
                        CancellationToken.None,
                        detalle =>
                        {
                            fallosProveedor[candidato.Nombre] = detalle;
                            VisorLog.Warn($"[Tunel/{candidato.Nombre}] {detalle}");
                            Console.WriteLine($"[Tunel/{candidato.Nombre}] {detalle}");
                        });
                    if (resSsh == null || string.IsNullOrEmpty(resSsh.Url))
                    {
                        string causaSsh = fallosProveedor.TryGetValue(candidato.Nombre, out string? detalleSsh)
                            ? detalleSsh
                            : "No publicó URL.";
                        _rotadorTunelWebNodo.RegistrarFallo(candidato.Clave, causaSsh);
                        continue;
                    }

                    if (await UrlPublicaSirvePortalAsync(resSsh.Url, resSsh.Process))
                    {
                        ActivarTunelWebNodo(resSsh, candidato.Nombre, candidato.Clave);
                        return;
                    }

                    fallosProveedor[candidato.Nombre] = $"URL pública no accesible: {resSsh.Url}";
                    VisorLog.Warn($"[Tunel/{candidato.Nombre}] {fallosProveedor[candidato.Nombre]}");
                    DetenerProcesoTunel(resSsh.Process);
                    _rotadorTunelWebNodo.RegistrarFallo(candidato.Clave, fallosProveedor[candidato.Nombre]);
                }

                _rotadorTunelWebNodo.LimpiarActivo();

                Dispatcher.Invoke(() =>
                {
                    string detalleCompleto = fallosProveedor.IsEmpty
                        ? "Cloudflare Quick Tunnel no publicó una URL."
                        : string.Join(" · ", fallosProveedor.Select(kv => $"{kv.Key}: {kv.Value}"));
                    string detalleBreve = ResumirErrorTunel(detalleCompleto);
                    _ultimoErrorTunelPublico = detalleBreve;
                    TxtEstadoP2P.Text = $"🔴 Túnel no disponible: {detalleBreve}";
                    VisorLog.Error($"[Tunel/Cloudflare] No se pudo publicar la URL: {detalleCompleto}");
                    Console.WriteLine($"[Tunel/Cloudflare] No se pudo publicar la URL: {detalleCompleto}");
                });
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                VisorLog.Error("[Tunel/Cloudflare] Excepción al iniciar el túnel.", ex);
                Console.WriteLine($"[Tunel/Cloudflare] Error: {ex.Message}");
                System.Diagnostics.Debug.WriteLine($"[Tunel] Error: {ex.Message}");
            }
        }

        /// <summary>
        /// Publica el WebNodo con una URL ya validada: registra el proceso, persiste
        /// el PID y actualiza la UI. La validación previa evita abrir una URL muerta.
        /// </summary>
        private void ActivarTunelWebNodo(
            Visor3D.Services.P2PIPFS.EphemeralTunnelResult res, string proveedor, string claveProveedor)
        {
            _ctsVigilanciaTunelWebNodo?.Cancel();
            _ctsVigilanciaTunelWebNodo?.Dispose();
            var ctsVigilancia = new CancellationTokenSource();
            _ctsVigilanciaTunelWebNodo = ctsVigilancia;

            _intentosReconexionTunelWebNodo = 0;
            _rotadorTunelWebNodo.RegistrarExito(claveProveedor);
            _rotadorTunelWebNodo.MarcarActivo(claveProveedor);
            _tunnelProcess = res.Process;
            VigilarCaidaTunel(res.Process, claveProveedor);
            _ = VigilarSaludTunelWebNodoAsync(res.Process, res.Url, claveProveedor, ctsVigilancia.Token);
            TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
            string pubUrl = res.Url;
            VisorLog.Info($"[Tunel/{proveedor}] URL pública lista y validada: {pubUrl}");
            Console.WriteLine($"[Tunel/{proveedor}] URL pública lista y validada: {pubUrl}");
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
            });
        }

        /// <summary>
        /// Comprueba que la URL pública no sólo resuelva, sino que sirva el portal
        /// WebNodo (marcador "Wold Virtual"). Reintenta para dar margen a DNS/túnel.
        /// Igual que P2PTunnelManager, en Cloudflare <c>dns-pendiente</c> no descarta el
        /// túnel mientras el proceso siga vivo: relanzarlo sólo crearía otro subdominio
        /// con el mismo retraso de propagación. Los fallos que no son de DNS mantienen
        /// el margen de ~45 s y el resto de proveedores se conforma con 3 intentos.
        /// </summary>
        private static async Task<bool> UrlPublicaSirvePortalAsync(string url, Process? proceso = null)
        {
            if (!UrlSegura.EsUrlHttpValida(url, out Uri? uri) || uri is null)
                return false;

            bool esCloudflare = uri.Host.EndsWith(".trycloudflare.com", StringComparison.OrdinalIgnoreCase);
            DateTime limite = DateTime.UtcNow + TimeSpan.FromSeconds(45);
            DateTime ultimoAvisoDns = DateTime.MinValue;
            using var cliente = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(8));
            for (int intento = 0; ; intento++)
            {
                bool dnsPendiente = false;
                try
                {
                    using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(8));
                    using var respuesta = await cliente.GetAsync(
                        uri, HttpCompletionOption.ResponseHeadersRead, cts.Token).ConfigureAwait(false);
                    if (respuesta.IsSuccessStatusCode)
                    {
                        string html = await LimitesEntrada.LeerRespuestaAsync(
                            respuesta.Content, 256 * 1024, cts.Token).ConfigureAwait(false);
                        if (html.Contains("Wold Virtual", StringComparison.OrdinalIgnoreCase))
                            return true;
                    }
                }
                catch (HttpRequestException ex) when (ex.InnerException is SocketException sock &&
                    (sock.SocketErrorCode == SocketError.HostNotFound ||
                     sock.SocketErrorCode == SocketError.TryAgain))
                {
                    dnsPendiente = true;
                }
                catch
                {
                    // Túnel aún no disponible: se reintenta.
                }

                if (dnsPendiente && esCloudflare)
                {
                    if (proceso is { HasExited: true })
                        return false;
                    // La espera de DNS no consume el margen de fallos reales.
                    limite = DateTime.UtcNow + TimeSpan.FromSeconds(45);
                    DateTime ahora = DateTime.UtcNow;
                    if (ultimoAvisoDns == DateTime.MinValue ||
                        (ahora - ultimoAvisoDns).TotalSeconds >= SaludTunelAvisoDnsSeg)
                    {
                        ultimoAvisoDns = ahora;
                        VisorLog.Info($"[Tunel/Cloudflare] Esperando propagación DNS local para {url}; el túnel sigue vivo y no se descarta.");
                    }
                }
                else
                {
                    bool quedan = esCloudflare ? DateTime.UtcNow < limite : intento < 2;
                    if (!quedan)
                        break;
                }
                await Task.Delay(TimeSpan.FromSeconds(2)).ConfigureAwait(false);
            }
            return false;
        }

        private static void DetenerProcesoTunel(Process? proceso)
        {
            if (proceso == null) return;
            try
            {
                if (!proceso.HasExited)
                    proceso.Kill(entireProcessTree: true);
            }
            catch (Exception ex)
            {
                VisorLog.FalloMudo(ex);
            }
            finally
            {
                proceso.Dispose();
            }
        }

        /// <summary>
        /// El Quick Tunnel puede morir después de publicar una URL. Detecta esa
        /// caída, limpia el enlace viejo y vuelve a publicar WebNodo automáticamente.
        /// </summary>
        private void VigilarCaidaTunel(Process proceso, string claveProveedor)
        {
            proceso.EnableRaisingEvents = true;
            proceso.Exited += (_, _) =>
            {
                try
                {
                    Dispatcher.BeginInvoke(new Action(async () =>
                    {
                        if (!ReferenceEquals(_tunnelProcess, proceso)) return;

                        CancelarVigilanciaSaludTunelWebNodo();
                        _rotadorTunelWebNodo.LimpiarActivo();
                        _rotadorTunelWebNodo.RegistrarFallo(claveProveedor, "proceso-terminado");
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
                        TimeSpan espera = EsperaReconexionTunelWebNodo(++_intentosReconexionTunelWebNodo);
                        try { await Task.Delay(espera); }
                        catch (OperationCanceledException) { return; }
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

        private void CancelarVigilanciaSaludTunelWebNodo()
        {
            try { _ctsVigilanciaTunelWebNodo?.Cancel(); }
            catch (ObjectDisposedException) { }
            try { _ctsVigilanciaTunelWebNodo?.Dispose(); }
            catch (ObjectDisposedException) { }
            _ctsVigilanciaTunelWebNodo = null;
        }

        /// <summary>
        /// Vigila que la URL pública del WebNodo siga respondiendo aunque el proceso
        /// (cloudflared/ssh) siga vivo. Un 429 entra en cuarentena; tres fallos
        /// seguidos de salud matan el proceso para disparar la reconexión con backoff.
        /// En Cloudflare, <c>dns-pendiente</c> no cuenta como fallo mientras el proceso
        /// viva (misma protección que <c>P2PTunnelManager</c>).
        /// </summary>
        private async Task VigilarSaludTunelWebNodoAsync(
            Process proceso, string url, string claveProveedor, CancellationToken token)
        {
            int fallos = 0;
            DateTime ultimoAvisoDns = DateTime.MinValue;
            bool esCloudflare = string.Equals(
                claveProveedor, CatalogoProveedoresTunel.ClaveCloudflare, StringComparison.OrdinalIgnoreCase);
            try
            {
                using var verificador = new VerificadorSalud(TimeSpan.FromSeconds(8));
                while (!token.IsCancellationRequested)
                {
                    await Task.Delay(TimeSpan.FromSeconds(SaludTunelIntervaloSeg), token).ConfigureAwait(false);
                    if (token.IsCancellationRequested) return;
                    if (!ReferenceEquals(_tunnelProcess, proceso) || proceso.HasExited) return;

                    ResultadoSalud salud = await verificador.ComprobarAsync(url, token).ConfigureAwait(false);
                    if (token.IsCancellationRequested) return;

                    if (salud.Ok)
                    {
                        fallos = 0;
                        ultimoAvisoDns = DateTime.MinValue;
                        _rotadorTunelWebNodo.RegistrarExito(claveProveedor);
                        continue;
                    }

                    if (salud.Motivo == "limite-429")
                    {
                        _rotadorTunelWebNodo.PonerEnCuarentena(claveProveedor, "salud:limite-429", salud.RetryAfter);
                        VisorLog.Warn($"[Tunel/{claveProveedor}] 429 en la URL pública; cuarentena y reconexión.");
                        MatarProcesoTunelParaReconectar(proceso);
                        return;
                    }

                    if (salud.Motivo == "dns-pendiente" && esCloudflare)
                    {
                        DateTime ahora = DateTime.UtcNow;
                        if (ultimoAvisoDns == DateTime.MinValue ||
                            (ahora - ultimoAvisoDns).TotalSeconds >= SaludTunelAvisoDnsSeg)
                        {
                            ultimoAvisoDns = ahora;
                            VisorLog.Info($"[Tunel/{claveProveedor}] Esperando propagación DNS local para {url}; el túnel sigue publicado y no se reconecta.");
                        }
                        continue;
                    }

                    fallos++;
                    VisorLog.Warn($"[Tunel/{claveProveedor}] Health-check {fallos}/{SaludTunelFallosMax} falló: {salud.Motivo}");
                    if (fallos >= SaludTunelFallosMax)
                    {
                        _rotadorTunelWebNodo.RegistrarFallo(claveProveedor, "salud:" + salud.Motivo);
                        MatarProcesoTunelParaReconectar(proceso);
                        return;
                    }
                }
            }
            catch (OperationCanceledException) { }
            catch (Exception ex)
            {
                VisorLog.Error("[Tunel/WebNodo] Error en la vigilancia de salud.", ex);
            }
        }

        private static void MatarProcesoTunelParaReconectar(Process proceso)
        {
            try
            {
                if (!proceso.HasExited) proceso.Kill(entireProcessTree: true);
            }
            catch (Exception ex)
            {
                VisorLog.FalloMudo(ex);
            }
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
                _intentosReconexionTunelWebNodo = 0;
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

        /// <summary>
        /// Detiene de forma forzosa y limpia el proceso del túnel del portal (cloudflared/ssh):
        /// mata todo su árbol de procesos y olvida su PID persistido. Idempotente.
        /// </summary>
        private void DetenerTunelWebNodo()
        {
            CancelarVigilanciaSaludTunelWebNodo();
            _rotadorTunelWebNodo.LimpiarActivo();
            TunnelProcessRegistry.MatarYOlvidar(TunelWebNodoSlot, _tunnelProcess);
            _tunnelProcess = null;
        }

        private async Task<Visor3D.Services.P2PIPFS.EphemeralTunnelResult?> TryRunProcessTunnelAsync(
            string exe, string args, string urlPattern, int timeoutMs, CancellationToken token,
            Action<string>? onDiagnostic = null)
        {
            return await Visor3D.Services.P2PIPFS.EphemeralTunnelRunner.StartAsync(exe, args, urlPattern, timeoutMs, token);
        }

        private async Task<string?> BuscarODescargarCloudflaredAsync(CancellationToken token)
        {
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string appBase = AppDomain.CurrentDomain.BaseDirectory;
            string localAppDataWold = Path.Combine(localApp, "WoldVirtualP2P3D");
            string tempDir = Path.GetTempPath();

            string[] candidateLocations = {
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

                    if (string.Equals(Environment.GetEnvironmentVariable("WVP_TUNNEL_PROVIDER"), "cloudflare", StringComparison.OrdinalIgnoreCase))
                    {
                        EscribirResultadoValidacion(false, "La validación SSH está desactivada; solo Cloudflare está habilitado.");
                        _validacionTunelEnCurso = false;
                        return;
                    }

                    // Mostrar diálogo de confirmación manual
                    Dispatcher.Invoke(() => MostrarDialogoConfirmacionTunel());
                }
                else if (accion == "conectar")
                {
                    // Botón Conectar valida el estado interno de la DAO única.
                    _validacionTunelEnCurso = true;
                    File.Delete(rutaSolicitud);
                    bool usoInterno = datos.RootElement.TryGetProperty("uso_interno", out var interno) && interno.ValueKind == System.Text.Json.JsonValueKind.True;
                    Dispatcher.Invoke(() => TxtEstadoP2P.Text = "Validando conexión interna con LucIA…");
                    Dispatcher.BeginInvoke(new Action(() =>
                    {
                        if (usoInterno) _ = ValidarSesionInternaAsync();
                        else _ = ConectarOficinaAsync();
                    }));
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
                // Cuando el servicio modular está activo, su FileBridgeModule es
                // el único consumidor del buzón. Si WPF lee las mismas peticiones,
                // puede separar /connect de /register y dejar tokens huérfanos.
                if (Environment.GetEnvironmentVariable("WVP_MODULAR_DAO") == "1" &&
                    Environment.GetEnvironmentVariable("WVP_LAUNCH_SERVER") == "1")
                    return;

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

                // El resultado de Conectar es de un solo uso; descarta cualquier
                // éxito previo para que Godot espere la respuesta de este intento.
                string dirResultado = !string.IsNullOrEmpty(_rutaDatosGodot)
                    ? _rutaDatosGodot
                    : PerfilUsuario.GodotUserDataDir;
                string rutaResultadoInterno = Path.Combine(dirResultado, "validacion_resultado.json");
                if (File.Exists(rutaResultadoInterno))
                {
                    try { File.Delete(rutaResultadoInterno); } catch { }
                }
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
                        string resFile = Path.GetFullPath(Path.Combine(resDir, id + ".res"));
                        // El id viene de la petición: validar antes de borrar o despachar.
                        string resDirFull = Path.GetFullPath(resDir) + Path.DirectorySeparatorChar;
                        if (!resFile.StartsWith(resDirFull, StringComparison.OrdinalIgnoreCase))
                        {
                            System.Diagnostics.Debug.WriteLine($"[IpcDao] id de petición rechazado: {id}");
                            continue;
                        }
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
                // El acceso interno no depende del URL compartible antiguo; basta
                // devolver el estado del transporte para que la recepción valide.
                EscribirResultadoValidacion(ok, mensaje, tunnelOnly: true);
                Dispatcher.Invoke(() =>
                {
                    TxtEstadoP2P.Text = ok ? $"🟢 Conectado · {_urlPublica}" : "🔴 Sin túnel WebNodo";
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
        private void EscribirResultadoValidacion(bool exito, string mensaje, bool tunnelOnly = false)
        {
            try
            {
                if (string.IsNullOrEmpty(_rutaDatosGodot))
                    return;

                var rutaResultado = Path.Combine(_rutaDatosGodot, "validacion_resultado.json");
                string urlFinal = !string.IsNullOrWhiteSpace(_urlPublica)
                    ? _urlPublica
                    : (App.WebNodo.PublicTunnelUrl ?? (_p2pServicio != null ? _p2pServicio.UrlPublicaPropia : null) ?? "");
                bool esDegradado = _p2pServicio != null && _p2pServicio.Tunel.EsModoDegradado;
                string modoGlobal = esDegradado ? "Modo degradado (SSH gratuito)" : "Cloudflare Túnel";
                var datos = new
                {
                    exito = exito,
                    mensaje = mensaje,
                    url = urlFinal,
                    // El enlace no se muestra ni se copia; peerUrl y token viajan
                    // al proceso Godot local por este IPC para su recepción.
                    enlace = "",
                    servicio = SenalTunel.Servicio,
                    protocolo = SenalTunel.Protocolo,
                    nodo_id = App.WebNodo.NodoId,
                    nodo_id_corto = App.WebNodo.NodoIdCorto,
                    tunel_id = App.WebNodo.TunelId,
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
                    servicio = SenalTunel.Servicio,
                    protocolo = SenalTunel.Protocolo,
                    nodo_id = App.WebNodo.NodoId,
                    nodo_id_corto = App.WebNodo.NodoIdCorto,
                    tunel_id = App.WebNodo.TunelId,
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
