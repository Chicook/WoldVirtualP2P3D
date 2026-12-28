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
        public void Operacion_autorizada_sin_despacho_real_no_reporta_exito()
        {
            // Review PR #203 #4: autorizar no es ejecutar. Sin despacho integrado,
            // la respuesta debe ser un fallo explícito, nunca un eco con Ok=true.
            var token = EmitirTokenValido();

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.FirmarOperacion), token.Id));

            Assert.False(resp.Ok);
            Assert.Equal("OPERACION_NO_IMPLEMENTADA", resp.Error);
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

            // La primera pasa autorización (sin despacho: no implementada);
            // la segunda muere en el anti-replay del motor, con razón distinta.
            Assert.False(primera.Ok);
            Assert.Equal("OPERACION_NO_IMPLEMENTADA", primera.Error);
            Assert.False(segunda.Ok);
            Assert.False(string.IsNullOrEmpty(segunda.Error));
            Assert.NotEqual(primera.Error, segunda.Error);
        }

        [Fact]
        public void La_respuesta_conserva_el_nonce_del_mensaje()
        {
            var token = EmitirTokenValido();
            string nonce = NonceB64();

            var resp = IpcCanalSeguro.ProcesarOperacion(
                Mensaje(nameof(OperacionSegura.ConsultarAuditoria), token.Id, nonce));

            Assert.Equal(nonce, resp.Nonce);
        }

        private static MensajeIpc MensajeFirmado(string type, string nonce, byte[] secreto)
        {
            var msg = new MensajeIpc { Type = type, TokenId = "t", Payload = "{}", Nonce = nonce };
            using var hmac = new HMACSHA256(secreto);
            msg.Mac = Convert.ToBase64String(hmac.ComputeHash(
                System.Text.Encoding.UTF8.GetBytes(msg.Nonce + msg.Type + msg.Payload)));
            return msg;
        }

        [Fact]
        public void VerificarMacMensaje_replay_secuencial_se_rechaza()
        {
            var secreto = RandomNumberGenerator.GetBytes(32);
            var msg = MensajeFirmado(nameof(OperacionSegura.VerificarIdentidad), NonceB64(), secreto);

            Assert.True(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
        }

        [Fact]
        public void VerificarMacMensaje_mac_invalido_no_consume_el_nonce()
        {
            var secreto = RandomNumberGenerator.GetBytes(32);
            var msg = MensajeFirmado(nameof(OperacionSegura.VerificarIdentidad), NonceB64(), secreto);
            msg.Mac = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));

            // El nonce no se quemó con un MAC inválido: el mensaje legítimo pasa.
            var legitimo = MensajeFirmado(msg.Type, msg.Nonce, secreto);
            Assert.True(IpcCanalSeguro.VerificarMacMensaje(legitimo, secreto));
        }

        [Fact]
        public async System.Threading.Tasks.Task VerificarMacMensaje_replay_concurrente_solo_uno_pasa()
        {
            // Regresión del review PR #203 #3: check-then-store permitía que dos
            // hilos con el mismo nonce pasaran ambos. Con TryAdd atómico, exactamente
            // uno gana aunque todas las tareas arranquen a la vez.
            var secreto = RandomNumberGenerator.GetBytes(32);
            var msg = MensajeFirmado(nameof(OperacionSegura.VerificarIdentidad), NonceB64(), secreto);

            const int intentos = 32;
            using var barrera = new System.Threading.Barrier(intentos);
            var tareas = new System.Threading.Tasks.Task<bool>[intentos];
            for (int i = 0; i < intentos; i++)
            {
                tareas[i] = System.Threading.Tasks.Task.Run(() =>
                {
                    barrera.SignalAndWait();
                    return IpcCanalSeguro.VerificarMacMensaje(msg, secreto);
                });
            }
            var resultados = await System.Threading.Tasks.Task.WhenAll(tareas);

            Assert.Equal(1, System.Linq.Enumerable.Count(resultados, ok => ok));
        }
    }
}
