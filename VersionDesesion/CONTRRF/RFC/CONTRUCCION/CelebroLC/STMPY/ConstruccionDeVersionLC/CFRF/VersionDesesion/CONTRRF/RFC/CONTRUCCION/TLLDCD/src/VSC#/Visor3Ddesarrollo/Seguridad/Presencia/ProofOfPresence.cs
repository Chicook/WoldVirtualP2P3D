// =============================================================================
// ProofOfPresence.cs
// Namespace : Visor3D.Seguridad.Presencia
// Proyecto  : Visor3D — Núcleo de Prueba de Presencia (PoP) Zero Trust
// =============================================================================
// Endurecimiento frente a la versión inicial de la revisión:
//   - Nonce de 128 bits con CSPRNG (RandomNumberGenerator.GetBytes(16));
//     la versión inicial usaba Guid[..8] → sólo 32 bits de entropía.
//   - Anti-replay con TTL mediante NonceCache.
//   - Frescura de timestamp (ventana configurable).
//   - Binding criptográfico issuer <-> witness + verificación de distancia.
//   - Firma/verificación ECDSA (P-256) sin dependencias de red ni de UI.
//
// Dependencias permitidas: System.*, System.Security.Cryptography.
// Este módulo es autocontenido y testeable de forma aislada.
// =============================================================================

