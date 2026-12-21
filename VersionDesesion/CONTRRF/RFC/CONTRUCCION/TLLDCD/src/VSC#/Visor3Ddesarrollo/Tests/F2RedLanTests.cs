using System;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// F2: la baliza LAN anuncia el puerto del mundo (<c>_WS_</c>) y el de la API P2P
    /// (<c>_API_</c>); los parsers no mezclan ambos sufijos y el chat/API derivan su
    /// puerto del desplazamiento de instancia del anfitrión.
    /// </summary>
    public sealed class F2RedLanTests
    {
        [Theory]
        [InlineData(8911, 8920)]
        [InlineData(8931, 8940)]
        [InlineData(9911, 9920)]
        [InlineData(9999, 8920)]
        [InlineData(8000, 8920)]
        public void PuertoChatDesdePuertoMundo_sigue_el_desplazamiento(int puertoMundo, int esperado)
            => Assert.Equal(esperado, ConfigRed.PuertoChatDesdePuertoMundo(puertoMundo));

        [Theory]
        [InlineData(8911, 7890)]
        [InlineData(8931, 7910)]
        [InlineData(9911, 8890)]
        [InlineData(9999, 7890)]
        [InlineData(8000, 7890)]
        public void PuertoApiDesdePuertoMundo_sigue_el_desplazamiento(int puertoMundo, int esperado)
            => Assert.Equal(esperado, ConfigRed.PuertoApiDesdePuertoMundo(puertoMundo));

        [Fact]
        public async Task Baliza_lan_anuncia_puerto_de_mundo_y_de_api()
        {
            var tarea = DescubrimientoP2P.BuscarEnLanAsync(1500, default, incluirPropio: true);
            await Task.Delay(250);
            using var emisor = new UdpClient(AddressFamily.InterNetwork);
            byte[] baliza = Encoding.UTF8.GetBytes("WOLDVIRTUAL_HOST_WS_8931_API_7910");
            emisor.Send(baliza, baliza.Length,
                new IPEndPoint(IPAddress.Loopback, DescubrimientoP2P.PuertoBeacon));

            var res = await tarea;
            Assert.True(res.Puertos.TryGetValue("127.0.0.1", out int puertoMundo), res.Error);
            Assert.Equal(8931, puertoMundo);
            Assert.Equal(7910, res.PuertosApi["127.0.0.1"]);
        }

        [Fact]
        public async Task Baliza_lan_sin_sufijo_api_conserva_compatibilidad()
        {
            var tarea = DescubrimientoP2P.BuscarEnLanAsync(1200, default, incluirPropio: true);
            await Task.Delay(250);
            using var emisor = new UdpClient(AddressFamily.InterNetwork);
            byte[] baliza = Encoding.UTF8.GetBytes("WOLDVIRTUAL_HOST_WS_8911");
            emisor.Send(baliza, baliza.Length,
                new IPEndPoint(IPAddress.Loopback, DescubrimientoP2P.PuertoBeacon));

            var res = await tarea;
            Assert.Equal(8911, res.Puertos["127.0.0.1"]);
            Assert.False(res.PuertosApi.ContainsKey("127.0.0.1"));
        }
    }
}
