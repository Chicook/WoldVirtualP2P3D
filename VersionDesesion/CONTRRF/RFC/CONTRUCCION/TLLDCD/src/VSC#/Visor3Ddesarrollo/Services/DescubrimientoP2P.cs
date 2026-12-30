using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Services
{
    /// <summary>
    /// Presencia de la red P2P antes de entrar al mundo. Dos fuentes:
    /// la baliza UDP que el anfitrión emite cada 2 s (puerto 8912, la misma que
    /// escucha <c>Red.buscar_host_en_lan</c> en Godot) y el portal del enlace de
    /// invitado. Nunca abre el WebSocket del juego: un handshake real crearía un
    /// invitado fantasma en la sesión.
    /// </summary>
    public static class DescubrimientoP2P
    {
        public const int PuertoBeacon = Visor3D.RedP2P.ConfigRed.PuertoBalizaUdp;
        public const int PuertoGodot = Visor3D.RedP2P.ConfigRed.PuertoMotorWs;
        private const string MarcaBeacon = "WOLDVIRTUAL_HOST";

        /// <summary>Cota de bytes leídos del portal: su presencia es un JSON diminuto.</summary>
        private const int MaxBytesCuerpo = 64 * 1024;

        public sealed class ResultadoLan
        {
            public List<string> Nodos { get; } = new();
            public Dictionary<string, int> Puertos { get; } = new(StringComparer.OrdinalIgnoreCase);
            /// <summary>Puerto HTTP de la API P2P por IP (baliza <c>_API_</c>): señal y DAO, no el mundo.</summary>
            public Dictionary<string, int> PuertosApi { get; } = new(StringComparer.OrdinalIgnoreCase);
            public string? Error { get; set; }
        }

        /// <summary>Escucha la baliza UDP durante <paramref name="timeoutMs"/>.</summary>
        public static Task<ResultadoLan> BuscarEnLanAsync(
            int timeoutMs = 1600, CancellationToken ct = default, bool incluirPropio = false)
            => Task.Run(() => BuscarEnLan(timeoutMs, ct, incluirPropio), ct);

        private static ResultadoLan BuscarEnLan(int timeoutMs, CancellationToken ct, bool incluirPropio)
        {
            var res = new ResultadoLan();
            using var udp = new UdpClient(AddressFamily.InterNetwork);
            try
            {
                // El motor del mismo equipo puede tener el puerto si sigue vivo;
                // compartir la dirección permite escuchar sin cerrarle el socket.
                udp.Client.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, true);
                udp.Client.Bind(new IPEndPoint(IPAddress.Any, PuertoBeacon));
            }
            catch (Exception ex)
            {
                res.Error = $"No se pudo escuchar el puerto {PuertoBeacon}: {ex.Message}";
                return res;
            }

            var propias = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { "127.0.0.1" };
            try
            {
                foreach (var ip in Dns.GetHostAddresses(Dns.GetHostName()))
                    if (ip.AddressFamily == AddressFamily.InterNetwork) propias.Add(ip.ToString());
            }
            catch { /* intencional: resolución DNS opcional; solo añade IPs propias */ }

            udp.Client.ReceiveTimeout = 200;
            var fin = DateTime.UtcNow.AddMilliseconds(Math.Max(300, timeoutMs));
            while (DateTime.UtcNow < fin && !ct.IsCancellationRequested)
            {
                try
                {
                    var origen = new IPEndPoint(IPAddress.Any, 0);
                    byte[] datos = udp.Receive(ref origen);
                    string mensaje = Encoding.UTF8.GetString(datos);
                    string ip = origen.Address.ToString();
                    if (!mensaje.StartsWith(MarcaBeacon, StringComparison.Ordinal)) continue;
                    if (!incluirPropio && propias.Contains(ip)) continue;

                    int puerto = PuertoGodot;
                    int idxWs = mensaje.IndexOf("_WS_", StringComparison.Ordinal);
                    if (idxWs > 0)
                    {
                        // El sufijo _WS_ puede ir seguido de _API_: cortar en el
                        // siguiente '_' para no intentar parsear "8911_API_7890".
                        string resto = mensaje.Substring(idxWs + 4);
                        int corte = resto.IndexOf('_');
                        if (corte >= 0) resto = resto[..corte];
                        if (int.TryParse(resto.Trim(), out int p) && p > 0 && p <= 65535)
                            puerto = p;
                    }

                    int idxApi = mensaje.IndexOf("_API_", StringComparison.Ordinal);
                    if (idxApi > 0
                        && int.TryParse(mensaje.Substring(idxApi + 5).Trim(), out int pa)
                        && pa > 0 && pa <= 65535)
                    {
                        res.PuertosApi[ip] = pa;
                    }

                    res.Puertos[ip] = puerto;
                    if (!res.Nodos.Contains(ip)) res.Nodos.Add(ip);
                }
                catch (SocketException ex) when (ex.SocketErrorCode == SocketError.TimedOut)
                {
                    // ventana de escucha: seguir hasta agotar el tiempo
                }
                catch (SocketException)
                {
                    break;
                }
            }
            return res;
        }

        /// <summary>
        /// True si el nodo del enlace está en línea. Consulta
        /// <c>/api/p2p-status</c> de su portal, que es lectura pública y no
        /// revela más de lo que ya muestra su página.
        ///
        /// Endurecido contra SSRF (PR-A): sólo http/https, <b>sin seguir
        /// redirecciones</b> (un 3xx es el vector clásico para saltar la
        /// política de destino), con cota de bytes en el cuerpo y de tiempo en
        /// la llamada, y cancelable por <paramref name="ct"/>.
        /// </summary>
        public static async Task<bool> ConsultarNodoAsync(string url, CancellationToken ct = default)
        {
            if (!TryConstruirEndpoint(url, out string endpoint)) return false;
            try
            {
                using var http = Visor3D.Services.HttpClientFactory.CrearSinRedireccion(TimeSpan.FromSeconds(6));
                using var respuesta = await http
                    .GetAsync(endpoint, HttpCompletionOption.ResponseHeadersRead, ct)
                    .ConfigureAwait(false);
                if (!respuesta.IsSuccessStatusCode) return false;

                string json = await LeerCuerpoAcotadoAsync(respuesta, ct).ConfigureAwait(false);
                using var doc = JsonDocument.Parse(json);
                return doc.RootElement.TryGetProperty("online", out var online)
                       && online.ValueKind == JsonValueKind.True;
            }
            catch
            {
                return false;
            }
        }

        /// <summary>
        /// Comprueba una entrada cualquiera: enlace de invitación (portal) o
        /// <c>ip:8911</c> de la red local (conexión TCP al WebSocket del motor).
        /// </summary>
        public static async Task<bool> SondearAsync(string entrada, CancellationToken ct = default)
        {
            string limpia = (entrada ?? "").Trim().Trim('"', '\'');
            if (limpia.Length == 0) return false;
            if (limpia.Contains("://"))
                return await ConsultarNodoAsync(limpia, ct).ConfigureAwait(false);

            if (TrySepararHostPuerto(limpia, out string host, out int puerto))
            {
                // Misma política de destino que el sondeo HTTP: si el host es una
                // IP literal prohibida (metadatos/link-local/no especificada), no
                // se abre siquiera la conexión TCP (evita el oráculo de sondeo).
                if (IPAddress.TryParse(host.Trim('[', ']'), out IPAddress? ip) && !EsIpSondeable(ip))
                    return false;
                return await TcpRespondeAsync(host, puerto, 2500, ct).ConfigureAwait(false);
            }

            return await ConsultarNodoAsync("https://" + limpia, ct).ConfigureAwait(false);
        }

        /// <summary>
        /// Política de destino del sondeo (PR-A · anti-SSRF). Sólo http/https y
        /// nunca una dirección que jamás es un portal legítimo: no especificada
        /// (<c>0.0.0.0/8</c>, <c>::</c>), multicast, difusión/reservado ni
        /// link-local (<c>169.254.0.0/16</c> y <c>fe80::/10</c>) — ahí vive el
        /// endpoint de metadatos de las nubes (<c>169.254.169.254</c>), objetivo
        /// clásico de SSRF.
        ///
        /// Se permiten loopback y rangos privados <b>a propósito</b>: el producto
        /// es «LAN-first» y la propia autoprueba (<c>RedSelfTest</c>) consulta
        /// <c>http://127.0.0.1:{portal}</c>. Lo que se cierra es la redirección
        /// (un 3xx saltaría esta comprobación) y todo lo que no sea http/https.
        /// </summary>
        public static bool EsDestinoSondeable(Uri uri)
        {
            if (uri is null) return false;
            if (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps) return false;
            // Host nominal: se resolverá en el cliente (no se fija aquí para no
            // introducir una resolución DNS que abra un TOCTOU de rebinding).
            // Uri.Host entrega los literales IPv6 entre corchetes: quitarlos.
            string host = uri.Host.Trim('[', ']');
            if (!IPAddress.TryParse(host, out IPAddress? ip)) return true;
            return EsIpSondeable(ip);
        }

        /// <summary>
        /// True si la IP literal puede ser un nodo P2P legítimo. Ver la política
        /// en <see cref="EsDestinoSondeable"/>.
        /// </summary>
        private static bool EsIpSondeable(IPAddress ip)
        {
            if (IPAddress.IsLoopback(ip)) return true;   // 127.0.0.0/8 y ::1 (autoprueba local)

            if (ip.AddressFamily == AddressFamily.InterNetwork)
            {
                byte[] b = ip.GetAddressBytes();
                if (b[0] == 0) return false;              // 0.0.0.0/8 «esta red»
                if (b[0] == 169 && b[1] == 254) return false; // 169.254.0.0/16 link-local + metadatos
                if (b[0] >= 224) return false;            // 224.0.0.0/4 multicast y 240.0.0.0/4 reservado
                return true;                              // privadas (10/8, 172.16/12, 192.168/16) y públicas
            }

            if (ip.AddressFamily == AddressFamily.InterNetworkV6)
            {
                if (ip.Equals(IPAddress.IPv6Any)) return false;     // ::
                if (ip.IsIPv6LinkLocal) return false;               // fe80::/10
                if (ip.IsIPv6SiteLocal) return false;               // fec0::/10 (obsoleto)
                if (ip.IsIPv6Multicast) return false;               // ff00::/8
                return true;
            }

            return false;
        }

        /// <summary>Lee el cuerpo respetando <see cref="MaxBytesCuerpo"/>.</summary>
        private static async Task<string> LeerCuerpoAcotadoAsync(HttpResponseMessage respuesta, CancellationToken ct)
        {
            await using var flujo = await respuesta.Content.ReadAsStreamAsync(ct).ConfigureAwait(false);
            var buffer = new byte[8192];
            using var acumulado = new MemoryStream();
            int leidos;
            while ((leidos = await flujo.ReadAsync(buffer.AsMemory(0, buffer.Length), ct).ConfigureAwait(false)) > 0)
            {
                int margen = MaxBytesCuerpo - (int)acumulado.Length;
                if (margen <= 0) break;
                acumulado.Write(buffer, 0, Math.Min(leidos, margen));
            }
            return Encoding.UTF8.GetString(acumulado.ToArray());
        }

        private static bool TryConstruirEndpoint(string url, out string endpoint)
        {
            endpoint = "";
            string limpia = (url ?? "").Trim().Trim('"', '\'');
            if (limpia.Length == 0) return false;
            if (!Uri.TryCreate(limpia, UriKind.Absolute, out Uri? uri)) return false;
            if (!EsDestinoSondeable(uri)) return false;
            endpoint = $"{uri.Scheme}://{uri.Authority}/api/p2p-status";
            return true;
        }

        private static bool TrySepararHostPuerto(string entrada, out string host, out int puerto)
        {
            host = entrada;
            puerto = PuertoGodot;
            if (string.IsNullOrWhiteSpace(entrada)) return false;

            int dosPuntos = entrada.LastIndexOf(':');
            if (dosPuntos > 0)
            {
                string resto = entrada[(dosPuntos + 1)..];
                if (int.TryParse(resto, out int p) && p > 0 && p <= 65535)
                {
                    host = entrada[..dosPuntos];
                    puerto = p;
                }
            }
            return !string.IsNullOrWhiteSpace(host);
        }

        private static async Task<bool> TcpRespondeAsync(string host, int puerto, int timeoutMs, CancellationToken ct)
        {
            try
            {
                using var tcp = new TcpClient();
                Task conexion = tcp.ConnectAsync(host, puerto, ct).AsTask();
                Task fin = await Task.WhenAny(conexion, Task.Delay(timeoutMs, ct)).ConfigureAwait(false);
                if (fin != conexion) return false;
                await conexion.ConfigureAwait(false);
                return tcp.Connected;
            }
            catch
            {
                return false;
            }
        }
    }
}
