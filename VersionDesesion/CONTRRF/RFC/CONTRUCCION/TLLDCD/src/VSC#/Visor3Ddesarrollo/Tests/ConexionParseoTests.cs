using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Parseo de enlaces y destinos de conexión del visor: normalización del
    /// enlace de invitación (host raíz + token), validación del token y
    /// extracción de host/puerto para el WebSocket del motor. Son funciones
    /// puras y críticas para no conectar con el nodo equivocado.
    /// </summary>
    public class ConexionParseoTests
    {
        [Theory]
        [InlineData("0123456789abcdef0123456789abcdef", true)]
        [InlineData("ABCDEF0123456789ABCDEF0123456789", false)] // solo minúsculas
        [InlineData("0123456789abcdef0123456789abcde", false)]  // 31
        [InlineData("0123456789abcdef0123456789abcdef0", false)] // 33
        [InlineData("0123456789abcdef0123456789abcdeg", false)] // no hex
        [InlineData("", false)]
        [InlineData(null, false)]
        public void Token_de_invitacion_exige_32_hex_minusculas(string? valor, bool esperado)
        {
            Assert.Equal(esperado, MainWindow.EsTokenInvitacion(valor));
        }

        [Fact]
        public void Normaliza_url_sin_parametros()
        {
            string r = MainWindow.NormalizarUrlSesion("  https://abc.trycloudflare.com/  ", out var host, out var token);

            Assert.Equal("https://abc.trycloudflare.com", r);
            Assert.Null(host);
            Assert.Null(token);
        }

        [Fact]
        public void Extrae_host_raiz_y_token_de_la_invitacion()
        {
            string url = "https://portal.example.com/?host=https%3A%2F%2Froot.example.com&invitacion=0123456789abcdef0123456789abcdef";

            string r = MainWindow.NormalizarUrlSesion(url, out var host, out var token);

            Assert.Equal("https://portal.example.com", r);
            Assert.Equal("https://root.example.com", host);
            Assert.Equal("0123456789abcdef0123456789abcdef", token);
        }

        [Fact]
        public void Rechaza_token_de_invitacion_invalido()
        {
            string url = "https://portal.example.com/?invitacion=NO-ES-UN-TOKEN";

            _ = MainWindow.NormalizarUrlSesion(url, out _, out var token);

            Assert.Null(token);
        }

        [Fact]
        public void Ignora_host_que_no_es_url_absoluta()
        {
            _ = MainWindow.NormalizarUrlSesion("https://portal.example.com/?host=root.example.com", out var host, out _);

            Assert.Null(host);
        }

        [Fact]
        public void Texto_sin_esquema_se_devuelve_tal_cual()
        {
            string r = MainWindow.NormalizarUrlSesion("abc.local:9000", out var host, out var token);

            Assert.Equal("abc.local:9000", r);
            Assert.Null(host);
            Assert.Null(token);
        }

        [Theory]
        [InlineData("https://abc.trycloudflare.com", "abc.trycloudflare.com", 8911)]
        [InlineData("abc.trycloudflare.com:9000", "abc.trycloudflare.com", 9000)]
        [InlineData("http://127.0.0.1:3030/", "127.0.0.1", 8911)]
        [InlineData("https://x.example.com:7890/path", "x.example.com", 8911)]
        [InlineData("woldvirtual://host:8912", "host", 8912)]
        public void Extrae_host_y_puerto_del_destino(string entrada, string hostEsperado, int puertoEsperado)
        {
            bool ok = MainWindow.TryParseConnectionTarget(entrada, out string host, out int puerto);

            Assert.True(ok);
            Assert.Equal(hostEsperado, host);
            Assert.Equal(puertoEsperado, puerto);
        }

        [Fact]
        public void Destino_vacio_no_es_valido()
        {
            bool ok = MainWindow.TryParseConnectionTarget("   ", out string host, out int puerto);

            Assert.False(ok);
            Assert.Equal("", host);
            Assert.Equal(8911, puerto);
        }
    }
}
