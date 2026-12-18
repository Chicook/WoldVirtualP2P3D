using System;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Política única de credenciales de sesión del visor. Decide qué.token es
    /// aceptable, en qué formato y qué puede revelar cada uno.
    /// </summary>
    /// <remarks>
    /// Spanish: Política única de credenciales de sesión del visor. Centraliza el
    /// formato del token (32 hexadecimales = 16 bytes CSPRNG), la comparación en
    /// tiempo constante y, sobre todo, el principio <b>fail-closed</b>: una
    /// credencial esperada vacía o mal formada NUNCA autoriza nada.
    ///
    /// English: Single policy for the viewer's session credentials. Centralizes the
    /// token format (32 hex chars = 16 CSPRNG bytes), the constant-time comparison
    /// and, above all, the <b>fail-closed</b> principle: an empty or malformed
    /// expected credential NEVER authorizes anything.
    ///
    /// Motivo / Rationale:
    /// <list type="bullet">
    /// <item>La credencial de API del portal es PÚBLICA: viaja embebida en el HTML
    /// que sirve el propio portal. Por tanto no puede revelar material secreto
    /// (como el token de invitación de sesión).</item>
    /// <item>El token de invitación de sesión SÍ es secreto: gobierna el proxy
    /// WebSocket (/chat y raíz), el proxy de control /p2p y la API del nodo P2P.</item>
    /// <item>Comparar credenciales contra una cadena vacía devolvería «igual»
    /// con un atacante que envíe la cadena vacía: por eso se valida primero el
    /// formato de la credencial esperada.</item>
    /// </list>
    /// </remarks>
    public static class SesionSegura
    {
        /// <summary>Longitud del token de sesión en caracteres hexadecimales (16 bytes).</summary>
        public const int LongitudTokenSesion = 32;

        /// <summary>Bytes de entropía reales de un token de sesión.</summary>
        public const int BytesTokenSesion = LongitudTokenSesion / 2;

        /// <summary>
        /// Valida el formato de un token de sesión: exactamente 32 caracteres
        /// hexadecimales en minúsculas. Rechaza mayúsculas, longitud distinta,
        /// espacios y cualquier carácter no hexadecimal.
        /// </summary>
        /// <param name="token">Candidato a token de sesión.</param>
        /// <returns>true solo si el token tiene el formato canónico.</returns>
        /// <remarks>
        /// Spanish: Valida el formato de un token de sesión: exactamente 32
        /// caracteres hexadecimales en minúsculas.
        /// 
        /// English: Validates a session token format: exactly 32 lowercase
        /// hexadecimal characters.
        /// </remarks>
        public static bool EsTokenSesionValido(string? token)
        {
            if (string.IsNullOrEmpty(token)) return false;
            if (token.Length != LongitudTokenSesion) return false;
            foreach (char c in token)
            {
                bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
                if (!hex) return false;
            }
            return true;
        }

        /// <summary>
        /// Devuelve el token si tiene el formato canónico; null en caso contrario.
        /// Útil para normalizar credenciales recibidas de una URL o de una cabecera.
        /// </summary>
        /// <remarks>
        /// Spanish: Devuelve el token si tiene el formato canónico; null en caso contrario.
        /// 
        /// English: Returns the token when it has the canonical format; null otherwise.
        /// </remarks>
        public static string? NormalizarTokenSesion(string? token)
        {
            string limpio = (token ?? "").Trim();
            return EsTokenSesionValido(limpio) ? limpio : null;
        }

        /// <summary>
        /// Comprueba una credencial presentada contra la esperada, en tiempo
        /// constante y con política fail-closed.
        /// </summary>
        /// <param name="esperada">Credencial que el servidor exige. Si está vacía o mal formada, se deniega.</param>
        /// <param name="recibida">Credencial que presenta el cliente.</param>
        /// <returns>true solo si ambas credenciales son válidas y coinciden.</returns>
        /// <remarks>
        /// Spanish: Comprueba una credencial presentada contra la esperada, en tiempo
        /// constante y con política fail-closed. Si la credencial esperada está vacía
        /// o mal formada, la denegación es automática: nunca hay un token vacío que
        /// «coincida» con cualquier cosa.
        /// 
        /// English: Checks a presented credential against the expected one, in
        /// constant time and with a fail-closed policy. If the expected credential is
        /// empty or malformed, denial is automatic: an empty token never "matches".
        /// </remarks>
        public static bool CredencialCoincide(string? esperada, string? recibida)
        {
            // Fail-closed: sin credencial esperada válida no hay autorización posible.
            if (!EsTokenSesionValido(esperada)) return false;

            string? limpia = NormalizarTokenSesion(recibida);
            if (limpia == null) return false;

            return CriptoSegura.IgualesTiempoConstante(limpia, esperada);
        }

        /// <summary>
        /// Extrae y normaliza un token de sesión de una URL de invitación
        /// (<c>?invitacion=&lt;token&gt;</c>). Ignora cualquier otro parámetro.
        /// </summary>
        /// <param name="url">URL absoluta de la que extraer la credencial.</param>
        /// <returns>El token canónico o null si no hay uno válido.</returns>
        /// <remarks>
        /// Spanish: Extrae y normaliza un token de sesión de una URL de invitación
        /// (<c>?invitacion=&lt;token&gt;</c>). Ignora cualquier otro parámetro.
        /// 
        /// English: Extracts and normalizes a session token from an invitation URL
        /// (<c>?invitacion=&lt;token&gt;</c>). Any other parameter is ignored.
        /// </remarks>
        public static string? ExtraerTokenDeUrl(string? url)
        {
            if (string.IsNullOrWhiteSpace(url)) return null;
            if (!Uri.TryCreate(url.Trim(), UriKind.Absolute, out Uri? uri)) return null;

            string query = uri.Query.TrimStart('?');
            if (query.Length == 0) return null;

            foreach (string parte in query.Split('&', StringSplitOptions.RemoveEmptyEntries))
            {
                int igual = parte.IndexOf('=');
                if (igual <= 0) continue;
                string nombre = Uri.UnescapeDataString(parte[..igual]);
                if (!nombre.Equals("invitacion", StringComparison.OrdinalIgnoreCase)) continue;

                string valor = Uri.UnescapeDataString(parte[(igual + 1)..]);
                return NormalizarTokenSesion(valor);
            }
            return null;
        }

        /// <summary>
        /// Registra en la auditoría del blindaje un intento de uso con credencial
        /// inválida, sin volcar el valor recibido.
        /// </summary>
        /// <param name="categoria">Componente que rechaza (WebNodo, Chat, P2P…).</param>
        /// <param name="evento">Nombre corto del evento.</param>
        /// <param name="detalle">Contexto no sensible (ruta, IP, motivo).</param>
        /// <remarks>
        /// Spanish: Registra en la auditoría del blindaje un intento de uso con
        /// credencial inválida, sin volcar el valor recibido.
        /// 
        /// English: Records a blindaje audit entry for an invalid credential attempt,
        /// without dumping the received value.
        /// </remarks>
        public static void AuditarCredencialInvalida(string categoria, string evento, string? detalle = null)
        {
            AuditoriaBlindaje.Amenaza(categoria, evento, detalle);
        }
    }
}
