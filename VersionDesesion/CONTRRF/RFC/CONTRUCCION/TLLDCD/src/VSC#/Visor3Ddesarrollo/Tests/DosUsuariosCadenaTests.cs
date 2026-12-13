using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad;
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

            using var nodoA = new P2PNodo(puertoA, "ana");
            using var nodoB = new P2PNodo(puertoB, "beto");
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

            using var nodoA = new P2PNodo(puertoA, "ana");
            using var nodoB = new P2PNodo(puertoB, "beto");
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

            using var nodoA = new P2PNodo(puertoA, "ana");
            await nodoA.IniciarAsync();

            using var motorA = new MotorCadenaInvitacion(IdNodo.Crear(), TokenSesion);
            nodoA.SenalRecibida += cuerpo => motorA.Ingerir(cuerpo);

            var falsa = SenalDe("99999999999999999999999999999999", "http://127.0.0.1:1234");
            falsa.Firmar("ffffffffffffffffffffffffffffffff");

            using var atacante = new MotorCadenaInvitacion(IdNodo.Crear(), "ffffffffffffffffffffffffffffffff");
            Assert.True(await atacante.EnviarSenalAsync(urlA, falsa.ToJson()));

            // El nodo recibió el POST, pero el registro lo rechazó por la firma.
            Assert.Empty(motorA.Registro.Vivos(DateTimeOffset.UtcNow));
        }
    }
}
