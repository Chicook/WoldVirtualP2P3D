using System;
using System.IO;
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

        [Theory]
        [InlineData("WOLDVIRTUAL_HOST_WS_8911", 8911, null)]
        [InlineData("WOLDVIRTUAL_HOST_WS_8931_API_7910", 8931, 7910)]
        [InlineData("WOLDVIRTUAL_HOST_WS_0", 0, null)]
        [InlineData("WOLDVIRTUAL_HOST_WS_70000", 0, null)]
        [InlineData("WOLDVIRTUAL_HOST_WS_abc", 0, null)]
        [InlineData("WOLDVIRTUAL_HOST_WS_8911_X", 0, null)]
        [InlineData("WOLDVIRTUAL_HOST_WS_8911_API_abc", 0, null)]
        [InlineData("WOLDVIRTUAL_HOSTILE_WS_8911", 0, null)]
        [InlineData("WOLDVIRTUAL_HOST_8911", 0, null)]
        [InlineData("BASURA", 0, null)]
        public void Parsear_baliza_exige_forma_exacta_y_puertos_en_rango(
            string mensaje, int esperadoMundo, int? esperadoApi)
        {
            bool valida = DescubrimientoP2P.TryParsearBaliza(mensaje, out int mundo, out int? api);
            Assert.Equal(esperadoMundo > 0, valida);
            if (!valida) return;
            Assert.Equal(esperadoMundo, mundo);
            Assert.Equal(esperadoApi, api);
        }

        [Fact]
        public async Task Baliza_lan_descarta_ruido_malformado_y_sobredimensionado()
        {
            var tarea = DescubrimientoP2P.BuscarEnLanAsync(1200, default, incluirPropio: true);
            await Task.Delay(250);
            using var emisor = new UdpClient(AddressFamily.InterNetwork);
            string[] basura =
            {
                "WOLDVIRTUAL_HOSTILE_WS_8911",
                "WOLDVIRTUAL_HOST_WS_8911_X",
                "WOLDVIRTUAL_HOST_WS_0",
                "WOLDVIRTUAL_HOST_WS_8911" + new string('_', 200)
            };
            foreach (string texto in basura)
            {
                byte[] datos = Encoding.UTF8.GetBytes(texto);
                emisor.Send(datos, datos.Length,
                    new IPEndPoint(IPAddress.Loopback, DescubrimientoP2P.PuertoBeacon));
            }

            var res = await tarea;
            Assert.Empty(res.Nodos);
            Assert.Empty(res.Puertos);
            Assert.Empty(res.PuertosApi);
        }

        [Theory]
        [InlineData("127.0.0.1", true)]
        [InlineData("192.168.1.20", true)]
        [InlineData("10.0.0.5", true)]
        [InlineData("172.16.0.1", true)]
        [InlineData("172.31.255.254", true)]
        [InlineData("169.254.1.2", true)]
        [InlineData("172.32.0.1", false)]
        [InlineData("8.8.8.8", false)]
        [InlineData("224.0.0.1", false)]
        [InlineData("0.0.0.0", false)]
        public void Baliza_solo_acepta_origen_en_red_local(string ip, bool permitida)
        {
            Assert.Equal(permitida, DescubrimientoP2P.EsIpLanPermitida(IPAddress.Parse(ip)));
        }

        [Fact]
        public async Task Sonda_portal_http_acepta_online_y_rechaza_502()
        {
            var listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int puerto = ((IPEndPoint)listener.LocalEndpoint).Port;

            async Task ServirAsync(int codigo, string cuerpo)
            {
                using TcpClient cliente = await listener.AcceptTcpClientAsync();
                using NetworkStream flujo = cliente.GetStream();
                var buffer = new byte[2048];
                _ = await flujo.ReadAsync(buffer, 0, buffer.Length);
                byte[] body = Encoding.UTF8.GetBytes(cuerpo);
                string cabecera = $"HTTP/1.1 {codigo} {(codigo == 200 ? "OK" : "Bad Gateway")}\r\n" +
                                  "Content-Type: application/json\r\n" +
                                  $"Content-Length: {body.Length}\r\n" +
                                  "Connection: close\r\n\r\n";
                byte[] head = Encoding.ASCII.GetBytes(cabecera);
                await flujo.WriteAsync(head, 0, head.Length);
                await flujo.WriteAsync(body, 0, body.Length);
                await flujo.FlushAsync();
            }

            Task servidor = Task.Run(async () =>
            {
                await ServirAsync(200, "{\"online\":true}");
                await ServirAsync(502, "Bad Gateway");
            });

            Assert.True(await MainWindow.RespondePortalHttpAsync(
                $"http://127.0.0.1:{puerto}/api/p2p-status", default));
            Assert.False(await MainWindow.RespondePortalHttpAsync(
                $"http://127.0.0.1:{puerto}/api/p2p-status", default));

            await servidor;
            listener.Stop();
        }

        [Theory]
        [InlineData(1, 1.6, 2.4)]
        [InlineData(3, 6.4, 9.6)]
        [InlineData(10, 24, 36)]
        public void Backoff_reconexion_tunel_webnodo_es_acotado(int intento, double minSeg, double maxSeg)
        {
            TimeSpan espera = MainWindow.EsperaReconexionTunelWebNodo(intento);
            Assert.InRange(espera.TotalSeconds, minSeg - 0.01, maxSeg + 0.01);
        }
    }
}
