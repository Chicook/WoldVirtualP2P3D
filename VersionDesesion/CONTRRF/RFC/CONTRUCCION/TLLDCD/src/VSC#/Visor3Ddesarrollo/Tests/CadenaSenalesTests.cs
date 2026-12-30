using System;
using Visor3D.RedP2P;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Cadena de señales P2P: emisión encadenada, verificación de Id y firma ECDSA,
    /// frescura (TTL), deduplicación y tope de tamaño.
    /// </summary>
    public class CadenaSenalesTests
    {
        private const string UrlA = "http://10.0.0.1:7890";
        private const string UrlB = "http://10.0.0.2:7890";

        [Fact]
        public void Emision_local_es_genesis_y_encadena_con_la_cabeza()
        {
            using var cadena = new CadenaSenales("ana");

            SenalP2P genesis = cadena.EmitirLocal(UrlA);

            Assert.Equal("", genesis.PadreId);
            Assert.Equal(0, genesis.Secuencia);
            Assert.True(CadenaSenales.Valida(genesis, out _));

            using var otra = new CadenaSenales("luis");
            SenalP2P remota = otra.EmitirLocal(UrlB);
            Assert.True(cadena.Importar(remota));

            // La siguiente emisión local enlaza con la señal más avanzada conocida.
            SenalP2P siguiente = cadena.EmitirLocal(UrlA);
            Assert.Equal(remota.Id, siguiente.PadreId);
            Assert.Equal(1, siguiente.Secuencia);
        }

        [Fact]
        public void Nodo_b_importa_al_a_y_emite_encima_formando_cadena()
        {
            using var nodoA = new CadenaSenales("ana");
            using var nodoB = new CadenaSenales("luis");

            SenalP2P senalA = nodoA.EmitirLocal(UrlA);
            Assert.True(nodoB.Importar(senalA));

            SenalP2P senalB = nodoB.EmitirLocal(UrlB);

            Assert.Equal(senalA.Id, senalB.PadreId);
            Assert.Equal(senalA.Secuencia + 1, senalB.Secuencia);
            Assert.Equal(2, nodoB.Longitud);
            Assert.Equal(senalB.Id, nodoB.Cabeza!.Id);
        }

        [Fact]
        public void Importar_rechaza_firma_manipulada()
        {
            using var nodoA = new CadenaSenales("ana");
            using var nodoB = new CadenaSenales("luis");

            SenalP2P senal = nodoA.EmitirLocal(UrlA).Clonar();
            senal.Firma = Convert.ToBase64String(new byte[64]); // firma basura

            Assert.False(nodoB.Importar(senal));
            Assert.Equal(0, nodoB.Longitud);
        }

        [Fact]
        public void Importar_rechaza_id_que_no_coincide()
        {
            using var nodoA = new CadenaSenales("ana");
            using var nodoB = new CadenaSenales("luis");

            SenalP2P senal = nodoA.EmitirLocal(UrlA).Clonar();
            senal.Secuencia += 5; // altera la forma canónica: el Id ya no coincide

            Assert.False(nodoB.Importar(senal));
            Assert.Equal(0, nodoB.Longitud);
        }

        [Fact]
        public void Valida_rechaza_senal_expirada()
        {
            using var cadena = new CadenaSenales("ana");
            SenalP2P expirada = cadena.EmitirLocal(UrlA, TimeSpan.FromSeconds(-5));

            Assert.False(CadenaSenales.Valida(expirada, out string motivo));
            Assert.Equal("expirada", motivo);
        }

        [Fact]
        public void Importar_deduplica_por_id()
        {
            using var nodoA = new CadenaSenales("ana");
            using var nodoB = new CadenaSenales("luis");

            SenalP2P senal = nodoA.EmitirLocal(UrlA);

            Assert.True(nodoB.Importar(senal));
            Assert.False(nodoB.Importar(senal));
            Assert.Equal(1, nodoB.Longitud);
        }

        [Fact]
        public void Valida_rechaza_padre_con_longitud_invalida()
        {
            using var cadena = new CadenaSenales("ana");
            SenalP2P senal = cadena.EmitirLocal(UrlA).Clonar();
            senal.PadreId = "no-es-un-hash";

            Assert.False(CadenaSenales.Valida(senal, out string motivo));
            Assert.Equal("padre", motivo);
        }

        [Fact]
        public void Cadena_vacia_es_genesis_con_longitud_cero()
        {
            using var cadena = new CadenaSenales("ana");
            Assert.Equal(0, cadena.Longitud);
            Assert.Null(cadena.Cabeza);
        }
    }
}
