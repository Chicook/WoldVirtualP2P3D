using System;
using System.Net;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Central URL validation: allowed schemes, absence of credentials,
    /// rejection of suspicious web routes and SSRF destinations for P2P peers.
    /// </summary>
    /// <remarks>
    /// Spanish: Validación central de URLs: esquemas permitidos, ausencia de credenciales,
    /// rechazo de rutas web sospechosas y de destinos SSRF para pares P2P.
    /// 
    /// English: Central URL validation: allowed schemes, absence of credentials,
    /// rejection of suspicious web routes and SSRF destinations for P2P peers.
    /// </remarks>
    public static class UrlSegura
    {
        public const string CabeceraInvitacion = "X-WVP-Invitacion";

        public static bool EsUrlHttpValida(string? valor, out Uri? uri, bool permitirCredenciales = false)
        {
            uri = null;
            if (string.IsNullOrWhiteSpace(valor)) return false;
            string texto = valor.Trim();
            if (texto.Length > LimitesEntrada.MaxUrl) return false;
            if (ContieneControl(texto)) return false;
            if (!Uri.TryCreate(texto, UriKind.Absolute, out Uri? creada)) return false;
            if (!creada.Scheme.Equals(Uri.UriSchemeHttp, StringComparison.OrdinalIgnoreCase) &&
                !creada.Scheme.Equals(Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase))
                return false;
            if (string.IsNullOrWhiteSpace(creada.Host)) return false;
            if (!permitirCredenciales && !string.IsNullOrEmpty(creada.UserInfo)) return false;
            uri = creada;
            return true;
        }

        /// <summary>URL de portal/release: solo HTTPS y sin credenciales embebidas.</summary>
        public static bool EsUrlHttpsPublica(string? valor, out Uri? uri)
        {
            if (!EsUrlHttpValida(valor, out uri)) return false;
            if (uri == null || !uri.Scheme.Equals(Uri.UriSchemeHttps, StringComparison.OrdinalIgnoreCase)) return false;
            if (EsIpLocalOPeligrosa(uri.Host)) return false;
            return true;
        }

        /// <summary>
        /// URL base de un par P2P/control: HTTP(S) sin credenciales y fuera de
        /// loopback, link-local, multicast o direcciones no especificadas.
        /// </summary>
        public static bool EsUrlParPermitida(string? valor, out Uri? uri)
        {
            if (!EsUrlHttpValida(valor, out uri)) return false;
            if (uri == null) return false;
            if (EsIpLocalOPeligrosa(uri.Host)) return false;
            if (uri.AbsolutePath.Length > LimitesEntrada.MaxRutaWeb) return false;
            if (uri.Query.Length > LimitesEntrada.MaxUrl) return false;
            return true;
        }

        public static bool EsIpLocalOPeligrosa(string? host)
        {
            if (string.IsNullOrWhiteSpace(host)) return true;
            string h = host.Trim().Trim('[', ']').ToLowerInvariant();
            if (h == "localhost" || h.EndsWith(".localhost", StringComparison.Ordinal)) return true;

            if (IPAddress.TryParse(h, out IPAddress? ip))
            {
                if (ip.IsIPv4MappedToIPv6) ip = ip.MapToIPv4();
                if (IPAddress.IsLoopback(ip)) return true;
                if (ip.Equals(IPAddress.Any) || ip.Equals(IPAddress.IPv6Any)) return true;
                if (ip.Equals(IPAddress.Broadcast)) return true;
                if (ip.AddressFamily == System.Net.Sockets.AddressFamily.InterNetwork)
                {
                    byte[] b = ip.GetAddressBytes();
                    if (b[0] == 10) return false; // LAN privada permitida entre pares
                    if (b[0] == 172 && b[1] >= 16 && b[1] <= 31) return false;
                    if (b[0] == 192 && b[1] == 168) return false;
                    if (b[0] == 169 && b[1] == 254) return true; // link-local/metadata
                    if (b[0] == 127) return true;
                    if (b[0] == 0) return true;
                    if (b[0] >= 224) return true; // multicast/reservado
                }
                else
                {
                    if (ip.IsIPv6LinkLocal || ip.IsIPv6SiteLocal || ip.IsIPv6Multicast) return true;
                    byte[] b = ip.GetAddressBytes();
                    if (b.Length == 16 && b[0] == 0xfc && (b[1] & 0xfe) == 0x00) return false; // ULA LAN
                }
                return false;
            }

            // Nombres de host: se rechazan los de loopback y los que suelen apuntar a metadata local.
            if (h == "metadata.google.internal" || h.EndsWith(".internal", StringComparison.Ordinal)) return true;
            return false;
        }

        public static bool EsRutaWebPermitida(string? ruta)
        {
            if (string.IsNullOrEmpty(ruta)) return false;
            if (ruta.Length > LimitesEntrada.MaxRutaWeb) return false;
            if (!ruta.StartsWith("/", StringComparison.Ordinal)) return false;
            if (ContieneControl(ruta) || ruta.IndexOf('\\') >= 0) return false;

            string decodificada;
            try { decodificada = Uri.UnescapeDataString(ruta); }
            catch { return false; }
            if (ContieneControl(decodificada) || decodificada.IndexOf('\\') >= 0) return false;

            foreach (string segmento in decodificada.Split('/'))
            {
                if (segmento == "..") return false;
                if (segmento.Contains("%2e", StringComparison.OrdinalIgnoreCase) ||
                    segmento.Contains("%2f", StringComparison.OrdinalIgnoreCase))
                    return false;
            }
            return true;
        }

        public static string? ObtenerValorQuery(Uri? uri, string clave)
        {
            if (uri == null) return null;
            string query = uri.Query;
            if (string.IsNullOrEmpty(query)) return null;
            string[] partes = query.TrimStart('?').Split('&');
            foreach (string parte in partes)
            {
                if (parte.Length == 0) continue;
                int igual = parte.IndexOf('=');
                string nombre = igual >= 0 ? parte[..igual] : parte;
                string valor = igual >= 0 ? parte[(igual + 1)..] : "";
                if (Uri.UnescapeDataString(nombre).Equals(clave, StringComparison.OrdinalIgnoreCase))
                    return Uri.UnescapeDataString(valor);
            }
            return null;
        }

        private static bool ContieneControl(string texto)
        {
            foreach (char c in texto)
            {
                if (c == '\0' || c == '\r' || c == '\n' || char.IsControl(c) && c != '\t')
                    return true;
            }
            return false;
        }
    }
}
