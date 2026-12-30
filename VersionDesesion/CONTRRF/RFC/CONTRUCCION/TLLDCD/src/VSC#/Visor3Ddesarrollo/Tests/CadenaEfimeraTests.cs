using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services.P2PIPFS;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Cadena efímera de túneles (WVP-CADENA-V1): usuario 1 crea su túnel y lanza su
    /// señal (génesis); usuario 2 se conecta al túnel del usuario 1 y lanza la suya;
    /// usuario 3 se conecta al túnel del usuario 2, y así sucesivamente. Cada eslabón
    /// queda encadenado al hash anterior y verificado con ECDSA P-256.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class CadenaEfimeraTests
    {
        private static SenalTunelPublicada Senal(IdentidadNodo id, string url) =>
            SenalTunelPublicada.Crear(url, CriptoSegura.NuevoTokenHex(), id)!;

        [Fact]
        public void Cadena_genesis_y_eslabones_encadenados()
        {
            using var u1 = IdentidadNodo.Generar();
            using var u2 = IdentidadNodo.Generar();
            using var u3 = IdentidadNodo.Generar();
            string url1 = "https://u1.example.com";
            string url2 = "https://u2.example.com";
            string url3 = "https://u3.example.com/";
            var cadena = new CadenaEfimera();

            var r1 = cadena.Registrar(Senal(u1, url1), "", "usuario1");
            Assert.True(r1.Ok, r1.Error);
            Assert.Equal(0, r1.Eslabon!.Indice);
            Assert.Equal(CadenaEfimera.HashGenesis, r1.Eslabon.Anterior);
            Assert.Equal("", r1.Eslabon.ConectadoA);

            // Usuario 2 se conecta al túnel de usuario 1 (con query de invitación incluida).
            var r2 = cadena.Registrar(Senal(u2, url2), url1 + "/?invitacion=abc", "usuario2");
            Assert.True(r2.Ok, r2.Error);
            Assert.Equal(1, r2.Eslabon!.Indice);
            Assert.Equal(r1.Eslabon.Hash, r2.Eslabon.Anterior);
            Assert.Equal(url1, r2.Eslabon.ConectadoA);

            // Usuario 3 se conecta al túnel de usuario 2.
            var r3 = cadena.Registrar(Senal(u3, url3), url2, "usuario3");
            Assert.True(r3.Ok, r3.Error);
            Assert.Equal(2, r3.Eslabon!.Indice);
            Assert.Equal(r2.Eslabon.Hash, r3.Eslabon.Anterior);
            Assert.Equal(url2, r3.Eslabon.ConectadoA);

            Assert.Equal(3, cadena.Total);
            Assert.True(cadena.Verificar(out string motivo), motivo);
            Assert.Equal(r3.Eslabon.Hash, cadena.Cabeza!.Hash);
            Assert.Equal(url3, cadena.Cabeza!.Url);
        }

        [Fact]
        public void Cadena_rechaza_genesis_con_padre_eslabon_sin_padre_y_padre_erroneo()
        {
            using var u1 = IdentidadNodo.Generar();
            using var u2 = IdentidadNodo.Generar();
            string url1 = "https://u1.example.com";
            string url2 = "https://u2.example.com";
            var cadena = new CadenaEfimera();

            var conPadre = cadena.Registrar(Senal(u1, url1), url1, "usuario1");
            Assert.False(conPadre.Ok);
            Assert.Equal("padre_desconocido", conPadre.Codigo);

            Assert.True(cadena.Registrar(Senal(u1, url1), "", "usuario1").Ok);

            var sinPadre = cadena.Registrar(Senal(u2, url2), "", "usuario2");
            Assert.False(sinPadre.Ok);
            Assert.Equal("padre_requerido", sinPadre.Codigo);

            var padreDesconocido = cadena.Registrar(Senal(u2, url2), "https://fantasma.example.com", "usuario2");
            Assert.False(padreDesconocido.Ok);
            Assert.Equal("padre_desconocido", padreDesconocido.Codigo);

            Assert.True(cadena.Registrar(Senal(u2, url2), url1, "usuario2").Ok);

            // Usuario 3 intenta colgarse de usuario 1, que ya no es la cabeza.
            using var u3 = IdentidadNodo.Generar();
            var noCabeza = cadena.Registrar(Senal(u3, "https://u3.example.com"), url1, "usuario3");
            Assert.False(noCabeza.Ok);
            Assert.Equal("padre_no_es_cabeza", noCabeza.Codigo);
            Assert.Equal(2, cadena.Total);
        }

        [Fact]
        public void Cadena_rechaza_replay_senal_falsa_y_senal_invalida()
        {
            using var u1 = IdentidadNodo.Generar();
            using var u2 = IdentidadNodo.Generar();
            string url1 = "https://u1.example.com";
            var cadena = new CadenaEfimera();
            var s1 = Senal(u1, url1);
            Assert.True(cadena.Registrar(s1, "", "usuario1").Ok);

            var replay = cadena.Registrar(s1, "", "usuario1");
            Assert.False(replay.Ok);
            Assert.Equal("tunel_repetido", replay.Codigo);

            var falsa = new SenalTunelPublicada
            {
                Servicio = s1.Servicio,
                Protocolo = s1.Protocolo,
                Tipo = s1.Tipo,
                NodoId = s1.NodoId,
                TunelId = s1.TunelId,
                Url = "https://otro.example.com",
                Ws = "wss://otro.example.com",
                Emitida = s1.Emitida,
                ClavePublica = s1.ClavePublica,
                Firma = s1.Firma
            };
            var r = cadena.Registrar(falsa, url1, "usuario2");
            Assert.False(r.Ok);
            Assert.Equal("senal_invalida", r.Codigo);

            var nula = cadena.Registrar(null, url1, "usuario2");
            Assert.False(nula.Ok);
            Assert.Equal("senal_invalida", nula.Codigo);

            var senalU2 = Senal(u2, "https://u2.example.com");
            Assert.True(cadena.Registrar(senalU2, url1, "usuario2").Ok);
            Assert.True(cadena.Verificar(out _));
            Assert.True(cadena.Reiniciar());
            Assert.Equal(0, cadena.Total);
            Assert.True(cadena.Verificar(out _));
        }

        private static int PuertoLibre()
        {
            var sonda = new TcpListener(IPAddress.Loopback, 0);
            sonda.Start();
            int puerto = ((IPEndPoint)sonda.LocalEndpoint).Port;
            sonda.Stop();
            return puerto;
        }

        [Fact]
        public async Task Servicio_conecta_al_tunel_padre_y_lanza_su_senal_en_la_cadena()
        {
            // Al hacer Dispose, el servicio purga el historial de sesión; se aísla del perfil real.
            using var entorno = new EntornoAisladoSesion();
            int puertoStub = PuertoLibre();
            string urlPadre = $"http://127.0.0.1:{puertoStub}";
            using var idPadre = IdentidadNodo.Generar();
            using var idHijo = IdentidadNodo.Generar();
            var cadena = new CadenaEfimera();
            var senalPadre = Senal(idPadre, urlPadre);
            var genesis = cadena.Registrar(senalPadre, "", "usuario1");
            Assert.True(genesis.Ok, genesis.Error);

            var listener = new HttpListener();
            listener.Prefixes.Add(urlPadre + "/");
            listener.Start();
            using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(20));
            Task bucle = Task.Run(async () =>
            {
                while (!cts.IsCancellationRequested)
                {
                    HttpListenerContext ctx;
                    try { ctx = await listener.GetContextAsync(); }
                    catch { break; }
                    try
                    {
                        string ruta = ctx.Request.Url?.AbsolutePath ?? "/";
                        byte[] cuerpo;
                        int estado = 200;
                        if (ctx.Request.HttpMethod == "GET" && ruta == "/api/p2p-status")
                        {
                            cuerpo = JsonSerializer.SerializeToUtf8Bytes(new
                            {
                                online = true,
                                tunnel_url = urlPadre,
                                senal = senalPadre.AObjetoPublico()
                            });
                        }
                        else if (ctx.Request.HttpMethod == "POST" && ruta == "/api/cadena/eslabon")
                        {
                            using var lector = new StreamReader(ctx.Request.InputStream, Encoding.UTF8);
                            string texto = await lector.ReadToEndAsync();
                            using var doc = JsonDocument.Parse(texto);
                            JsonElement root = doc.RootElement;
                            SenalTunelPublicada? senal = null;
                            if (root.TryGetProperty("senal", out JsonElement sEl))
                                SenalTunelPublicada.TryParse(sEl, out senal);
                            string conectadoA = root.TryGetProperty("conectado_a", out JsonElement ca) ? ca.GetString() ?? "" : "";
                            string alias = root.TryGetProperty("alias", out JsonElement al) ? al.GetString() ?? "" : "";
                            var res = cadena.Registrar(senal, conectadoA, alias);
                            estado = res.Ok ? 201 : 409;
                            cuerpo = JsonSerializer.SerializeToUtf8Bytes(new { ok = res.Ok, eslabon = res.Eslabon, error = res.Error });
                        }
                        else
                        {
                            estado = 404;
                            cuerpo = Encoding.UTF8.GetBytes("{\"error\":\"no\"}");
                        }
                        ctx.Response.StatusCode = estado;
                        ctx.Response.ContentType = "application/json";
                        ctx.Response.ContentLength64 = cuerpo.Length;
                        await ctx.Response.OutputStream.WriteAsync(cuerpo, 0, cuerpo.Length);
                        ctx.Response.OutputStream.Close();
                    }
                    catch
                    {
                        try { ctx.Response.Abort(); } catch { }
                    }
                }
            });

            try
            {
                int puertoPropio = PuertoLibre();
                using var servicio = new RedP2PServicio("usuario2", puertoPropio, iniciarTunelPropio: false,
                    servidorCadena: urlPadre, identidad: idHijo);
                servicio.EstablecerUrlControlPropia("https://hijo.example.com");
                Assert.True(servicio.Tunel.SoloCloudflare);
                Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare,
                    Assert.Single(servicio.Tunel.RotadorPruebas.Proveedores).Clave);

                bool unido = await servicio.ConectarAlTunelPadreAsync(urlPadre);
                Assert.True(unido, servicio.UltimoErrorCadena);
                Assert.Equal(urlPadre, servicio.UrlPadre);
                Assert.NotNull(servicio.SenalPadre);
                Assert.Equal(idPadre.NodoId, servicio.SenalPadre!.NodoId);

                EslabonCadenaEfimera? eslabon = await servicio.LanzarSenalAsync();
                Assert.NotNull(eslabon);
                Assert.Equal(1, eslabon!.Indice);
                Assert.Equal(genesis.Eslabon!.Hash, eslabon.Anterior);
                Assert.Equal(urlPadre, eslabon.ConectadoA);
                Assert.Equal("https://hijo.example.com", eslabon.Url);
                Assert.Equal(idHijo.NodoId, eslabon.NodoId);
                Assert.Equal(1, servicio.IndiceEnCadena);
                Assert.Same(eslabon, servicio.EslabonPropio);
                Assert.True(servicio.SenalPropia!.EsValida(out _));
                Assert.NotNull(servicio.Nodo.SenalPublicada);

                // Segunda llamada para la misma URL: devuelve el mismo eslabón sin duplicar.
                var repetido = await servicio.LanzarSenalAsync();
                Assert.Equal(eslabon.Hash, repetido?.Hash);
                Assert.Equal(2, cadena.Total);
                Assert.True(cadena.Verificar(out string motivo), motivo);
            }
            finally
            {
                cts.Cancel();
                try { listener.Stop(); listener.Close(); } catch { }
                try { await bucle.WaitAsync(TimeSpan.FromSeconds(5)); } catch { }
            }
        }

        [Fact]
        public void WebNodo_sin_tunel_no_publica_senal_y_expone_tunel_id_valido()
        {
            string repo = Path.Combine(Path.GetTempPath(), "wvp_webnodo_repo_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(repo);
            try
            {
                var nodo = new P2PWebNode("tester", repo);
                Assert.True(SesionSegura.EsTokenSesionValido(nodo.TunelId));
                Assert.Null(nodo.ObtenerSenalActual());
                Assert.Null(nodo.UrlTunelPublica);
                Assert.False(nodo.IsTunnelActive);
                Assert.True(nodo.TunelPruebas.SoloCloudflare);
                Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare,
                    Assert.Single(nodo.TunelPruebas.RotadorPruebas.Proveedores).Clave);
            }
            finally
            {
                try { Directory.Delete(repo, true); } catch { }
            }
        }
    }
}
