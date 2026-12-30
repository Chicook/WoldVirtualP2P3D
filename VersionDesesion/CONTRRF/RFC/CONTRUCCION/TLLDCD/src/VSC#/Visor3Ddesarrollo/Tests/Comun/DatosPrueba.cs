using System;
using System.Reflection;
using System.Security.Cryptography;

namespace Visor3D.Tests.Comun
{
    /// <summary>
    /// Datos y utilidades transversales de las pruebas: tokens de sesión
    /// canónicos, generación de nonces del canal IPC y el nombre esperado del
    /// binario cuando no hay <c>release.json</c>.
    ///
    /// Es la fuente única de estos valores: antes cada prueba los redefinía, de
    /// modo que un cambio en el formato canónico obligaba a tocar varios
    /// ficheros por separado.
    /// </summary>
    public static class DatosPrueba
    {
        /// <summary>Token de sesión válido: 32 hexadecimales en minúsculas.</summary>
        public const string TokenValido = "0123456789abcdef0123456789abcdef";

        /// <summary>Segundo token válido, distinto del anterior.</summary>
        public const string OtroToken = "fedcba9876543210fedcba9876543210";

        /// <summary>Token API del portal: público, nunca debe revelar la invitación.</summary>
        public const string TokenApi = "aaaabbbbccccdddd1111222233334444";

        /// <summary>Nonce aleatorio de 256 bits en base64 (formato esperado por el canal IPC).</summary>
        public static string NonceBase64()
            => Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));

        /// <summary>
        /// Nombre del binario esperado cuando no hay <c>release.json</c>: el del
        /// ensamblado de entrada o, en su defecto, el del propio visor.
        /// </summary>
        public static string NombreBinarioEjecutable(Type tipoVisor)
            => (Assembly.GetEntryAssembly()?.GetName().Name
                ?? tipoVisor.Assembly.GetName().Name
                ?? "Visor3D") + ".exe";
    }
}
