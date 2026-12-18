using System;

namespace Visor3D.RedP2P
{
<<<<<<< HEAD
    /// <summary>
    /// Tabla canónica de puertos y parser de destinos compartido por los visores.
    /// Godot declara los mismos números en <c>Red.gd</c>; las pruebas verifican
    /// que ambas tablas coincidan. Los puertos de portal, API y HTTP se
    /// reescriben al WebSocket del motor.
    /// </summary>
=======
    /// <summary>Tabla canónica de puertos y parser de destinos compartido por los visores.</summary>
>>>>>>> a8d4f6520013e586bd0b9bf77296db9a4e042756
    public static class ConfigRed
    {
        public const int PuertoMotorWs = 8911;
        public const int PuertoBalizaUdp = 8912;
        public const int PuertoApiP2P = 7890;
        public const int PuertoPortal = 3030;
        public const int PuertoPortalMax = 3040;
        public const int PuertoChat = 8920;
        public const int DesplazamientoProxyInterno = 100;
        public const int RangoChat = 10;

        public static bool EsPuertoReescribibleAlMotor(int puerto) =>
            (puerto >= PuertoPortal && puerto <= PuertoPortalMax) ||
            puerto == PuertoApiP2P || puerto is 80 or 443;

        /// <summary>Parsea URL/host y aplica una única regla de destino al WebSocket del motor.</summary>
        public static bool ProbarDestino(string? entrada, out string host, out int puerto)
        {
            host = string.Empty;
            puerto = PuertoMotorWs;
            if (string.IsNullOrWhiteSpace(entrada)) return false;

            string valor = entrada.Trim().Trim('"', '\'');
<<<<<<< HEAD
            string[] esquemas = { "https://", "http://", "wss://", "ws://", "woldvirtual://" };
            bool esquemaValido = false;
            foreach (string esquema in esquemas)
            {
                if (!valor.StartsWith(esquema, StringComparison.OrdinalIgnoreCase)) continue;
                valor = valor[esquema.Length..];
                esquemaValido = true;
                break;
            }
            if (valor.Contains("://", StringComparison.Ordinal) || (!esquemaValido && valor.Contains("://", StringComparison.Ordinal))) return false;
=======
            int separadorEsquema = valor.IndexOf("://", StringComparison.Ordinal);
            if (separadorEsquema >= 0)
            {
                string esquema = valor[..separadorEsquema];
                if (!esquema.Equals("http", StringComparison.OrdinalIgnoreCase) &&
                    !esquema.Equals("https", StringComparison.OrdinalIgnoreCase) &&
                    !esquema.Equals("woldvirtual", StringComparison.OrdinalIgnoreCase) &&
                    !esquema.Equals("ws", StringComparison.OrdinalIgnoreCase) &&
                    !esquema.Equals("wss", StringComparison.OrdinalIgnoreCase))
                    return false;
                valor = valor[(separadorEsquema + 3)..];
            }
>>>>>>> a8d4f6520013e586bd0b9bf77296db9a4e042756

            int sufijo = valor.IndexOfAny(new[] { '/', '?', '#', '&', ' ', '\t' });
            if (sufijo >= 0) valor = valor[..sufijo];
            if (string.IsNullOrWhiteSpace(valor)) return false;

            string hostParseado = valor;
            int separadorPuerto = -1;
            if (valor.StartsWith("[", StringComparison.Ordinal))
            {
                int cierreIp = valor.IndexOf(']');
                if (cierreIp < 0) return false;
                hostParseado = valor[..(cierreIp + 1)];
                if (cierreIp + 1 < valor.Length)
                {
                    if (valor[cierreIp + 1] != ':') return false;
                    separadorPuerto = cierreIp + 1;
                }
            }
            else
            {
                int primero = valor.IndexOf(':');
                int ultimo = valor.LastIndexOf(':');
                if (primero >= 0 && primero == ultimo) separadorPuerto = ultimo;
            }

            if (separadorPuerto >= 0)
            {
                string puertoTexto = valor[(separadorPuerto + 1)..];
                if (!int.TryParse(puertoTexto, out int puertoLeido) || puertoLeido is < 1 or > 65535)
                    return false;
                puerto = EsPuertoReescribibleAlMotor(puertoLeido) ? PuertoMotorWs : puertoLeido;
                hostParseado = valor[..separadorPuerto];
            }

            host = hostParseado.Trim();
            return host.Length > 0;
        }
    }
}
