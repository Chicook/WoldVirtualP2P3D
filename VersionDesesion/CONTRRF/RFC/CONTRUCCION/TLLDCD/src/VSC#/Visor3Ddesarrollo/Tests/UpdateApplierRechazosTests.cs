using System;
using System.IO;
using Visor3D.Update;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Aplicacion de la actualizacion (OTA): ante cualquier estado incompleto o
    /// incoherente el visor debe seguir con la version actual y no tocar nada
    /// (rollback por omision). El unico camino que lanza el .bat es el completo,
    /// asi que aqui se cubren los caminos de rechazo y el contenido del script.
    /// </summary>
    public sealed class UpdateApplierRechazosTests : IDisposable
    {
        private static readonly string BaseDir =
            Path.Combine(AppContext.BaseDirectory, "STM_actualizar");

        private static string StateFile => Path.Combine(BaseDir, "state.json");
        private static string PendingDir => Path.Combine(BaseDir, "update-pending");
        private static string Script => Path.Combine(BaseDir, "apply-pending.bat");

        public UpdateApplierRechazosTests() => Limpiar();

        public void Dispose() => Limpiar();

        private static void Limpiar()
        {
            try { if (Directory.Exists(PendingDir)) Directory.Delete(PendingDir, recursive: true); } catch { }
            foreach (var f in new[] { StateFile, Script })
            {
                try { if (File.Exists(f)) File.Delete(f); } catch { }
            }
        }

        private static void Estado(string json)
        {
            Directory.CreateDirectory(BaseDir);
            File.WriteAllText(StateFile, json);
        }

        [Fact]
        public void SinEstado_NoAplicaNiLanzaScript()
        {
            Assert.False(UpdateApplier.ApplyPendingUpdate("visor-inexistente.exe"));
            Assert.False(File.Exists(Script));
        }

        [Fact]
        public void EstadoSinApply_NoAplica()
        {
            Estado("{\"apply\":false}");
            Assert.False(UpdateApplier.ApplyPendingUpdate("visor-inexistente.exe"));
            Assert.False(File.Exists(Script));
        }

        [Fact]
        public void ApplyTrueSinCarpetaPendiente_NoAplica()
        {
            Estado("{\"apply\":true}");
            Assert.False(UpdateApplier.ApplyPendingUpdate("visor-inexistente.exe"));
            Assert.False(File.Exists(Script));
        }

        [Fact]
        public void PendienteSinEjecutable_NoAplica()
        {
            Estado("{\"apply\":true}");
            Directory.CreateDirectory(PendingDir);
            Assert.False(UpdateApplier.ApplyPendingUpdate("visor-inexistente.exe"));
            Assert.False(File.Exists(Script));
        }

        [Fact]
        public void EjecutableActualAusente_NoLanzaReemplazo()
        {
            Estado("{\"apply\":true}");
            Directory.CreateDirectory(PendingDir);
            File.WriteAllText(Path.Combine(PendingDir, "nuevo.exe"), "binario");

            string ausente = Path.Combine(Path.GetTempPath(), Guid.NewGuid().ToString("N") + ".exe");
            Assert.False(UpdateApplier.ApplyPendingUpdate(ausente));
            Assert.False(File.Exists(Script));
        }

        [Fact]
        public void ScriptDeReemplazo_EsperaPorPidYHaceRollbackConCopiaDeSeguridad()
        {
            string script = UpdateApplier.ConstruirScript(
                @"C:\app\visor.exe",
                @"C:\app\STM_actualizar\update-pending\update.exe",
                4242);

            Assert.Contains("set \"PID=4242\"", script);
            Assert.Contains("tasklist /FI \"PID eq %PID%\"", script);
            Assert.Contains("move /Y \"%EXE%\" \"%EXE%.old\"", script);
            Assert.Contains(":retry_rename", script);
            Assert.Contains(":retry_copy", script);
            Assert.Contains("copy /Y \"%NEWEXE%\" \"%EXE%\"", script);
            Assert.Contains("start \"\" /D", script);
            Assert.Contains("del \"%~f0\"", script);
            Assert.DoesNotContain("runas", script);
        }
    }
}
