using System;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Tabla canónica de puertos y parser de destinos compartido por los visores.
    /// Godot declara los mismos números en <c>Red.gd</c>; las pruebas verifican
    /// que ambas tablas coincidan. Los puertos de portal, API y HTTP se
    /// reescriben al WebSocket del motor.
    /// </summary>
    public static class ConfigRed
    {
        public const int PuertoMotorWs = 8911;
        public const int PuertoBalizaUdp = 8912;
        public const int PuertoApiP2P = 7890;
        public const int PuertoPortal = 3030;
        public const int PuertoPortalMax = 3040;
        public const int PuertoChat = 8920;
        public const int PuertoDaoModularBase = 8766;
        public const int PuertoWebNodo = 8082;
        public const int PuertoDaoPuente = 7892;
        public const int DesplazamientoProxyInterno = 100;
        public const int RangoChat = 10;
        public const int PasoInstancia = 20;
        public const int MaxInstanciasLocales = 50;

        /// <summary>
        /// Índice de instancia local tomado de <c>WVP_INSTANCE_ID</c> (1..50), o 0 en modo normal.
        /// Permite ejecutar dos o más visores en un mismo equipo sin colisión de puertos.
        /// </summary>
        public static int IndiceInstancia
        {
            get
            {
                string? raw = Environment.GetEnvironmentVariable("WVP_INSTANCE_ID");
                if (int.TryParse(raw?.Trim(), out int idx) && idx > 0 && idx <= MaxInstanciasLocales)
                    return idx;
                return 0;
            }
        }

        private static int DesplazamientoInstancia => IndiceInstancia * PasoInstancia;

        public static int PuertoMotorInstancia => PuertoMotorWs + DesplazamientoInstancia;
        public static int PuertoApiP2PInstancia => PuertoApiP2P + DesplazamientoInstancia;
        public static int PuertoPortalInstancia => PuertoPortal + DesplazamientoInstancia;
        public static int PuertoPortalMaxInstancia => PuertoPortalMax + DesplazamientoInstancia;
        public static int PuertoChatInstancia => PuertoChat + DesplazamientoInstancia;
        public static int PuertoDaoModularInstancia => PuertoDaoModularBase + DesplazamientoInstancia;
        public static int PuertoWebNodoInstancia => PuertoWebNodo + DesplazamientoInstancia;
        public static int PuertoDaoPuenteInstancia => PuertoDaoPuente + DesplazamientoInstancia;

        /// <summary>
        /// Bandera de reversión del canario F3: <c>WVP_TUNNEL_ROTATION=0</c> devuelve el
        /// ciclado clásico de proveedores sin cuarentenas. La clasificación de salud
        /// (429 nunca es OK) se mantiene siempre: es corrección, no rotación.
        /// </summary>
        public static bool RotacionTunelesActiva =>
            !string.Equals(Environment.GetEnvironmentVariable("WVP_TUNNEL_ROTATION"), "0", StringComparison.Ordinal);

        /// <summary>
        /// Puerto del relay de chat de un anfitrión LAN a partir del puerto de su
        /// mundo (baliza <c>_WS_</c>). El desplazamiento de instancia es el mismo
        /// para todos los puertos; si el puerto no encaja en la tabla, se asume
        /// la instancia base.
        /// </summary>
        public static int PuertoChatDesdePuertoMundo(int puertoMundo)
        {
            int desplazamiento = DesplazamientoDesdePuertoMundo(puertoMundo);
            return PuertoChat + desplazamiento;
        }

        /// <summary>
        /// Puerto HTTP de la API P2P (control/señal) de un anfitrión LAN a partir del
        /// puerto de su mundo (baliza <c>_WS_</c>), con el mismo desplazamiento de instancia.
        /// </summary>
        public static int PuertoApiDesdePuertoMundo(int puertoMundo)
            => PuertoApiP2P + DesplazamientoDesdePuertoMundo(puertoMundo);

        private static int DesplazamientoDesdePuertoMundo(int puertoMundo)
        {
            int desplazamiento = puertoMundo - PuertoMotorWs;
            bool valido = desplazamiento >= 0
                          && desplazamiento <= MaxInstanciasLocales * PasoInstancia
                          && desplazamiento % PasoInstancia == 0;
            return valido ? desplazamiento : 0;
        }

        /// <summary>
        /// True cuando el número leído en un enlace no es el del motor.
        /// </summary>
        public static bool EsPuertoReescribibleAlMotor(int puerto)
        {
            bool portal = puerto >= PuertoPortal && puerto <= PuertoPortalMax;
            bool portalInst = puerto >= PuertoPortalInstancia && puerto <= PuertoPortalMaxInstancia;
            bool api = puerto == PuertoApiP2P || puerto == PuertoApiP2PInstancia;
            bool http = puerto == 80 || puerto == 443;
            return portal || portalInst || api || http;
        }

        /// <summary>Parsea URL/host y aplica una única regla de destino al WebSocket del motor.</summary>
        public static bool ProbarDestino(string? entrada, out string host, out int puerto)
        {
            host = string.Empty;
            puerto = PuertoMotorWs;
            if (string.IsNullOrWhiteSpace(entrada)) return false;

            string valor = entrada.Trim().Trim('"', '\'');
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
