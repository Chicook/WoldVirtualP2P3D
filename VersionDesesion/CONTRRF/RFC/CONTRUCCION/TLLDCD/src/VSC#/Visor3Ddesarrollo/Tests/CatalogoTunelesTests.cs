using System;
using System.Linq;
using Visor3D.RedP2P;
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
    }
}
