using System;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Tabla única de puertos del visor. Godot declara los mismos números en
    /// <c>Red.gd</c>; la prueba <c>test_config_red</c> obliga a que coincidan.
    /// Un puerto del portal, de la API o de HTTP no escucha el mundo: se
    /// reescribe al WebSocket del motor.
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

        /// <summary>
        /// Corta esquema, ruta y puerto de un destino escrito por el usuario.
        /// </summary>
        public static bool ProbarDestino(string? entrada, out string host, out int puerto)
        {
            host = "";
            puerto = PuertoMotorWs;
            if (string.IsNullOrWhiteSpace(entrada)) return false;

            string s = entrada.Trim().Trim('"', '\'');
            if (s.StartsWith("https://", StringComparison.OrdinalIgnoreCase)) s = s["https://".Length..];
            else if (s.StartsWith("http://", StringComparison.OrdinalIgnoreCase)) s = s["http://".Length..];
            else if (s.StartsWith("wss://", StringComparison.OrdinalIgnoreCase)) s = s["wss://".Length..];
            else if (s.StartsWith("ws://", StringComparison.OrdinalIgnoreCase)) s = s["ws://".Length..];
            else if (s.StartsWith("woldvirtual://", StringComparison.OrdinalIgnoreCase)) s = s["woldvirtual://".Length..];

            int barra = s.IndexOf('/');
            if (barra >= 0) s = s[..barra];

            int dosPuntos = s.LastIndexOf(':');
            if (dosPuntos > 0 && dosPuntos < s.Length - 1
                && int.TryParse(s[(dosPuntos + 1)..], out int leido))
            {
                puerto = EsPuertoReescribibleAlMotor(leido) ? PuertoMotorWs : leido;
                s = s[..dosPuntos];
            }

            host = s.Trim();
            return host.Length > 0;
        }
    }
}
