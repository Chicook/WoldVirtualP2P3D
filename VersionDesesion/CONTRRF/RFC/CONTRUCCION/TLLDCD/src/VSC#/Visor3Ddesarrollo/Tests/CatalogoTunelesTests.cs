using System;
using System.Linq;
using Visor3D.RedP2P;
using Visor3D.RedP2P.Tuneles;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// F4: los túneles SSH del catálogo verifican la clave del servidor
    /// (StrictHostKeyChecking=accept-new) y la persisten en un known_hosts real,
    /// en lugar de desactivar la comprobación con <c>=no</c> y <c>NUL</c>.
    /// </summary>
    public sealed class CatalogoTunelesTests
    {
        [Fact]
        public void Ssh_verifica_clave_de_host_y_persiste_known_hosts()
        {
            var ssh = CatalogoProveedoresTunel.ObtenerCandidatos()
                .Where(c => c.PlantillaArgs.Contains("StrictHostKeyChecking", StringComparison.Ordinal))
                .ToList();

            Assert.NotEmpty(ssh);
            foreach (var candidato in ssh)
            {
                Assert.DoesNotContain("StrictHostKeyChecking=no", candidato.PlantillaArgs);
                Assert.DoesNotContain("UserKnownHostsFile=NUL", candidato.PlantillaArgs);
                Assert.DoesNotContain("UserKnownHostsFile=/dev/null", candidato.PlantillaArgs);
                Assert.Contains("StrictHostKeyChecking=" + CatalogoProveedoresTunel.PoliticaHostKeySsh, candidato.PlantillaArgs);
                Assert.Contains("UserKnownHostsFile=", candidato.PlantillaArgs);
            }
        }

        [Fact]
        public void Ruta_known_hosts_es_un_archivo_real()
        {
            string ruta = CatalogoProveedoresTunel.RutaKnownHostsSsh();
            Assert.False(string.IsNullOrWhiteSpace(ruta));
            Assert.False(ruta.Equals("NUL", StringComparison.OrdinalIgnoreCase));
            Assert.False(ruta.Equals("/dev/null", StringComparison.OrdinalIgnoreCase));
            Assert.EndsWith(CatalogoProveedoresTunel.ArchivoKnownHostsSsh, ruta, StringComparison.OrdinalIgnoreCase);
        }

        [Fact]
        public void Tuneles_ssh_apuntan_a_loopback_ipv4()
        {
            foreach (var candidato in CatalogoProveedoresTunel.ObtenerCandidatos()
                         .Where(c => c.PlantillaArgs.Contains("StrictHostKeyChecking", StringComparison.Ordinal)))
            {
                Assert.DoesNotContain("localhost:{0}", candidato.PlantillaArgs);
                Assert.Contains("127.0.0.1:{0}", candidato.PlantillaArgs);
            }
        }

        [Fact]
        public void Solo_cloudflare_devuelve_unicamente_quick_tunnel_sin_cuarentena_por_fallos()
        {
            var solo = CatalogoProveedoresTunel.ObtenerSoloCloudflare();
            var unico = Assert.Single(solo);
            Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare, unico.Clave);
            Assert.True(unico.EsCloudflare);
            Assert.Contains("trycloudflare", unico.PatronUrl);
            Assert.Contains("tunnel --no-autoupdate", unico.PlantillaArgs);
            Assert.Equal(int.MaxValue, unico.UmbralFallos);
            Assert.True(unico.CuarentenaEfectiva <= TimeSpan.FromSeconds(30));
            Assert.DoesNotContain(solo, p => p.PlantillaArgs.Contains("StrictHostKeyChecking", StringComparison.Ordinal));

            var rotador = new RotadorTuneles(solo);
            ProveedorTunel? siguiente = rotador.Siguiente();
            Assert.NotNull(siguiente);
            Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare, siguiente!.Value.Clave);
            for (int i = 0; i < 50; i++) Assert.False(rotador.RegistrarFallo(unico.Clave, "transitorio"));
            Assert.False(rotador.EnCuarentena(unico.Clave));
        }

        [Fact]
        public void Gestor_de_cadena_queda_restringido_a_cloudflare_y_el_normal_conserva_el_catalogo()
        {
            using var cadena = new P2PTunnelManager(puertoLocal: 0, soloCloudflare: true);
            Assert.True(cadena.SoloCloudflare);
            Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare, Assert.Single(cadena.RotadorPruebas.Proveedores).Clave);

            using var normal = new P2PTunnelManager(puertoLocal: 0);
            Assert.False(normal.SoloCloudflare);
            Assert.True(normal.RotadorPruebas.Proveedores.Count >= 2);
        }
    }
}
