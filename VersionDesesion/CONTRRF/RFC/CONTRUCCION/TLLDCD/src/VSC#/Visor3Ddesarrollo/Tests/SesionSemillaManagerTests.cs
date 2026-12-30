using System.IO;
using Visor3D.Services;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Ciclo de la carpeta semilla: ausente durante la sesión y regenerada al cerrar,
    /// sin tocar el perfil real del usuario.
    /// </summary>
    public class SesionSemillaManagerTests
    {
        private static string NuevaRuta()
        {
            return Path.Combine(Path.GetTempPath(), "wvp_semilla_" + Guid.NewGuid().ToString("N"));
        }

        [Fact]
        public void Sesion_aisla_la_semilla_y_la_restaura_al_cerrar()
        {
            string fija = NuevaRuta();
            string trabajo = NuevaRuta();
            Directory.CreateDirectory(Path.Combine(fija, "construccion"));
            File.WriteAllText(Path.Combine(fija, "registro.cfg"), "[jugador]\nnick=Prueba\n");
            File.WriteAllText(Path.Combine(fija, "construccion", "prims_0_uuid.json"), "{}");

            var sesion = new SesionSemillaManager(fija, trabajo);

            Assert.True(sesion.PrepararSesion());
            Assert.False(Directory.Exists(fija));
            Assert.True(File.Exists(Path.Combine(sesion.UserDataSesion, "registro.cfg")));

            File.WriteAllText(Path.Combine(sesion.UserDataSesion, "construccion", "prims_1_uuid.json"), "{\"nuevo\":true}");

            Assert.True(sesion.FinalizarSesion());
            Assert.True(File.Exists(Path.Combine(fija, "construccion", "prims_0_uuid.json")));
            Assert.True(File.Exists(Path.Combine(fija, "construccion", "prims_1_uuid.json")));
            Assert.False(Directory.Exists(sesion.RaizAppDataSesion));
        }

        [Fact]
        public void Sin_semilla_previa_la_sesion_crea_un_userdata_temporal_vacio()
        {
            string fija = NuevaRuta();
            string trabajo = NuevaRuta();
            var sesion = new SesionSemillaManager(fija, trabajo);

            Assert.True(sesion.PrepararSesion());
            Assert.False(Directory.Exists(fija));
            Assert.True(Directory.Exists(sesion.UserDataSesion));
            Assert.Empty(Directory.EnumerateFileSystemEntries(sesion.UserDataSesion));

            Assert.True(sesion.FinalizarSesion());
            Assert.True(Directory.Exists(fija));
            Assert.Empty(Directory.EnumerateFileSystemEntries(fija));
        }
    }
}
