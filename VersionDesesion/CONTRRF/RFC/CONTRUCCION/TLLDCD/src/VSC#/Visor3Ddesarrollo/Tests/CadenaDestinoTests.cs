using System;
using System.Linq;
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
    /// F2: destino y esquema de la cadena. La señal y la DAO viajan por HTTP al
    /// portal/API del anfitrión; el puerto de la baliza LAN es el del mundo
    /// (WebSocket). Un destino sin esquema o una URL ws(s) heredada del registro
    /// no deben romper el intercambio de señales.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class CadenaDestinoTests
    {
        private const string TokenSesion = "0123456789abcdef0123456789abcdef";

        private static int PuertoLibre()
        {
            var escucha = new TcpListener(IPAddress.Loopback, 0);
            escucha.Start();
            int puerto = ((IPEndPoint)escucha.LocalEndpoint).Port;
            escucha.Stop();
            return puerto;
        }

        [Theory]
        [InlineData("192.168.1.10:8911", "http://192.168.1.10:8911")]
        [InlineData("192.168.1.10:8931/", "http://192.168.1.10:8931")]
        [InlineData("ws://192.168.1.10:8911", "http://192.168.1.10:8911")]
        [InlineData("wss://tunel.example.com", "https://tunel.example.com")]
        [InlineData("https://tunel.example.com/", "https://tunel.example.com")]
        [InlineData("http://127.0.0.1:7890", "http://127.0.0.1:7890")]
        public void NormalizarDestinoHttp_convierte_esquema(string entrada, string esperada)
            => Assert.Equal(esperada, MotorCadenaInvitacion.NormalizarDestinoHttp(entrada));

        [Fact]
        public async Task ConectarYEncadenar_acepta_destino_lan_sin_esquema()
        {
            int puerto = PuertoLibre();
            string url = $"http://127.0.0.1:{puerto}";
            using var nodo = new P2PNodo(puerto, "ana");
            await nodo.IniciarAsync();

            using var motorAnfitrion = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            using var motorInvitado = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            motorAnfitrion.UsarSenalPropia(() => new SenalInvitacion
            {
                NodoId = motorAnfitrion.NodoId,
                UrlPortal = url,
                UrlMundo = $"ws://127.0.0.1:{puerto}",
                AnfitrionRaiz = url
            });
            motorInvitado.UsarSenalPropia(() => new SenalInvitacion
            {
                NodoId = motorInvitado.NodoId,
                UrlPortal = url,
                UrlMundo = $"ws://127.0.0.1:{puerto}",
                AnfitrionRaiz = url
            });
            nodo.SenalPropia = motorAnfitrion.SenalPropia()?.ToJson();
            nodo.SenalRecibida += cuerpo => motorAnfitrion.Ingerir(cuerpo);

            // La auto-adopción LAN entrega "ip:puerto" sin esquema: antes HttpClient
            // lo rechazaba y la cadena no llegaba a formarse.
            var senal = await motorInvitado.ConectarYEncadenarAsync($"127.0.0.1:{puerto}");
            Assert.NotNull(senal);
            Assert.Equal(motorAnfitrion.NodoId, senal!.NodoId);
            Assert.Contains(motorAnfitrion.NodoId,
                motorInvitado.Registro.Vivos(DateTimeOffset.UtcNow).Select(s => s.NodoId));

            // Y la señal del invitado llega al anfitrión por HTTP real (POST /senal).
            Assert.Contains(motorInvitado.NodoId,
                motorAnfitrion.Registro.Vivos(DateTimeOffset.UtcNow).Select(s => s.NodoId));
        }

        [Fact]
        public async Task EnviarSenal_acepta_url_ws_heredada_del_registro()
        {
            int puerto = PuertoLibre();
            using var nodo = new P2PNodo(puerto, "ana");
            await nodo.IniciarAsync();

            using var motorAnfitrion = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            using var motorInvitado = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            motorInvitado.UsarSenalPropia(() => new SenalInvitacion
            {
                NodoId = motorInvitado.NodoId,
                UrlPortal = $"http://127.0.0.1:{puerto}",
                UrlMundo = $"ws://127.0.0.1:{puerto}"
            });
            nodo.SenalRecibida += cuerpo => motorAnfitrion.Ingerir(cuerpo);

            // UrlsVivas cae a UrlMundo (ws) cuando no hay portal: el envío debe
            // convertirse a HTTP en vez de fallar.
            Assert.True(await motorInvitado.EnviarSenalAsync($"ws://127.0.0.1:{puerto}"),
                motorInvitado.UltimoFallo);
            Assert.Contains(motorInvitado.NodoId,
                motorAnfitrion.Registro.Vivos(DateTimeOffset.UtcNow).Select(s => s.NodoId));
        }

        [Theory]
        [InlineData(8911, 8920)]
        [InlineData(8931, 8940)]
        [InlineData(9911, 9920)]
        [InlineData(9999, 8920)]
        [InlineData(8000, 8920)]
        public void PuertoChatDesdePuertoMundo_sigue_el_desplazamiento(int puertoMundo, int esperado)
            => Assert.Equal(esperado, ConfigRed.PuertoChatDesdePuertoMundo(puertoMundo));

        [Theory]
        [InlineData("https://tunel.example.com/?invitacion=0123456789abcdef0123456789abcdef",
                    "https://tunel.example.com/?invitacion=***")]
        [InlineData("https://tunel.example.com/chat?invitacion=0123456789abcdef0123456789abcdef&x=1",
                    "https://tunel.example.com/chat?invitacion=***&x=1")]
        [InlineData("--client --ip=1.2.3.4 --peer-url=\"https://t.example.com/?invitacion=0123456789abcdef0123456789abcdef\"",
                    "--client --ip=1.2.3.4 --peer-url=\"https://t.example.com/?invitacion=***\"")]
        [InlineData("https://tunel.example.com/sin-token", "https://tunel.example.com/sin-token")]
        [InlineData("", "")]
        public void RedactarInvitacion_oculta_el_token_en_logs(string entrada, string esperada)
            => Assert.Equal(esperada, UrlSesion.RedactarInvitacion(entrada));

        [Fact]
        public async Task Baliza_lan_anuncia_puerto_de_mundo_y_de_api()
        {
            var tarea = DescubrimientoP2P.BuscarEnLanAsync(3000, default, incluirPropio: true);
            using var emisor = new UdpClient(AddressFamily.InterNetwork);
            byte[] baliza = Encoding.UTF8.GetBytes("WOLDVIRTUAL_HOST_WS_8931_API_7910");
            var destino = new IPEndPoint(IPAddress.Loopback, DescubrimientoP2P.PuertoBeacon);
            // UDP no reintenta: bajo carga el oyente puede tardar en bind; se repite
            // la baliza hasta que cierre la ventana de escucha.
            while (!tarea.IsCompleted)
            {
                emisor.Send(baliza, baliza.Length, destino);
                await Task.Delay(150);
            }

            var res = await tarea;
            Assert.Equal(8931, res.Puertos["127.0.0.1"]);
            Assert.Equal(7910, res.PuertosApi["127.0.0.1"]);
        }
    }
}