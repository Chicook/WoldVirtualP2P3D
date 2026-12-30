using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad.Blindaje;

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
        public const int PuertoBeacon = ConfigRed.PuertoBalizaUdp;
        public const int PuertoGodot = ConfigRed.PuertoMotorWs;
        public const string MarcaBeacon = "WOLDVIRTUAL_HOST";
        public const int LongitudMaximaBeacon = 128;
        private const int MaxBytesCuerpo = 64 * 1024;

        public sealed class ResultadoLan
        {
            public List<string> Nodos { get; } = new();
            public Dictionary<string, int> Puertos { get; } = new(StringComparer.OrdinalIgnoreCase);
            /// <summary>Puerto HTTP de la API P2P por IP (baliza <c>_API_</c>): señal y control, no el mundo.</summary>
            public Dictionary<string, int> PuertosApi { get; } = new(StringComparer.OrdinalIgnoreCase);
            /// <summary>Prefijo de identidad del nodo anunciado (<c>_N_</c>); se contrasta con la señal firmada.</summary>
            public Dictionary<string, string> NodoIds { get; } = new(StringComparer.OrdinalIgnoreCase);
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
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

            udp.Client.ReceiveTimeout = 200;
            var fin = DateTime.UtcNow.AddMilliseconds(Math.Max(300, timeoutMs));
            while (DateTime.UtcNow < fin && !ct.IsCancellationRequested)
            {
                try
                {
                    var origen = new IPEndPoint(IPAddress.Any, 0);
                    byte[] datos = udp.Receive(ref origen);
                    if (datos.Length > LongitudMaximaBeacon) continue;
                    if (!EsIpLanPermitida(origen.Address)) continue;
                    string mensaje = Encoding.UTF8.GetString(datos);
                    if (!TryParsearBaliza(mensaje, out int puerto, out int? puertoApi, out string? nodoIdCorto)) continue;
                    string ip = origen.Address.ToString();
                    if (!incluirPropio && propias.Contains(ip)) continue;

                    res.Puertos[ip] = puerto;
                    if (puertoApi.HasValue) res.PuertosApi[ip] = puertoApi.Value;
                    if (!string.IsNullOrWhiteSpace(nodoIdCorto)) res.NodoIds[ip] = nodoIdCorto!;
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
        /// Forma de la baliza: <c>WOLDVIRTUAL_HOST_WS_&lt;puerto&gt;</c> con sufijo
        /// opcional <c>_API_&lt;puerto&gt;</c> y huella opcional <c>_N_&lt;16 hex&gt;</c>
        /// del nodo emisor. Cualquier otro texto o puerto fuera de rango se descarta;
        /// la huella de la baliza es una sugerencia que se contrasta con la señal
        /// firmada de <c>/api/p2p-status</c>.
        /// </summary>
        public static bool TryParsearBaliza(string mensaje, out int puertoMundo, out int? puertoApi)
            => TryParsearBaliza(mensaje, out puertoMundo, out puertoApi, out _);

        public static bool TryParsearBaliza(
            string mensaje, out int puertoMundo, out int? puertoApi, out string? nodoIdCorto)
        {
            puertoMundo = PuertoGodot;
            puertoApi = null;
            nodoIdCorto = null;
            if (string.IsNullOrEmpty(mensaje)) return false;

            string prefijo = MarcaBeacon + "_WS_";
            if (!mensaje.StartsWith(prefijo, StringComparison.Ordinal)) return false;

            string resto = mensaje[prefijo.Length..];
            int corte = resto.IndexOf('_');
            string tokenWs = corte >= 0 ? resto[..corte] : resto;
            if (!TryPuerto(tokenWs, out int puerto)) return false;
            puertoMundo = puerto;

            if (corte < 0) return true;
            string cola = resto[corte..];
            const string sufijoApi = "_API_";
            if (!cola.StartsWith(sufijoApi, StringComparison.Ordinal))
                return TryNodoIdCola(cola, out nodoIdCorto);

            string restoApi = cola[sufijoApi.Length..];
            int corteNodo = restoApi.IndexOf("_N_", StringComparison.Ordinal);
            string tokenApi = corteNodo >= 0 ? restoApi[..corteNodo] : restoApi;
            if (!TryPuerto(tokenApi, out int puertoApiLeido) || puertoApiLeido <= 0) return false;
            puertoApi = puertoApiLeido;
            return corteNodo < 0 || TryNodoIdCola(restoApi[corteNodo..], out nodoIdCorto);
        }

        private static bool TryNodoIdCola(string cola, out string? nodoIdCorto)
        {
            nodoIdCorto = null;
            const string prefijoNodo = "_N_";
            if (!cola.StartsWith(prefijoNodo, StringComparison.Ordinal)) return false;
            string id = cola[prefijoNodo.Length..];
            if (id.Length != SenalTunel.LongitudNodoIdBaliza) return false;
            foreach (char c in id)
            {
                bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
                if (!hex) return false;
            }
            nodoIdCorto = id;
            return true;
        }

        private static bool TryPuerto(string texto, out int puerto)
        {
            puerto = 0;
            if (string.IsNullOrEmpty(texto)) return false;
            if (!int.TryParse(texto, NumberStyles.None, CultureInfo.InvariantCulture, out int valor)) return false;
            if (valor <= 0 || valor > 65535) return false;
            puerto = valor;
            return true;
        }

        /// <summary>
        /// La baliza sólo se acepta desde la red local (privada, loopback o enlace local),
        /// nunca desde una dirección pública o multicast.
        /// </summary>
        public static bool EsIpLanPermitida(IPAddress ip)
        {
            if (ip is null) return false;
            if (ip.AddressFamily == AddressFamily.InterNetwork)
            {
                if (IPAddress.IsLoopback(ip)) return true;
                byte[] b = ip.GetAddressBytes();
                if (b[0] == 10) return true;
                if (b[0] == 172 && b[1] >= 16 && b[1] <= 31) return true;
                if (b[0] == 192 && b[1] == 168) return true;
                if (b[0] == 169 && b[1] == 254) return true;
                return false;
            }
            if (ip.AddressFamily == AddressFamily.InterNetworkV6)
            {
                if (IPAddress.IsLoopback(ip)) return true;
                if (ip.IsIPv6LinkLocal) return true;
                byte[] b = ip.GetAddressBytes();
                return b.Length == 16 && b[0] == 0xfc && (b[1] & 0xfe) == 0x00;
            }
            return false;
        }

        /// <summary>
        /// True si el nodo del enlace está en línea. Consulta
        /// <c>/api/p2p-status</c> de su portal, que es lectura pública y no
        /// revela más de lo que ya muestra su página.
        ///
        /// Endurecido contra SSRF: sólo http/https, sin seguir redirecciones,
        /// con cota de bytes y tiempo en la llamada.
        /// </summary>
        public static async Task<bool> ConsultarNodoAsync(string url, CancellationToken ct = default)
        {
            string? json = await ObtenerCuerpoEstadoAsync(url, ct).ConfigureAwait(false);
            if (string.IsNullOrWhiteSpace(json)) return false;
            try
            {
                using var doc = JsonDocument.Parse(json, LimitesEntrada.OpcionesJson);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return false;
                if (!root.TryGetProperty("online", out var online) || online.ValueKind != JsonValueKind.True)
                    return false;

                // Si el nodo declara la señal identificada (servicio WoldVirtualP2P3D),
                // la firma ECDSA y la coherencia deben verificar; un texto que dice ser
                // WoldVirtual sin firma válida se rechaza. Sin marcador se acepta como
                // nodo legado (solo presencia) para no romper versiones anteriores.
                bool declaraServicio = root.TryGetProperty("servicio", out _);
                bool declaraSenal = root.TryGetProperty("senal", out _);
                if (declaraServicio || declaraSenal)
                    return await VerificarEstadoIdentificadoAsync(root).ConfigureAwait(false);
                return true;
            }
            catch
            {
                return false;
            }
        }

        /// <summary>
        /// Consulta la señal de túnel firmada del nodo. Devuelve null si el nodo no
        /// está en línea, no declara ser WoldVirtualP2P3D o la firma no verifica.
        /// </summary>
        public static async Task<SenalTunelPublicada?> ConsultarSenalAsync(string url, CancellationToken ct = default)
        {
            string? json = await ObtenerCuerpoEstadoAsync(url, ct).ConfigureAwait(false);
            if (string.IsNullOrWhiteSpace(json)) return null;
            try
            {
                using var doc = JsonDocument.Parse(json, LimitesEntrada.OpcionesJson);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return null;
                if (!root.TryGetProperty("online", out var online) || online.ValueKind != JsonValueKind.True)
                    return null;
                return await VerificarEstadoIdentificadoAsync(root, exigirSenal: true).ConfigureAwait(false)
                    ? LeerSenal(root)
                    : null;
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return null; }
        }

        private static Task<bool> VerificarEstadoIdentificadoAsync(JsonElement root, bool exigirSenal = false)
        {
            if (!root.TryGetProperty("servicio", out var servicio) ||
                servicio.ValueKind != JsonValueKind.String ||
                servicio.GetString() != SenalTunel.Servicio)
                return Task.FromResult(false);
            if (!root.TryGetProperty("protocolo", out var protocolo) ||
                protocolo.ValueKind != JsonValueKind.Number ||
                !protocolo.TryGetInt32(out int numero) || numero != SenalTunel.Protocolo)
                return Task.FromResult(false);
            if (!root.TryGetProperty("senal", out var senalEl) ||
                !SenalTunelPublicada.TryParse(senalEl, out SenalTunelPublicada? senal) ||
                senal == null)
                return Task.FromResult(false);
            if (!root.TryGetProperty("nodo_id", out var nodoId) ||
                nodoId.ValueKind != JsonValueKind.String ||
                nodoId.GetString() != senal.NodoId)
                return Task.FromResult(false);
            if (root.TryGetProperty("online", out var online) && online.ValueKind != JsonValueKind.True)
                return Task.FromResult(false);
            return Task.FromResult(!exigirSenal || senal.EsValida(out _));
        }

        private static SenalTunelPublicada? LeerSenal(JsonElement root)
            => root.TryGetProperty("senal", out var senalEl) &&
               SenalTunelPublicada.TryParse(senalEl, out SenalTunelPublicada? senal)
                ? senal : null;

        private static async Task<string?> ObtenerCuerpoEstadoAsync(string url, CancellationToken ct)
        {
            if (!TryConstruirEndpoint(url, out string endpoint)) return null;
            try
            {
                using var http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(6));
                using var respuesta = await http
                    .GetAsync(endpoint, HttpCompletionOption.ResponseHeadersRead, ct)
                    .ConfigureAwait(false);
                if (!respuesta.IsSuccessStatusCode) return null;
                return await LeerCuerpoAcotadoAsync(respuesta, ct).ConfigureAwait(false);
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return null; }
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
                if (IPAddress.TryParse(host.Trim('[', ']'), out IPAddress? ip) && !EsIpSondeable(ip))
                    return false;
                return await TcpRespondeAsync(host, puerto, 2500, ct).ConfigureAwait(false);
            }

            return await ConsultarNodoAsync("https://" + limpia, ct).ConfigureAwait(false);
        }

        /// <summary>
        /// Política de destino del sondeo (anti-SSRF): sólo http/https y nunca
        /// direcciones que jamás son un portal legítimo (no especificada, multicast,
        /// difusión/reservado, link-local/metadatos). Loopback y rangos privados se
        /// permiten a propósito porque el producto es LAN-first.
        /// </summary>
        public static bool EsDestinoSondeable(Uri uri)
        {
            if (uri is null) return false;
            if (uri.Scheme != Uri.UriSchemeHttp && uri.Scheme != Uri.UriSchemeHttps) return false;
            string host = uri.Host.Trim('[', ']');
            if (!IPAddress.TryParse(host, out IPAddress? ip)) return true;
            return EsIpSondeable(ip);
        }

        private static bool EsIpSondeable(IPAddress ip)
        {
            if (IPAddress.IsLoopback(ip)) return true;
            if (ip.AddressFamily == AddressFamily.InterNetwork)
            {
                byte[] b = ip.GetAddressBytes();
                if (b[0] == 0) return false;
                if (b[0] == 169 && b[1] == 254) return false;
                if (b[0] >= 224) return false;
                return true;
            }
            if (ip.AddressFamily == AddressFamily.InterNetworkV6)
            {
                if (ip.Equals(IPAddress.IPv6Any)) return false;
                if (ip.IsIPv6LinkLocal || ip.IsIPv6SiteLocal || ip.IsIPv6Multicast) return false;
                return true;
            }
            return false;
        }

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
