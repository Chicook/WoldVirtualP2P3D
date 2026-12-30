using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// PR-A · Política de destino del sondeo P2P (anti-SSRF). Pruebas de la
    /// función pura <see cref="DescubrimientoP2P.EsDestinoSondeable"/>: no abren
    /// conexiones; loopback y privadas se permiten (LAN-first), metadatos y
    /// esquemas no HTTP se rechazan.
    /// </summary>
    public sealed class DescubrimientoP2PTests
    {
        private static bool Sondear(string url) => DescubrimientoP2P.EsDestinoSondeable(new System.Uri(url));

        [Theory]
        [InlineData("http://169.254.169.254/latest/meta-data/")]
        [InlineData("http://169.254.0.1/")]
        [InlineData("http://0.0.0.0/")]
        [InlineData("http://224.0.0.1/")]
        [InlineData("http://240.0.0.1/")]
        [InlineData("http://255.255.255.255/")]
        [InlineData("http://[fe80::1]/")]
        [InlineData("http://[::]/")]
        [InlineData("ftp://host.invalid/")]
        [InlineData("ws://host.invalid/")]
        public void Rechaza_destinos_que_nunca_son_un_portal(string url)
            => Assert.False(Sondear(url), url);

        [Theory]
        [InlineData("http://127.0.0.1:3030/")]
        [InlineData("http://192.168.1.10:3030/")]
        [InlineData("http://10.0.0.5/")]
        [InlineData("https://nodo.example.com/")]
        [InlineData("https://203.0.113.5/")]
        public void Acepta_destinos_legitimos_incluido_loopback_y_LAN(string url)
            => Assert.True(Sondear(url), url);

        [Fact]
        public async Task Un_enlace_vacio_o_ilegible_no_lanza()
        {
            // SondearAsync no debe propagar excepciones por entradas del usuario.
            Assert.False(await DescubrimientoP2P.SondearAsync("   "));
            Assert.False(await DescubrimientoP2P.SondearAsync("http://169.254.169.254/"));
        }
    }
}
