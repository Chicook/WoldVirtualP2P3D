using System;
using Visor3D.Services;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using Visor3D.Seguridad.Blindaje;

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
    ///
    /// Postura de seguridad (fail-closed):
    ///   · Antes de lanzar nada se revalida el estado: <c>apply=true</c>, digest
    ///     SHA-256 bien formado, nombre de asset seguro y confinado en el
    ///     directorio pendiente.
    ///   · Se rehashea el binario pendiente y se compara con el digest guardado:
    ///     un fichero manipulado entre la descarga y la aplicacion se rechaza.
    ///   · Se comprueba que no hay puntos de reparseo en la ruta.
    ///   · Las rutas que se interpolan en el <c>.bat</c> se validan contra
    ///     metacaracteres de cmd (<see cref="ProcesoSeguro"/>).
    ///   · El script se escribe en un temporal y se renombra de forma atomica.
    /// </summary>
    /// <remarks>
    /// Spanish: Aplica la actualizacion descargada mediante un script por lotes.
    /// Fail-closed: revalida el estado, rehashea el binario pendiente, comprueba
    /// que no hay reparseo y sanea las rutas que se interpolan en el .bat.
    /// 
    /// English: Applies the downloaded update through a batch script. Fail-closed:
    /// it revalidates the state, rehashes the pending binary, checks for reparse
    /// points and sanitizes the paths interpolated into the .bat.
    /// </remarks>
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
                // Validación fail-closed: estado, nombre de asset, confinamiento y
                // rehash SHA-256 del binario pendiente contra state.json.
                if (!ValidarPendienteParaAplicar(StateFile, PendingDir, out string nuevoExe, out _))
                    return false;

                // Ruta del ejecutable en curso (funciona también en single-file).
                string exeActual = currentExePath ?? Environment.ProcessPath ?? "";
                if (string.IsNullOrWhiteSpace(exeActual) || !File.Exists(exeActual))
                    return false;
                exeActual = Path.GetFullPath(exeActual);
                if (RutasSeguras.TienePuntoReparseo(exeActual)) return false;

                Directory.CreateDirectory(BaseDir);
                if (RutasSeguras.TienePuntoReparseo(BaseDir)) return false;

                string bat = Path.Combine(BaseDir, "apply-pending.bat");
                if (!ValidarRutasScript(exeActual, nuevoExe, BaseDir, bat)) return false;

                string script = ConstruirScript(exeActual, nuevoExe, Environment.ProcessId);
                string batTmp = bat + ".tmp";
                File.WriteAllText(batTmp, script);
                File.Move(batTmp, bat, overwrite: true);

                var psi = ProcesoSeguro.CrearBatch(bat, BaseDir);
                Process.Start(psi);
                return true;
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return false; }
        }

        /// <summary>
        /// Comprueba el estado y el binario pendiente sin lanzar el actualizador.
        /// Expuesto para pruebas deterministas: exige apply=true, asset .exe seguro
        /// confinado en el directorio pendiente, sin puntos de reparseo y con
        /// SHA-256 coincidente con el guardado.
        /// </summary>
        internal static bool ValidarPendienteParaAplicar(
            string stateFile, string pendingDir, out string nuevoExe, out string error)
        {
            nuevoExe = "";
            error = "";
            try
            {
                if (!File.Exists(stateFile))
                {
                    error = "sin estado pendiente";
                    return false;
                }
                if (!Directory.Exists(pendingDir))
                {
                    error = "sin directorio pendiente";
                    return false;
                }
                if (RutasSeguras.TienePuntoReparseo(stateFile) ||
                    RutasSeguras.TienePuntoReparseo(pendingDir))
                {
                    error = "ruta con punto de reparseo";
                    return false;
                }

                string texto;
                using (var fs = new FileStream(stateFile, FileMode.Open, FileAccess.Read, FileShare.Read))
                {
                    texto = LimitesEntrada.LeerTextoAcotado(fs, 64 * 1024);
                }

                using var doc = LimitesEntrada.ParsearJson(texto, 64 * 1024);
                var raiz = doc.RootElement;
                if (!LimitesEntrada.EsObjetoJson(raiz))
                {
                    error = "estado no es un objeto JSON";
                    return false;
                }
                if (!raiz.TryGetProperty("apply", out var apply) || apply.ValueKind != JsonValueKind.True)
                {
                    error = "apply no activo";
                    return false;
                }
                if (!raiz.TryGetProperty("sha256", out var shaProp) ||
                    shaProp.ValueKind != JsonValueKind.String)
                {
                    error = "sha256 ausente";
                    return false;
                }
                string sha = (shaProp.GetString() ?? "").Trim().ToLowerInvariant();
                if (!CriptoSegura.EsTokenHex(sha, 32))
                {
                    error = "sha256 mal formado";
                    return false;
                }
                if (!raiz.TryGetProperty("asset", out var assetProp) ||
                    assetProp.ValueKind != JsonValueKind.String)
                {
                    error = "asset ausente";
                    return false;
                }
                string asset = (assetProp.GetString() ?? "").Trim();
                if (!RutasSeguras.EsNombreArchivoSeguro(asset) ||
                    !asset.EndsWith(".exe", StringComparison.OrdinalIgnoreCase))
                {
                    error = "nombre de asset inválido";
                    return false;
                }

                string destino = RutasSeguras.CombinarBajoRaiz(pendingDir, asset);
                if (!File.Exists(destino))
                {
                    error = "binario pendiente inexistente";
                    return false;
                }
                if (RutasSeguras.TienePuntoReparseo(destino))
                {
                    error = "binario pendiente con punto de reparseo";
                    return false;
                }
                var info = new FileInfo(destino);
                if (info.Length <= 0 || info.Length > LimitesEntrada.MaxDescargaActualizacion)
                {
                    error = "tamaño de binario pendiente fuera de límites";
                    return false;
                }

                string? hash = CriptoSegura.Sha256ArchivoHex(destino);
                if (hash == null || !CriptoSegura.HashHexIgual(hash, sha))
                {
                    error = "SHA-256 del binario pendiente no coincide";
                    return false;
                }

                nuevoExe = destino;
                return true;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }
        }

        internal static bool ValidarRutasScript(
            string exeActual, string nuevoExe, string baseDir, string bat)
        {
            return ProcesoSeguro.EsRutaBatchSegura(exeActual) &&
                   ProcesoSeguro.EsRutaBatchSegura(nuevoExe) &&
                   ProcesoSeguro.EsRutaBatchSegura(baseDir) &&
                   ProcesoSeguro.EsRutaBatchSegura(bat);
        }

        /// <summary>
        /// Ejecuta el reemplazo transaccional en disco con respaldo (.old),
        /// verificación posterior, restauración ante fallo (restore-on-failure)
        /// y limpieza de residuos únicamente tras verificar éxito (cleanup-after-verify).
        /// Expuesto para pruebas deterministas del flujo transaccional.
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
