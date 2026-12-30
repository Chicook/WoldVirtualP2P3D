using System.IO;
using Visor3D.Services;
using Visor3D.Tests.Comun;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Ciclo de la carpeta semilla: ausente durante la sesión y regenerada al cerrar,
    /// sin tocar el perfil real del usuario.
    /// </summary>
    public class SesionSemillaManagerTests
    {
        [Fact]
        public void Sesion_aisla_la_semilla_y_la_restaura_al_cerrar()
        {
            // Las rutas se reservan sin crear: la prueba verifica que la semilla
            // «todavía no existe» y que el gestor la genera.
            using var fija = new DirectorioTemporal("wvp_semilla_fija", crear: false);
            using var trabajo = new DirectorioTemporal("wvp_semilla_trabajo", crear: false);
            Directory.CreateDirectory(Path.Combine(fija.Ruta, "construccion"));
            File.WriteAllText(fija.De("registro.cfg"), "[jugador]\nnick=Prueba\n");
            File.WriteAllText(fija.De("construccion", "prims_0_uuid.json"), "{}");

            var sesion = new SesionSemillaManager(fija.Ruta, trabajo.Ruta);

            Assert.True(sesion.PrepararSesion());
            Assert.False(Directory.Exists(fija.Ruta));
            Assert.True(File.Exists(Path.Combine(sesion.UserDataSesion, "registro.cfg")));

            File.WriteAllText(Path.Combine(sesion.UserDataSesion, "construccion", "prims_1_uuid.json"), "{\"nuevo\":true}");

            Assert.True(sesion.FinalizarSesion());
            Assert.True(File.Exists(fija.De("construccion", "prims_0_uuid.json")));
            Assert.True(File.Exists(fija.De("construccion", "prims_1_uuid.json")));
            Assert.False(Directory.Exists(sesion.RaizAppDataSesion));
        }

        [Fact]
        public void Sin_semilla_previa_la_sesion_crea_un_userdata_temporal_vacio()
        {
            using var fija = new DirectorioTemporal("wvp_semilla_fija", crear: false);
            using var trabajo = new DirectorioTemporal("wvp_semilla_trabajo", crear: false);
            var sesion = new SesionSemillaManager(fija.Ruta, trabajo.Ruta);

            Assert.True(sesion.PrepararSesion());
            Assert.False(Directory.Exists(fija.Ruta));
            Assert.True(Directory.Exists(sesion.UserDataSesion));
            Assert.Empty(Directory.EnumerateFileSystemEntries(sesion.UserDataSesion));

            Assert.True(sesion.FinalizarSesion());
            Assert.True(Directory.Exists(fija.Ruta));
            Assert.Empty(Directory.EnumerateFileSystemEntries(fija.Ruta));
        }
    }
}
