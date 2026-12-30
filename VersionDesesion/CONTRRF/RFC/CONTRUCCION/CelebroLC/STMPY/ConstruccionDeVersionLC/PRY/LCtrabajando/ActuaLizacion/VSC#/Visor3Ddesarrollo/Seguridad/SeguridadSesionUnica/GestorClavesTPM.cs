// GestorClavesTPM.cs
// Namespace: Visor3D.Seguridad.SesionUnica
// Gestión de claves criptográficas con soporte TPM 2.0 (Microsoft Platform Crypto Provider)
// y fallback a Software KSP (CNG) cuando el TPM no está disponible.
// Solo dependencias: System.*, System.Security.Cryptography, Microsoft.Win32, P/Invoke (ncrypt.dll / bcrypt.dll).
// Compatible con .NET 8 Windows.

using System;
using Visor3D.Services;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace Visor3D.Seguridad.SesionUnica
{
    /// <summary>
    /// Gestión de claves criptográficas con soporte TPM 2.0 (Microsoft Platform Crypto Provider)
    /// y fallback a DPAPI cuando el TPM no está disponible o la clave no es sellable.
    ///
    /// Prioridad:
    ///   1. TPM físico — clave no exportable, sellada a PCR si disponible
    ///   2. Software KSP (CNG) — clave no exportable pero sin hardware root
    ///   3. DPAPI — última línea (AlmacenSeguro ya lo hace para el secreto maestro)
    ///
    /// Las claves se identifican por nombre: "LuciaSecureCore_v1_&lt;cuentaId&gt;"
    /// La clave privada NUNCA sale del KSP. Solo se expone la clave pública.
    /// Las operaciones de firma se realizan en el KSP (NCryptSignHash).
    /// </summary>
    public static class GestorClavesTPM
    {
        // ─────────────────────────────────────────────────────────────────────────
        // Constantes NCrypt / BCrypt
        // ─────────────────────────────────────────────────────────────────────────

        private const string NCRYPT_RSA_ALGORITHM               = "RSA";
        private const string MS_PLATFORM_CRYPTO_PROVIDER        = "Microsoft Platform Crypto Provider";
        private const string MS_KEY_STORAGE_PROVIDER            = "Microsoft Software Key Storage Provider";
        private const string BCRYPT_RSAPUBLIC_BLOB              = "RSAPUBLICBLOB";
        private const string NCRYPT_ALGORITHM_PROPERTY          = "Algorithm Name";
        private const string NCRYPT_LENGTH_PROPERTY             = "Length";
        private const string NCRYPT_EXPORT_POLICY_PROPERTY      = "Export Policy";
        private const string NCRYPT_KEY_USAGE_PROPERTY          = "Key Usage";
        private const string BCRYPT_SHA256_ALGORITHM            = "SHA256";

        // NCrypt flags
        private const uint NCRYPT_SILENT_FLAG                   = 0x00000040;
        private const uint NCRYPT_OVERWRITE_KEY_FLAG            = 0x00000080;
        private const uint NCRYPT_PERSIST_FLAG                  = 0x00000001;
        private const uint NCRYPT_ALLOW_EXPORT_FLAG             = 0x00000001;
        private const uint NCRYPT_ALLOW_PLAINTEXT_EXPORT_FLAG   = 0x00000002;
        private const uint NCRYPT_ALLOW_ARCHIVING_FLAG          = 0x00000004;
        private const uint NCRYPT_ALLOW_PLAINTEXT_ARCHIVING_FLAG = 0x00000008;
        // Export policy = 0 means NOT exportable
        private const uint NCRYPT_NO_EXPORT_FLAG                = 0x00000000;
        // Key usage
        private const uint NCRYPT_ALLOW_SIGNING_FLAG            = 0x00000001;
        private const uint NCRYPT_ALLOW_DECRYPT_FLAG            = 0x00000002;

        // NCrypt property flags
        private const uint NCRYPT_PROPERTY_SET_NO_FLAG          = 0x00000000;
        private const uint NCRYPT_PERSIST_ONLY_FLAG             = 0x40000000;

        // NCryptFinalizeKey flags
        private const uint NCRYPT_NO_FLAG                       = 0x00000000;

        // BCrypt/NCrypt error codes
        private const int NTE_BAD_KEYSET                        = unchecked((int)0x80090016);
        private const int NTE_NO_KEY                            = unchecked((int)0x8009002D);
        private const int ERROR_SUCCESS                         = 0;

        // BCrypt padding info for PSS / PKCS1
        private const uint BCRYPT_PAD_PKCS1                     = 0x00000002;

        // ─────────────────────────────────────────────────────────────────────────
        // P/Invoke — ncrypt.dll
        // ─────────────────────────────────────────────────────────────────────────

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptOpenStorageProvider(
            out IntPtr phProvider,
            string pszProviderName,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptCreatePersistedKey(
            IntPtr hProvider,
            out IntPtr phKey,
            string pszAlgId,
            string? pszKeyName,
            uint dwLegacyKeySpec,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptSetProperty(
            IntPtr hObject,
            string pszProperty,
            byte[] pbInput,
            uint cbInput,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptFinalizeKey(
            IntPtr hKey,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptOpenKey(
            IntPtr hProvider,
            out IntPtr phKey,
            string pszKeyName,
            uint dwLegacyKeySpec,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptExportKey(
            IntPtr hKey,
            IntPtr hExportKey,
            string pszBlobType,
            IntPtr pParameterList,
            byte[]? pbOutput,
            uint cbOutput,
            out uint pcbResult,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptSignHash(
            IntPtr hKey,
            IntPtr pPaddingInfo,
            byte[] pbHashValue,
            uint cbHashValue,
            byte[]? pbSignature,
            uint cbSignature,
            out uint pcbResult,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptDeleteKey(
            IntPtr hKey,
            uint dwFlags);

        [DllImport("ncrypt.dll", CharSet = CharSet.Unicode, SetLastError = false)]
        private static extern int NCryptFreeObject(IntPtr hObject);

        // ─────────────────────────────────────────────────────────────────────────
        // Struct para BCRYPT_PKCS1_PADDING_INFO
        // ─────────────────────────────────────────────────────────────────────────

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        private struct BCRYPT_PKCS1_PADDING_INFO
        {
            [MarshalAs(UnmanagedType.LPWStr)]
            public string pszAlgId;
        }

        // ─────────────────────────────────────────────────────────────────────────
        // Helpers privados
        // ─────────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Intenta abrir un KSP por nombre. Devuelve el handle o IntPtr.Zero si falla.
        /// </summary>
        private static IntPtr AbrirProvider(string providerName)
        {
            int status = NCryptOpenStorageProvider(out IntPtr hProv, providerName, 0);
            return status == ERROR_SUCCESS ? hProv : IntPtr.Zero;
        }

        /// <summary>
        /// Libera un handle NCrypt si es válido (no lanza).
        /// </summary>
        private static void LiberarHandle(IntPtr h)
        {
            if (h != IntPtr.Zero)
            {
                try { NCryptFreeObject(h); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }
        }

        /// <summary>
        /// Establece una propiedad DWORD en un objeto NCrypt.
        /// </summary>
        private static int SetPropertyDword(IntPtr hObj, string property, uint value)
        {
            byte[] buf = BitConverter.GetBytes(value);
            return NCryptSetProperty(hObj, property, buf, (uint)buf.Length, NCRYPT_PROPERTY_SET_NO_FLAG);
        }

        /// <summary>
        /// Abre la clave por nombre probando primero TPM y luego Software KSP.
        /// Devuelve (hProvider, hKey) o (Zero, Zero) si no existe.
        /// El llamador debe liberar ambos handles.
        /// </summary>
        private static (IntPtr hProv, IntPtr hKey) AbrirClaveExistente(string nombreClave)
        {
            // Prioridad 1: TPM
            IntPtr hProv = AbrirProvider(MS_PLATFORM_CRYPTO_PROVIDER);
            if (hProv != IntPtr.Zero)
            {
                int s = NCryptOpenKey(hProv, out IntPtr hKey, nombreClave, 0, NCRYPT_SILENT_FLAG);
                if (s == ERROR_SUCCESS)
                    return (hProv, hKey);
                LiberarHandle(hProv);
            }

            // Prioridad 2: Software KSP
            hProv = AbrirProvider(MS_KEY_STORAGE_PROVIDER);
            if (hProv != IntPtr.Zero)
            {
                int s = NCryptOpenKey(hProv, out IntPtr hKey, nombreClave, 0, NCRYPT_SILENT_FLAG);
                if (s == ERROR_SUCCESS)
                    return (hProv, hKey);
                LiberarHandle(hProv);
            }

            return (IntPtr.Zero, IntPtr.Zero);
        }

        // ─────────────────────────────────────────────────────────────────────────
        // API pública
        // ─────────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Comprueba si el TPM 2.0 (Microsoft Platform Crypto Provider) está disponible en este equipo.
        /// Nunca lanza excepción.
        /// </summary>
        public static bool TpmDisponible()
        {
            try
            {
                IntPtr hProv = AbrirProvider(MS_PLATFORM_CRYPTO_PROVIDER);
                if (hProv == IntPtr.Zero) return false;
                LiberarHandle(hProv);
                return true;
            }
            catch(Exception ex){
                Debug.WriteLine($"[GestorClavesTPM] TpmDisponible excepción: {ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// Crea una clave RSA-2048 persistente con el nombre dado.
        /// Intenta primero el TPM (Microsoft Platform Crypto Provider).
        /// Si falla, cae al Software KSP (Microsoft Software Key Storage Provider).
        /// La clave privada NO es exportable.
        /// Devuelve true si la clave fue creada (o ya existía); false si falla todo.
        /// </summary>
        public static bool CrearClaveIdentidad(string nombreClave)
        {
            if (string.IsNullOrWhiteSpace(nombreClave)) return false;

            // Lista de proveedores en orden de preferencia
            string[] proveedores = TpmDisponible()
                ? new[] { MS_PLATFORM_CRYPTO_PROVIDER, MS_KEY_STORAGE_PROVIDER }
                : new[] { MS_KEY_STORAGE_PROVIDER };

            foreach (string provName in proveedores)
            {
                IntPtr hProv = IntPtr.Zero;
                IntPtr hKey  = IntPtr.Zero;
                try
                {
                    hProv = AbrirProvider(provName);
                    if (hProv == IntPtr.Zero) continue;

                    // ¿Ya existe la clave? Abrirla es suficiente.
                    int openStatus = NCryptOpenKey(hProv, out hKey, nombreClave, 0, NCRYPT_SILENT_FLAG);
                    if (openStatus == ERROR_SUCCESS)
                    {
                        Debug.WriteLine($"[GestorClavesTPM] Clave '{nombreClave}' ya existe en '{provName}'.");
                        return true;
                    }
                    if (hKey != IntPtr.Zero) { LiberarHandle(hKey); hKey = IntPtr.Zero; }

                    // Crear clave nueva RSA-2048
                    int createStatus = NCryptCreatePersistedKey(
                        hProv,
                        out hKey,
                        NCRYPT_RSA_ALGORITHM,
                        nombreClave,
                        0,
                        NCRYPT_OVERWRITE_KEY_FLAG | NCRYPT_SILENT_FLAG);

                    if (createStatus != ERROR_SUCCESS)
                    {
                        Debug.WriteLine($"[GestorClavesTPM] NCryptCreatePersistedKey falló (0x{createStatus:X8}) en '{provName}'.");
                        continue;
                    }

                    // Longitud de clave: 2048 bits
                    int setLen = SetPropertyDword(hKey, NCRYPT_LENGTH_PROPERTY, 2048);
                    if (setLen != ERROR_SUCCESS)
                        Debug.WriteLine($"[GestorClavesTPM] SetProperty(Length) advirtió 0x{setLen:X8}.");

                    // Política de exportación: NO exportable (valor 0)
                    int setExp = SetPropertyDword(hKey, NCRYPT_EXPORT_POLICY_PROPERTY, NCRYPT_NO_EXPORT_FLAG);
                    if (setExp != ERROR_SUCCESS)
                        Debug.WriteLine($"[GestorClavesTPM] SetProperty(ExportPolicy) advirtió 0x{setExp:X8}.");

                    // Uso: solo firma
