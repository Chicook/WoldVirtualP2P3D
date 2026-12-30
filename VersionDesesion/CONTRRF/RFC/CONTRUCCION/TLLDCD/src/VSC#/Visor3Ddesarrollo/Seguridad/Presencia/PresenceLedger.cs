// =============================================================================
// PresenceLedger.cs
// Namespace : Visor3D.Seguridad.Presencia
// Proyecto  : Visor3D — Registro de pruebas de presencia
// =============================================================================
// Registro en memoria (por sesión) de pruebas de presencia ya validadas.
//   - Evita duplicados por par + minuto (ClaimId).
//   - Sólo admite pruebas cuyas DOS firmas verifican contra las claves
//     confiables del peer (registro externo peerId -> clave pública), nunca
//     contra claves auto-declaradas en la propia prueba (review PR #203 #2).
//   - Exige frescura de la afirmación y anti-replay del nonce.
// No persiste en disco: la persistencia (CID/IPFS) es responsabilidad de la capa
// de red. Dependencias permitidas: System.*, System.Collections.Concurrent.
// =============================================================================

using System;
using System.Collections.Concurrent;

namespace Visor3D.Seguridad.Presencia
{
    /// <summary>
    /// Registro de pruebas de presencia. Cada entrada exige firma válida de issuer
    /// y de witness sobre la misma afirmación canónica, verificada contra las claves
    /// públicas confiables de cada peer (no contra las que la prueba declare).
    /// </summary>
    public sealed class PresenceLedger
    {
        private readonly ConcurrentDictionary<string, PresenceProof> _pruebas =
            new(StringComparer.Ordinal);

        private readonly Func<string, string?> _clavesConfiables;
        private readonly int _maxDesfaseSeg;
        private readonly NonceCache _nonces;

        /// <param name="resolvedorClavesConfiables">
        /// Devuelve la clave pública confiable (Base64 SPKI) de un peerId, o null
        /// si el peer no está registrado. Sin claves confiables no se admite nada.
        /// </param>
        /// <param name="maxDesfaseSeg">Ventana de frescura de la afirmación.</param>
        public PresenceLedger(Func<string, string?> resolvedorClavesConfiables, int maxDesfaseSeg = 30)
        {
            _clavesConfiables = resolvedorClavesConfiables
                ?? throw new ArgumentNullException(nameof(resolvedorClavesConfiables));
            if (maxDesfaseSeg <= 0)
                throw new ArgumentOutOfRangeException(nameof(maxDesfaseSeg), "La ventana de frescura debe ser positiva.");
            _maxDesfaseSeg = maxDesfaseSeg;
            // El nonce debe seguir siendo detectable como replay mientras la
            // afirmación pueda considerarse fresca.
            _nonces = new NonceCache(maxDesfaseSeg * 2);
        }

        /// <summary>Número de pruebas registradas.</summary>
        public int Total => _pruebas.Count;

        /// <summary>
        /// ¿Ya existe una prueba válida para este par dentro del mismo minuto?
        /// </summary>
        public bool YaSeConocen(string issuerId, string witnessId, long timestampUnix)
        {
            if (string.IsNullOrWhiteSpace(issuerId) || string.IsNullOrWhiteSpace(witnessId))
                return false;

            string par = string.CompareOrdinal(issuerId, witnessId) < 0
                ? issuerId + "+" + witnessId
                : witnessId + "+" + issuerId;

            return _pruebas.ContainsKey(par + "@" + (timestampUnix / 60));
        }

        /// <summary>
        /// Valida y registra una prueba. Devuelve <c>false</c> si la prueba es nula,
        /// si no es fresca, si algún peer no tiene clave confiable registrada, si las
        /// claves declaradas no coinciden con las confiables, si alguna firma no
        /// verifica, si el nonce ya fue usado o si ya existía una prueba equivalente.
        /// </summary>
        public bool Registrar(PresenceProof proof)
        {
            if (proof?.Claim is null) return false;

            // Frescura: una prueba antigua (o con reloj adelantado) no se admite.
            if (!ProofOfPresence.EsFresca(proof.Claim, _maxDesfaseSeg)) return false;

            // Vínculo de identidad: las claves deben ser las confiables del peer.
            string? claveIssuer = _clavesConfiables(proof.Claim.IssuerPeerId);
            string? claveWitness = _clavesConfiables(proof.Claim.WitnessPeerId);
            if (string.IsNullOrEmpty(claveIssuer) || string.IsNullOrEmpty(claveWitness))
                return false;

            if (!string.Equals(proof.IssuerPublicKey, claveIssuer, StringComparison.Ordinal))
                return false;
            if (!string.Equals(proof.WitnessPublicKey, claveWitness, StringComparison.Ordinal))
                return false;

            // Ambas firmas deben verificar contra las claves confiables.
            if (!ProofOfPresence.VerificarFirma(
                    proof.Claim, proof.SignatureIssuer, claveIssuer))
                return false;

            if (!ProofOfPresence.VerificarFirma(
                    proof.Claim, proof.SignatureWitness, claveWitness))
                return false;

            // Anti-replay: un nonce de issuer sólo es admisible una vez.
            if (!_nonces.TryAdd(proof.Claim.IssuerPeerId + ":" + proof.Claim.Nonce))
                return false;

            string id = ProofOfPresence.ClaimId(proof.Claim);
            return _pruebas.TryAdd(id, proof);
        }
    }
}