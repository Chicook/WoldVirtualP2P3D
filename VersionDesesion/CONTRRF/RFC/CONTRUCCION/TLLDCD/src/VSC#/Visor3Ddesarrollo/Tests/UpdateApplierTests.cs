using System;
using System.IO;
using Visor3D.Update;
using Xunit;

namespace Visor3D.Tests
{
    public class UpdateApplierTests : IDisposable
    {
        private readonly string _tempDir;

        public UpdateApplierTests()
        {
            _tempDir = Path.Combine(Path.GetTempPath(), "wv_update_applier_test_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(_tempDir);
        }

        public void Dispose()
        {
            try
            {
                if (Directory.Exists(_tempDir))
                    Directory.Delete(_tempDir, recursive: true);
            }
            catch
            {
                // Ignorar limpieza en Windows si algún handle tardó en liberarse
            }
        }

        [Fact]
        public void AplicarConRollback_RestauraOriginalSiFallaVerificacion()
        {
            string exeActual = Path.Combine(_tempDir, "Visor.exe");
            string stateDir = Path.Combine(_tempDir, "STM_actualizar");
            string pendingDir = Path.Combine(stateDir, "update-pending");
            Directory.CreateDirectory(pendingDir);

            string nuevoExe = Path.Combine(pendingDir, "Visor_nuevo.exe");
            string stateFile = Path.Combine(stateDir, "state.json");

            File.WriteAllText(exeActual, "BINARIO_ORIGINAL_V1");
            File.WriteAllText(nuevoExe, "BINARIO_CORRUPTO_V2");
            File.WriteAllText(stateFile, "{\"apply\": true}");

            bool resultado = UpdateApplier.AplicarConRollback(
                exeActual,
                nuevoExe,
                stateDir,
                verificador: _ => false);

            Assert.False(resultado);
            Assert.True(File.Exists(exeActual));
            Assert.Equal("BINARIO_ORIGINAL_V1", File.ReadAllText(exeActual));
            Assert.False(File.Exists(exeActual + ".old"));
            // Al fallar, state.json y update-pending no se destruyen silenciosamente
            Assert.True(File.Exists(stateFile));
            Assert.True(Directory.Exists(pendingDir));
        }

        [Fact]
        public void AplicarConRollback_LimpiaResiduosTrasVerificacionExitosa()
        {
            string exeActual = Path.Combine(_tempDir, "Visor.exe");
            string stateDir = Path.Combine(_tempDir, "STM_actualizar");
            string pendingDir = Path.Combine(stateDir, "update-pending");
            Directory.CreateDirectory(pendingDir);

            string nuevoExe = Path.Combine(pendingDir, "Visor_nuevo.exe");
            string stateFile = Path.Combine(stateDir, "state.json");

            File.WriteAllText(exeActual, "BINARIO_ORIGINAL_V1");
            File.WriteAllText(nuevoExe, "BINARIO_VALIDO_V2");
            File.WriteAllText(stateFile, "{\"apply\": true}");

            bool resultado = UpdateApplier.AplicarConRollback(
                exeActual,
                nuevoExe,
                stateDir,
                verificador: path => File.Exists(path) && File.ReadAllText(path) == "BINARIO_VALIDO_V2");

            Assert.True(resultado);
            Assert.True(File.Exists(exeActual));
            Assert.Equal("BINARIO_VALIDO_V2", File.ReadAllText(exeActual));
            Assert.False(File.Exists(exeActual + ".old"));
            Assert.False(File.Exists(nuevoExe));
            Assert.False(Directory.Exists(pendingDir));
            Assert.False(File.Exists(stateFile));
        }

        [Fact]
        public void ConstruirScript_IncluyeBloquesRollbackYCleanupTrasVerificacion()
        {
            string script = UpdateApplier.ConstruirScript(
                @"C:\Temp\Visor.exe",
                @"C:\Temp\STM_actualizar\update-pending\Visor.exe",
                12345,
                @"C:\Temp\STM_actualizar");

            Assert.Contains(":verify_copy", script);
            Assert.Contains(":rollback", script);
            Assert.Contains("move /Y \"%EXE%.old\" \"%EXE%\"", script);
            Assert.Contains(":cleanup_after_verify", script);
            Assert.Contains("del /f /q \"%EXE%.old\"", script);
        }

        [Fact]
        public void AplicarConRollback_RestauraOriginalSiElReemplazoLanzaExcepcion()
        {
            // Review PR #174 #2: si el reemplazo falla a mitad (excepción tras
            // mover el original a .old), el ejecutable original debe restaurarse
            // y no debe ejecutarse ninguna limpieza.
            string exeActual = Path.Combine(_tempDir, "Visor.exe");
            string stateDir = Path.Combine(_tempDir, "STM_actualizar");
            string pendingDir = Path.Combine(stateDir, "update-pending");
            Directory.CreateDirectory(pendingDir);
            string nuevoExe = Path.Combine(pendingDir, "Visor_nuevo.exe");
            string stateFile = Path.Combine(stateDir, "state.json");

            File.WriteAllText(exeActual, "BINARIO_ORIGINAL_V1");
            File.WriteAllText(nuevoExe, "BINARIO_NUEVO_V2");
            File.WriteAllText(stateFile, "{\"apply\": true}");

            bool resultado = UpdateApplier.AplicarConRollback(
                exeActual,
                nuevoExe,
                stateDir,
                verificador: _ => throw new IOException("fallo de disco simulado"));

            Assert.False(resultado);
            Assert.True(File.Exists(exeActual));
            Assert.Equal("BINARIO_ORIGINAL_V1", File.ReadAllText(exeActual));
            Assert.False(File.Exists(exeActual + ".old"));
            Assert.True(File.Exists(nuevoExe));
            Assert.True(File.Exists(stateFile));
            Assert.True(Directory.Exists(pendingDir));
        }

        [Fact]
        public void AplicarConRollback_SinNuevoExe_NoTocaElOriginal()
        {
            string exeActual = Path.Combine(_tempDir, "Visor.exe");
            string stateDir = Path.Combine(_tempDir, "STM_actualizar");
            Directory.CreateDirectory(stateDir);
            string nuevoExe = Path.Combine(stateDir, "update-pending", "no_existe.exe");

            File.WriteAllText(exeActual, "BINARIO_ORIGINAL_V1");

            bool resultado = UpdateApplier.AplicarConRollback(exeActual, nuevoExe, stateDir);

            Assert.False(resultado);
            Assert.Equal("BINARIO_ORIGINAL_V1", File.ReadAllText(exeActual));
            Assert.False(File.Exists(exeActual + ".old"));
        }
    }
}
