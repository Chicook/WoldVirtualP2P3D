using System;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// PR-A · Politica de destino del sondeo P2P (anti-SSRF). Son pruebas de la
    /// funcion pura <see cref="DescubrimientoP2P.EsDestinoSondeable"/>: no abren
    /// ninguna conexion, de modo que la evidencia negativa (metadatos, link-local,
    /// multicast) se comprueba sin emitir trafico externo real.
    ///
    /// Decision de diseno documentada en el propio metodo: loopback y rangos
    /// privados SI se permiten (producto «LAN-first»); lo que se cierra es el
    /// endpoint de metadatos de las nubes, lo no especificado, multicast,
    /// difusion/reservado, link-local y cualquier esquema que no sea http/https.
    /// </summary>
    public sealed class DescubrimientoP2PTests
    {
        private static bool Sondear(string url) => DescubrimientoP2P.EsDestinoSondeable(new Uri(url));

        [Theory]
        [InlineData("http://169.254.169.254/latest/meta-data/")] // metadatos de nube (link-local)
        [InlineData("http://169.254.0.1/")]                      // link-local generico
        [InlineData("http://0.0.0.0/")]                          // no especificada
        [InlineData("http://224.0.0.1/")]                        // multicast
        [InlineData("http://240.0.0.1/")]                        // reservado
        [InlineData("http://255.255.255.255/")]                  // difusion
        [InlineData("http://[fe80::1]/")]                        // link-local IPv6
        [InlineData("http://[::]/")]                             // no especificada IPv6
        [InlineData("ftp://host.invalid/")]                      // esquema no HTTP
        [InlineData("ws://host.invalid/")]                       // WebSocket fuera de proposito
        public void Rechaza_destinos_que_nunca_son_un_portal(string url)
            => Assert.False(Sondear(url), url);

        [Theory]
        [InlineData("http://127.0.0.1:3030/")]   // autoprueba local (RedSelfTest)
        [InlineData("http://192.168.1.10:3030/")] // portal de un vecino LAN
        [InlineData("http://10.0.0.5/")]
        [InlineData("https://nodo.example.com/")]
        [InlineData("https://203.0.113.5/")]
        public void Acepta_destinos_legitimos_incluido_loopback_y_LAN(string url)
            => Assert.True(Sondear(url), url);

        [Fact]
        public void Un_enlace_vacio_o_ilegible_no_lanza()
        {
            // SondearAsync no debe propagar excepciones por entradas del usuario.
            Assert.False(DescubrimientoP2P.SondearAsync("   ").GetAwaiter().GetResult());
            Assert.False(DescubrimientoP2P.SondearAsync("http://169.254.169.254/").GetAwaiter().GetResult());
        }
    }
}
