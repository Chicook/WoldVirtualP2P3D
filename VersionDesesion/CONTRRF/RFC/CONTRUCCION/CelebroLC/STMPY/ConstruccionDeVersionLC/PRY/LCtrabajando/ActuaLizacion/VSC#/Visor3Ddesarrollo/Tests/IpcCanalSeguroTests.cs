using System;
using System.Security.Cryptography;
using Visor3D.Seguridad.SesionUnica;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Autorización Zero Trust del canal IPC. Cubre los vectores del review:
    /// operación desconocida, token inexistente/revocado/expirado, nonce malformado
    /// o repetido (replay) y falta de permiso explícito para la operación.
    /// Ninguna petición debe autorizarse de forma implícita.
    /// </summary>
    public class IpcCanalSeguroTests
    {
        private static string NonceB64()
            => Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));

        private static TokenSesion EmitirTokenValido()
        {
            var sello = new ResultadoRevision(EstadoVerificacionSello.Valido, null, "prueba");
            var token = MotorAutorizacion.EmitirToken("cuenta-prueba-" + Guid.NewGuid().ToString("N"), sello, TimeSpan.FromMinutes(5));
            Assert.NotNull(token);
            return token!;
        }

        private static MensajeIpc Mensaje(string type, string tokenId, string? nonce = null) => new()
        {
            Type    = type,
            TokenId = tokenId,
            Payload = "{}",
            Nonce   = nonce ?? NonceB64()
        };

        [Fact]
        public void Operacion_valida_con_token_valido_se_autoriza()
        {
            var token = EmitirTokenValido();

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.FirmarOperacion), token.Id));

            Assert.True(resp.Ok);
            Assert.Null(resp.Error);
        }

        [Theory]
        [InlineData("HackearElSistema")]
        [InlineData("NoExisteEsaOperacion")]
        [InlineData("")]
        [InlineData("999")]   // valor numérico fuera del catálogo definido
        public void Operacion_desconocida_se_deniega(string tipo)
        {
            var token = EmitirTokenValido();

            var resp = IpcCanalSeguro.ProcesarOperacion(Mensaje(tipo, token.Id));

            Assert.False(resp.Ok);
            Assert.Equal("OPERACION_DESCONOCIDA", resp.Error);
        }

        [Fact]
        public void Nonce_malformado_se_deniega()
        {
            var token = EmitirTokenValido();

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.VerificarIdentidad), token.Id, nonce: "###no-es-base64###"));

            Assert.False(resp.Ok);
            Assert.Equal("NONCE_INVALIDO", resp.Error);
        }

        [Fact]
        public void Token_inexistente_se_deniega()
        {
            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.VerificarIdentidad), "token-que-no-existe"));

            Assert.False(resp.Ok);
            Assert.False(string.IsNullOrEmpty(resp.Error));
        }

        [Fact]
        public void Token_revocado_se_deniega()
        {
            var token = EmitirTokenValido();
            Assert.True(MotorAutorizacion.RevocarToken(token.Id));

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.VerificarIdentidad), token.Id));

            Assert.False(resp.Ok);
            Assert.False(string.IsNullOrEmpty(resp.Error));
        }

        [Fact]
        public void Token_expirado_se_deniega()
        {
            var sello = new ResultadoRevision(EstadoVerificacionSello.Valido, null, "prueba");
            var token = MotorAutorizacion.EmitirToken(
                "cuenta-expirada-" + Guid.NewGuid().ToString("N"), sello, TimeSpan.FromMilliseconds(-1));
            Assert.NotNull(token);

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.VerificarIdentidad), token!.Id));

            Assert.False(resp.Ok);
            Assert.False(string.IsNullOrEmpty(resp.Error));
        }

        [Fact]
        public void Operacion_sin_permiso_se_deniega()
        {
            // Sello autoreparado: pierde el permiso de EliminarSello por política.
            var sello = new ResultadoRevision(EstadoVerificacionSello.AutorreparadoDesdeArchivo, null, "prueba");
            var token = MotorAutorizacion.EmitirToken(
                "cuenta-autoreparada-" + Guid.NewGuid().ToString("N"), sello, TimeSpan.FromMinutes(5));
            Assert.NotNull(token);
            Assert.False(token!.PermiteOperacion(OperacionSegura.EliminarSello));

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.EliminarSello), token.Id));

            Assert.False(resp.Ok);
            Assert.False(string.IsNullOrEmpty(resp.Error));
        }

        [Fact]
        public void Nonce_repetido_se_deniega_por_replay()
        {
            var token = EmitirTokenValido();
            string nonce = NonceB64();

            var primera = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.ConsultarEstadoSello), token.Id, nonce));
            var segunda = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.ConsultarEstadoSello), token.Id, nonce));

            Assert.True(primera.Ok);
            Assert.False(segunda.Ok);
            Assert.False(string.IsNullOrEmpty(segunda.Error));
        }

        [Fact]
        public void La_respuesta_conserva_el_nonce_del_mensaje()
        {
            var token = EmitirTokenValido();
            string nonce = NonceB64();

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.ConsultarAuditoria), token.Id, nonce));

            Assert.True(resp.Ok);
            Assert.Equal(nonce, resp.Nonce);
        }
    }
}
