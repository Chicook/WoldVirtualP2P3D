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
    // Extraído de MainWindow.xaml.cs (R-05): red P2P, portal WebNodo, túneles
    // públicos, tokens de invitación, IPC de la DAO y validación de túneles.
    // Movimiento mecánico sin cambios de comportamiento.
    public partial class MainWindow : Window
    {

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

                    if (string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                    {
                        string ipAuto = _nodosRedLan[0];
                        int puertoAuto = _puertosRedLan.TryGetValue(ipAuto, out int pa) ? pa : DescubrimientoP2P.PuertoGodot;
                        if (puertoAuto != ConfigRed.PuertoMotorInstancia || !EsIpLocalPropia(ipAuto))
                        {
                            string destinoAuto = $"{ipAuto}:{puertoAuto}";
                            _urlAmigoPendiente = destinoAuto;
                            _hostSesionUrl = destinoAuto;
                            _hostInicial = destinoAuto;
                            TxtUrlAmigo.Text = destinoAuto;
                            TxtEstadoP2P.Text = $"🔗 Auto-conectado al anfitrión: {destinoAuto}";
                            GuardarP2PSessionConfig();
                        }
                    }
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
                string baseGodot = !string.IsNullOrEmpty(_rutaDatosGodot)
                    ? _rutaDatosGodot
                    : PerfilUsuario.GodotUserDataDir;
                string path = Path.Combine(baseGodot, "session_host.txt");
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
                GuardarP2PSessionConfig();
                _ = _p2pServicio?.Cadena?.DifundirAsync();
                AjustarBarraResponsive();
                ActualizarIndicadorCadenaUI(
                    _p2pServicio?.Cadena?.Registro.Resumen(DateTimeOffset.UtcNow) ?? "Anfitrión migrado",
                    _p2pServicio?.Cadena?.SenalPropia());
                TxtUrlP2P.ToolTip = $"Anfitrión actual de la sesión:\n{nuevo}\n\nTu portal: {_urlPublica}";
                Log($"[Migracion] Nuevo anfitrión de sesión: {nuevo}");
            }
            catch (IOException) { /* intencional: lectura concurrente mientras Godot escribe session_host.txt */ }
            catch (UnauthorizedAccessException) { /* intencional: lectura concurrente de session_host.txt */ }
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

        /// <summary>
        /// Destino HTTP de la señal/DAO para un destino de sesión. Un destino LAN
        /// (<c>ip:puerto</c> de la baliza) apunta al WebSocket del mundo: la señal
        /// se pide por HTTP a la API P2P del anfitrión (puerto <c>_API_</c> de la
        /// baliza, o 7890 si el anfitrión no lo anuncia). Las URL con esquema se
        /// dejan intactas: el motor de cadena ya las normaliza a HTTP.
        /// </summary>
        private string UrlSenalDeDestino(string destino)
        {
            if (string.IsNullOrWhiteSpace(destino)) return destino;
            if (destino.Contains("://")) return destino;
            if (!TryParseConnectionTarget(destino, out string host, out _)) return destino;
            int puertoApi = _puertosApiRedLan.TryGetValue(host, out int pa) ? pa : ConfigRed.PuertoApiP2P;
            return $"http://{host}:{puertoApi}";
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
            // Oculto en UI: el enlace se negocia internamente entre visores.
            BannerP2P.Visibility = Visibility.Collapsed;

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
            // Oculto en UI: el enlace se negocia internamente entre visores.
            BannerP2P.Visibility = Visibility.Collapsed;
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

        private static bool EsIpLocalPropia(string ip) =>
            ip == "127.0.0.1" || ip == "localhost" || IpsLanCompartibles().Contains(ip, StringComparer.OrdinalIgnoreCase);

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
                    remotePort = hasTarget ? targetPort : ConfigRed.PuertoMotorInstancia,
                    esCliente = esClienteRemoto,
                    rolEfectivo = esClienteRemoto ? "cliente_remoto" : "servidor_local",
                    hostResuelto = esClienteRemoto ? targetHost : "127.0.0.1",
                    myTunnelUrl = App.WebNodo.PublicTunnelUrl ?? "",
                    puertoLocal = ConfigRed.PuertoApiP2PInstancia,
                    puertoGodot = ConfigRed.PuertoMotorInstancia,
                    esPrimerUsuario = !hasTarget,
                    timestamp = DateTime.UtcNow.ToString("o")
                };

                string json = JsonSerializer.Serialize(sessionData, new JsonSerializerOptions { WriteIndented = true });
                string dir = Path.Combine(TestUserDataDir, "user");
                if (!Directory.Exists(dir)) Directory.CreateDirectory(dir);
                File.WriteAllText(Path.Combine(dir, "p2p_session.json"), json, Encoding.UTF8);

                // También en la carpeta del proyecto Godot user:// si aplica
                string godotUserDir = !string.IsNullOrEmpty(_rutaDatosGodot)
                    ? _rutaDatosGodot
                    : PerfilUsuario.GodotUserDataDir;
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

        private Action<string?>? _onWebNodoSenalRecibida;

        private async void IniciarP2P(string user)
        {
            try
            {
                _p2pServicio = new RedP2PServicio(user, ConfigRed.PuertoApiP2PInstancia);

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

                // Un solo túnel público por visor (WebNodo). El nodo P2P local atiende en loopback/LAN
                // sin levantar un segundo cloudflared en paralelo.
                await _p2pServicio.IniciarSoloNodoAsync();

                // Cadena automática por señal de invitación (plan F0.4/F0.7/H1c): cada
                // nodo publica su señal en /api/senal, acepta señales entrantes desde
                // WebNodoService e ingiere/re-emite a sus pares vivos.
                var cadena = await _p2pServicio.IniciarCadenaAsync(
                    TokenSesionP2P,
                    () => string.IsNullOrWhiteSpace(_urlPublica) ? null : _urlPublica.Replace("https://", "wss://", StringComparison.OrdinalIgnoreCase).Replace("http://", "ws://", StringComparison.OrdinalIgnoreCase),
                    () => string.IsNullOrWhiteSpace(_urlPublica) ? null : _urlPublica,
                    () => string.IsNullOrWhiteSpace(_hostSesionUrl) ? null : _hostSesionUrl);

                App.WebNodo.ProveedorSenalJson = () => cadena.SenalPropia()?.ToJson();
                if (_onWebNodoSenalRecibida != null)
                    App.WebNodo.SenalRecibida -= _onWebNodoSenalRecibida;
                _onWebNodoSenalRecibida = cuerpo => cadena.Ingerir(cuerpo);
                App.WebNodo.SenalRecibida += _onWebNodoSenalRecibida;

                cadena.CadenaCambiada += estado => Dispatcher.Invoke(() =>
                {
                    var senal = cadena.SenalPropia();
                    App.WebNodo.SenalJson = senal?.ToJson();
                    App.WebNodo.UrlMundo = senal?.UrlMundo;
                    ActualizarIndicadorCadenaUI(estado, senal);
                });

                // H1c: TODO visor (anfitrión U1 o invitado U2/U3) levanta su propio túnel efímero
                // para encadenar su señal al siguiente usuario sin punto único de fallo.
                _ = EstablecerTunelEfimeroAsync();

                // Si había URL de invitación, leer su señal (/api/senal), heredar peers[]
                // y anunciar nuestra señal en cuanto el túnel esté listo.
                if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente))
                {
                    var senalPar = await _p2pServicio.ConectarYEncadenarAsync(UrlSenalDeDestino(_urlAmigoPendiente));
                    if (senalPar != null)
                    {
                        if (string.IsNullOrWhiteSpace(_hostSesionUrl) && !string.IsNullOrWhiteSpace(senalPar.AnfitrionRaiz))
                            _hostSesionUrl = senalPar.AnfitrionRaiz;
                        Dispatcher.Invoke(() =>
                        {
                            TxtEstadoP2P.Text = $"🟢 Enlazado con cadena ({cadena.Registro.Resumen(DateTimeOffset.UtcNow)})";
                        });
                    }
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
            try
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
            catch (Exception ex)
            {
                BtnConectarAmigo.Content = "🔗 Validar conexión";
                BtnConectarAmigo.IsEnabled = true;
                VisorLog.Warn($"[P2P] Error al validar conexión: {ex.Message}");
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
        // TÚNEL PÚBLICO EFÍMERO ÚNICO para WebNodo (CatalogoProveedoresTunel + P2PTunnelManager)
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

            // Idempotente: si ya hay un túnel activo con URL, reutilizarlo sin abrir otro proceso.
            if (_tunelWebNodo is { Activo: true } && !string.IsNullOrWhiteSpace(_tunelWebNodo.UrlPublica))
            {
                AplicarUrlTunelWebNodo(_tunelWebNodo.UrlPublica!);
                EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {_tunelWebNodo.UrlPublica}");
                return;
            }

            try
            {
                // Asegurar que WebNodo está activo antes de levantar el túnel.
                if (!App.WebNodo.IsRunning)
                {
                    App.WebNodo.Start();
                }

                int webPort = App.WebNodo.ActivePort;
                if (!await EsperarWebNodoLocalAsync(webPort))
                {
                    _ultimoErrorTunelPublico = $"WebNodo local no respondió en puerto {webPort}.";
                    EscribirResultadoValidacion(false, _ultimoErrorTunelPublico);
                    return;
                }

                // Si ya existe un gestor en marcha para el mismo puerto, esperar un poco su URL antes de recrear.
                if (_tunelWebNodo == null || _tunelWebNodo.PuertoLocal != webPort)
                {
                    _tunelWebNodo?.Dispose();
                    _tunelWebNodo = new P2PTunnelManager(webPort, TunelWebNodoSlot, "/api/p2p-status");
                    _tunelWebNodo.UrlObtenida += pubUrl =>
                    {
                        AplicarUrlTunelWebNodo(pubUrl);
                        EscribirResultadoValidacion(true, $"Túnel WebNodo activo: {pubUrl}");
                    };
                    _tunelWebNodo.TunnelMuerto += OnTunelWebNodoCaido;
                    _tunelWebNodo.FalloConexion += detalle =>
                    {
                        _ultimoErrorTunelPublico = ResumirErrorTunel(detalle);
                        Dispatcher.BeginInvoke(new Action(() =>
                        {
                            if (!_cerrandoVentana)
                                TxtEstadoP2P.Text = $"🔄 {_ultimoErrorTunelPublico}";
                        }));
                    };
                    _tunelWebNodo.Reintentando += (intento, espera) =>
                    {
                        Dispatcher.BeginInvoke(new Action(() =>
                        {
                            if (!_cerrandoVentana)
                                TxtEstadoP2P.Text = $"🔄 Reconectando túnel… (intento {intento}, en {espera}s)";
                        }));
                    };
                }

                var tcsUrl = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
                void CapturarUrl(string u) => tcsUrl.TrySetResult(u);
                _tunelWebNodo.UrlObtenida += CapturarUrl;
                try
                {
                    await _tunelWebNodo.IniciarAsync();
                    if (!string.IsNullOrWhiteSpace(_tunelWebNodo.UrlPublica))
                    {
                        tcsUrl.TrySetResult(_tunelWebNodo.UrlPublica!);
                    }
                    else
                    {
                        var completada = await Task.WhenAny(tcsUrl.Task, Task.Delay(TimeSpan.FromSeconds(28)));
                        if (completada != tcsUrl.Task)
                        {
                            Dispatcher.Invoke(() =>
                            {
                                string detalle = string.IsNullOrWhiteSpace(_ultimoErrorTunelPublico)
                                    ? "Esperando URL pública del túnel…"
                                    : _ultimoErrorTunelPublico;
                                TxtEstadoP2P.Text = $"🔄 {detalle}";
                            });
                        }
                    }
                }
                finally
                {
                    _tunelWebNodo.UrlObtenida -= CapturarUrl;
                }
            }
            catch (Exception ex)
            {
                _ultimoErrorTunelPublico = ex.Message;
                System.Diagnostics.Debug.WriteLine($"[Tunel] Error: {ex.Message}");
            }
        }

        private void AplicarUrlTunelWebNodo(string pubUrl)
        {
            if (string.IsNullOrWhiteSpace(pubUrl)) return;
            App.WebNodo.PublicTunnelUrl = pubUrl;
            _urlPublica = pubUrl;
            if (string.IsNullOrEmpty(_hostSesionUrl)) _hostSesionUrl = pubUrl;
            _enlaceCompartible = EnlaceInvitacion(pubUrl);

            var senal = _p2pServicio?.Cadena?.SenalPropia();
            if (senal != null)
            {
                App.WebNodo.SenalJson = senal.ToJson();
                App.WebNodo.UrlMundo = senal.UrlMundo;
            }
            if (!string.IsNullOrWhiteSpace(_urlAmigoPendiente) && _p2pServicio?.Cadena != null)
                _ = _p2pServicio.Cadena.EnviarSenalAsync(UrlSenalDeDestino(_urlAmigoPendiente));
            _ = _p2pServicio?.Cadena?.DifundirAsync();

            Dispatcher.Invoke(() =>
            {
                ActualizarIndicadorCadenaUI(_p2pServicio?.Cadena?.Registro.Resumen(DateTimeOffset.UtcNow) ?? "Túnel activo", senal);
                GuardarP2PSessionConfig();
                MostrarEnlacePublico(pubUrl);
                BtnWebNodo.Content = "🌐 WebNodo (Online)";
                BtnWebNodo.ToolTip = $"WebNodo público activo:\n{pubUrl}\nHaz clic para abrir en el navegador y copiar.";
                BtnWebNodo.Background = new System.Windows.Media.SolidColorBrush(
                    System.Windows.Media.Color.FromRgb(6, 78, 59));
                BtnWebNodo.BorderBrush = new System.Windows.Media.SolidColorBrush(
                    System.Windows.Media.Color.FromRgb(34, 197, 94));
                try { Clipboard.SetText(pubUrl); } catch { /* intencional: acceso opcional al portapapeles */ }
            });
        }

        private void ActualizarIndicadorCadenaUI(string estadoCadena, SenalInvitacion? senal)
        {
            int vecinosDao = _daoDaoMiembros.Values.Count(m =>
                !(m.TryGetProperty("esPropio", out var p) && p.ValueKind == System.Text.Json.JsonValueKind.True));
            bool mundoActivo = ComprobarPuertoLocalActivo(ConfigRed.PuertoMotorInstancia);
            string prefijo = string.IsNullOrWhiteSpace(_urlPublica) ? "🔗" : "🌍";
            TxtEstadoP2P.Text = vecinosDao > 0
                ? $"{prefijo} {estadoCadena} · DAO: {vecinosDao} vecino(s)"
                : $"{prefijo} {estadoCadena}";
            TxtEstadoP2P.ToolTip = senal is null
                ? $"Cadena de invitación: esperando el túnel público.\nPuerto mundo ({ConfigRed.PuertoMotorInstancia}): {(mundoActivo ? "activo" : "inactivo")}"
                : $"Cadena de invitación: {estadoCadena}\nPortal: {senal.UrlPortal}\nMundo: {senal.UrlMundo}\nAnfitrión raíz: {senal.AnfitrionRaiz}\nPuerto mundo ({ConfigRed.PuertoMotorInstancia}): {(mundoActivo ? "activo" : "inactivo")}";
        }

        private static async Task<bool> EsperarWebNodoLocalAsync(int puerto)
        {
            using var http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(2));
            for (int i = 0; i < 10; i++)
            {
                try
                {
                    using var resp = await http.GetAsync($"http://127.0.0.1:{puerto}/api/p2p-status").ConfigureAwait(false);
                    if (resp.IsSuccessStatusCode) return true;
                }
                catch { /* intencional: esperando arranque de WebNodo */ }
                await Task.Delay(250).ConfigureAwait(false);
            }
            return false;
        }

        /// <summary>
        /// Detiene de forma forzosa y limpia el proceso del túnel único del portal (cloudflared/ssh):
        /// mata todo su árbol de procesos y olvida su PID persistido. Idempotente.
        /// </summary>
        private void DetenerTunelWebNodo()
        {
            try { _tunelWebNodo?.Detener(); }
            catch { /* intencional: parada best-effort del túnel */ }
            try { _tunelWebNodo?.Dispose(); }
            catch { /* intencional: dispose defensivo del túnel */ }
            _tunelWebNodo = null;
            TunnelProcessRegistry.BarrerHuerfano(TunelWebNodoSlot);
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
                // v2.9.8: el buzón se crea él mismo. Antes, si Godot aún no había
                // escrito su primera petición, el bucle salía y no volvía a mirar.
                Directory.CreateDirectory(reqDir);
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
        /// <summary>
        /// El catálogo de avatares de Godot usa ids ("AVMJ1"), no rutas. Si llega
        /// una ruta ("res://avatares/AVMJ1.tscn"), se reduce a su id.
        /// </summary>
        private static string NormalizarAvatarId(string? valor)
        {
            string v = (valor ?? "").Trim();
            if (v.Length == 0) return "";
            if (!v.Contains('/') && !v.Contains('\\'))
                return v.ToUpperInvariant();
            string archivo = Path.GetFileNameWithoutExtension(v);
            if (archivo.EndsWith("Ch3D", StringComparison.OrdinalIgnoreCase))
                archivo = archivo[..^4];
            return archivo.ToUpperInvariant();
        }

        internal object? ProcesarLlamadaDao(string method, string path, System.Text.Json.JsonElement body)
        {
            bool esRemoto = body.ValueKind == System.Text.Json.JsonValueKind.Object
                && body.TryGetProperty("remoto", out var jr)
                && jr.ValueKind == System.Text.Json.JsonValueKind.True;

            // POST /api/session/connect  → genera token, registra nick básico
            if (method == "POST" && path == "/api/session/connect")
            {
                string nick = body.ValueKind == System.Text.Json.JsonValueKind.Object
                    ? (body.TryGetProperty("nick", out var jn) ? jn.GetString() ?? "Vecino" : "Vecino")
                    : "Vecino";
                string token = Guid.NewGuid().ToString("N");
                _daoTokens[token] = nick;
                string id = _daoDaoMiembros.TryGetValue(nick, out var previo)
                    && previo.TryGetProperty("id", out var jPrevId)
                    && !string.IsNullOrWhiteSpace(jPrevId.GetString())
                    ? jPrevId.GetString()!
                    : Guid.NewGuid().ToString("N")[..8];
                // Pre-registrar el miembro con la URL del túnel activo
                string url = _urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "";
                _daoDaoMiembros[nick] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                    System.Text.Json.JsonSerializer.Serialize(new
                    {
                        id,
                        nick,
                        avatar = "",
                        url,
                        esPropio = !esRemoto,
                        lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                    }));
                Console.WriteLine($"[IpcDao] Sesión conectada: nick={nick} remoto={esRemoto} token={token[..8]}…");
                return new { token, nick, url };
            }

            // POST /api/dao/register  → registra avatar y confirma miembro
            if (method == "POST" && path == "/api/dao/register")
            {
                string token  = body.ValueKind == System.Text.Json.JsonValueKind.Object && body.TryGetProperty("token",  out var jt) ? jt.GetString() ?? "" : "";
                string nick   = body.ValueKind == System.Text.Json.JsonValueKind.Object && body.TryGetProperty("nick",   out var jn) ? jn.GetString() ?? "" : "";
                string avatar = NormalizarAvatarId(body.ValueKind == System.Text.Json.JsonValueKind.Object && body.TryGetProperty("avatar", out var ja) ? ja.GetString() : "");
                if (!_daoTokens.TryGetValue(token, out string? nickToken))
                    nickToken = nick;
                string id = _daoDaoMiembros.TryGetValue(nickToken, out var previo)
                    && previo.TryGetProperty("id", out var jPrevId)
                    && !string.IsNullOrWhiteSpace(jPrevId.GetString())
                    ? jPrevId.GetString()!
                    : Guid.NewGuid().ToString("N")[..8];
                string url = _urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "";
                var miembro = new
                {
                    id,
                    nick     = nickToken,
                    avatar,
                    url,
                    esPropio = !esRemoto,
                    lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                };
                _daoDaoMiembros[nickToken] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                    System.Text.Json.JsonSerializer.Serialize(miembro));
                Console.WriteLine($"[IpcDao] Miembro registrado: {nickToken} avatar={avatar} remoto={esRemoto}");
                Dispatcher.InvokeAsync(() =>
                {
                    ActualizarIndicadorCadenaUI(
                        _p2pServicio?.Cadena?.Registro.Resumen(DateTimeOffset.UtcNow) ?? "Sesión activa",
                        _p2pServicio?.Cadena?.SenalPropia());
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
                // v2.9.10: se devuelve el id del avatar, no la ruta. Godot crea el
                // avatar del vecino con Catalogo.crear(id): una ruta no se resuelve
                // y la consola repite "No se pudo cargar el avatar".
                // v2.9.11: el miembro local del anfitrión lleva esPropio=true. Para su propio
                // Godot se omite para no duplicarlo; a invitados remotos sí se les entrega
                // porque IslaUnicaLucIA.gd descarta por _miembro_id.
                return _daoDaoMiembros.Values
                    .Where(m => esRemoto || !(m.TryGetProperty("esPropio", out var esPropio) &&
                                              esPropio.ValueKind == System.Text.Json.JsonValueKind.True))
                    .Select(m =>
                {
                    var copia = new Dictionary<string, object?>(StringComparer.OrdinalIgnoreCase);
                    foreach (var prop in m.EnumerateObject())
                    {
                        object? v = prop.Value.ValueKind switch
                        {
                            System.Text.Json.JsonValueKind.String => prop.Value.GetString(),
                            System.Text.Json.JsonValueKind.True => true,
                            System.Text.Json.JsonValueKind.False => false,
                            System.Text.Json.JsonValueKind.Number when prop.Value.TryGetInt64(out long l) => l,
                            _ => prop.Value.Clone()
                        };
                        if (string.Equals(prop.Name, "avatar", StringComparison.OrdinalIgnoreCase))
                            v = NormalizarAvatarId(prop.Value.GetString());
                        else if (esRemoto && string.Equals(prop.Name, "esPropio", StringComparison.OrdinalIgnoreCase))
                            v = false;
                        copia[prop.Name] = v;
                    }
                    return copia;
                }).ToArray();
            }

            // POST /api/dao/heartbeat  → renueva presencia
            if (method == "POST" && path == "/api/dao/heartbeat")
            {
                string id = body.ValueKind == System.Text.Json.JsonValueKind.Object && body.TryGetProperty("id", out var ji) ? ji.GetString() ?? "" : "";
                // Actualizar lastSeen del miembro con ese id preservando esPropio
                foreach (var kv in _daoDaoMiembros.ToArray())
                {
                    if (kv.Value.TryGetProperty("id", out var kId) && kId.GetString() == id)
                    {
                        string nick   = kv.Value.TryGetProperty("nick",   out var kn) ? kn.GetString() ?? "" : kv.Key;
                        string avatar = kv.Value.TryGetProperty("avatar", out var ka) ? ka.GetString() ?? "" : "";
                        string url    = kv.Value.TryGetProperty("url",    out var ku) && !string.IsNullOrWhiteSpace(ku.GetString())
                            ? ku.GetString()!
                            : (_urlPublica ?? App.WebNodo.PublicTunnelUrl ?? "");
                        bool eraPropio = kv.Value.TryGetProperty("esPropio", out var ep)
                            && ep.ValueKind == System.Text.Json.JsonValueKind.True;
                        _daoDaoMiembros[kv.Key] = System.Text.Json.JsonSerializer.Deserialize<System.Text.Json.JsonElement>(
                            System.Text.Json.JsonSerializer.Serialize(new { id, nick, avatar, url, esPropio = eraPropio, lastSeen = DateTimeOffset.UtcNow.ToUnixTimeSeconds() }));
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
                    // Un solo túnel público por visor (WebNodo). El nodo P2P local atiende en loopback/LAN
                // sin levantar un segundo cloudflared en paralelo.
                await _p2pServicio.IniciarSoloNodoAsync();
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
