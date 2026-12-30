using System.IO;
using Visor3D.RedP2P;
using Visor3D.Services;
using Visor3D.Tests.Comun;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// La réplica de estado solo transporta archivos del mundo y nunca acepta rutas
    /// que puedan salir de la carpeta de datos de Godot.
    /// </summary>
    public class ReplicadorEstadoMundoTests
    {
        [Fact]
        public void Captura_incluye_construccion_e_islas_pero_no_identidad()
        {
            using var temporal = new DirectorioTemporal("wvp_replica");
            string raiz = temporal.Ruta;
            Directory.CreateDirectory(Path.Combine(raiz, "construccion"));
            Directory.CreateDirectory(Path.Combine(raiz, "inventario"));
            File.WriteAllText(Path.Combine(raiz, "construccion", "prims_0_uuid.json"), "{}");
            File.WriteAllBytes(Path.Combine(raiz, "construccion", "terreno_0_uuid.bin"), new byte[] { 1, 2, 3 });
            File.WriteAllText(Path.Combine(raiz, "islas_registro.cfg"), "[propietarios]\nuuid=0\n");
            File.WriteAllText(Path.Combine(raiz, "registro.cfg"), "secreto=no-debe-viajar");
            File.WriteAllText(Path.Combine(raiz, "cuenta.json"), "{\"token\":\"no\"}");

            var cap = ReplicadorEstadoMundo.Capturar(raiz, "pc-prueba");

            Assert.NotNull(cap);
            Assert.Contains(cap!.Archivos, a => a.Ruta == "construccion/prims_0_uuid.json");
            Assert.Contains(cap.Archivos, a => a.Ruta == "islas_registro.cfg");
            Assert.DoesNotContain(cap.Archivos, a => a.Ruta == "registro.cfg");
            Assert.DoesNotContain(cap.Archivos, a => a.Ruta == "cuenta.json");
        }

        [Fact]
        public void Aplicar_en_replica_rechaza_traversal_y_verifica_hash()
        {
            using var temporal = new DirectorioTemporal("wvp_replica_destino");
            string raiz = temporal.Ruta;
            string json = """
            {
              "Formato": 1,
              "Origen": "pc-remoto",
              "Version": 1,
              "Huella": "x",
              "CapturadoUtc": "2026-01-01T00:00:00Z",
              "Truncada": false,
              "Archivos": [
                { "Ruta": "../fuera.txt", "Sha256": "00", "Bytes": 1, "Base64": "QQ==" },
                { "Ruta": "construccion/bueno.json", "Sha256": "BAD", "Bytes": 1, "Base64": "QQ==" }
              ]
            }
            """;

            int escritos = ReplicadorEstadoMundo.AplicarEnReplica(json, raiz);

            Assert.Equal(0, escritos);
            Assert.False(File.Exists(Path.Combine(raiz, "replica_red", "pc_remoto", "fuera.txt")));
            Assert.False(File.Exists(Path.Combine(raiz, "replica_red", "pc_remoto", "construccion", "bueno.json")));
        }

        [Fact]
        public void Respaldo_en_semilla_rellena_islas_ajenas_sin_pisar_lo_local_reciente()
        {
            using var origenTemporal = new DirectorioTemporal("wvp_resp_origen");
            using var semillaTemporal = new DirectorioTemporal("wvp_resp_semilla");
            string origen = origenTemporal.Ruta;
            string semilla = semillaTemporal.Ruta;
            Directory.CreateDirectory(Path.Combine(origen, "construccion"));
            Directory.CreateDirectory(Path.Combine(semilla, "construccion"));
            File.WriteAllText(Path.Combine(origen, "construccion", "prims_1_remoto.json"), "{\"remoto\":true}");
            File.WriteAllText(Path.Combine(origen, "construccion", "prims_0_local.json"), "{\"viejo\":true}");
            File.SetLastWriteTimeUtc(Path.Combine(origen, "construccion", "prims_0_local.json"), DateTime.UtcNow.AddHours(-2));
            File.WriteAllText(Path.Combine(origen, "islas_registro.cfg"), "[propietarios]\nremoto=1\nlocal=5\n");

            string localPrims = Path.Combine(semilla, "construccion", "prims_0_local.json");
            File.WriteAllText(localPrims, "{\"nuevo\":true}");
            File.WriteAllText(Path.Combine(semilla, "islas_registro.cfg"), "[propietarios]\nlocal=0\n");

            var cap = ReplicadorEstadoMundo.Capturar(origen, "pc-remoto");
            ReplicadorEstadoMundo.AplicarRespaldoEnDestino(cap!.Serializar(), semilla);

            Assert.True(File.Exists(Path.Combine(semilla, "construccion", "prims_1_remoto.json")));
            Assert.Equal("{\"nuevo\":true}", File.ReadAllText(localPrims));
            string registro = File.ReadAllText(Path.Combine(semilla, "islas_registro.cfg"));
            Assert.Contains("remoto=1", registro);
            Assert.Contains("local=0", registro);
            Assert.DoesNotContain("local=5", registro);
        }

        [Fact]
        public void Ruta_relativa_segura_solo_acepta_rutas_dentro_del_user_data()
        {
            Assert.True(ReplicadorEstadoMundo.RutaRelativaSegura("construccion/prims_0.json", out string ok));
            Assert.Equal("construccion/prims_0.json", ok);
            Assert.False(ReplicadorEstadoMundo.RutaRelativaSegura("../secreto", out _));
            Assert.False(ReplicadorEstadoMundo.RutaRelativaSegura("C:/Windows/x", out _));
        }
    }
}
