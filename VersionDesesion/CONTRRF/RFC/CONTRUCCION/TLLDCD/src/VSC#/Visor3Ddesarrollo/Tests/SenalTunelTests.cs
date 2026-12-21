using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Señal de túnel firmada (WVP-TUNEL-V1), identidad persistente ECDSA P-256,
    /// apretón de manos local (WVP-HANDSHAKE-V1) e identificación de la baliza LAN.
    /// </summary>
    public sealed class SenalTunelTests
    {
        private static string RutaTemporal(string nombre)
        {
            string dir = Path.Combine(Path.GetTempPath(), "wvp_senal_tests", Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(dir);
            return Path.Combine(dir, nombre);
        }

        [Fact]
        public void Identidad_persistente_conserva_nodo_id_y_firma()
        {
            string ruta = RutaTemporal("identidad_nodo.json");
            string id1;
            using (var a = IdentidadNodo.CargarOCrear(ruta))
            {
                id1 = a.NodoId;
                Assert.True(SenalTunel.EsNodoIdValido(id1));
                Assert.Equal(16, a.NodoIdCorto.Length);
                Assert.Equal(id1[..16], a.NodoIdCorto);
                string firma = a.Firmar("hola-mundo");
                Assert.True(IdentidadNodo.VerificarFirma(a.ClavePublicaBase64, "hola-mundo", firma));
                Assert.False(IdentidadNodo.VerificarFirma(a.ClavePublicaBase64, "hola-mundo!", firma));
                Assert.True(IdentidadNodo.ClaveCorrespondeANodoId(a.ClavePublicaBase64, id1));
            }
            using (var b = IdentidadNodo.CargarOCrear(ruta))
            {
                Assert.Equal(id1, b.NodoId);
                string firma = b.Firmar("otra-vez");
                Assert.True(IdentidadNodo.VerificarFirma(b.ClavePublicaBase64, "otra-vez", firma));
            }
        }

        [Fact]
        public void Senal_publicada_valida_y_detecta_manipulacion()
        {
            using var id = IdentidadNodo.Generar();
            string tunelId = CriptoSegura.NuevoTokenHex();
            var senal = SenalTunelPublicada.Crear("https://nodo.example.com/portal", tunelId, id);
            Assert.NotNull(senal);
            Assert.True(senal!.EsValida(out _));
            Assert.Equal("wss://nodo.example.com", senal.Ws);

            string json = JsonSerializer.Serialize(senal.AObjetoPublico());
            using (var doc = JsonDocument.Parse(json))
            {
                Assert.True(SenalTunelPublicada.TryParse(doc.RootElement, out var parseada));
                Assert.Equal(senal.NodoId, parseada!.NodoId);
                Assert.Equal(tunelId, parseada.TunelId);
            }

            string manipulado = json.Replace("nodo.example.com", "atacante.example.com");
            using (var doc = JsonDocument.Parse(manipulado))
            {
                Assert.False(SenalTunelPublicada.TryParse(doc.RootElement, out _));
            }

            string firmaMala = json;
            var nodoFirma = JsonNode.Parse(json)!;
            nodoFirma["firma"] = Convert.ToBase64String(new byte[64]);
            firmaMala = nodoFirma.ToJsonString();
            using (var doc = JsonDocument.Parse(firmaMala))
            {
                Assert.False(SenalTunelPublicada.TryParse(doc.RootElement, out _));
            }
        }

        [Fact]
        public void Senal_rechaza_urls_invalidas_y_deriva_ws()
        {
            Assert.False(SenalTunel.EsUrlTunelValida("ftp://host/x", out _));
            Assert.False(SenalTunel.EsUrlTunelValida("https://user:pass@host/x", out _));
            Assert.False(SenalTunel.EsUrlTunelValida("", out _));
            Assert.True(SenalTunel.EsUrlTunelValida("http://127.0.0.1:3030/portal", out _));
            Assert.Equal("ws://127.0.0.1:3030", SenalTunel.DerivarWs("http://127.0.0.1:3030/portal"));
            Assert.Equal("wss://nodo.example.com", SenalTunel.DerivarWs("https://nodo.example.com/"));
        }

        [Fact]
        public void Apretura_local_valida_y_rechaza_replay_y_variaciones()
        {
            using var servidor = IdentidadNodo.Generar();
            using var cliente = IdentidadNodo.Generar();
            string secreto = CriptoSegura.NuevoTokenHex(32);
            string nodoServidor = servidor.NodoId;
            string tunel = CriptoSegura.NuevoTokenHex();
            string invitacion = CriptoSegura.NuevoTokenHex();

            string solicitud = CanalLocal.ConstruirSolicitud(cliente, secreto, nodoServidor, tunel);
            string? respuesta = CanalLocal.ProcesarSolicitud(
                solicitud, secreto, nodoServidor, tunel, invitacion, servidor);
            Assert.NotNull(respuesta);
            using (var doc = JsonDocument.Parse(respuesta!))
            {
                var root = doc.RootElement;
                Assert.True(root.GetProperty("ok").GetBoolean());
                Assert.Equal(SenalTunel.Servicio, root.GetProperty("servicio").GetString());
                Assert.Equal(nodoServidor, root.GetProperty("nodo_id").GetString());
                Assert.Equal(tunel, root.GetProperty("tunel_id").GetString());
                Assert.Equal(invitacion, root.GetProperty("invitacion").GetString());
                Assert.True(CriptoSegura.EsTokenHex(root.GetProperty("nonce_servidor").GetString()));
                Assert.Equal(servidor.ClavePublicaBase64, root.GetProperty("clave_publica").GetString());
                Assert.False(string.IsNullOrWhiteSpace(root.GetProperty("firma").GetString()));
            }

            // Replay del mismo cuerpo: el nonce ya está usado.
            Assert.Null(CanalLocal.ProcesarSolicitud(
                solicitud, secreto, nodoServidor, tunel, invitacion, servidor));

            // Secreto local incorrecto: el MAC no verifica.
            string otra = CanalLocal.ConstruirSolicitud(cliente, secreto, nodoServidor, tunel);
            Assert.Null(CanalLocal.ProcesarSolicitud(
                otra, CriptoSegura.NuevoTokenHex(32), nodoServidor, tunel, invitacion, servidor));

            // Firma manipulada (se modifica el nodo JSON: Base64 lleva '+' que el
            // serializador escapa como \u002B y un Replace literal no lo tocaría).
            var nodoRoto = JsonNode.Parse(otra)!;
            nodoRoto["firma"] = Convert.ToBase64String(new byte[64]);
            Assert.Null(CanalLocal.ProcesarSolicitud(
                nodoRoto.ToJsonString(), secreto, nodoServidor, tunel, invitacion, servidor));

            // Fuera de ventana temporal (expirada hace mucho).
            long expVieja = DateTimeOffset.UtcNow.ToUnixTimeSeconds() - 3600;
            string vieja = CanalLocal.ConstruirSolicitud(cliente, secreto, nodoServidor, tunel, null, expVieja);
            Assert.Null(CanalLocal.ProcesarSolicitud(
                vieja, secreto, nodoServidor, tunel, invitacion, servidor));
        }

        private static async Task<(int Puerto, Task Servidor)> ServirUnaRespuestaAsync(string cuerpo)
        {
            var listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int puerto = ((IPEndPoint)listener.LocalEndpoint).Port;
            var tarea = Task.Run(async () =>
            {
                try
                {
                    using var client = await listener.AcceptTcpClientAsync();
                    using var stream = client.GetStream();
                    var buffer = new byte[8192];
                    int total = 0;
                    string texto = "";
                    while (total < buffer.Length && !texto.Contains("\r\n\r\n"))
                    {
                        int leidos = await stream.ReadAsync(buffer, total, buffer.Length - total);
                        if (leidos <= 0) break;
                        total += leidos;
                        texto = Encoding.UTF8.GetString(buffer, 0, total);
                    }
                    byte[] cuerpoBytes = Encoding.UTF8.GetBytes(cuerpo);
                    string cabecera =
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n" +
                        $"Content-Length: {cuerpoBytes.Length}\r\nConnection: close\r\n\r\n";
                    byte[] cabBytes = Encoding.UTF8.GetBytes(cabecera);
                    await stream.WriteAsync(cabBytes, 0, cabBytes.Length);
                    await stream.WriteAsync(cuerpoBytes, 0, cuerpoBytes.Length);
                    await stream.FlushAsync();
                }
                finally
                {
                    listener.Stop();
                }
            });
            await Task.Yield();
            return (puerto, tarea);
        }

        [Fact]
        public async Task AutenticarAsync_completa_apretura_con_portal_local()
        {
            using var servidor = IdentidadNodo.Generar();
            string secreto = CriptoSegura.NuevoTokenHex(32);
            string tunel = CriptoSegura.NuevoTokenHex();
            string invitacion = CriptoSegura.NuevoTokenHex();
            string? respuestaJson = null;

            var listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int puerto = ((IPEndPoint)listener.LocalEndpoint).Port;
            var servidorTarea = Task.Run(async () =>
            {
                try
                {
                    using var client = await listener.AcceptTcpClientAsync();
                    using var stream = client.GetStream();
                    var buffer = new byte[16384];
                    int total = 0;
                    string texto = "";
                    int contentLength = 0;
                    while (true)
                    {
                        int leidos = await stream.ReadAsync(buffer, total, buffer.Length - total);
                        if (leidos <= 0) break;
                        total += leidos;
                        texto = Encoding.UTF8.GetString(buffer, 0, total);
                        int finCabecera = texto.IndexOf("\r\n\r\n", StringComparison.Ordinal);
                        if (finCabecera >= 0)
                        {
                            foreach (var linea in texto[..finCabecera].Split("\r\n"))
                            {
                                if (linea.StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase))
                                    int.TryParse(linea["Content-Length:".Length..].Trim(), out contentLength);
                            }
                            int inicioCuerpo = finCabecera + 4;
                            int bytesCuerpo = total - inicioCuerpo;
                            if (bytesCuerpo >= contentLength) break;
                        }
                    }
                    int idx = texto.IndexOf("\r\n\r\n", StringComparison.Ordinal);
                    string cuerpo = idx >= 0 ? texto[(idx + 4)..] : "";
                    respuestaJson = CanalLocal.ProcesarSolicitud(
                        cuerpo, secreto, servidor.NodoId, tunel, invitacion, servidor)
                        ?? "{\"error\":\"denegado\"}";
                    byte[] cuerpoBytes = Encoding.UTF8.GetBytes(respuestaJson);
                    string cabecera =
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n" +
                        $"Content-Length: {cuerpoBytes.Length}\r\nConnection: close\r\n\r\n";
                    byte[] cabBytes = Encoding.UTF8.GetBytes(cabecera);
                    await stream.WriteAsync(cabBytes, 0, cabBytes.Length);
                    await stream.WriteAsync(cuerpoBytes, 0, cuerpoBytes.Length);
                    await stream.FlushAsync();
                }
                finally
                {
                    listener.Stop();
                }
            });

            var info = new CanalLocalInfo
            {
                Servicio = SenalTunel.Servicio,
                Protocolo = SenalTunel.Protocolo,
                NodoId = servidor.NodoId,
                TunelId = tunel,
                Secreto = secreto,
                Puerto = puerto,
                UrlPublica = ""
            };
            var resultado = await CanalLocal.AutenticarAsync(
                $"http://127.0.0.1:{puerto}", info);
            await servidorTarea;

            Assert.NotNull(resultado);
            Assert.Equal(invitacion, resultado!.Invitacion);
            Assert.Equal(servidor.NodoId, resultado.NodoId);
            Assert.Equal(tunel, resultado.TunelId);

            Assert.Null(await CanalLocal.AutenticarAsync("https://remoto.example.com", info));
        }

        [Fact]
        public async Task Estado_identificado_exige_senal_firmada()
        {
            using var id = IdentidadNodo.Generar();
            string tunel = CriptoSegura.NuevoTokenHex();
            var senal = SenalTunelPublicada.Crear("https://nodo.example.com/", tunel, id)!;
            string senalJson = JsonSerializer.Serialize(senal.AObjetoPublico());

            string bueno = "{\"online\":true,\"servicio\":\"WoldVirtualP2P3D\",\"protocolo\":1," +
                           $"\"nodo_id\":\"{senal.NodoId}\",\"senal\":{senalJson}}}";
            var s1 = await ServirUnaRespuestaAsync(bueno);
            Assert.True(await DescubrimientoP2P.ConsultarNodoAsync($"http://127.0.0.1:{s1.Puerto}/api/p2p-status"));
            await s1.Servidor;

            var s2 = await ServirUnaRespuestaAsync(bueno);
            var leida = await DescubrimientoP2P.ConsultarSenalAsync($"http://127.0.0.1:{s2.Puerto}/api/p2p-status");
            await s2.Servidor;
            Assert.NotNull(leida);
            Assert.Equal(senal.NodoId, leida!.NodoId);
            Assert.Equal(tunel, leida.TunelId);

            string manipulado = bueno.Replace("nodo.example.com", "atacante.example.com");
            var s3 = await ServirUnaRespuestaAsync(manipulado);
            Assert.False(await DescubrimientoP2P.ConsultarNodoAsync($"http://127.0.0.1:{s3.Puerto}/api/p2p-status"));
            await s3.Servidor;

            var s4 = await ServirUnaRespuestaAsync(manipulado);
            Assert.Null(await DescubrimientoP2P.ConsultarSenalAsync($"http://127.0.0.1:{s4.Puerto}/api/p2p-status"));
            await s4.Servidor;

            // Nodo legado sin señal: se acepta solo la presencia.
            var s5 = await ServirUnaRespuestaAsync("{\"online\":true}");
            Assert.True(await DescubrimientoP2P.ConsultarNodoAsync($"http://127.0.0.1:{s5.Puerto}/api/p2p-status"));
            await s5.Servidor;
            var s6 = await ServirUnaRespuestaAsync("{\"online\":true}");
            Assert.Null(await DescubrimientoP2P.ConsultarSenalAsync($"http://127.0.0.1:{s6.Puerto}/api/p2p-status"));
            await s6.Servidor;
        }

        [Fact]
        public void Baliza_lan_acepta_huella_del_nodo_y_rechaza_formas_invalidas()
        {
            string huella = "0123456789abcdef";
            Assert.True(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_API_7890", out int p1, out int? a1));
            Assert.Equal(8911, p1);
            Assert.Equal(7890, a1);

            Assert.True(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_API_7890_N_" + huella, out int p2, out int? a2, out string? n2));
            Assert.Equal(8911, p2);
            Assert.Equal(7890, a2);
            Assert.Equal(huella, n2);

            Assert.True(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_N_" + huella, out int p3, out int? a3, out string? n3));
            Assert.Equal(8911, p3);
            Assert.Null(a3);
            Assert.Equal(huella, n3);

            Assert.False(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_API_7890_N_0123456789ABCDEF", out _, out _, out _));
            Assert.False(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_N_0123456789abc", out _, out _, out _));
            Assert.False(DescubrimientoP2P.TryParsearBaliza(
                "WOLDVIRTUAL_HOST_WS_8911_X_0123456789abcdef", out _, out _, out _));
        }
    }
}