using System;
using System.Collections.Concurrent;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Visor3D.Seguridad.Presencia
{
    /// <summary>Afirmación de presencia: "el issuer vio al witness en este chunk".</summary>
    public sealed record PresenceClaim(
        string IssuerPeerId,
        string WitnessPeerId,
        string IslandChunk,
        double PosX,
        double PosY,
        double PosZ,
        long TimestampUnix,
        string Nonce);

    /// <summary>Prueba de presencia firmada por ambas partes.</summary>
    public sealed record PresenceProof(
        PresenceClaim Claim,
        string SignatureIssuer,
        string SignatureWitness,
        string IssuerPublicKey,
        string WitnessPublicKey,
        string Cid,
        string LuciaSummary);

    /// <summary>
    /// Caché de nonces de un solo uso con expiración (anti-replay).
    /// Un nonce sólo es admisible una vez dentro de la ventana de TTL.
    /// </summary>
    public sealed class NonceCache
    {
        private readonly ConcurrentDictionary<string, long> _vistos =
            new(StringComparer.Ordinal);

        private readonly long _ttlSegundos;

        public NonceCache(int ttlSegundos)
        {
            if (ttlSegundos <= 0)
                throw new ArgumentOutOfRangeException(nameof(ttlSegundos), "El TTL debe ser positivo.");
            _ttlSegundos = ttlSegundos;
        }

        /// <summary>
        /// Registra el nonce. Devuelve <c>true</c> si es nuevo (primer uso);
        /// <c>false</c> si ya fue visto (intento de replay).
        /// </summary>
        public bool TryAdd(string clave)
        {
            if (string.IsNullOrEmpty(clave)) return false;

            long ahora = DateTimeOffset.UtcNow.ToUnixTimeSeconds();

            // Purga oportunista de entradas expiradas.
            foreach (var kv in _vistos)
                if (ahora - kv.Value > _ttlSegundos)
                    _vistos.TryRemove(kv.Key, out _);

            return _vistos.TryAdd(clave, ahora);
        }
    }

    /// <summary>Utilidades de clave ECDSA (P-256) para el PoP.</summary>
    public static class ClavesPresencia
    {
        /// <summary>Crea una clave ECDSA P-256 efímera.</summary>
        public static ECDsa CrearClave() => ECDsa.Create(ECCurve.NamedCurves.nistP256);

        /// <summary>Exporta la clave pública en Base64 (SubjectPublicKeyInfo).</summary>
        public static string ExportarPublicaB64(ECDsa clave)
        {
            if (clave is null) throw new ArgumentNullException(nameof(clave));
            return Convert.ToBase64String(clave.ExportSubjectPublicKeyInfo());
        }

        /// <summary>Importa una clave pública Base64 (SubjectPublicKeyInfo) para verificar.</summary>
        public static ECDsa ImportarPublicaB64(string publicaB64)
        {
            if (string.IsNullOrEmpty(publicaB64))
                throw new ArgumentException("Clave pública vacía.", nameof(publicaB64));

            var clave = ECDsa.Create();
            clave.ImportSubjectPublicKeyInfo(Convert.FromBase64String(publicaB64), out _);
            return clave;
        }
    }

    /// <summary>
    /// Núcleo de Prueba de Presencia: creación, firma y verificación de afirmaciones
    /// de proximidad entre dos peers. La forma canónica es determinista entre
    /// plataformas y lenguajes, de modo que la firma es verificable en cualquier nodo.
    /// </summary>
    public static class ProofOfPresence
    {
        /// <summary>Tamaño del nonce en bytes (128 bits).</summary>
        public const int NonceBytes = 16;

        /// <summary>Formatea un componente numérico de forma invariante por cultura.</summary>
        private static string F(double v) => v.ToString("F2", CultureInfo.InvariantCulture);

        /// <summary>
        /// Representación canónica de una afirmación: misma secuencia de bytes en
        /// cualquier plataforma. Toda firma se calcula sobre esta forma.
        /// </summary>
        public static string Canonical(PresenceClaim c)
        {
            if (c is null) throw new ArgumentNullException(nameof(c));
            return string.Join("|",
                "WVP1", c.IssuerPeerId, c.WitnessPeerId, c.IslandChunk,
                F(c.PosX), F(c.PosY), F(c.PosZ),
                c.TimestampUnix.ToString(CultureInfo.InvariantCulture), c.Nonce);
        }

        /// <summary>Identificador estable del par + minuto (una prueba por par y minuto).</summary>
        public static string ClaimId(PresenceClaim c)
        {
            if (c is null) throw new ArgumentNullException(nameof(c));
            string par = string.CompareOrdinal(c.IssuerPeerId, c.WitnessPeerId) < 0
                ? c.IssuerPeerId + "+" + c.WitnessPeerId
                : c.WitnessPeerId + "+" + c.IssuerPeerId;
            return par + "@" + (c.TimestampUnix / 60);
        }

        /// <summary>
        /// Crea una afirmación con un nonce criptográficamente seguro de 128 bits.
        /// </summary>
        public static PresenceClaim CrearAfirmacion(
            string issuerId,
            string witnessId,
            string chunk,
            float x, float y, float z,
            long? timestampUnix = null)
        {
            if (string.IsNullOrWhiteSpace(issuerId))
                throw new ArgumentException("issuerId requerido.", nameof(issuerId));
            if (string.IsNullOrWhiteSpace(witnessId))
                throw new ArgumentException("witnessId requerido.", nameof(witnessId));
            if (string.Equals(issuerId, witnessId, StringComparison.Ordinal))
                throw new ArgumentException("issuer y witness no pueden ser el mismo peer.", nameof(witnessId));

            return new PresenceClaim(
                issuerId, witnessId, chunk ?? string.Empty,
                Math.Round((double)x, 2), Math.Round((double)y, 2), Math.Round((double)z, 2),
                timestampUnix ?? DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
                Convert.ToHexString(RandomNumberGenerator.GetBytes(NonceBytes)).ToLowerInvariant());
        }

        /// <summary>Firma la forma canónica de la afirmación con ECDSA-SHA256.</summary>
        public static string FirmarAfirmacion(PresenceClaim claim, ECDsa clave)
        {
            if (claim is null) throw new ArgumentNullException(nameof(claim));
            if (clave is null) throw new ArgumentNullException(nameof(clave));
            return Convert.ToBase64String(
                clave.SignData(Encoding.UTF8.GetBytes(Canonical(claim)), HashAlgorithmName.SHA256));
        }

        /// <summary>
        /// Verifica una firma sobre la forma canónica (sólo criptografía, sin reloj):
        /// válido también para pruebas antiguas.
        /// </summary>
        public static bool VerificarFirma(PresenceClaim claim, string firmaB64, string publicaB64)
        {
            if (claim is null || string.IsNullOrEmpty(firmaB64) || string.IsNullOrEmpty(publicaB64))
                return false;

            try
            {
                using var pub = ClavesPresencia.ImportarPublicaB64(publicaB64);
                return pub.VerifyData(
                    Encoding.UTF8.GetBytes(Canonical(claim)),
                    Convert.FromBase64String(firmaB64),
                    HashAlgorithmName.SHA256);
            }
            catch (Exception)
            {
                // Firma o clave malformadas → no verificable.
                return false;
            }
        }

        /// <summary>¿Está la afirmación dentro de la ventana de frescura?</summary>
        public static bool EsFresca(PresenceClaim c, int maxDesfaseSeg = 30)
        {
            if (c is null) return false;
            long ahora = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            return Math.Abs(ahora - c.TimestampUnix) <= maxDesfaseSeg;
        }

        /// <summary>
        /// Lado witness: valida la petición ANTES de firmarla.
        /// Devuelve (firma, clavePública) o <c>null</c> si la prueba no es admisible.
        /// Comprueba: destinatario correcto, no auto-firma, frescura, distancia y anti-replay.
        /// </summary>
        public static (string Firma, string ClavePublica)? IntentarFirmarComoWitness(
            PresenceClaim claim,
            ECDsa miClave,
            string miPeerId,
            float miX, float miY, float miZ,
            NonceCache nonces,
            double distanciaMaxima = 15.0)
        {
            if (claim is null || miClave is null || nonces is null) return null;

            // Se me pide ser witness y no puedo ser el propio issuer.
            if (!string.Equals(claim.WitnessPeerId, miPeerId, StringComparison.Ordinal)) return null;
            if (string.Equals(claim.IssuerPeerId, miPeerId, StringComparison.Ordinal)) return null;

            // Frescura: descarta pruebas antiguas o con reloj adelantado.
            if (!EsFresca(claim)) return null;

            // Proximidad real: no puedo atestiguar a quien está lejos de mi posición.
            double dx = claim.PosX - miX;
            double dy = claim.PosY - miY;
            double dz = claim.PosZ - miZ;
            if (Math.Sqrt(dx * dx + dy * dy + dz * dz) > distanciaMaxima) return null;

            // Anti-replay: una prueba por (issuer, nonce).
            if (!nonces.TryAdd(claim.IssuerPeerId + ":" + claim.Nonce)) return null;

            return (FirmarAfirmacion(claim, miClave), ClavesPresencia.ExportarPublicaB64(miClave));
        }
    }
}
