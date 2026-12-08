using System.IO;
using Visor3D.RedP2P;
using Visor3D.Services;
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
            string raiz = Path.Combine(Path.GetTempPath(), "wvp_replica_" + Guid.NewGuid().ToString("N"));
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
            string raiz = Path.Combine(Path.GetTempPath(), "wvp_replica_destino_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(raiz);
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
        public void Ruta_relativa_segura_solo_acepta_rutas_dentro_del_user_data()
        {
            Assert.True(ReplicadorEstadoMundo.RutaRelativaSegura("construccion/prims_0.json", out string ok));
            Assert.Equal("construccion/prims_0.json", ok);
            Assert.False(ReplicadorEstadoMundo.RutaRelativaSegura("../secreto", out _));
            Assert.False(ReplicadorEstadoMundo.RutaRelativaSegura("C:/Windows/x", out _));
        }
    }
}
