using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Cryptographic primitives and constant-time comparisons used by the
    /// transverse blindness of the viewer. Does not replace session keys:
    /// centralizes their generation, verification and memory cleanup.
    /// </summary>
    /// <remarks>
    /// Spanish: Primitivas criptográficas y comparaciones en tiempo constante usadas por
    /// el blindaje transversal del visor. No sustituye a las claves de sesión:
    /// centraliza su generación, verificación y limpieza de memoria.
    /// 
    /// English: Cryptographic primitives and constant-time comparisons used by the
    /// viewer's transverse blindness. Does not replace session keys:
    /// centralizes their generation, verification and memory cleanup.
    /// </remarks>
    public static class CriptoSegura
    {
        public const int BytesTokenPorDefecto = 16;

        public static string NuevoTokenHex(int bytes = BytesTokenPorDefecto)
        {
            if (bytes < 16) bytes = 16;
            if (bytes > 64) bytes = 64;
            return Convert.ToHexString(RandomNumberGenerator.GetBytes(bytes)).ToLowerInvariant();
        }

        public static byte[] NuevoSecreto(int bytes = 32)
        {
            if (bytes < 16) bytes = 16;
            if (bytes > 128) bytes = 128;
            return RandomNumberGenerator.GetBytes(bytes);
        }

        /// <summary>Compara dos textos en tiempo constante (incluido su tamaño).</summary>
        public static bool IgualesTiempoConstante(string? a, string? b)
        {
            byte[] da = Encoding.UTF8.GetBytes(a ?? string.Empty);
            byte[] db = Encoding.UTF8.GetBytes(b ?? string.Empty);
            try
            {
                byte[] ha = SHA256.HashData(da);
                byte[] hb = SHA256.HashData(db);
                bool iguales = CryptographicOperations.FixedTimeEquals(ha, hb);
                bool mismoTamano = da.Length == db.Length;
                return iguales & mismoTamano & (a != null) & (b != null);
            }
            finally
            {
                CryptographicOperations.ZeroMemory(da);
                CryptographicOperations.ZeroMemory(db);
            }
        }

        public static bool IgualesTiempoConstante(ReadOnlySpan<byte> a, ReadOnlySpan<byte> b)
        {
            if (a.Length != b.Length) return false;
            return CryptographicOperations.FixedTimeEquals(a, b);
        }

        public static bool EsTokenHex(string? token, int bytes = BytesTokenPorDefecto)
        {
            if (token == null || token.Length != bytes * 2) return false;
            foreach (char c in token)
            {
                bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
                if (!hex) return false;
            }
            return true;
        }

        public static string Sha256Hex(ReadOnlySpan<byte> datos) =>
            Convert.ToHexString(SHA256.HashData(datos)).ToLowerInvariant();

        public static string Sha256Hex(string texto) =>
            Sha256Hex(Encoding.UTF8.GetBytes(texto ?? string.Empty));

        public static string? Sha256ArchivoHex(string ruta)
        {
            try
            {
                if (string.IsNullOrWhiteSpace(ruta) || !File.Exists(ruta)) return null;
                using var fs = new FileStream(ruta, FileMode.Open, FileAccess.Read, FileShare.Read);
                return Convert.ToHexString(SHA256.HashData(fs)).ToLowerInvariant();
            }
            catch
            {
                return null;
            }
        }

        public static string? Sha512ArchivoHex(string ruta)
        {
            try
            {
                if (string.IsNullOrWhiteSpace(ruta) || !File.Exists(ruta)) return null;
                using var fs = new FileStream(ruta, FileMode.Open, FileAccess.Read, FileShare.Read);
                return Convert.ToHexString(SHA512.HashData(fs)).ToLowerInvariant();
            }
            catch
            {
                return null;
            }
        }

        public static string Sha256Hex(Stream stream)
        {
            using var sha = SHA256.Create();
            return Convert.ToHexString(sha.ComputeHash(stream)).ToLowerInvariant();
        }

        public static string HmacBase64(byte[] secreto, string datos)
        {
            ArgumentNullException.ThrowIfNull(secreto);
            using var hmac = new HMACSHA256(secreto);
            return Convert.ToBase64String(hmac.ComputeHash(Encoding.UTF8.GetBytes(datos ?? string.Empty)));
        }

        public static bool VerificarHmacBase64(byte[] secreto, string datos, string? macBase64)
        {
            if (secreto == null || secreto.Length == 0 || string.IsNullOrWhiteSpace(macBase64)) return false;
            try
            {
                byte[] esperado = Convert.FromBase64String(HmacBase64(secreto, datos));
                byte[] recibido = Convert.FromBase64String(macBase64);
                try
                {
                    return esperado.Length == recibido.Length &&
                           CryptographicOperations.FixedTimeEquals(esperado, recibido);
                }
                finally
                {
                    CryptographicOperations.ZeroMemory(esperado);
                    CryptographicOperations.ZeroMemory(recibido);
                }
            }
            catch
            {
                return false;
            }
        }

        /// <summary>Compara dos hashes hexadecimales normalizando mayúsculas.</summary>
        public static bool HashHexIgual(string? a, string? b)
        {
            if (string.IsNullOrWhiteSpace(a) || string.IsNullOrWhiteSpace(b)) return false;
            string na = a.Trim().ToLowerInvariant();
            string nb = b.Trim().ToLowerInvariant();
            if (na.Length != nb.Length) return false;
            return IgualesTiempoConstante(na, nb);
        }

        public static void ZeroMemory(byte[]? datos)
        {
            if (datos != null && datos.Length > 0)
                CryptographicOperations.ZeroMemory(datos);
        }
    }
}
