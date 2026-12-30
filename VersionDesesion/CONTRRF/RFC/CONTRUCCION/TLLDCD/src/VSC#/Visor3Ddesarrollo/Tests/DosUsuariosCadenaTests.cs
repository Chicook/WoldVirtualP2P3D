using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Dos usuarios de verdad: cuenta local y visor con su nodo P2P.
    ///
    /// Comprueba el criterio de aceptación CA2 del plan DevDAO: el segundo
    /// usuario entra con un único enlace y a partir de ahí los dos nodos se ven
    /// sin pegar más URLs. Se usan dos <see cref="P2PNodo"/> reales escuchando en
    /// loopback, de modo que el intercambio de señales pasa por HTTP de verdad y
    /// no por una simulación.
    ///
    /// No se abre la ventana WPF ni el motor Godot: aquí se prueba la capa de
    /// red (cuentas, señal firmada, difusión y registro), que es lo que decide si
    /// dos usuarios pueden verse.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class DosUsuariosCadenaTests : IDisposable
    {
        private const string TokenSesion = "0123456789abcdef0123456789abcdef";
        private readonly string _dir;

        public DosUsuariosCadenaTests()
        {
            _dir = Path.Combine(Path.GetTempPath(), "wvp3d_dos_usuarios_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(_dir);
        }

        public void Dispose()
        {
            try { if (Directory.Exists(_dir)) Directory.Delete(_dir, true); } catch { /* limpieza best-effort */ }
        }

        private static int PuertoLibre()
        {
            var escucha = new TcpListener(IPAddress.Loopback, 0);
            escucha.Start();
            int puerto = ((IPEndPoint)escucha.LocalEndpoint).Port;
            escucha.Stop();
            return puerto;
        }

        /// <summary>
        /// Señal propia de un usuario. <paramref name="registro"/> aporta la lista
        /// de pares ya conocidos: así el tercero hereda la malla por la señal.
        /// </summary>
        private static SenalInvitacion SenalDe(string nodoId, string url, RegistroNodos? registro = null) => new()
        {
            NodoId = nodoId,
            MundoId = IdNodo.DesdeTexto(url),
            UrlMundo = $"{url}/?invitacion={TokenSesion}",
            UrlPortal = url,
            AnfitrionRaiz = url,
            Invitacion = TokenSesion,
            Peers = registro is null ? new List<string>() : new List<string>(registro.UrlsVivas(DateTimeOffset.UtcNow)),
            Ttl = SenalInvitacion.TtlPorDefectoSegundos
        };

        [Fact]
        public void Dos_cuentas_locales_pueden_iniciar_sesion()
        {
            string rutaAna = Path.Combine(_dir, "ana", "credentials.json");
            string rutaBeto = Path.Combine(_dir, "beto", "credentials.json");

            CredencialesLocales.Crear(rutaAna, "nombre", "ana", "Clave-Ana-123");
            CredencialesLocales.Crear(rutaBeto, "nombre", "beto", "Clave-Beto-456");

            Assert.True(CredencialesLocales.Validar(rutaAna, "nombre", "ana", "Clave-Ana-123", out _));
            Assert.True(CredencialesLocales.Validar(rutaBeto, "nombre", "beto", "Clave-Beto-456", out _));

            // Cada cuenta tiene su UUID: no se confunden entre sí.
            Assert.NotEqual(
                CredencialesLocales.ObtenerUuid(rutaAna, "nombre", "ana"),
                CredencialesLocales.ObtenerUuid(rutaBeto, "nombre", "beto"));

            // Contraseña de otro, usuario de otro y usuario inexistente: fuera.
            Assert.False(CredencialesLocales.Validar(rutaAna, "nombre", "ana", "Clave-Beto-456", out _));
            Assert.False(CredencialesLocales.Validar(rutaAna, "nombre", "beto", "Clave-Ana-123", out _));
            Assert.False(CredencialesLocales.Validar(rutaAna, "nombre", "carla", "Clave-Ana-123", out _));
        }

        [Fact]
        public async Task Los_dos_usuarios_se_ven_a_traves_de_la_cadena()
        {
            int puertoA = PuertoLibre();
            int puertoB = PuertoLibre();
            string urlA = $"http://127.0.0.1:{puertoA}";
            string urlB = $"http://127.0.0.1:{puertoB}";

            using var nodoA = new P2PNodo(puertoA, "ana") { TokenSesion = TokenSesion };
            using var nodoB = new P2PNodo(puertoB, "beto") { TokenSesion = TokenSesion };
            await nodoA.IniciarAsync();
            await nodoB.IniciarAsync();

            using var motorA = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            using var motorB = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            motorA.UsarSenalPropia(() => SenalDe(motorA.NodoId, urlA, motorA.Registro));
            motorB.UsarSenalPropia(() => SenalDe(motorB.NodoId, urlB, motorB.Registro));

            // Lo mismo que hace RedP2PServicio: la señal que llega se ingiere y la
            // propia queda publicada en el nodo para que otro la lea (GET /senal).
            nodoA.SenalRecibida += cuerpo => motorA.Ingerir(cuerpo);
            nodoB.SenalRecibida += cuerpo => motorB.Ingerir(cuerpo);
            nodoA.SenalPropia = motorA.SenalPropia()?.ToJson();
            nodoB.SenalPropia = motorB.SenalPropia()?.ToJson();

            // Usuario 1 comparte su enlace; usuario 2 lo abre e ingiere la señal.
            Assert.True(motorB.Ingerir(motorA.SenalPropia()));

            // Usuario 2 re-emite su señal al nodo de 1 por HTTP real (POST /senal).
            Assert.True(await motorB.EnviarSenalAsync(urlA), motorB.UltimoFallo);

            var ahora = DateTimeOffset.UtcNow;
            Assert.Contains(motorA.NodoId, motorB.Registro.Vivos(ahora).Select(s => s.NodoId));
            Assert.Contains(motorB.NodoId, motorA.Registro.Vivos(ahora).Select(s => s.NodoId));

            // Cada usuario conoce la URL del otro: con eso ya puede entrar a su mundo.
            Assert.Contains(urlB, motorA.Registro.UrlsVivas(ahora));
            Assert.Contains(urlA, motorB.Registro.UrlsVivas(ahora));
        }

        [Fact]
        public async Task Un_tercer_usuario_hereda_los_pares_de_la_cadena()
        {
            int puertoA = PuertoLibre();
            int puertoB = PuertoLibre();
            string urlA = $"http://127.0.0.1:{puertoA}";
            string urlB = $"http://127.0.0.1:{puertoB}";

            using var nodoA = new P2PNodo(puertoA, "ana") { TokenSesion = TokenSesion };
            using var nodoB = new P2PNodo(puertoB, "beto") { TokenSesion = TokenSesion };
            await nodoA.IniciarAsync();
            await nodoB.IniciarAsync();

            using var motorA = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            using var motorB = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            using var motorC = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            motorA.UsarSenalPropia(() => SenalDe(motorA.NodoId, urlA, motorA.Registro));
            motorB.UsarSenalPropia(() => SenalDe(motorB.NodoId, urlB, motorB.Registro));
            motorC.UsarSenalPropia(() => SenalDe(motorC.NodoId, "http://127.0.0.1:1", motorC.Registro));

            nodoA.SenalRecibida += cuerpo => motorA.Ingerir(cuerpo);
            nodoB.SenalRecibida += cuerpo => motorB.Ingerir(cuerpo);
            nodoA.SenalPropia = motorA.SenalPropia()?.ToJson();   // GET /senal del nodo de A

            Assert.True(motorB.Ingerir(motorA.SenalPropia()));
            Assert.True(await motorB.EnviarSenalAsync(urlA));
            nodoB.SenalPropia = motorB.SenalPropia()?.ToJson();   // ya incluye a A en peers[]

            // El tercero solo conoce a B, pero la señal de B ya lleva a A en peers[].
            var senalDeB = motorB.SenalPropia();
            Assert.NotNull(senalDeB);
            Assert.Contains(urlA, senalDeB!.Peers);
            Assert.True(motorC.Ingerir(senalDeB));

            // Con la URL de A en la mano, C pide su señal y la incorpora (F0.6).
            Assert.True(await motorC.DescubrirAsync() >= 1, motorC.UltimoFallo);
            Assert.Contains(motorA.NodoId, motorC.Registro.Vivos(DateTimeOffset.UtcNow).Select(s => s.NodoId));
            Assert.Contains(urlA, motorC.Registro.UrlsVivas(DateTimeOffset.UtcNow));
        }

        [Fact]
        public async Task Un_nodo_falso_sin_la_firma_de_la_sesion_no_entra_en_la_cadena()
        {
            int puertoA = PuertoLibre();
            string urlA = $"http://127.0.0.1:{puertoA}";

            using var nodoA = new P2PNodo(puertoA, "ana") { TokenSesion = TokenSesion };
            await nodoA.IniciarAsync();

            using var motorA = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            nodoA.SenalRecibida += cuerpo => motorA.Ingerir(cuerpo);

            var falsa = SenalDe("99999999999999999999999999999999", "http://127.0.0.1:1234");
            falsa.Firmar("ffffffffffffffffffffffffffffffff");

            using var atacante = new MotorCadenaInvitacion(IdNodo.Crear(), "ffffffffffffffffffffffffffffffff");
            // Endurecimiento respecto al diseño original: el nodo exige la credencial
            // de la sesión en TODAS las rutas, así que el atacante ni siquiera logra
            // transportar su señal falsa (403). Si alguna vez la transportara, la
            // verificación de firma del motor la rechazaría igualmente.
            Assert.False(await atacante.EnviarSenalAsync(urlA, falsa.ToJson()));

            // El registro sigue vacío: el nodo falso no entra en la cadena.
            Assert.Empty(motorA.Registro.Vivos(DateTimeOffset.UtcNow));
        }

        [Fact]
        public async Task WebNodo_comparte_senal_y_dao_entre_anfitrion_e_invitado_sin_exponer_token()
        {
            string? previo = Environment.GetEnvironmentVariable("WVP_INSTANCE_ID");
            Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", "45");
            try
            {
                using var webNodo = new WebNodoService { TokenInvitacion = TokenSesion };
                var miembros = new ConcurrentDictionary<string, Dictionary<string, object?>>(StringComparer.OrdinalIgnoreCase);

                webNodo.ProcesadorDao = (metodo, ruta, body) =>
                {
                    bool esRemoto = body.ValueKind == JsonValueKind.Object
                        && body.TryGetProperty("remoto", out var jr)
                        && jr.ValueKind == JsonValueKind.True;

                    if (metodo == "POST" && ruta == "/api/session/connect")
                    {
                        string nick = body.TryGetProperty("nick", out var jn) ? jn.GetString() ?? "Vecino" : "Vecino";
                        string id = miembros.TryGetValue(nick, out var prev) ? prev["id"]?.ToString() ?? "id1" : Guid.NewGuid().ToString("N")[..8];
                        miembros[nick] = new Dictionary<string, object?>
                        {
                            ["id"] = id,
                            ["nick"] = nick,
                            ["avatar"] = "",
                            ["esPropio"] = !esRemoto,
                            ["lastSeen"] = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                        };
                        return new { token = "tok-" + id, nick, url = webNodo.PublicTunnelUrl ?? "" };
                    }
                    if (metodo == "POST" && ruta == "/api/dao/register")
                    {
                        string nick = body.TryGetProperty("nick", out var jn) ? jn.GetString() ?? "Vecino" : "Vecino";
                        string avatarRaw = body.TryGetProperty("avatar", out var ja) ? ja.GetString() ?? "" : "";
                        string avatar = avatarRaw.Contains('/') ? Path.GetFileNameWithoutExtension(avatarRaw).Replace("Ch3D", "", StringComparison.OrdinalIgnoreCase).ToUpperInvariant() : avatarRaw.ToUpperInvariant();
                        string id = miembros.TryGetValue(nick, out var prev) ? prev["id"]?.ToString() ?? "id1" : Guid.NewGuid().ToString("N")[..8];
                        var m = new Dictionary<string, object?>
                        {
                            ["id"] = id,
                            ["nick"] = nick,
                            ["avatar"] = avatar,
                            ["esPropio"] = !esRemoto,
                            ["lastSeen"] = DateTimeOffset.UtcNow.ToUnixTimeSeconds()
                        };
                        miembros[nick] = m;
                        return new { miembro = m };
                    }
                    if (metodo == "GET" && ruta == "/api/dao/members")
                    {
                        return miembros.Values
                            .Where(m => esRemoto || !(m.TryGetValue("esPropio", out var ep) && ep is true))
                            .Select(m => new Dictionary<string, object?>(m) { ["esPropio"] = esRemoto ? false : m["esPropio"] })
                            .ToArray();
                    }
                    return null;
                };

                webNodo.Start();
                Assert.True(webNodo.IsRunning, webNodo.StartError);
                string urlLocal = $"http://127.0.0.1:{webNodo.ActivePort}";
                webNodo.PublicTunnelUrl = urlLocal;

                using var ecdsa = ECDsa.Create(ECCurve.NamedCurves.nistP256);
                var senal = SenalDe(IdNodo.Crear(), urlLocal);
                senal.Invitacion = null;
                senal.FirmarConClaveNodo(ecdsa);
                webNodo.ProveedorSenalJson = () => senal.ToJson();

                using var http = HttpClientFactory.Crear(TimeSpan.FromSeconds(5));
                string jsonSenal = await http.GetStringAsync($"{urlLocal}/api/senal");
                var senalLeida = SenalInvitacion.Leer(jsonSenal);
                Assert.NotNull(senalLeida);
                Assert.True(senalLeida!.FirmaNodoValida());
                Assert.True(string.IsNullOrEmpty(senalLeida.Invitacion));

                string jsonStatus = await http.GetStringAsync($"{urlLocal}/api/p2p-status");
                using var docStatus = JsonDocument.Parse(jsonStatus);
                Assert.True(docStatus.RootElement.GetProperty("online").GetBoolean());
                Assert.True(docStatus.RootElement.GetProperty("senal").TryGetProperty("firmaNodo", out var fn) && !string.IsNullOrEmpty(fn.GetString()));

                // Sin invitación válida -> 403
                var unauth = await http.GetAsync($"{urlLocal}/api/dao/members");
                Assert.Equal(HttpStatusCode.Forbidden, unauth.StatusCode);

                // Registrar anfitrión localmente (sin marca remoto)
                webNodo.ProcesadorDao("POST", "/api/dao/register",
                    JsonSerializer.SerializeToElement(new { nick = "Anfitrion", avatar = "res://avatares/AVMJ1Ch3D.tscn" }));

                // Invitado conecta y se registra vía HTTP real con ?invitacion=
                var regResp = await http.PostAsync(
                    $"{urlLocal}/api/dao/register?invitacion={TokenSesion}",
                    new StringContent(JsonSerializer.Serialize(new { nick = "Invitado", avatar = "AVHM1" }), Encoding.UTF8, "application/json"));
                Assert.Equal(HttpStatusCode.OK, regResp.StatusCode);

                string listaInvitado = await http.GetStringAsync($"{urlLocal}/api/dao/members?invitacion={TokenSesion}");
                using var docMiembros = JsonDocument.Parse(listaInvitado);
                var lista = docMiembros.RootElement.EnumerateArray().ToList();
                Assert.Equal(2, lista.Count);
                Assert.Contains(lista, el => el.GetProperty("nick").GetString() == "Anfitrion" && el.GetProperty("avatar").GetString() == "AVMJ1");
                Assert.Contains(lista, el => el.GetProperty("nick").GetString() == "Invitado");
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", previo);
            }
        }

        [Fact]
        public void Cadena_poda_nodo_caido_por_ttl_y_elige_siguiente_anfitrion_determinista()
        {
            var baseUtc = new DateTimeOffset(2026, 12, 13, 19, 0, 0, TimeSpan.Zero);
            var u1 = new SenalInvitacion
            {
                NodoId = IdNodo.DesdeTexto("u1"),
                UrlPortal = "https://u1.invalid",
                UrlMundo = "wss://u1.invalid",
                Ts = baseUtc.ToString("O", CultureInfo.InvariantCulture),
                Ttl = 15
            };
            var u2 = new SenalInvitacion
            {
                NodoId = IdNodo.DesdeTexto("u2"),
                UrlPortal = "https://u2.invalid",
                UrlMundo = "wss://u2.invalid",
                Ts = baseUtc.AddSeconds(5).ToString("O", CultureInfo.InvariantCulture),
                Ttl = 90
            };
            var u3 = new SenalInvitacion
            {
                NodoId = IdNodo.DesdeTexto("u3"),
                UrlPortal = "https://u3.invalid",
                UrlMundo = "wss://u3.invalid",
                Ts = baseUtc.AddSeconds(10).ToString("O", CultureInfo.InvariantCulture),
                Ttl = 90
            };

            var reg = new RegistroNodos();
            Assert.True(reg.Registrar(u1, baseUtc));
            Assert.True(reg.Registrar(u2, baseUtc.AddSeconds(5)));
            Assert.True(reg.Registrar(u3, baseUtc.AddSeconds(10)));

            // U1 caduca a los 20s; U2 y U3 siguen vivos y eligen de forma determinista a U2.
            var despues = baseUtc.AddSeconds(20);
            int podados = reg.Podar(despues);
            Assert.Equal(1, podados);
            var siguiente = reg.ElegirSiguienteAnfitrion(despues);
            Assert.NotNull(siguiente);
            Assert.Equal(u2.NodoId, siguiente!.NodoId);
        }

        [Fact]
        public void ConfigRed_desplaza_puertos_por_WVP_INSTANCE_ID_sin_alterar_constantes()
        {
            string? previo = Environment.GetEnvironmentVariable("WVP_INSTANCE_ID");
            try
            {
                Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", null);
                Assert.Equal(ConfigRed.PuertoMotorWs, ConfigRed.PuertoMotorInstancia);
                Assert.Equal(ConfigRed.PuertoPortal, ConfigRed.PuertoPortalInstancia);
                Assert.Equal(8766, ConfigRed.PuertoDaoModularInstancia);

                Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", "1");
                int motor1 = ConfigRed.PuertoMotorInstancia;
                int portal1 = ConfigRed.PuertoPortalInstancia;
                int dao1 = ConfigRed.PuertoDaoModularInstancia;

                Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", "2");
                int motor2 = ConfigRed.PuertoMotorInstancia;
                int portal2 = ConfigRed.PuertoPortalInstancia;
                int dao2 = ConfigRed.PuertoDaoModularInstancia;

                Assert.Equal(ConfigRed.PuertoMotorWs + ConfigRed.PasoInstancia, motor1);
                Assert.Equal(ConfigRed.PuertoMotorWs + 2 * ConfigRed.PasoInstancia, motor2);
                Assert.NotEqual(motor1, motor2);
                Assert.NotEqual(portal1, portal2);
                Assert.NotEqual(dao1, dao2);
                Assert.True(ConfigRed.EsPuertoReescribibleAlMotor(portal2));
            }
            finally
            {
                Environment.SetEnvironmentVariable("WVP_INSTANCE_ID", previo);
            }
        }
    }
}
