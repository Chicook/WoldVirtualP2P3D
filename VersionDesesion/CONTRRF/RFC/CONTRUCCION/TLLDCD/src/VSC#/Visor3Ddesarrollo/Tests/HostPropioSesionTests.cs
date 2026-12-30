using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Regresión de «la isla desaparece en lugar de crearse»: el anfitrión local
    /// anunciaba su IP LAN en session_host.txt, el visor la adoptaba como
    /// «Nuevo anfitrión de sesión» y p2p_session.json quedaba con esCliente=true
    /// hacia ws://&lt;su propia IP&gt;:8911 (nadie escucha) y Godot, como cliente
    /// explícito, no cae a servidor local ni crea isla.
    /// </summary>
    public class HostPropioSesionTests
    {
        private static readonly string[] MisIps = { "192.168.1.103", "10.0.0.5" };
        private const string MiTunel = "https://titten-girls-sells-wednesday.trycloudflare.com";

        [Theory]
        [InlineData("127.0.0.1", true)]
        [InlineData("127.0.0.5", true)]
        [InlineData("localhost", true)]
        [InlineData("::1", true)]
        [InlineData("192.168.1.50", false)]
        [InlineData("tunel-ajeno.trycloudflare.com", false)]
        [InlineData("", false)]
        public void Loopback_reconocido(string host, bool esperado)
        {
            Assert.Equal(esperado, MainWindow.EsLoopback(host));
        }

        [Fact]
        public void Tunel_publico_propio_se_detecta_por_host()
        {
            Assert.True(MainWindow.EsTunelPublicoPropio("titten-girls-sells-wednesday.trycloudflare.com", MiTunel));
            Assert.True(MainWindow.EsTunelPublicoPropio(MiTunel, MiTunel));
            Assert.False(MainWindow.EsTunelPublicoPropio("lyric-cadillac-vanilla-roland.trycloudflare.com", MiTunel));
            Assert.False(MainWindow.EsTunelPublicoPropio(MiTunel, ""));
        }

        [Fact]
        public void Ip_lan_propia_anunciada_en_session_host_no_es_un_anfitrion_ajeno()
        {
            Assert.True(MainWindow.EsHostLocalPropio("192.168.1.103", MiTunel, MisIps));
            Assert.True(MainWindow.EsHostLocalPropio("192.168.1.103:8911", MiTunel, MisIps));
            Assert.True(MainWindow.EsHostLocalPropio("ws://10.0.0.5:8911/", MiTunel, MisIps));
            Assert.True(MainWindow.EsHostLocalPropio("127.0.0.1:8911", MiTunel, MisIps));
            Assert.True(MainWindow.EsHostLocalPropio(MiTunel, MiTunel, MisIps));
        }

        [Fact]
        public void Anfitrion_ajeno_no_se_confunde_con_la_maquina_propia()
        {
            Assert.False(MainWindow.EsHostLocalPropio("192.168.1.50", MiTunel, MisIps));
            Assert.False(MainWindow.EsHostLocalPropio("https://otro-nodo.trycloudflare.com", MiTunel, MisIps));
        }

        [Fact]
        public void Anfitrion_sin_invitacion_nunca_se_escribe_como_cliente_de_su_ip()
        {
            // session_host.txt contaminado con la IP propia (el bug observado).
            var r = MainWindow.ResolverDestinoSesion("192.168.1.103", "", MiTunel);
            Assert.False(r.EsClienteRemoto);
            Assert.Equal("", r.PeerUrl);
            Assert.Equal("", r.RemoteIp);
            Assert.Equal(8911, r.RemotePort);
        }

        [Fact]
        public void Anfitrion_sin_invitacion_nunca_se_escribe_como_cliente_de_su_tunel()
        {
            var r = MainWindow.ResolverDestinoSesion(MiTunel, "", MiTunel);
            Assert.False(r.EsClienteRemoto);
            Assert.Equal("", r.PeerUrl);
            Assert.Equal("", r.RemoteIp);
        }

        [Fact]
        public void Anfitrion_sin_destino_es_servidor_local()
        {
            var r = MainWindow.ResolverDestinoSesion("", "", "");
            Assert.False(r.EsClienteRemoto);
            Assert.Equal("", r.PeerUrl);
        }

        [Fact]
        public void Invitado_conserva_su_destino_remoto()
        {
            const string anfitrion = "https://anfitrion-sesion.trycloudflare.com";
            var r = MainWindow.ResolverDestinoSesion(anfitrion, anfitrion, MiTunel);
            Assert.True(r.EsClienteRemoto);
            Assert.Equal(anfitrion, r.PeerUrl);
            Assert.Equal("anfitrion-sesion.trycloudflare.com", r.RemoteIp);
            Assert.Equal(8911, r.RemotePort);
        }

        [Fact]
        public void Invitacion_a_la_propia_ip_lan_sigue_siendo_cliente()
        {
            // Otra instancia del visor en ESTE mismo equipo puede ser el anfitrión
            // (la baliza LAN incluye la propia máquina): «Usar este nodo» debe entrar
            // como cliente, no convertirse en servidor local.
            var r = MainWindow.ResolverDestinoSesion("192.168.1.103:8911", "192.168.1.103:8911", MiTunel);
            Assert.True(r.EsClienteRemoto);
            Assert.Equal("192.168.1.103", r.RemoteIp);
            Assert.Equal(8911, r.RemotePort);
        }

        [Fact]
        public void Invitado_promovido_a_anfitrion_apunta_a_su_propio_tunel()
        {
            // Migración: el anfitrión viejo cayó y este nodo es ahora el anfitrión
            // (su enlace raíz es su propio túnel). No debe arrancar como cliente.
            const string anfitrionViejo = "https://viejo-anfitrion.trycloudflare.com";
            var r = MainWindow.ResolverDestinoSesion(MiTunel, anfitrionViejo, MiTunel);
            Assert.False(r.EsClienteRemoto);
            Assert.Equal("", r.PeerUrl);
            Assert.Equal("", r.RemoteIp);
        }

        [Fact]
        public void Invitacion_loopback_es_servidor_local()
        {
            var r = MainWindow.ResolverDestinoSesion("127.0.0.1:8911", "127.0.0.1:8911", "");
            Assert.False(r.EsClienteRemoto);
            Assert.Equal("", r.RemoteIp);
        }
    }
}
