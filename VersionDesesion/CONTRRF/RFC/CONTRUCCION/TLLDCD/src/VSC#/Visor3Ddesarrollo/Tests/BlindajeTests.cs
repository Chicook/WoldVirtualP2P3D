using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    public sealed class BlindajeTransversalTests
    {
        [Fact]
        public void Cripto_token_comparacion_y_hmac()
        {
            string token = CriptoSegura.NuevoTokenHex();
            Assert.True(CriptoSegura.EsTokenHex(token));
            Assert.False(CriptoSegura.EsTokenHex(token.ToUpperInvariant()));
            Assert.False(CriptoSegura.EsTokenHex(null));
            Assert.False(CriptoSegura.EsTokenHex(new string('a', 31)));

            Assert.True(CriptoSegura.IgualesTiempoConstante("secreto", "secreto"));
            Assert.False(CriptoSegura.IgualesTiempoConstante("secreto", "secreta"));
            Assert.False(CriptoSegura.IgualesTiempoConstante((string?)null, (string?)null));

            byte[] clave = CriptoSegura.NuevoSecreto(32);
            try
            {
                string mac = CriptoSegura.HmacBase64(clave, "mensaje");
                Assert.True(CriptoSegura.VerificarHmacBase64(clave, "mensaje", mac));
                Assert.False(CriptoSegura.VerificarHmacBase64(clave, "otro", mac));
                Assert.False(CriptoSegura.VerificarHmacBase64(clave, "mensaje", "***"));
            }
            finally
            {
                CriptoSegura.ZeroMemory(clave);
            }

            Assert.True(CriptoSegura.HashHexIgual(CriptoSegura.Sha256Hex("x"), CriptoSegura.Sha256Hex("x").ToUpperInvariant()));
            Assert.False(CriptoSegura.HashHexIgual(CriptoSegura.Sha256Hex("x"), CriptoSegura.Sha256Hex("y")));
        }

        [Fact]
        public void Limites_json_profundidad_y_streams()
        {
            using (var doc = LimitesEntrada.ParsearJson("{\"a\":1}"))
                Assert.Equal(1, doc.RootElement.GetProperty("a").GetInt32());

            Assert.Throws<EntradaInvalidaException>(() =>
            {
                using var _ = LimitesEntrada.ParsearJson(new string('[', 40) + new string(']', 40));
            });
            Assert.Throws<EntradaInvalidaException>(() =>
            {
                using var _ = LimitesEntrada.ParsearJson("{\"a\":\"" + new string('x', 200) + "\"}", maxBytes: 32);
            });

            using var grande = new MemoryStream(new byte[100]);
            Assert.Throws<EntradaInvalidaException>(() => LimitesEntrada.LeerBytesAcotados(grande, 10));

            using var pequeno = new MemoryStream(Encoding.UTF8.GetBytes("hola"));
            Assert.Equal("hola", LimitesEntrada.LeerTextoAcotado(pequeno, 10));
        }

        [Fact]
        public void Url_segura_rechaza_esquemas_credenciales_y_ssrf()
        {
            Assert.True(UrlSegura.EsUrlHttpsPublica("https://example.com/path", out _));
            Assert.False(UrlSegura.EsUrlHttpsPublica("http://example.com/path", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("file:///C:/Windows/win.ini", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("https://user:pass@example.com", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("https://example.com/\r\nX: y", out _));

            Assert.False(UrlSegura.EsUrlParPermitida("http://127.0.0.1:8080", out _));
            Assert.False(UrlSegura.EsUrlParPermitida("http://localhost:8080", out _));
            Assert.False(UrlSegura.EsUrlParPermitida("http://169.254.169.254/latest/meta-data", out _));
            Assert.False(UrlSegura.EsUrlParPermitida("http://[::1]:8080", out _));
            Assert.True(UrlSegura.EsUrlParPermitida("https://peer.example.com/api", out _));

            Assert.True(UrlSegura.EsRutaWebPermitida("/ipfs/QmCid/archivo.txt"));
            Assert.False(UrlSegura.EsRutaWebPermitida("/ipfs/../secret"));
            Assert.False(UrlSegura.EsRutaWebPermitida("/ipfs/%2e%2e/secret"));
            Assert.False(UrlSegura.EsRutaWebPermitida("/ipfs/%5csecret"));
            Assert.False(UrlSegura.EsRutaWebPermitida("relative"));
        }

        [Fact]
        public void Rutas_confinadas_y_nombres_seguros()
        {
            string raiz = Path.Combine(Path.GetTempPath(), "wvp3d_blindaje_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(raiz);
            try
            {
                string dentro = RutasSeguras.CombinarBajoRaiz(raiz, "a/b.txt");
                Assert.True(RutasSeguras.EsRutaContenida(raiz, dentro, out _));
                Assert.False(RutasSeguras.EsRutaContenida(Path.Combine(raiz, "otra"), dentro, out _));

                Assert.Throws<InvalidDataException>(() => RutasSeguras.CombinarBajoRaiz(raiz, "../fuera.txt"));
                Assert.Throws<InvalidDataException>(() => RutasSeguras.CombinarBajoRaiz(raiz, "/absoluto.txt"));
                Assert.Throws<InvalidDataException>(() => RutasSeguras.CombinarBajoRaiz(raiz, "C:\\disco.txt"));
                Assert.Throws<InvalidDataException>(() => RutasSeguras.CombinarBajoRaiz(raiz, "CON"));
                Assert.Throws<InvalidDataException>(() => RutasSeguras.CombinarBajoRaiz(raiz, "a/../b"));

                Assert.True(RutasSeguras.EsNombreArchivoSeguro("archivo.txt"));
                Assert.False(RutasSeguras.EsNombreArchivoSeguro(".."));
                Assert.False(RutasSeguras.EsNombreArchivoSeguro("a/b"));
                Assert.False(RutasSeguras.EsNombreArchivoSeguro("NUL"));
                Assert.Equal("default", RutasSeguras.SanearNombreArchivo("../x\x01y", "default"));

                Assert.False(RutasSeguras.EsDirectorioSeguroParaBorrado(Path.GetPathRoot(raiz), out _));
                Assert.True(RutasSeguras.EsDirectorioSeguroParaBorrado(raiz, out _));
                RutasSeguras.EliminarDirectorioSeguro(raiz);
                Assert.False(Directory.Exists(raiz));
            }
            finally
            {
                try { if (Directory.Exists(raiz)) Directory.Delete(raiz, true); }
                catch { }
            }
        }

        [Fact]
        public void Zip_seguro_rechaza_zip_slip_y_enlaces_simbolicos()
        {
            string raiz = Path.Combine(Path.GetTempPath(), "wvp3d_zip_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(raiz);
            try
            {
                using (var malo = new MemoryStream())
                {
                    using (var za = new ZipArchive(malo, ZipArchiveMode.Create, true))
                        za.CreateEntry("../evil.txt");
                    malo.Position = 0;
                    Assert.Throws<InvalidDataException>(() =>
                        RutasSeguras.ExtraerZipSeguro(malo, raiz, 1024, 1024, 10));
                }

                using (var enlace = new MemoryStream())
                {
                    using (var za = new ZipArchive(enlace, ZipArchiveMode.Create, true))
                    {
                        var e = za.CreateEntry("link");
                        e.ExternalAttributes = unchecked((int)0xA1FF0000);
                    }
                    enlace.Position = 0;
                    Assert.Throws<InvalidDataException>(() =>
                        RutasSeguras.ExtraerZipSeguro(enlace, raiz, 1024, 1024, 10));
                }

                using (var bueno = new MemoryStream())
                {
                    using (var za = new ZipArchive(bueno, ZipArchiveMode.Create, true))
                    {
                        var e = za.CreateEntry("dir/ok.txt");
                        using var w = new StreamWriter(e.Open());
                        w.Write("hola");
                    }
                    bueno.Position = 0;
                    long total = RutasSeguras.ExtraerZipSeguro(bueno, raiz, 1024, 1024, 10);
                    Assert.Equal(4, total);
                    Assert.True(File.Exists(Path.Combine(raiz, "dir", "ok.txt")));
                }
            }
            finally
            {
                try { if (Directory.Exists(raiz)) Directory.Delete(raiz, true); }
                catch { }
            }
        }

        [Fact]
        public void Proceso_seguro_sin_shell_y_batch_validado()
        {
            Assert.Throws<ArgumentException>(() => ProcesoSeguro.Crear("cmd.exe"));
            Assert.Throws<ArgumentException>(() => ProcesoSeguro.Crear(@"C:\Windows\System32\cmd.exe", new[] { "a\0b" }));

            string cmd = Path.Combine(Environment.SystemDirectory, "cmd.exe");
            var psi = ProcesoSeguro.Crear(cmd, new[] { "/c", "exit", "0" });
            Assert.False(psi.UseShellExecute);
            Assert.True(psi.CreateNoWindow);
            Assert.Equal(Path.GetFullPath(cmd), psi.FileName, ignoreCase: true);
            Assert.Equal(3, psi.ArgumentList.Count);
            Assert.Equal("exit", psi.ArgumentList[1]);

            Assert.True(ProcesoSeguro.EsRutaBatchSegura(@"C:\carpeta\script.bat"));
            Assert.False(ProcesoSeguro.EsRutaBatchSegura(@"C:\carpeta\a&b.bat"));
            Assert.False(ProcesoSeguro.EsRutaBatchSegura(@"C:\carpeta\%PATH%.bat"));
            Assert.False(ProcesoSeguro.EsRutaBatchSegura("relativo.bat"));
        }

        [Fact]
        public void Auditoria_acotada_y_recorte()
        {
            AuditoriaBlindaje.Limpiar();
            for (int i = 0; i < 600; i++)
                AuditoriaBlindaje.Registrar(new string('c', 200), "evento", new string('d', 500));
            Assert.Equal(600, AuditoriaBlindaje.TotalEventos);
            var recientes = AuditoriaBlindaje.Recientes(10);
            Assert.Equal(10, recientes.Count);
            Assert.Equal(48, recientes[0].Categoria.Length);
            Assert.Equal(256, recientes[0].Detalle.Length);
            Assert.Equal(512, AuditoriaBlindaje.Recientes(9999).Count);

            AuditoriaBlindaje.Amenaza("Cat", "Ev", "det");
            Assert.Equal(1, AuditoriaBlindaje.TotalAmenazas);
            Assert.True(AuditoriaBlindaje.Recientes(1)[0].Amenaza);
            AuditoriaBlindaje.Limpiar();
        }

        /// <summary>
        /// El límite de respuesta HTTP evita que un servidor hostil devuelva un
        /// cuerpo enorme y agote la memoria del visor (DoS por agotamiento).
        /// </summary>
        [Fact]
        public async Task Las_respuestas_http_se_leen_con_cota_estricta()
        {
            // Servidor local que devuelve un cuerpo mayor que el tope admitido.
            var oyente = new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback, 0);
            oyente.Start();
            int puerto = ((System.Net.IPEndPoint)oyente.LocalEndpoint).Port;
            oyente.Stop();

            using var listener = new System.Net.HttpListener();
            listener.Prefixes.Add($"http://127.0.0.1:{puerto}/");
            listener.Start();

            var servidor = Task.Run(async () =>
            {
                for (int i = 0; i < 4; i++)
                {
                    var ctx = await listener.GetContextAsync();
                    byte[] cuerpo = System.Text.Encoding.UTF8.GetBytes(new string('A', 64 * 1024));
                    ctx.Response.ContentType = "text/plain";
                    ctx.Response.ContentLength64 = cuerpo.Length;
                    await ctx.Response.OutputStream.WriteAsync(cuerpo, 0, cuerpo.Length);
                    ctx.Response.Close();
                }
            });

            try
            {
                using var http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(10));
                string url = $"http://127.0.0.1:{puerto}/";

                // Con un tope holgado la lectura funciona.
                string ok = await HttpClientesVisor.ObtenerTextoAcotado(
                    http, url, 256 * 1024);
                Assert.Equal(64 * 1024, ok.Length);

                // Con un tope estrecho la lectura se rechaza y NO se materializa el cuerpo.
                await Assert.ThrowsAsync<EntradaInvalidaException>(async () =>
                    await HttpClientesVisor.ObtenerTextoAcotado(http, url, 1024));
            }
            finally
            {
                try { listener.Stop(); } catch { }
                try { listener.Close(); } catch { }
                await Task.WhenAny(servidor, Task.Delay(1000));
            }
        }

        /// <summary>
        /// La validación central de URL no admite credenciales embebidas, esquemas
        /// local-file ni caracteres de control: es la puerta de entrada de las
        /// peticiones salientes.
        /// </summary>
        [Fact]
        public void La_validacion_central_de_url_rechaza_entradas_hostiles()
        {
            Assert.True(UrlSegura.EsUrlHttpValida("https://nodo.example.com/api", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("file:///C:/Windows/win.ini", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("ftp://nodo.example.com", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("https://user:pass@nodo.example.com", out _));
            Assert.False(UrlSegura.EsUrlHttpValida("https://nodo.example.com/\r\nX: 1", out _));
            Assert.False(UrlSegura.EsUrlHttpValida(new string('a', LimitesEntrada.MaxUrl + 1), out _));
            Assert.False(UrlSegura.EsUrlHttpValida("", out _));
            Assert.False(UrlSegura.EsUrlHttpValida(null, out _));
        }
    }
}
