using System;
using System.Net;
using System.Text;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Security headers for local HTTP surfaces (WebNodo portal, P2P API and IPFS proxy)
    /// and uniform session token validation.
    /// </summary>
    /// <remarks>
    /// Spanish: Cabeceras de seguridad para las superficies HTTP locales (portal WebNodo,
    /// API P2P y proxy IPFS) y validación uniforme de tokens de sesión.
    /// 
    /// English: Security headers for local HTTP surfaces (WebNodo portal, P2P API and IPFS proxy)
    /// and uniform session token validation.
    /// </remarks>
    public static class CabecerasSeguras
    {
        public const string CspPortal =
            "default-src 'self'; " +
            "base-uri 'none'; " +
            "form-action 'self'; " +
            "frame-ancestors 'none'; " +
            "object-src 'none'; " +
            "img-src 'self' data:; " +
            "style-src 'self' 'unsafe-inline'; " +
            "script-src 'self' 'unsafe-inline'; " +
            "connect-src 'self' ws: wss:; " +
            "font-src 'self' data:";

        public const string CspApi =
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'";

        public static void AplicarPortal(HttpListenerResponse respuesta, bool esRespuestaHtml = false)
        {
            AplicarBase(respuesta, esRespuestaHtml ? CspPortal : CspApi);
            Establecer(respuesta, "X-Frame-Options", "DENY");
            Establecer(respuesta, "X-Content-Type-Options", "nosniff");
            Establecer(respuesta, "Referrer-Policy", "no-referrer");
            Establecer(respuesta, "Permissions-Policy", "camera=(), microphone=(), geolocation=()");
            Establecer(respuesta, "Cross-Origin-Resource-Policy", "same-origin");
            Establecer(respuesta, "Cache-Control", "no-store");
        }

        public static void AplicarApi(HttpListenerResponse respuesta)
        {
            AplicarBase(respuesta, CspApi);
            Establecer(respuesta, "X-Content-Type-Options", "nosniff");
            Establecer(respuesta, "X-Frame-Options", "DENY");
            Establecer(respuesta, "Referrer-Policy", "no-referrer");
            Establecer(respuesta, "Cross-Origin-Resource-Policy", "same-origin");
            Establecer(respuesta, "Cache-Control", "no-store");
        }

        private static void AplicarBase(HttpListenerResponse respuesta, string csp)
        {
            if (respuesta == null) return;
            Establecer(respuesta, "Content-Security-Policy", csp);
        }

        private static void Establecer(HttpListenerResponse respuesta, string nombre, string valor)
        {
            try { respuesta.Headers[nombre] = valor; }
            catch (Exception ex) { System.Diagnostics.Debug.WriteLine($"[Blindaje] cabecera {nombre}: {ex.Message}"); }
        }

        /// <summary>Token de sesión desde cabecera X-WVP-Invitacion, Authorization Bearer o query.</summary>
        public static string? ObtenerTokenDePeticion(HttpListenerRequest peticion, string nombreQuery = "invitacion")
        {
            if (peticion == null) return null;
            string? directo = peticion.Headers[UrlSegura.CabeceraInvitacion];
            if (!string.IsNullOrEmpty(directo)) return directo.Trim();

            string? auth = peticion.Headers["Authorization"];
            if (!string.IsNullOrEmpty(auth) && auth.StartsWith("Bearer ", StringComparison.OrdinalIgnoreCase))
                return auth[7..].Trim();

            string? query = peticion.QueryString[nombreQuery];
            return string.IsNullOrEmpty(query) ? null : query.Trim();
        }

        /// <summary>
        /// Comprueba la credencial de sesión de una petición HTTP.
        /// Fail-closed: sin credencial esperada válida la petición se deniega;
        /// la comparación es en tiempo constante.
        /// </summary>
        /// <remarks>
        /// Spanish: Comprueba la credencial de sesión de una petición HTTP.
        /// Fail-closed: sin credencial esperada válida la petición se deniega.
        /// 
        /// English: Checks the session credential of an HTTP request.
        /// Fail-closed: without a valid expected credential the request is denied.
        /// </remarks>
        public static bool TokenValido(HttpListenerRequest peticion, string? tokenEsperado, string nombreQuery = "invitacion")
        {
            if (string.IsNullOrWhiteSpace(tokenEsperado)) return false;
            string? recibido = ObtenerTokenDePeticion(peticion, nombreQuery);
            if (string.IsNullOrEmpty(recibido) || recibido.Length > LimitesEntrada.MaxToken) return false;
            return SesionSegura.CredencialCoincide(tokenEsperado, recibido);
        }

        public static bool OrigenPermitido(HttpListenerRequest peticion, params string[] origenesPermitidos)
        {
            string? origen = peticion?.Headers["Origin"];
            if (string.IsNullOrWhiteSpace(origen)) return true; // clientes nativos sin Origin
            foreach (string permitido in origenesPermitidos)
            {
                if (!string.IsNullOrWhiteSpace(permitido) &&
                    CriptoSegura.IgualesTiempoConstante(origen.Trim().TrimEnd('/'), permitido.Trim().TrimEnd('/')))
                    return true;
            }
            return false;
        }
    }
}
