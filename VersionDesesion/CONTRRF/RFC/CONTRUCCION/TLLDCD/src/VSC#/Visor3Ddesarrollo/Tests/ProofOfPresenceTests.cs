using System;
using System.Linq;
using System.Security.Cryptography;
using Visor3D.Seguridad.Presencia;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Núcleo de Prueba de Presencia (PoP) Zero Trust. Cubre el endurecimiento
    /// frente a la versión inicial: nonce de 128 bits, anti-replay con TTL,
    /// frescura temporal, binding criptográfico issuer/witness y validación
    /// de proximidad antes de atestiguar.
    /// </summary>
    public class ProofOfPresenceTests
    {
        private static (PresenceProof proof, PresenceClaim claim) PruebaValida(
            ECDsa issuer, ECDsa witness)
        {
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "chunk-1", 1f, 2f, 3f);
            var proof = new PresenceProof(
                claim,
                ProofOfPresence.FirmarAfirmacion(claim, issuer),
                ProofOfPresence.FirmarAfirmacion(claim, witness),
                ClavesPresencia.ExportarPublicaB64(issuer),
                ClavesPresencia.ExportarPublicaB64(witness),
                "cid-prueba",
                "resumen-lucia");
            return (proof, claim);
        }

        [Fact]
        public void Afirmacion_usa_nonce_de_128_bits()
        {
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "c", 0, 0, 0);

            // 16 bytes → 32 dígitos hexadecimales (la versión inicial usaba sólo 8).
            Assert.Equal(ProofOfPresence.NonceBytes * 2, claim.Nonce.Length);
            Assert.True(claim.Nonce.All(c => Uri.IsHexDigit(c)));
        }

        [Fact]
        public void Afirmacion_rechaza_issuer_igual_a_witness()
        {
            Assert.Throws<ArgumentException>(() =>
                ProofOfPresence.CrearAfirmacion("mismo", "mismo", "c", 0, 0, 0));
        }

        [Theory]
        [InlineData("", "peerB")]
        [InlineData("peerA", "")]
        [InlineData("   ", "peerB")]
        public void Afirmacion_rechaza_identificadores_vacios(string issuer, string witness)
        {
            Assert.Throws<ArgumentException>(() =>
                ProofOfPresence.CrearAfirmacion(issuer, witness, "c", 0, 0, 0));
        }

        [Fact]
        public void Forma_canonica_es_determinista()
        {
            var baseClaim = ProofOfPresence.CrearAfirmacion("A", "B", "chunk", 1.5f, 2f, 3f, timestampUnix: 1000);
            var c1 = baseClaim with { Nonce = "0a1b2c3d4e5f" };
            var c2 = baseClaim with { Nonce = "0a1b2c3d4e5f" };

            // Mismos campos y mismo nonce → misma forma canónica, byte a byte.
            Assert.Equal(ProofOfPresence.Canonical(c1), ProofOfPresence.Canonical(c2));

            // La forma es estable e independiente de la cultura: separadores '|' y F2.
            Assert.StartsWith("WVP1|A|B|chunk|1.50|2.00|3.00|1000|", ProofOfPresence.Canonical(c1));
        }

        [Fact]
        public void Firma_y_verificacion_hacen_roundtrip()
        {
            using var clave = ClavesPresencia.CrearClave();
            var claim = ProofOfPresence.CrearAfirmacion("A", "B", "chunk", 0, 0, 0);

            string firma = ProofOfPresence.FirmarAfirmacion(claim, clave);
            string pub = ClavesPresencia.ExportarPublicaB64(clave);

            Assert.True(ProofOfPresence.VerificarFirma(claim, firma, pub));
        }

        [Fact]
        public void Verificacion_con_clave_distinta_falla()
        {
            using var firmante = ClavesPresencia.CrearClave();
            using var impostor = ClavesPresencia.CrearClave();
            var claim = ProofOfPresence.CrearAfirmacion("A", "B", "chunk", 0, 0, 0);

            string firma = ProofOfPresence.FirmarAfirmacion(claim, firmante);
            string pubImpostor = ClavesPresencia.ExportarPublicaB64(impostor);

            Assert.False(ProofOfPresence.VerificarFirma(claim, firma, pubImpostor));
        }

        [Fact]
        public void Verificacion_con_firma_corrupta_falla()
        {
            using var clave = ClavesPresencia.CrearClave();
            var claim = ProofOfPresence.CrearAfirmacion("A", "B", "chunk", 0, 0, 0);
            string pub = ClavesPresencia.ExportarPublicaB64(clave);

            Assert.False(ProofOfPresence.VerificarFirma(claim, "###no-base64###", pub));
            Assert.False(ProofOfPresence.VerificarFirma(claim, "", pub));
        }

        [Fact]
        public void Frescura_respeta_la_ventana()
        {
            long ahora = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            var reciente = ProofOfPresence.CrearAfirmacion("A", "B", "c", 0, 0, 0, ahora);
            var antigua = ProofOfPresence.CrearAfirmacion("A", "B", "c", 0, 0, 0, ahora - 120);

            Assert.True(ProofOfPresence.EsFresca(reciente, maxDesfaseSeg: 30));
            Assert.False(ProofOfPresence.EsFresca(antigua, maxDesfaseSeg: 30));
        }

        [Fact]
        public void Witness_firma_cuando_esta_cerca()
        {
            using var clave = ClavesPresencia.CrearClave();
            var cache = new NonceCache(60);
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "chunk", 0, 0, 0);

            var resultado = ProofOfPresence.IntentarFirmarComoWitness(
                claim, clave, "peerB", 0, 0, 0, cache);

            Assert.NotNull(resultado);
            var (firma, pub) = resultado!.Value;
            Assert.True(ProofOfPresence.VerificarFirma(claim, firma, pub));
        }

        [Fact]
        public void Witness_rechaza_si_no_es_el_destinatario()
        {
            using var clave = ClavesPresencia.CrearClave();
            var cache = new NonceCache(60);
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "chunk", 0, 0, 0);

            var resultado = ProofOfPresence.IntentarFirmarComoWitness(
                claim, clave, "peerC", 0, 0, 0, cache);

            Assert.Null(resultado);
        }

        [Fact]
        public void Witness_rechaza_si_esta_lejos()
        {
            using var clave = ClavesPresencia.CrearClave();
            var cache = new NonceCache(60);
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "chunk", 0, 0, 0);

            var resultado = ProofOfPresence.IntentarFirmarComoWitness(
                claim, clave, "peerB", 100, 100, 100, cache);

            Assert.Null(resultado);
        }

        [Fact]
        public void Witness_rechaza_replay_del_mismo_nonce()
        {
            using var clave = ClavesPresencia.CrearClave();
            var cache = new NonceCache(60);
            var claim = ProofOfPresence.CrearAfirmacion("peerA", "peerB", "chunk", 0, 0, 0);

            var primera = ProofOfPresence.IntentarFirmarComoWitness(claim, clave, "peerB", 0, 0, 0, cache);
            var segunda = ProofOfPresence.IntentarFirmarComoWitness(claim, clave, "peerB", 0, 0, 0, cache);

            Assert.NotNull(primera);
            Assert.Null(segunda);
        }

        [Fact]
        public void Ledger_registra_prueba_valida_una_sola_vez()
        {
            using var issuer = ClavesPresencia.CrearClave();
            using var witness = ClavesPresencia.CrearClave();
            var (proof, claim) = PruebaValida(issuer, witness);
            var ledger = new PresenceLedger();

            Assert.True(ledger.Registrar(proof));
            Assert.Equal(1, ledger.Total);
            Assert.True(ledger.YaSeConocen("peerA", "peerB", claim.TimestampUnix));

            // Segundo registro del mismo par y minuto: duplicado.
            Assert.False(ledger.Registrar(proof));
            Assert.Equal(1, ledger.Total);
        }

        [Fact]
        public void Ledger_rechaza_firma_invalida()
        {
            using var issuer = ClavesPresencia.CrearClave();
            using var witness = ClavesPresencia.CrearClave();
            using var atacante = ClavesPresencia.CrearClave();
            var (proof, claim) = PruebaValida(issuer, witness);

            // Se sustituye la firma del witness por una de otra clave.
            var falsificado = proof with
            {
                SignatureWitness = ProofOfPresence.FirmarAfirmacion(claim, atacante)
            };

            var ledger = new PresenceLedger();
            Assert.False(ledger.Registrar(falsificado));
            Assert.Equal(0, ledger.Total);
        }
    }
}
