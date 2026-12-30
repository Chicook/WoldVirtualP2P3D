using System.Text.RegularExpressions;

namespace Visor3D.RedP2P
{
    /// <summary>Utilidades de URL de sesión compartidas por los visores WPF y Linux.</summary>
    public static class UrlSesion
    {
        /// <summary>
        /// Oculta el valor de <c>?invitacion=</c> en una URL antes de escribirla en
        /// logs o en la UI: el token de sesión nunca se imprime en claro (F2).
        /// </summary>
        public static string RedactarInvitacion(string? url)
        {
            if (string.IsNullOrEmpty(url)) return url ?? string.Empty;
            return Regex.Replace(url, @"(?i)([?&]invitacion=)[^&\s""']*", "$1***");
        }
    }
}