using System;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.RedP2P.Tuneles;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// F3: portas de las autopruebas de TNLC# a xUnit + cobertura de 429/Retry-After,
    /// cuarentena inmediata y del supervisor con un proceso real sin red (cmd echo).
    /// Comparte colección con TunelTests y CadenaDestinoTests: mutan variables de entorno
    /// del proceso y usan UDP con ventanas de tiempo; en paralelo se pisan.
    /// </summary>
    [Collection("Tuneles")]
    public class RotacionTunelesTests
    {
        private static ProveedorTunel Sintetico(string clave, TimeSpan? vida = null, TimeSpan? renovar = null)
            => new(clave, clave, "cmd.exe",
                   "/c echo https://prueba.trycloudflare.com & ping -n 2 127.0.0.1 >NUL",
                   @"https://[\w\-]+\.trycloudflare\.com", 10_000, false,
                   VidaMaxima: vida, RenovarAntes: renovar);

        // Proveedor Cloudflare sintético: cmd.exe absoluto para que el gestor no intente
        // resolver/descargar cloudflared, y proceso vivo lo bastante para vigilar su salud.
        private static ProveedorTunel SinteticoCloudflare(string clave = "cf", int pings = 30)
            => new(clave, "Cloudflare Quick Tunnel",
                   System.IO.Path.Combine(Environment.SystemDirectory, "cmd.exe"),
                   $"/c echo https://prueba.trycloudflare.com & ping -n {pings} 127.0.0.1 >NUL",
                   @"https://[\w\-]+\.trycloudflare\.com", 10_000, true);

        private static RotadorTuneles RotadorSintetico(Func<DateTimeOffset> reloj)
            => new(new[] { Sintetico("a"), Sintetico("b"), Sintetico("c") }, reloj);

        // ── Catálogo vivo ────────────────────────────────────────────────────────────────

        [Fact]
        public void Catalogo_ssh_anuncia_srv_us_pinggy_localhost_run_serveo_en_orden()
        {
            string? previo = Environment.GetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia);
            Environment.SetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia, "ssh");
            try
            {
                var claves = CatalogoProveedoresTunel.ObtenerCandidatos().Select(p => p.Clave).ToList();
                var esperadas = new[] { "srv.us", "pinggy", "localhost.run", "serveo.net" };
                Assert.Equal(esperadas, claves.Take(4));
                if (claves.Count > 4) Assert.Equal("zrok", claves[4]);
            }
            finally
            {
                Environment.SetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia, previo);
            }
        }

        [Fact]
        public void Catalogo_pinggy_tiene_politica_de_renovacion_y_cuarentena_por_defecto()
        {
            string? previo = Environment.GetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia);
            Environment.SetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia, "ssh");
            try
            {
                var pinggy = CatalogoProveedoresTunel.ObtenerCandidatos().First(p => p.Clave == "pinggy");
                Assert.Equal(TimeSpan.FromMinutes(60), pinggy.VidaMaxima);
                Assert.Equal(TimeSpan.FromMinutes(5), pinggy.RenovarAntes);
                Assert.Equal(3, pinggy.UmbralFallos);
                Assert.Equal(TimeSpan.FromMinutes(10), pinggy.CuarentenaEfectiva);
            }
            finally
            {
                Environment.SetEnvironmentVariable(CatalogoProveedoresTunel.VariablePreferencia, previo);
            }
        }

        // ── Rotador: orden, cuarentena y renovación (reloj falso) ────────────────────────

        [Fact]
        public void Rotador_primer_proveedor_y_avance_tras_fallo_sin_cuarentena()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            Assert.Equal("a", rotador.Siguiente()?.Clave);
            Assert.False(rotador.RegistrarFallo("a", "test"));
            Assert.Equal("b", rotador.Siguiente("a")?.Clave);
            Assert.False(rotador.EnCuarentena("a"));
        }

        [Fact]
        public void Rotador_tercer_fallo_entra_en_cuarentena_y_expira_a_los_10_min()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            rotador.RegistrarFallo("a", "f1");
            rotador.RegistrarFallo("a", "f2");
            Assert.True(rotador.RegistrarFallo("a", "f3"));
            Assert.True(rotador.EnCuarentena("a"));
            Assert.Equal("b", rotador.Siguiente()?.Clave);
            Assert.Equal(EstadoProveedor.Cuarentena, rotador.Instantaneas()[0].Estado);

            ahora = ahora.AddMinutes(11);
            Assert.False(rotador.EnCuarentena("a"));
            Assert.Equal("a", rotador.Siguiente()?.Clave);
        }

        [Fact]
        public void Rotador_exito_limpia_fallos_y_cuarentena()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            rotador.RegistrarFallo("a", "f1");
            rotador.RegistrarFallo("a", "f2");
            rotador.PonerEnCuarentena("a", "limite-429");
            Assert.True(rotador.EnCuarentena("a"));

            rotador.RegistrarExito("a");
            Assert.False(rotador.EnCuarentena("a"));
            Assert.Equal(0, rotador.FallosSeguidos("a"));
        }

        [Fact]
        public void Rotador_todos_en_cuarentena_devuelve_null()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            foreach (string clave in new[] { "a", "b", "c" })
                rotador.PonerEnCuarentena(clave, "limite-429");

            Assert.Null(rotador.Siguiente());
        }

        [Fact]
        public void Rotador_429_cuarentena_inmediata_respeta_retry_after_mayor()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            rotador.PonerEnCuarentena("a", "limite-429", TimeSpan.FromMinutes(15));
            Assert.True(rotador.EnCuarentena("a"));

            ahora = ahora.AddMinutes(11);
            Assert.True(rotador.EnCuarentena("a"));   // 15 min > 10 min por defecto

            ahora = ahora.AddMinutes(5);
            Assert.False(rotador.EnCuarentena("a"));
        }

        [Fact]
        public void Rotador_429_cuarentena_inmediata_con_retry_after_menor_usa_el_defecto()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = RotadorSintetico(() => ahora);

            rotador.PonerEnCuarentena("a", "limite-429", TimeSpan.FromSeconds(30));
            ahora = ahora.AddMinutes(9);
            Assert.True(rotador.EnCuarentena("a"));
            ahora = ahora.AddMinutes(2);
            Assert.False(rotador.EnCuarentena("a"));
        }

        [Fact]
        public void Rotador_renovacion_por_tiempo_pinggy_55_min()
        {
            var ahora = new DateTimeOffset(2026, 12, 14, 12, 0, 0, TimeSpan.Zero);
            var rotador = new RotadorTuneles(new[]
            {
                Sintetico("pinggy", TimeSpan.FromMinutes(60), TimeSpan.FromMinutes(5)),
                Sintetico("srv.us")
            }, () => ahora);
            var inicio = ahora;

            ahora = inicio.AddMinutes(50);
            Assert.False(rotador.DebeRenovar("pinggy", inicio));
            ahora = inicio.AddMinutes(55);
            Assert.True(rotador.DebeRenovar("pinggy", inicio));
            Assert.False(rotador.DebeRenovar("srv.us", inicio));
        }

        [Theory]
        [InlineData(1, 4, 6)]
        [InlineData(2, 8, 12)]
        [InlineData(3, 16, 24)]
        [InlineData(10, 24, 36)]
        public void Rotador_backoff_exponencial_acotado_con_jitter(int intento, int minSeg, int maxSeg)
        {
            var rotador = RotadorSintetico(() => DateTimeOffset.UtcNow);
            double seg = rotador.EsperaAntesDeReintentar(intento).TotalSeconds;
            Assert.InRange(seg, minSeg, maxSeg);
        }

        [Fact]
        public void Jitter_de_10s_dentro_de_mas_menos_20_por_ciento()
        {
            for (int i = 0; i < 200; i++)
            {
                int v = CatalogoProveedoresTunel.ConJitter(10, 0.2);
                Assert.InRange(v, 8, 12);
            }
        }

        // ── VerificadorSalud: clasificación y Retry-After ────────────────────────────────

        private sealed class ManejadorFalso : HttpMessageHandler
        {
            private readonly Func<HttpRequestMessage, HttpResponseMessage> _responder;
            private readonly TimeSpan _retraso;
            public ManejadorFalso(HttpStatusCode codigo)
                : this(_ => new HttpResponseMessage(codigo)) { }
            public ManejadorFalso(HttpStatusCode codigo, TimeSpan retraso)
                : this(codigo) => _retraso = retraso;
            public ManejadorFalso(Func<HttpRequestMessage, HttpResponseMessage> responder)
                => _responder = responder;
            protected override async Task<HttpResponseMessage> SendAsync(
                HttpRequestMessage request, CancellationToken cancellationToken)
            {
                if (_retraso > TimeSpan.Zero)
                    await Task.Delay(_retraso, cancellationToken).ConfigureAwait(false);
                return _responder(request);
            }
        }

        private static async Task<ResultadoSalud> Comprobar(HttpMessageHandler handler, TimeSpan? timeout = null)
        {
            using var verificador = new VerificadorSalud(timeout ?? TimeSpan.FromSeconds(5), handler);
            return await verificador.ComprobarAsync("https://ejemplo.test", CancellationToken.None);
        }

        [Theory]
        [InlineData(HttpStatusCode.OK, true, "ok")]
        [InlineData(HttpStatusCode.Redirect, true, "ok")]
        [InlineData(HttpStatusCode.Unauthorized, true, "protegido")]
        [InlineData(HttpStatusCode.Forbidden, true, "protegido")]
        [InlineData(HttpStatusCode.NotFound, true, "sin-ruta")]
        [InlineData(HttpStatusCode.TooManyRequests, false, "limite-429")]
        [InlineData(HttpStatusCode.BadGateway, false, "servidor-502")]
        [InlineData(HttpStatusCode.ServiceUnavailable, false, "servidor-503")]
        public async Task Salud_clasifica_codigos(HttpStatusCode codigo, bool ok, string motivo)
        {
            var r = await Comprobar(new ManejadorFalso(codigo));
            Assert.Equal(ok, r.Ok);
            Assert.Equal(motivo, r.Motivo);
        }

        [Fact]
        public async Task Salud_429_captura_retry_after_en_segundos()
        {
            var r = await Comprobar(new ManejadorFalso(_ =>
            {
                var resp = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
                resp.Headers.TryAddWithoutValidation("Retry-After", "120");
                return resp;
            }));
            Assert.False(r.Ok);
            Assert.Equal(TimeSpan.FromSeconds(120), r.RetryAfter);
        }

        [Fact]
        public async Task Salud_503_captura_retry_after_como_fecha()
        {
            var r = await Comprobar(new ManejadorFalso(_ =>
            {
                var resp = new HttpResponseMessage(HttpStatusCode.ServiceUnavailable);
                resp.Headers.TryAddWithoutValidation("Retry-After",
                    DateTimeOffset.UtcNow.AddSeconds(90).ToString("R"));
                return resp;
            }));
            Assert.False(r.Ok);
            Assert.NotNull(r.RetryAfter);
            Assert.InRange(r.RetryAfter!.Value.TotalSeconds, 80, 90);
        }

        [Fact]
        public async Task Salud_405_en_head_reintenta_con_get()
        {
            var r = await Comprobar(new ManejadorFalso(req =>
                new HttpResponseMessage(req.Method == HttpMethod.Head
                    ? HttpStatusCode.MethodNotAllowed
                    : HttpStatusCode.OK)));
            Assert.True(r.Ok);
            Assert.Equal("ok", r.Motivo);
        }

        [Fact]
        public async Task Salud_timeout_se_clasifica_como_fallo()
        {
            var lento = new ManejadorFalso(HttpStatusCode.OK, TimeSpan.FromSeconds(3));
            var r = await Comprobar(lento, TimeSpan.FromMilliseconds(200));
            Assert.False(r.Ok);
            Assert.Equal("timeout", r.Motivo);
        }

        [Fact]
        public async Task Salud_dns_no_propagado_se_distingue_de_fallo()
        {
            var dns = new ManejadorFalso(_ => throw new HttpRequestException(
                "sin dns", new System.Net.Sockets.SocketException(
                    (int)System.Net.Sockets.SocketError.HostNotFound)));
            var r = await Comprobar(dns);
            Assert.False(r.Ok);
            Assert.Equal("dns-pendiente", r.Motivo);
        }

        // ── SupervisorRotacion con proceso real sin red (cmd echo) ──────────────────────

        [Fact]
        public async Task Supervisor_publica_url_solo_tras_health_check_y_detecta_proceso_terminado()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-rot-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                var rotador = new RotadorTuneles(new[] { Sintetico("a") });
                using var salud = new VerificadorSalud(TimeSpan.FromSeconds(5),
                    new ManejadorFalso(HttpStatusCode.OK));
                using var supervisor = new SupervisorRotacion(
                    rotador, new GestorProcesosTunel("test-rotacion"), salud,
                    slot: "test-rotacion", intervaloSalud: TimeSpan.FromMilliseconds(50));

                string? publicada = null;
                string? caida = null;
                using var fin = new CancellationTokenSource(TimeSpan.FromSeconds(20));
                supervisor.UrlPublicada += (_, url, _) => publicada = url;
                supervisor.TunelCaido += (_, causa) =>
                {
                    caida = causa;
                    fin.Cancel();
                };

                await supervisor.EjecutarAsync(12345, fin.Token);

                Assert.Equal("https://prueba.trycloudflare.com", publicada);
                Assert.Equal("proceso-terminado", caida);
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Supervisor_429_inicial_no_anuncia_url_y_pone_en_cuarentena_inmediata()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-rot-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                var rotador = new RotadorTuneles(new[] { Sintetico("a") });
                using var salud = new VerificadorSalud(TimeSpan.FromSeconds(5),
                    new ManejadorFalso(_ =>
                    {
                        var resp = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
                        resp.Headers.TryAddWithoutValidation("Retry-After", "60");
                        return resp;
                    }));
                using var supervisor = new SupervisorRotacion(
                    rotador, new GestorProcesosTunel("test-rotacion-429"), salud,
                    slot: "test-rotacion-429", intervaloSalud: TimeSpan.FromMilliseconds(50));

                string? publicada = null;
                EventoRotacion? rotacion = null;
                using var fin = new CancellationTokenSource(TimeSpan.FromSeconds(20));
                supervisor.UrlPublicada += (_, url, _) => publicada = url;
                supervisor.RotacionOcurrida += ev =>
                {
                    rotacion = ev;
                    fin.Cancel();
                };

                await supervisor.EjecutarAsync(12345, fin.Token);

                Assert.Null(publicada);
                Assert.NotNull(rotacion);
                Assert.Contains("cuarentena", rotacion!.Causa);
                Assert.True(rotador.EnCuarentena("a"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Supervisor_cloudflare_dns_pendiente_tras_publicar_no_relanza_el_tunel()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-rot-dns-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                int llamadas = 0;
                int dnsPendientes = 0;
                var rotador = new RotadorTuneles(new[] { SinteticoCloudflare() });
                using var salud = new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(_ =>
                {
                    if (Interlocked.Increment(ref llamadas) == 1)
                        return new HttpResponseMessage(HttpStatusCode.OK);
                    Interlocked.Increment(ref dnsPendientes);
                    throw new HttpRequestException("sin dns", new System.Net.Sockets.SocketException(
                        (int)System.Net.Sockets.SocketError.HostNotFound));
                }));
                using var supervisor = new SupervisorRotacion(
                    rotador, new GestorProcesosTunel("test-rotacion-dns"), salud,
                    slot: "test-rotacion-dns", intervaloSalud: TimeSpan.FromMilliseconds(50));

                string? publicada = null;
                string? caida = null;
                int publicadas = 0;
                using var fin = new CancellationTokenSource(TimeSpan.FromSeconds(20));
                supervisor.UrlPublicada += (_, url, _) => { publicada = url; Interlocked.Increment(ref publicadas); };
                supervisor.TunelCaido += (_, causa) => { caida = causa; fin.Cancel(); };

                var tarea = supervisor.EjecutarAsync(12345, fin.Token);

                // Más comprobaciones seguidas en dns-pendiente que fallos tolerados (3):
                // antes el supervisor rotaba el proveedor y cambiaba la URL.
                var limite = DateTime.UtcNow.AddSeconds(20);
                while (Volatile.Read(ref dnsPendientes) < 8 && DateTime.UtcNow < limite)
                    await Task.Delay(50);
                fin.Cancel();
                await tarea;

                Assert.Equal("https://prueba.trycloudflare.com", publicada);
                Assert.Equal(1, Volatile.Read(ref publicadas));
                Assert.True(Volatile.Read(ref dnsPendientes) >= 8, "el supervisor sigue comprobando la URL");
                Assert.Null(caida);
                Assert.Equal(0, rotador.FallosSeguidos("cf"));
                Assert.False(rotador.EnCuarentena("cf"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Supervisor_cloudflare_dns_pendiente_inicial_reintenta_y_solo_rota_si_muere_el_proceso()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-rot-dns-ini-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                int comprobaciones = 0;
                var rotador = new RotadorTuneles(new[] { SinteticoCloudflare("cf", pings: 6) });
                using var salud = new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(_ =>
                {
                    Interlocked.Increment(ref comprobaciones);
                    throw new HttpRequestException("sin dns", new System.Net.Sockets.SocketException(
                        (int)System.Net.Sockets.SocketError.HostNotFound));
                }));
                using var supervisor = new SupervisorRotacion(
                    rotador, new GestorProcesosTunel("test-rotacion-dns-ini"), salud,
                    slot: "test-rotacion-dns-ini", intervaloSalud: TimeSpan.FromMilliseconds(50))
                {
                    IntervaloGraciaDns = TimeSpan.FromMilliseconds(200)
                };

                string? publicada = null;
                EventoRotacion? rotacion = null;
                var rotado = new TaskCompletionSource<EventoRotacion>(TaskCreationOptions.RunContinuationsAsynchronously);
                using var fin = new CancellationTokenSource(TimeSpan.FromSeconds(25));
                supervisor.UrlPublicada += (_, url, _) => publicada = url;
                supervisor.RotacionOcurrida += ev =>
                {
                    rotacion = ev;
                    rotado.TrySetResult(ev);
                };

                var tarea = supervisor.EjecutarAsync(12345, fin.Token);

                // Mientras el proceso vive, dns-pendiente no descarta el túnel ni suma fallos.
                var limite = DateTime.UtcNow.AddSeconds(4);
                while (Volatile.Read(ref comprobaciones) < 4 && DateTime.UtcNow < limite)
                    await Task.Delay(50);
                Assert.True(Volatile.Read(ref comprobaciones) >= 4, "el health-check inicial sigue reintentando");
                Assert.Null(publicada);
                Assert.Null(rotacion);
                Assert.Equal(0, rotador.FallosSeguidos("cf"));
                Assert.False(rotador.EnCuarentena("cf"));

                // Al morir el proceso deja de esperar y rota.
                var ganadora = await Task.WhenAny(rotado.Task, Task.Delay(TimeSpan.FromSeconds(15)));
                fin.Cancel();
                await tarea;

                Assert.Same(rotado.Task, ganadora);
                Assert.Contains("health-inicial:dns-pendiente", rotacion!.Causa);
                Assert.Equal(1, rotador.FallosSeguidos("cf"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        // ── P2PTunnelManager con rotación (F3-2) ────────────────────────────────────────

        [Fact]
        public async Task Gestor_429_pone_en_cuarentena_inmediata_y_rota_al_siguiente()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-gestor-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                var rotador = new RotadorTuneles(new[] { Sintetico("a"), Sintetico("b") });
                using var gestor = new P2PTunnelManager(12345, "test-gestor-429", "/",
                    rotador,
                    () => new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(_ =>
                    {
                        var resp = new HttpResponseMessage(HttpStatusCode.TooManyRequests);
                        resp.Headers.TryAddWithoutValidation("Retry-After", "120");
                        return resp;
                    })))
                {
                    GraciaInicialSalud = TimeSpan.FromMilliseconds(50),
                    IntervaloSalud = TimeSpan.FromMilliseconds(50)
                };

                var publicadas = new System.Collections.Concurrent.ConcurrentQueue<string>();
                gestor.UrlObtenida += url => publicadas.Enqueue(url);
                await gestor.IniciarAsync();

                // Ambos proveedores deben entrar en cuarentena por 429 (nunca salud OK).
                var limite = DateTime.UtcNow.AddSeconds(20);
                while (!(rotador.EnCuarentena("a") && rotador.EnCuarentena("b")) &&
                       DateTime.UtcNow < limite)
                    await Task.Delay(50);

                gestor.Detener();

                Assert.True(rotador.EnCuarentena("a"), "el 429 pone al proveedor a en cuarentena");
                Assert.True(rotador.EnCuarentena("b"), "tras rotar, b también recibe 429 y queda en cuarentena");
                Assert.True(publicadas.Count >= 2, "se intentaron ambos proveedores");
                var inst = rotador.Instantaneas().First(i => i.Clave == "a");
                Assert.True(inst.CuarentenaHasta > DateTimeOffset.UtcNow.AddMinutes(8),
                    "la cuarentena respeta el mínimo de 10 min por encima del Retry-After de 120 s");
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Gestor_proceso_terminado_registra_fallo_y_rota()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-gestor-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                var rotador = new RotadorTuneles(new[] { Sintetico("a"), Sintetico("b") });
                using var gestor = new P2PTunnelManager(12345, "test-gestor-muerte", "/",
                    rotador,
                    () => new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(HttpStatusCode.OK)))
                {
                    GraciaInicialSalud = TimeSpan.FromMilliseconds(50),
                    IntervaloSalud = TimeSpan.FromMilliseconds(50)
                };

                var muerteB = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
                gestor.TunnelMuerto += nombre =>
                {
                    if (nombre == "b") muerteB.TrySetResult(nombre);
                };
                await gestor.IniciarAsync();

                var ganadora = await Task.WhenAny(muerteB.Task, Task.Delay(TimeSpan.FromSeconds(20)));
                gestor.Detener();

                Assert.Same(muerteB.Task, ganadora);
                // Al morir b, a ya acumuló su fallo por proceso-terminado (b aún no se registró).
                Assert.Equal(1, rotador.FallosSeguidos("a"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Gestor_cloudflare_dns_pendiente_no_relanza_el_tunel()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-gestor-dns-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                int comprobaciones = 0;
                var rotador = new RotadorTuneles(new[] { SinteticoCloudflare() });
                using var gestor = new P2PTunnelManager(12345, "test-gestor-dns", "/", rotador,
                    () => new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(_ =>
                    {
                        Interlocked.Increment(ref comprobaciones);
                        throw new HttpRequestException("sin dns", new System.Net.Sockets.SocketException(
                            (int)System.Net.Sockets.SocketError.HostNotFound));
                    })))
                {
                    GraciaInicialSalud = TimeSpan.FromMilliseconds(50),
                    IntervaloSalud = TimeSpan.FromMilliseconds(50)
                };

                int publicadas = 0;
                bool muerto = false;
                gestor.UrlObtenida += _ => Interlocked.Increment(ref publicadas);
                gestor.TunnelMuerto += _ => muerto = true;
                await gestor.IniciarAsync();

                // Más comprobaciones seguidas en dns-pendiente que HealthFallosMax (3):
                // el comportamiento anterior relanzaba el túnel y cambiaba la URL.
                var limite = DateTime.UtcNow.AddSeconds(20);
                while (Volatile.Read(ref comprobaciones) < 8 && DateTime.UtcNow < limite)
                    await Task.Delay(50);

                gestor.Detener();

                Assert.True(Volatile.Read(ref comprobaciones) >= 8, "el health-check sigue comprobando la URL");
                Assert.Equal(1, Volatile.Read(ref publicadas));
                Assert.False(muerto, "dns-pendiente en Cloudflare no declara muerto el túnel");
                Assert.Equal(0, rotador.FallosSeguidos("cf"));
                Assert.False(rotador.EnCuarentena("cf"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }

        [Fact]
        public async Task Gestor_cloudflare_fallos_http_reales_si_relanzan_el_tunel()
        {
            string? pidPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            string dirPids = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "wvp-gestor-502-" + Guid.NewGuid().ToString("N"));
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", dirPids);
            try
            {
                var rotador = new RotadorTuneles(new[] { SinteticoCloudflare() });
                using var gestor = new P2PTunnelManager(12345, "test-gestor-502", "/", rotador,
                    () => new VerificadorSalud(TimeSpan.FromSeconds(5), new ManejadorFalso(HttpStatusCode.BadGateway)))
                {
                    GraciaInicialSalud = TimeSpan.FromMilliseconds(50),
                    IntervaloSalud = TimeSpan.FromMilliseconds(50)
                };

                var muerte = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
                gestor.TunnelMuerto += nombre => muerte.TrySetResult(nombre);
                await gestor.IniciarAsync();

                var ganadora = await Task.WhenAny(muerte.Task, Task.Delay(TimeSpan.FromSeconds(20)));
                var limite = DateTime.UtcNow.AddSeconds(2);
                while (rotador.FallosSeguidos("cf") < 1 && DateTime.UtcNow < limite)
                    await Task.Delay(50);
                gestor.Detener();

                Assert.Same(muerte.Task, ganadora);
                Assert.Equal("Cloudflare Quick Tunnel", muerte.Task.Result);
                Assert.Equal(1, rotador.FallosSeguidos("cf"));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", pidPrevio);
                try { System.IO.Directory.Delete(dirPids, true); } catch { /* limpieza best-effort */ }
            }
        }
    }
}