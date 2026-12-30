// =============================================================================
// SelloCuenta.cs
// Namespace  : Visor3D.Seguridad.SesionUnica
// Proyecto   : Visor3D — Bloque Canónico de Cadena Local y Autocustodia (v3)
// =============================================================================

using System;
using Visor3D.Services;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Visor3D.Seguridad.SesionUnica
{
    /// <summary>
    /// Modelo canónico del bloque de identidad 1:1 para la cadena local append-only.
    ///
    /// Separación estricta de dominios:
    ///   - idCuentaHash: Identificador público de cuenta, generado de entropía pura CSPRNG.
    ///   - hashBloque: Huella SHA-256 de la serialización canónica del bloque.
    ///   - compromisoRecuperacion: SHA-256(codigoRecuperacion || salt). El código NUNCA se persiste.
    ///   - firmaEcdsa / mac: Firma ECDSA P-256 (v3) o HMAC-SHA256 (v2) sobre el texto canónico.
    ///   - clavePublicaEcdsa: Clave pública ECDSA P-256 (formato SPKI / Base64) para verificación.
    /// </summary>
    public sealed class SelloCuenta
    {
        public const int VersionActual = 3;
        public const string ContextoDominioV2 = "WoldVirtualP2P3D::BloqueCadena::v2";
        public const string ContextoDominioV3 = "WoldVirtualP2P3D::BloqueCadena::v3";
        public const string DominioCuentaId = "WoldVirtualP2P3D::AccountID::v3";

        // ── Campos Canónicos de la Cadena ─────────────────────────────────────

        [JsonPropertyName("versionFormato")]
        public int VersionFormato { get; set; } = VersionActual;

        [JsonPropertyName("idCuentaHash")]
        public string IdCuentaHash { get; set; } = "";

        [JsonPropertyName("indice")]
        public long Indice { get; set; } = 0;

        [JsonPropertyName("hashPrevio")]
        public string HashPrevio { get; set; } = new string('0', 64);

        [JsonPropertyName("contador")]
        public long Contador { get; set; } = 1;

        [JsonPropertyName("timestampUtc")]
        public long TimestampUtc { get; set; } = DateTimeOffset.UtcNow.ToUnixTimeSeconds();

        [JsonPropertyName("huellaAnonimizada")]
        public string HuellaAnonimizada { get; set; } = "";

        [JsonPropertyName("salt")]
        public string Salt { get; set; } = "";

        [JsonPropertyName("compromisoRecuperacion")]
        public string CompromisoRecuperacion { get; set; } = "";

        [JsonPropertyName("keyId")]
        public string KeyId { get; set; } = "k1_ecdsa_p256";

        [JsonPropertyName("clavePublicaEcdsa")]
        public string ClavePublicaEcdsa { get; set; } = "";

        [JsonPropertyName("firmaEcdsa")]
        public string FirmaEcdsa { get; set; } = "";

        [JsonPropertyName("mac")]
        public string Mac { get; set; } = ""; // Para bloques v2 y compatibilidad hacia atrás

        [JsonPropertyName("hashBloque")]
        public string HashBloque { get; set; } = "";

        [JsonPropertyName("componentesHardware")]
        public List<string> ComponentesHardware { get; set; } = new();

        [JsonPropertyName("nivelProteccion")]
        public string NivelProteccion { get; set; } = "Dpapi";

        [JsonPropertyName("nota")]
        public string Nota { get; set; } = "Bloque de Identidad Canónica v3 — WoldVirtualP2P3D Zero Trust";

        // ── Propiedades de Compatibilidad hacia atrás (v1 / v2 / adaptadores) ─────

        [JsonIgnore]
        public int Version { get => VersionFormato; set => VersionFormato = value; }

        [JsonIgnore]
        public string CuentaId { get => IdCuentaHash; set => IdCuentaHash = value; }

        [JsonIgnore]
        public string BloqueId { get => HashBloque; set => HashBloque = value; }

        [JsonIgnore]
        public long ContadorMonotonico { get => Contador; set => Contador = value; }

        [JsonIgnore]
        public string MacFirma { get => string.IsNullOrWhiteSpace(FirmaEcdsa) ? Mac : FirmaEcdsa; set { if (VersionFormato >= 3) FirmaEcdsa = value; else Mac = value; } }

        [JsonIgnore]
        public string ClaveRecuperacionHash { get => CompromisoRecuperacion; set => CompromisoRecuperacion = value; }

        // ─────────────────────────────────────────────────────────────────────
        // Generación Criptográfica de Identificador de Cuenta
        // ─────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Genera un nuevo identificador público de cuenta (idCuentaHash) a partir
        /// de entropía criptográfica aleatoria con separación de dominio.
        /// No depende de hardware, marcas de tiempo ni datos personales.
        /// </summary>
        public static string GenerarIdCuentaAleatorio()
        {
            byte[] entropy = new byte[32];
            RandomNumberGenerator.Fill(entropy);

            byte[] domainBytes = Encoding.UTF8.GetBytes(DominioCuentaId);
            byte[] payload = new byte[domainBytes.Length + entropy.Length];
            Buffer.BlockCopy(domainBytes, 0, payload, 0, domainBytes.Length);
            Buffer.BlockCopy(entropy, 0, payload, domainBytes.Length, entropy.Length);

            using var sha = SHA256.Create();
            byte[] hash = sha.ComputeHash(payload);
            CryptographicOperations.ZeroMemory(entropy);

            return Convert.ToHexString(hash).ToLowerInvariant();
        }

        // ─────────────────────────────────────────────────────────────────────
        // Serialización Canónica e Inequívoca
        // ─────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Obtiene la representación canónica determinista del bloque para cálculo de hash.
        /// Formato delimitado libre de ambigüedades.
        /// </summary>
        public string ObtenerTextoCanonico()
        {
            if (VersionFormato >= 3)
            {
                return $"V:{VersionFormato}|ID:{IdCuentaHash}|IDX:{Indice}|PREV:{HashPrevio}|" +
                       $"CNT:{Contador}|TS:{TimestampUtc}|HW:{HuellaAnonimizada}|" +
                       $"SALT:{Salt}|REC:{CompromisoRecuperacion}|KEY:{KeyId}|PUB:{ClavePublicaEcdsa}";
            }

            // Formato Canónico v2
            return $"V:{VersionFormato}|ID:{IdCuentaHash}|IDX:{Indice}|PREV:{HashPrevio}|" +
                   $"CNT:{Contador}|TS:{TimestampUtc}|HW:{HuellaAnonimizada}|" +
                   $"SALT:{Salt}|REC:{CompromisoRecuperacion}|KEY:{KeyId}";
        }

        /// <summary>
        /// Calcula el hash SHA-256 del bloque sobre su serialización canónica.
        /// </summary>
        public string ComputarHashBloque()
        {
            byte[] bytes = Encoding.UTF8.GetBytes(ObtenerTextoCanonico());
            using var sha = SHA256.Create();
            return Convert.ToHexString(sha.ComputeHash(bytes)).ToLowerInvariant();
        }

        /// <summary>
        /// Obtiene el payload binario canónico para cálculo de firma o MAC.
        /// </summary>
        public byte[] ObtenerPayloadParaFirma(byte[] huellaComprometida)
        {
            string canonico = ObtenerTextoCanonico();
            byte[] baseBytes = Encoding.UTF8.GetBytes(canonico);
            byte[] full = new byte[baseBytes.Length + 1 + huellaComprometida.Length];
            Buffer.BlockCopy(baseBytes, 0, full, 0, baseBytes.Length);
            full[baseBytes.Length] = (byte)'|';
            Buffer.BlockCopy(huellaComprometida, 0, full, baseBytes.Length + 1, huellaComprometida.Length);
            return full;
        }

        // ─────────────────────────────────────────────────────────────────────
        // Firma y Verificación Criptográfica (ECDSA v3 + HMAC v2)
        // ─────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Firma el bloque v3 con clave privada ECDSA P-256.
        /// </summary>
        public void FirmarEcdsa(ECDsa clavePrivada, byte[] huellaComprometida)
        {
            VersionFormato = 3;
            ClavePublicaEcdsa = Convert.ToBase64String(clavePrivada.ExportSubjectPublicKeyInfo());
            HashBloque = ComputarHashBloque();
            byte[] payload = ObtenerPayloadParaFirma(huellaComprometida);
            byte[] firma = clavePrivada.SignData(payload, HashAlgorithmName.SHA256);
            FirmaEcdsa = Convert.ToBase64String(firma);
        }

        /// <summary>
        /// Verifica la firma ECDSA P-256 de un bloque v3.
        /// </summary>
        public bool VerificarEcdsa(byte[] huellaComprometida, ECDsa? claveVerificadora = null)
        {
            if (string.IsNullOrWhiteSpace(FirmaEcdsa)) return false;

            // 1. Verificar hash canónico del bloque
            string hashEsperado = ComputarHashBloque();
            byte[] hashEspBytes = Encoding.UTF8.GetBytes(hashEsperado);
            byte[] hashLeidoBytes = Encoding.UTF8.GetBytes(HashBloque ?? "");
            if (!CryptographicOperations.FixedTimeEquals(hashEspBytes, hashLeidoBytes))
                return false;

            // 2. Verificar firma ECDSA P-256
            byte[] payload = ObtenerPayloadParaFirma(huellaComprometida);
            byte[] firmaBytes;
            try { firmaBytes = Convert.FromBase64String(FirmaEcdsa); }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return false; }

            if (claveVerificadora != null)
            {
                return claveVerificadora.VerifyData(payload, firmaBytes, HashAlgorithmName.SHA256);
            }

            if (string.IsNullOrWhiteSpace(ClavePublicaEcdsa)) return false;
            try
            {
                using var ecdsa = ECDsa.Create();
                ecdsa.ImportSubjectPublicKeyInfo(Convert.FromBase64String(ClavePublicaEcdsa), out _);
                return ecdsa.VerifyData(payload, firmaBytes, HashAlgorithmName.SHA256);
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return false; }
        }

        /// <summary>
        /// Firma v2 basada en HMAC (para compatibilidad de cadena existente).
        /// </summary>
        public void FirmarHmac(byte[] secretoClave, byte[] huellaComprometida)
        {
            HashBloque = ComputarHashBloque();
            byte[] payload = ObtenerPayloadParaFirma(huellaComprometida);
            using var hmac = new HMACSHA256(secretoClave);
            byte[] hash = hmac.ComputeHash(payload);
            Mac = Convert.ToHexString(hash).ToLowerInvariant();
        }

        /// <summary>
        /// Verifica el MAC HMAC de un bloque v2.
        /// </summary>
        public bool VerificarMac(byte[] secretoClave, byte[] huellaComprometida)
        {
            if (string.IsNullOrWhiteSpace(Mac)) return false;

            string hashEsperado = ComputarHashBloque();
            byte[] hashEspBytes = Encoding.UTF8.GetBytes(hashEsperado);
            byte[] hashLeidoBytes = Encoding.UTF8.GetBytes(HashBloque ?? "");
            if (!CryptographicOperations.FixedTimeEquals(hashEspBytes, hashLeidoBytes))
                return false;

            byte[] payload = ObtenerPayloadParaFirma(huellaComprometida);
            using var hmac = new HMACSHA256(secretoClave);
            byte[] macCalculado = hmac.ComputeHash(payload);

            byte[] macLeido;
            try { macLeido = Convert.FromHexString(Mac); }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return false; }

            return CryptographicOperations.FixedTimeEquals(macCalculado, macLeido);
        }

        /// <summary>
        /// Método de verificación unificado que soporta verificación dual:
        /// - Para v3: Verifica firma ECDSA P-256.
        /// - Para v2: Verifica MAC HMAC-SHA256.
        /// </summary>
        public bool VerificarAutenticidad(byte[] secretoHmac, byte[] huellaComprometida, ECDsa? claveEcdsa = null)
        {
            if (VersionFormato >= 3)
            {
                return VerificarEcdsa(huellaComprometida, claveEcdsa);
            }
            return VerificarMac(secretoHmac, huellaComprometida);
        }

        // ─────────────────────────────────────────────────────────────────────
        // Generación y Validación de Código de Recuperación (Base32)
        // ─────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Genera un nuevo par de recuperación: código aleatorio de 32 bytes con sal de 32 bytes,
        /// calculando el compromiso SHA-256(código || sal).
        /// Devuelve el código formateado en Base32 con checksum Crockford para mostrar UNA SOLA VEZ.
        /// </summary>
        public static void GenerarNuevoParRecuperacion(
            out byte[] codigoRaw32,
            out string saltHex,
            out string compromisoHex,
            out string codigoBase32Legible)
        {
            codigoRaw32 = new byte[32];
            byte[] saltBytes = new byte[32];
            RandomNumberGenerator.Fill(codigoRaw32);
            RandomNumberGenerator.Fill(saltBytes);
