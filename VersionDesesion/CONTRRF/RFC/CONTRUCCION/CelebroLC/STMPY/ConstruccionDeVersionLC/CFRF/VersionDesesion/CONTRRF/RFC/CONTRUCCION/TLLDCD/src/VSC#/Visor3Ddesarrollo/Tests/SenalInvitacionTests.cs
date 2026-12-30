using System;
using System.Collections.Generic;
using System.Linq;
using Visor3D.RedP2P;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Señal de invitación y registro de nodos (plan DevDAO, F0.1 y F0.5).
    ///
    /// Lo que se prueba aquí es lo que sostiene la cadena: la señal viaja firmada,
    /// caduca por TTL y el registro deduplica por nodo. Si la firma no se
    /// verifica, cualquiera podría inyectar nodos falsos en la malla.
    /// </summary>
    public class SenalInvitacionTests
    {
        private const string Secreto = "0123456789abcdef0123456789abcdef";

        private static SenalInvitacion NuevaSenal(string nodo = "a1b2c3d4a1b2c3d4a1b2c3d4a1b2c3d4") => new()
        {
            NodoId = nodo,
            MundoId = "mundo-1",
            UrlMundo = "https://uno.trycloudflare.com",
            UrlPortal = "https://portal-uno.trycloudflare.com",
            AnfitrionRaiz = "https://portal-uno.trycloudflare.com",
            Invitacion = Secreto,
            Peers = new List<string> { "https://b.trycloudflare.com" },
            Ttl = 90
        };

        [Fact]
        public void Json_va_y_vuelve_con_todos_los_campos()
        {
            var original = NuevaSenal();
            original.Firmar(Secreto);

            var leida = SenalInvitacion.Leer(original.ToJson());

            Assert.NotNull(leida);
            Assert.Equal(original.NodoId, leida!.NodoId);
            Assert.Equal(original.UrlMundo, leida.UrlMundo);
            Assert.Equal(original.UrlPortal, leida.UrlPortal);
            Assert.Equal(original.Invitacion, leida.Invitacion);
            Assert.Equal(original.Peers, leida.Peers);
            Assert.Equal(original.Firma, leida.Firma);
            Assert.True(leida.FirmaValida(Secreto));
        }

        [Fact]
        public void La_firma_cambia_si_cambia_la_url_del_mundo()
        {
            var senal = NuevaSenal();
            senal.Firmar(Secreto);
            string firmaBuena = senal.Firma;

            senal.UrlMundo = "https://otro.example.com";

            Assert.NotEqual(firmaBuena, SenalInvitacion.CalcularFirma(senal, Secreto));
            Assert.False(senal.FirmaValida(Secreto));
        }

        [Fact]
        public void Una_firma_de_otro_secreto_se_rechaza()
        {
            var senal = NuevaSenal();
            senal.Firmar("ffffffffffffffffffffffffffffffff");

            Assert.False(senal.FirmaValida(Secreto));
        }

        [Fact]
        public void Sin_firma_o_sin_secreto_no_se_acepta()
        {
            var senal = NuevaSenal();
            Assert.False(senal.FirmaValida(Secreto));   // sin firmar

            senal.Firmar(Secreto);
            Assert.False(senal.FirmaValida(null));
            Assert.False(senal.FirmaValida(""));
        }

        [Fact]
        public void El_orden_de_los_pares_no_altera_la_firma()
        {
            var uno = NuevaSenal();
            uno.Peers = new List<string> { "https://b.example.com", "https://a.example.com" };
            var dos = NuevaSenal();
            dos.Ts = uno.Ts;   // la firma cubre el sello: sin él no hay nada que comparar
            dos.Peers = new List<string> { "https://a.example.com/", "https://b.example.com" };

            Assert.Equal(SenalInvitacion.CalcularFirma(uno, Secreto), SenalInvitacion.CalcularFirma(dos, Secreto));
        }

        [Fact]
        public void Una_senal_caducada_no_esta_viva()
        {
            var senal = NuevaSenal();
            senal.Ttl = 1;
            senal.Ts = DateTimeOffset.UtcNow.AddSeconds(-30).ToString("O");

            Assert.False(senal.Viva(DateTimeOffset.UtcNow));
            Assert.True(senal.Viva(DateTimeOffset.UtcNow.AddSeconds(-31)));   // dentro de su vida
        }

        [Fact]
        public void Una_senal_del_futuro_no_esta_viva()
        {
            var senal = NuevaSenal();
            senal.Ts = DateTimeOffset.UtcNow.AddHours(1).ToString("O");

            Assert.False(senal.Viva(DateTimeOffset.UtcNow));
        }

        [Fact]
        public void Los_sellos_ilegibles_no_cuentan_como_vivos()
        {
            var senal = NuevaSenal();
            senal.Ts = "no-es-una-fecha";

            Assert.False(senal.Viva(DateTimeOffset.UtcNow));
        }

        // ── Registro de nodos (F0.5) ─────────────────────────────────────────────

        [Fact]
        public void El_registro_deduplica_por_nodo_id()
        {
            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;

            Assert.True(registro.Registrar(NuevaSenal(), ahora));
            Assert.False(registro.Registrar(NuevaSenal(), ahora));   // mismo nodoId

            Assert.Single(registro.Vivos(ahora));
        }

        [Fact]
        public void Un_cambio_de_url_del_mismo_nodo_cuenta_como_nuevo()
        {
            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;
            registro.Registrar(NuevaSenal(), ahora);

            var otra = NuevaSenal();
            otra.UrlPortal = "https://portal-nuevo.trycloudflare.com";

            Assert.True(registro.Registrar(otra, ahora));
            Assert.Equal("https://portal-nuevo.trycloudflare.com", registro.Vivos(ahora).Single().UrlPortal);
        }

        [Fact]
        public void Podar_quita_los_nodos_cuya_senal_caduco()
        {
            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;
            var vieja = NuevaSenal("11111111111111111111111111111111");
            vieja.Ttl = 1;
            vieja.Ts = ahora.AddSeconds(-60).ToString("O");

            registro.Registrar(vieja, ahora);
            registro.Registrar(NuevaSenal(), ahora);

            Assert.Equal(1, registro.Podar(ahora));
            Assert.Single(registro.Vivos(ahora));
        }

        [Fact]
        public void Las_urls_vivas_usan_el_portal_y_no_repiten()
        {
            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;
            registro.Registrar(NuevaSenal(), ahora);
            var otro = NuevaSenal("22222222222222222222222222222222");
            otro.UrlPortal = "https://portal-dos.trycloudflare.com";
            registro.Registrar(otro, ahora);

            var urls = registro.UrlsVivas(ahora);

            Assert.Equal(2, urls.Count);
            Assert.Contains("https://portal-uno.trycloudflare.com", urls);
            Assert.Contains("https://portal-dos.trycloudflare.com", urls);
        }

        [Fact]
        public void El_resumen_cuenta_el_nodo_propio()
        {
            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;

            Assert.Contains("solo este nodo", registro.Resumen(ahora));
            registro.Registrar(NuevaSenal(), ahora);
            Assert.Contains("2 nodos vivos", registro.Resumen(ahora));
        }

        [Fact]
        public void Firma_asimetrica_por_nodo_no_expone_el_token_y_rechaza_suplantacion()
        {
            using var claveA = System.Security.Cryptography.ECDsa.Create(
                System.Security.Cryptography.ECCurve.NamedCurves.nistP256);
            using var claveAtacante = System.Security.Cryptography.ECDsa.Create(
                System.Security.Cryptography.ECCurve.NamedCurves.nistP256);

            var senal = NuevaSenal();
            senal.FirmarConClaveNodo(claveA, Secreto);

            Assert.Null(senal.Invitacion);
            Assert.False(string.IsNullOrWhiteSpace(senal.ClavePublica));
            Assert.False(string.IsNullOrWhiteSpace(senal.FirmaNodo));
            Assert.True(senal.FirmaNodoValida());
            Assert.True(senal.VerificarAutenticidad(Secreto));
            Assert.False(senal.VerificarAutenticidad("ffffffffffffffffffffffffffffffff"));

            var registro = new RegistroNodos();
            var ahora = DateTimeOffset.UtcNow;
            Assert.True(registro.Registrar(senal, ahora));

            // Intento de suplantar el mismo NodoId con otra clave pública
            var suplantada = NuevaSenal();
            suplantada.FirmarConClaveNodo(claveAtacante, Secreto);
            Assert.False(registro.Registrar(suplantada, ahora));
        }
    }
}
