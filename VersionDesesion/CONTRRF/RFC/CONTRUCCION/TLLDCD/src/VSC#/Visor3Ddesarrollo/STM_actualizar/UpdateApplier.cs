using System;
using Visor3D.Services;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;

namespace Visor3D.Update
{
    /// <summary>
    /// Aplica la actualización descargada. Como el visor se distribuye como un
    /// ÚNICO .exe, no puede sobrescribirse a sí mismo mientras se ejecuta. La
    /// técnica segura en Windows es delegar en un script por lotes que:
    ///   1) espera a que el proceso actual termine,
    ///   2) sustituye el binario (con REINTENTOS para evitar "Access Denied"),
    ///   3) relanza el visor ya actualizado,
    ///   4) se autodestruye.
    /// Esto evita cualquier problema de bloqueo de archivo o de permisos.
    /// </summary>
    public static class UpdateApplier
    {
        private static readonly string BaseDir =
            Path.Combine(AppContext.BaseDirectory, "STM_actualizar");

        private static string StateFile => Path.Combine(BaseDir, "state.json");
        private static string PendingDir => Path.Combine(BaseDir, "update-pending");

        /// <summary>
        /// Si hay una actualización pendiente marcada como "apply", arranca el
        /// script de reemplazo y devuelve true. El llamador debe cerrar la app
        /// inmediatamente después para liberar el .exe.
        /// </summary>
        public static bool ApplyPendingUpdate(string? currentExePath = null)
        {
            try
            {
                if (!File.Exists(StateFile)) return false;

                // Sólo se aplica si el estado lo indica explícitamente y sus datos
                // identifican el mismo binario verificado que dejó la descarga.
                string nombreAsset;
                string hashEsperado;
                long tamanoEsperado;
                using (var doc = JsonDocument.Parse(File.ReadAllText(StateFile)))
                {
                    if (!doc.RootElement.TryGetProperty("apply", out var apply) || !apply.GetBoolean())
                        return false;
                    if (!doc.RootElement.TryGetProperty("asset", out var asset))
                        return false;
                    nombreAsset = asset.GetString() ?? "";
                    if (string.IsNullOrWhiteSpace(nombreAsset) ||
                        !string.Equals(Path.GetFileName(nombreAsset), nombreAsset, StringComparison.Ordinal) ||
                        !nombreAsset.EndsWith(".exe", StringComparison.OrdinalIgnoreCase) ||
                        nombreAsset.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
                        return false;
                    if (!doc.RootElement.TryGetProperty("sha256", out var hash))
                        return false;
                    hashEsperado = hash.GetString() ?? "";
                    if (hashEsperado.Length != 64)
                        return false;
                    foreach (char digito in hashEsperado)
                        if (!Uri.IsHexDigit(digito)) return false;
                    if (!doc.RootElement.TryGetProperty("size", out var size) || !size.TryGetInt64(out tamanoEsperado) || tamanoEsperado <= 0)
                        return false;
                }

                if (!Directory.Exists(PendingDir)) return false;
                string pendingRoot = Path.GetFullPath(PendingDir);
                string nuevoExe = Path.GetFullPath(Path.Combine(pendingRoot, nombreAsset));
                string pendingPrefix = Path.EndsInDirectorySeparator(pendingRoot)
                    ? pendingRoot
                    : pendingRoot + Path.DirectorySeparatorChar;
                if (!nuevoExe.StartsWith(pendingPrefix, StringComparison.OrdinalIgnoreCase) || !File.Exists(nuevoExe))
                    return false;

                var info = new FileInfo(nuevoExe);
                if (info.Length != tamanoEsperado) return false;
                using (var stream = File.OpenRead(nuevoExe))
                {
                    string hashReal = Convert.ToHexString(SHA256.HashData(stream));
                    if (!hashReal.Equals(hashEsperado, StringComparison.OrdinalIgnoreCase)) return false;
                }

                // Ruta del ejecutable en curso (funciona también en single-file).
                string exeActual = currentExePath ?? Environment.ProcessPath ?? "";
                if (string.IsNullOrWhiteSpace(exeActual) || !File.Exists(exeActual))
                    return false;

                string bat = Path.Combine(BaseDir, "apply-pending.bat");
                File.WriteAllText(bat, ConstruirScript(exeActual, nuevoExe, Environment.ProcessId));

                var psi = new ProcessStartInfo
                {
                    FileName = bat,
                    UseShellExecute = true,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden,
                    WorkingDirectory = BaseDir
                };
                Process.Start(psi);
                return true;
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return false; }
        }

        /// <summary>
        /// Ejecuta el reemplazo transaccional en disco con respaldo (.old),
        /// verificación posterior, restauración ante fallo (restore-on-failure)
        /// y limpieza de residuos únicamente tras verificar éxito (cleanup-after-verify).
        /// </summary>
        internal static bool AplicarConRollback(
            string exeActual,
            string nuevoExe,
            string stateDir,
            Func<string, bool>? verificador = null)
        {
            if (string.IsNullOrWhiteSpace(exeActual) || !File.Exists(exeActual))
                return false;
            if (string.IsNullOrWhiteSpace(nuevoExe) || !File.Exists(nuevoExe))
                return false;

            string backupPath = exeActual + ".old";
            bool respaldado = false;

            try
            {
                if (File.Exists(backupPath))
                    File.Delete(backupPath);

                File.Move(exeActual, backupPath);
                respaldado = true;

                File.Copy(nuevoExe, exeActual, overwrite: true);

                bool verificado = verificador != null
                    ? verificador(exeActual)
                    : File.Exists(exeActual) && new FileInfo(exeActual).Length > 0;

                if (!verificado)
                {
                    RestaurarDesdeRespaldo(exeActual, backupPath);
                    return false;
                }

                // Cleanup-after-verify: solo tras verificación exitosa
                LimpiarResiduos(backupPath, nuevoExe, stateDir);
                return true;
            }
            catch
            {
                if (respaldado)
                    RestaurarDesdeRespaldo(exeActual, backupPath);
                return false;
            }
        }

        private static void RestaurarDesdeRespaldo(string exeActual, string backupPath)
        {
            try
            {
                if (File.Exists(backupPath))
                {
                    if (File.Exists(exeActual))
                        File.Delete(exeActual);
                    File.Move(backupPath, exeActual);
                }
            }
            catch
            {
                // Best-effort restore
            }
        }

        private static void LimpiarResiduos(string backupPath, string nuevoExe, string stateDir)
        {
            try { if (File.Exists(backupPath)) File.Delete(backupPath); } catch { }
            try { if (File.Exists(nuevoExe)) File.Delete(nuevoExe); } catch { }
            try
            {
                string pendingDir = Path.Combine(stateDir, "update-pending");
                if (Directory.Exists(pendingDir))
                    Directory.Delete(pendingDir, recursive: true);
            }
            catch { }
            try
            {
                string stateFile = Path.Combine(stateDir, "state.json");
                if (File.Exists(stateFile))
                    File.Delete(stateFile);
            }
            catch { }
        }

        /// <summary>
        /// Ejecuta el reemplazo transaccional en disco con respaldo (.old),
        /// verificación posterior, restauración ante fallo (restore-on-failure)
        /// y limpieza de residuos únicamente tras verificar éxito (cleanup-after-verify).
        /// </summary>
        internal static bool AplicarConRollback(
            string exeActual,
            string nuevoExe,
            string stateDir,
            Func<string, bool>? verificador = null)
        {
            if (string.IsNullOrWhiteSpace(exeActual) || !File.Exists(exeActual))
                return false;
            if (string.IsNullOrWhiteSpace(nuevoExe) || !File.Exists(nuevoExe))
                return false;

            string backupPath = exeActual + ".old";
            bool respaldado = false;

            try
            {
                if (File.Exists(backupPath))
                    File.Delete(backupPath);

                File.Move(exeActual, backupPath);
                respaldado = true;

                File.Copy(nuevoExe, exeActual, overwrite: true);

                bool verificado = verificador != null
                    ? verificador(exeActual)
                    : File.Exists(exeActual) && new FileInfo(exeActual).Length > 0;

                if (!verificado)
                {
                    RestaurarDesdeRespaldo(exeActual, backupPath);
                    return false;
                }

                // Cleanup-after-verify: solo tras verificación exitosa
                LimpiarResiduos(backupPath, nuevoExe, stateDir);
                return true;
            }
            catch
            {
                if (respaldado)
                    RestaurarDesdeRespaldo(exeActual, backupPath);
                return false;
            }
        }

        private static void RestaurarDesdeRespaldo(string exeActual, string backupPath)
        {
            try
            {
                if (File.Exists(backupPath))
                {
                    if (File.Exists(exeActual))
                        File.Delete(exeActual);
                    File.Move(backupPath, exeActual);
                }
            }
            catch
            {
                // Best-effort restore
            }
        }

        private static void LimpiarResiduos(string backupPath, string nuevoExe, string stateDir)
        {
            try { if (File.Exists(backupPath)) File.Delete(backupPath); } catch { }
            try { if (File.Exists(nuevoExe)) File.Delete(nuevoExe); } catch { }
            try
            {
                string pendingDir = Path.Combine(stateDir, "update-pending");
                if (Directory.Exists(pendingDir))
                    Directory.Delete(pendingDir, recursive: true);
            }
            catch { }
            try
            {
                string stateFile = Path.Combine(stateDir, "state.json");
                if (File.Exists(stateFile))
                    File.Delete(stateFile);
            }
            catch { }
        }

        /// <summary>
        /// Genera el .bat de reemplazo. Nada de elevar privilegios: el visor es
        /// portable (se ejecuta desde una carpeta con permiso de escritura), por
        /// lo que basta con reintentar hasta que el .exe quede desbloqueado.
        /// La espera se hace por PID (preciso) y no por nombre de imagen.
        /// Incluye restauración automática (restore-on-failure) y limpieza solo
        /// tras verificar la presencia del nuevo binario (cleanup-after-verify).
        /// </summary>
        internal static string ConstruirScript(string exeActual, string nuevoExe, int pid, string? stateDirOverride = null)
        {
            string exeDir = Path.GetDirectoryName(exeActual) ?? ".";
            string stateDir = stateDirOverride ?? BaseDir;

            return $$"""
                @echo off
                setlocal enabledelayedexpansion
                title Wold Virtual P2P 3D - Actualizador

                set "PID={{pid}}"
                set "EXE={{exeActual}}"
                set "EXEDIR={{exeDir}}"
                set "NEWEXE={{nuevoExe}}"
                set "STATEDIR={{stateDir}}"
                set "COPY_OK=0"

                rem --- 1) Esperar a que el visor principal termine (por PID, max ~120 s) ---
                set /a WAIT=0
                :wait_exit
                tasklist /FI "PID eq %PID%" 2>NUL | find /I "%PID%" >NUL
                if not errorlevel 1 (
                    timeout /t 1 /nobreak >NUL
                    set /a WAIT+=1
                    if !WAIT! LSS 120 goto wait_exit
                )
                timeout /t 2 /nobreak >NUL

                rem --- 2) Respaldar el binario actual y colocar el nuevo ---
                if exist "%EXE%.old" del /f /q "%EXE%.old" >NUL 2>&1
                set /a TRY=0
                :retry_rename
                move /Y "%EXE%" "%EXE%.old" >NUL 2>&1
                if errorlevel 1 (
                    set /a TRY+=1
                    if !TRY! LSS 20 (
                        timeout /t 1 /nobreak >NUL
                        goto retry_rename
                    )
                    goto rollback
                )
                set /a TRY=0
                :retry_copy
                copy /Y "%NEWEXE%" "%EXE%" >NUL 2>&1
                if not errorlevel 1 (
                    set "COPY_OK=1"
                    goto verify_copy
                )
                set /a TRY+=1
                if !TRY! LSS 20 (
                    timeout /t 1 /nobreak >NUL
                    goto retry_copy
                )

                :verify_copy
                if "!COPY_OK!"=="1" if exist "%EXE%" goto cleanup_after_verify

                :rollback
                rem --- Restore-on-failure: restaurar respaldo original ---
                if exist "%EXE%.old" (
                    if exist "%EXE%" del /f /q "%EXE%" >NUL 2>&1
                    move /Y "%EXE%.old" "%EXE%" >NUL 2>&1
                )
                goto relaunch

                :cleanup_after_verify
                rem --- 3) Limpieza de residuos solo tras verificar el nuevo binario ---
                if exist "%EXE%.old" del /f /q "%EXE%.old" >NUL 2>&1
                del /f /q "%NEWEXE%" >NUL 2>&1
                rd /s /q "%STATEDIR%\update-pending" >NUL 2>&1
                del /f /q "%STATEDIR%\state.json" >NUL 2>&1

                :relaunch
                rem --- 4) Relanzar el visor ---
                if exist "%EXE%" start "" /D "%EXEDIR%" "%EXE%"

                rem --- 5) Autodestruccion del script ---
                (goto) 2>nul & del "%~f0"
                """;
        }
    }
}
