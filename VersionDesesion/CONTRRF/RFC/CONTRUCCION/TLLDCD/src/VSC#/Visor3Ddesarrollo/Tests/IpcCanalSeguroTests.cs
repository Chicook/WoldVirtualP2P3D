using System;
using System.Security.Cryptography;
using System.Text;
using Visor3D.Seguridad.SesionUnica;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Canal IPC seguro: el MAC del mensaje (HMAC-SHA256 de nonce+type+payload)
    /// debe aceptarse solo si coincide y una sola vez. Estos tests cubren el
    /// caso negativo que exige F1.1: manipulación, firma inválida y replay.
    /// </summary>
    public class IpcCanalSeguroTests
    {
        private static string Mac(string nonce, string type, string payload, byte[] secreto)
        {
            using var hmac = new HMACSHA256(secreto);
            return Convert.ToBase64String(hmac.ComputeHash(Encoding.UTF8.GetBytes(nonce + type + payload)));
        }

        private static byte[] Secreto() => RandomNumberGenerator.GetBytes(32);

        private static MensajeIpc Mensaje(string nonce, string type, string payload, byte[] secreto) => new()
        {
            Nonce = nonce,
            Type = type,
            Payload = payload,
            Mac = Mac(nonce, type, payload, secreto)
        };

        [Fact]
        public void Acepta_un_mensaje_bien_firmado_y_rechaza_el_replay()
        {
            byte[] secreto = Secreto();
            var msg = Mensaje(Guid.NewGuid().ToString("N"), "CONSULTAR_SALDO", "{}", secreto);

            Assert.True(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
            // El nonce ya quedó registrado: el mismo mensaje no vale dos veces.
            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
        }

        [Fact]
        public void Rechaza_payload_manipulado_tras_firmar()
        {
            byte[] secreto = Secreto();
            var msg = Mensaje(Guid.NewGuid().ToString("N"), "CONSULTAR_SALDO", "{\"cuenta\":\"A\"}", secreto);
            msg.Payload = "{\"cuenta\":\"B\"}";

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
        }

        [Fact]
        public void Rechaza_tipo_manipulado_tras_firmar()
        {
            byte[] secreto = Secreto();
            var msg = Mensaje(Guid.NewGuid().ToString("N"), "CONSULTAR_SALDO", "{}", secreto);
            msg.Type = "TRANSFERIR";

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
        }

        [Fact]
        public void Rechaza_firma_de_otro_secreto()
        {
            var msg = Mensaje(Guid.NewGuid().ToString("N"), "CONSULTAR_SALDO", "{}", Secreto());

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, Secreto()));
        }

        [Fact]
        public void Rechaza_mac_mal_formado_sin_lanzar()
        {
            byte[] secreto = Secreto();
            var msg = Mensaje(Guid.NewGuid().ToString("N"), "CONSULTAR_SALDO", "{}", secreto);
            msg.Mac = "esto-no-es-base64";

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(msg, secreto));
        }

        [Fact]
        public void Rechaza_mensaje_o_secreto_nulo()
        {
            byte[] secreto = Secreto();

            Assert.False(IpcCanalSeguro.VerificarMacMensaje(null!, secreto));
            Assert.False(IpcCanalSeguro.VerificarMacMensaje(Mensaje("n", "t", "p", secreto), null!));
        }
    }
}
