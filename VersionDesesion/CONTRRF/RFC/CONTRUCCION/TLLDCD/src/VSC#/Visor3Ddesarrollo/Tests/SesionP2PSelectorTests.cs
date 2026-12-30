using System.Collections.Generic;
using System.Linq;
using Xunit;
using Visor3D.RedP2P;

namespace Visor3D.Tests
{
    public class SesionP2PSelectorTests
    {
        private static SesionP2PCliente.SesionRemota Sesion(string id, string estado) =>
            new(
                Id: id,
                PeerId: "peer-" + id,
                Alias: "alias-" + id,
                Isla: 0,
                Region: "LAN",
                Url: "https://" + id + ".example.com",
                Estado: estado,
                MaxPeers: 2,
                Conexiones: 0,
                Epoch: 1,
                ExpiraEn: 45);

        [Fact]
        public void Filtra_sesiones_llenas_sin_distinguir_mayusculas()
        {
            var lista = new List<SesionP2PCliente.SesionRemota>
            {
                Sesion("a", "libre"),
                Sesion("b", "LLENA"),
                Sesion("c", "llena"),
                Sesion("d", "ocupada"),
            };

            var vivas = SesionP2PSelector.Elegibles(lista);

            Assert.Equal(new[] { "a", "d" }, vivas.Select(s => s.Id));
        }

        [Fact]
        public void Conserva_la_seleccion_si_sigue_en_la_lista_nueva()
        {
            var a = Sesion("a", "libre");
            var b = Sesion("b", "libre");
            var vivas = SesionP2PSelector.Elegibles(new[] { a, b });

            Assert.True(SesionP2PSelector.DebeConservarSeleccion(vivas, a));
            Assert.False(SesionP2PSelector.DebeConservarSeleccion(vivas, null));
            Assert.False(SesionP2PSelector.DebeConservarSeleccion(vivas, Sesion("z", "libre")));
        }

        [Fact]
        public void Lista_vacia_no_tiene_elegibles()
        {
            Assert.Empty(SesionP2PSelector.Elegibles(new List<SesionP2PCliente.SesionRemota>()));
        }
    }
}
