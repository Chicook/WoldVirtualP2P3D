// =============================================================================
// PresenceLedger.cs
// Namespace : Visor3D.Seguridad.Presencia
// Proyecto  : Visor3D — Registro de pruebas de presencia
// =============================================================================
// Registro en memoria (por sesión) de pruebas de presencia ya validadas.
//   - Evita duplicados por par + minuto (ClaimId).
//   - Sólo admite pruebas cuyas DOS firmas verifican contra las claves declaradas.
// No persiste en disco: la persistencia (CID/IPFS) es responsabilidad de la capa
// de red. Dependencias permitidas: System.*, System.Collections.Concurrent.
// =============================================================================

using System;
using System.Collections.Concurrent;

namespace Visor3D.Seguridad.Presencia
{
    /// <summary>
    /// Registro de pruebas de presencia. Cada entrada exige firma válida de issuer
    /// y de witness sobre la misma afirmación canónica.
    /// </summary>
    public sealed class PresenceLedger
    {
        private readonly ConcurrentDictionary<string, PresenceProof> _pruebas =
            new(StringComparer.Ordinal);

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
        /// si alguna firma no verifica o si ya existía una prueba equivalente.
        /// </summary>
        public bool Registrar(PresenceProof proof)
        {
            if (proof?.Claim is null) return false;

            // Ambas firmas deben verificar contra las claves públicas declaradas.
            if (!ProofOfPresence.VerificarFirma(
                    proof.Claim, proof.SignatureIssuer, proof.IssuerPublicKey))
                return false;

            if (!ProofOfPresence.VerificarFirma(
                    proof.Claim, proof.SignatureWitness, proof.WitnessPublicKey))
                return false;

            string id = ProofOfPresence.ClaimId(proof.Claim);
            return _pruebas.TryAdd(id, proof);
        }
    }
}
