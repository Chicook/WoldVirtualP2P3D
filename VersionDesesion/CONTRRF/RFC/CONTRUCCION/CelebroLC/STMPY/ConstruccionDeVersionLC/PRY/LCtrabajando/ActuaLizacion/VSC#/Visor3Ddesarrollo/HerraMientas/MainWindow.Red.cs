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
