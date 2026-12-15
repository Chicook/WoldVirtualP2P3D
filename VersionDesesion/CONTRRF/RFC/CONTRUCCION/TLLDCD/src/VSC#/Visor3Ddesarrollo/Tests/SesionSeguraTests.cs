using System;
using System.IO;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Seguridad.SesionUnica;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Política única de credenciales de sesión (<c>SesionSegura</c>) y sus tres
    /// guarantees de seguridad:
    ///   · T-01 Fail-closed: una credencial esperada vacía o mal formada NO autoriza.
    ///   · T-02 Separación de secretos: la credencial PÚBLICA del portal (token API,
    ///          embebido en el HTML que sirve cualquiera) NO puede revelar el token
    ///          de invitación de sesión.
    ///   · T-03 Formato canónico: 32 hexadecimales en minúsculas, sin excepciones.
    /// </summary>
    /// <remarks>
    /// Spanish: Política única de credenciales de sesión y sus tres garantías de
    /// seguridad: fail-closed, separación de secretos y formato canónico.
    /// 
    /// English: Single session-credential policy and its three security guarantees:
    /// fail-closed, secret separation and canonical format.
    /// </remarks>
    public sealed class SesionSeguraTests
    {
        private const string TokenValido = "0123456789abcdef0123456789abcdef";
        private const string OtroToken = "fedcba9876543210fedcba9876543210";

        [Fact]
        public void T01_Fail_closed_una_credencial_esperada_vacia_nunca_autoriza()
        {
            // Este es el vector que quedaba abierto: comparar contra una credencial
            // esperada vacía devolvía «coincide» para cualquier cadena vacía.
            Assert.False(SesionSegura.CredencialCoincide("", ""));
            Assert.False(SesionSegura.CredencialCoincide("", TokenValido));
            Assert.False(SesionSegura.CredencialCoincide(null, TokenValido));
            Assert.False(SesionSegura.CredencialCoincide("   ", ""));
            Assert.False(SesionSegura.CredencialCoincide("no-es-hex", "no-es-hex"));
        }

        [Fact]
        public void T01_La_credencial_correcta_si_se_acepta_y_otra_se_rechaza()
        {
            Assert.True(SesionSegura.CredencialCoincide(TokenValido, TokenValido));
            Assert.False(SesionSegura.CredencialCoincide(TokenValido, OtroToken));
            Assert.False(SesionSegura.CredencialCoincide(TokenValido, ""));
            Assert.False(SesionSegura.CredencialCoincide(TokenValido, null));
            Assert.False(SesionSegura.CredencialCoincide(TokenValido, TokenValido + "00"));
        }

        [Fact]
        public void T03_El_formato_canonico_es_exactamente_32_hex_en_minusculas()
        {
            Assert.True(SesionSegura.EsTokenSesionValido(TokenValido));
            Assert.True(SesionSegura.EsTokenSesionValido(OtroToken));

            Assert.False(SesionSegura.EsTokenSesionValido(null));
            Assert.False(SesionSegura.EsTokenSesionValido(""));
            Assert.False(SesionSegura.EsTokenSesionValido(TokenValido.ToUpperInvariant()));
            Assert.False(SesionSegura.EsTokenSesionValido(TokenValido[..31]));
            Assert.False(SesionSegura.EsTokenSesionValido(TokenValido + "a"));
            Assert.False(SesionSegura.EsTokenSesionValido("0123456789abcdef0123456789abcdeg"));
            Assert.False(SesionSegura.EsTokenSesionValido(" 0123456789abcdef0123456789abcdef"));
        }

        [Fact]
        public void T03_Normalizar_devuelve_el_token_o_null()
        {
            Assert.Equal(TokenValido, SesionSegura.NormalizarTokenSesion(TokenValido));
            Assert.Equal(TokenValido, SesionSegura.NormalizarTokenSesion("  " + TokenValido + "  "));
            Assert.Null(SesionSegura.NormalizarTokenSesion(TokenValido.ToUpperInvariant()));
            Assert.Null(SesionSegura.NormalizarTokenSesion(null));
            Assert.Null(SesionSegura.NormalizarTokenSesion("basura"));
        }

        [Fact]
        public void Extraer_el_token_de_la_url_de_invitacion()
        {
            string url = "https://nodo.trycloudflare.com/?host=https://raiz&invitacion=" + TokenValido;
            Assert.Equal(TokenValido, SesionSegura.ExtraerTokenDeUrl(url));

            Assert.Null(SesionSegura.ExtraerTokenDeUrl("https://nodo.trycloudflare.com/"));
            Assert.Null(SesionSegura.ExtraerTokenDeUrl("https://nodo.trycloudflare.com/?invitacion=basura"));
            Assert.Null(SesionSegura.ExtraerTokenDeUrl("no-es-una-url"));
            Assert.Null(SesionSegura.ExtraerTokenDeUrl(null));
        }

        /// <summary>
        /// T-02: el token de API del portal es PÚBLICO (viaja en el HTML que sirve
        /// el portal). Con él NO debe revelarse el enlace de invitación, que es el
        /// material que gobierna el proxy WebSocket, el plano /p2p y la API del nodo.
        /// </summary>
        [Fact]
        public void T02_El_token_publico_de_la_api_no_revela_la_invitacion_de_sesion()
        {
            const string tokenApi = "aaaabbbbccccdddd1111222233334444";
            const string tokenSesion = "0123456789abcdef0123456789abcdef";
            const string tunel = "https://nodo.trycloudflare.com";

            // Solo el token público: hay presencia y túnel, pero NO invitación.
            var soloApi = WebNodoService.ConstruirEstadoP2P(
                tunel, null, null, tokenApi, tokenSesion, tokenApi);
            Assert.True(soloApi.Online);
            Assert.Equal(tunel, soloApi.TunnelUrl);
            Assert.True(string.IsNullOrEmpty(soloApi.InvitacionUrl),
                "el token público de la API no puede revelar la invitación de sesión");

            // Sin ninguna credencial: se anuncia la presencia y el tunel (que es
            // publico por diseno: el HUD del mundo lo necesita para pintar el
            // boton «WebNodo»), pero NUNCA la invitacion de sesion.
            var sinCredencial = WebNodoService.ConstruirEstadoP2P(
                tunel, null, null, null, tokenSesion, tokenApi);
            Assert.True(sinCredencial.Online);
            Assert.Equal(tunel, sinCredencial.TunnelUrl);
            Assert.True(string.IsNullOrEmpty(sinCredencial.InvitacionUrl));

            // Con la invitación válida de la sesión: sí se revela.
            var conInvitacion = WebNodoService.ConstruirEstadoP2P(
                tunel, null, tokenSesion, null, tokenSesion, tokenApi);
            Assert.True(conInvitacion.Online);
            Assert.Contains("invitacion=" + tokenSesion, conInvitacion.InvitacionUrl);

            // Con una invitación FALSA: no se revela nada.
            var conInvitacionMala = WebNodoService.ConstruirEstadoP2P(
                tunel, null, "ffffffffffffffffffffffffffffffff", tokenSesion, tokenSesion, tokenApi);
            Assert.True(string.IsNullOrEmpty(conInvitacionMala.InvitacionUrl));
        }

        [Fact]
        public void T02_Sin_tunel_no_hay_enlace_de_invitacion()
        {
            var estado = WebNodoService.ConstruirEstadoP2P(
                "", null, TokenValido, null, TokenValido, TokenValido);
            Assert.False(estado.Online);
            Assert.True(string.IsNullOrEmpty(estado.InvitacionUrl));
        }

        [Fact]
        public void La_auditoria_registra_el_intento_sin_volcar_el_token()
        {
            AuditoriaBlindaje.Limpiar();
            SesionSegura.AuditarCredencialInvalida("Test", "credencial_invalida", "longitud=3");
            Assert.Equal(1, AuditoriaBlindaje.TotalAmenazas);
            var reciente = AuditoriaBlindaje.Recientes(1);
            Assert.Single(reciente);
            Assert.True(reciente[0].Amenaza);
            Assert.Equal("Test", reciente[0].Categoria);
            AuditoriaBlindaje.Limpiar();
        }

        /// <summary>
        /// La URL publica del tunel NO es un secreto: el HUD del mundo la consulta
        /// sin credencial para pintar el boton «WebNodo». Ocultarla dejaba el boton
        /// sin URL. Lo que si es secreto es el token de invitacion.
        /// </summary>
        [Fact]
        public void El_tunel_es_publico_pero_la_invitacion_no()
        {
            const string tokenApi = "aaaabbbbccccdddd1111222233334444";
            const string tokenSesion = "0123456789abcdef0123456789abcdef";
            const string tunel = "https://nodo.trycloudflare.com";

            // Sin credenciales: el mundo ve el tunel para poder pintar el boton.
            var sinCredencial = WebNodoService.ConstruirEstadoP2P(
                tunel, null, null, null, tokenSesion, tokenApi);
            Assert.True(sinCredencial.Online);
            Assert.Equal(tunel, sinCredencial.TunnelUrl);
            Assert.True(string.IsNullOrEmpty(sinCredencial.InvitacionUrl));

            // Con la credencial publica tampoco se entrega la invitacion.
            var soloApi = WebNodoService.ConstruirEstadoP2P(
                tunel, null, null, tokenApi, tokenSesion, tokenApi);
            Assert.Equal(tunel, soloApi.TunnelUrl);
            Assert.True(string.IsNullOrEmpty(soloApi.InvitacionUrl));

            // Con la invitacion valida, si se entrega el enlace completo.
            var conInvitacion = WebNodoService.ConstruirEstadoP2P(
                tunel, null, tokenSesion, null, tokenSesion, tokenApi);
            Assert.Contains("invitacion=" + tokenSesion, conInvitacion.InvitacionUrl);
        }

        /// <summary>
        /// La frontera zero-trust debe rechazar el path traversal incluso cuando
        /// la ruta normalizada acabaría dentro de la raíz canónica: normalizar
        /// antes de validar convertía el intento de escape en una ruta
        /// aparentemente inocua.
        /// </summary>
        [Fact]
        public void La_frontera_zero_trust_rechaza_el_segmento_de_travesia()
        {
            Assert.False(FronteraSeguraZeroTrust.EsRutaPermitida(
                "../../Windows/System32/cmd.exe", out _));
            Assert.False(FronteraSeguraZeroTrust.EsRutaPermitida(
                @"..\..\Windows\System32\cmd.exe", out _));
            Assert.False(FronteraSeguraZeroTrust.EsRutaPermitida(
                "VersionDesesion/../../fuera.txt", out _));

            // Las rutas canónicas legítimas siguen aceptándose.
            Assert.True(FronteraSeguraZeroTrust.EsRutaPermitida(
                Path.Combine(FronteraSeguraZeroTrust.RaizRepositorio, "VersionDesesion"),
                out string canonica));
            Assert.False(string.IsNullOrEmpty(canonica));
        }

        /// <summary>
        /// El argumento con travesía debe propagar la excepción de frontera:
        /// la supresión silenciosa convertiría un rechazo en un permiso.
        /// </summary>
        [Fact]
        public void La_validacion_de_argumentos_propaga_el_rechazo_de_frontera()
        {
            Assert.Throws<SecurityBoundaryException>(() =>
                FronteraSeguraZeroTrust.ValidarArgumentos(
                    ("posicional_0", "VersionDesesion"),
                    ("kwarg_peligroso", @"..\..\..\Windows\System32")));

            // Un argumento inocuo no debe lanzar.
            FronteraSeguraZeroTrust.ValidarArgumentos(("posicional_0", "VersionDesesion"));
        }
    }
}
