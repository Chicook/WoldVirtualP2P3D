using System;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D.Services
{
    /// <summary>
    /// Gestiona el ciclo de vida del Servidor Oficial de Cuentas y Blockchain (STM_BKCH)
    /// en el puerto 8545. LucIA 3D y el visor consumen este servidor para alta de cuentas,
    /// minado de bloques inmutables y validación de originalidad de avatar.
    /// </summary>
    public class ServidorBlockchainOficial : IDisposable
    {
        private const string SlotPid = "servidor-blockchain";
        public const int PuertoPorDefecto = 8545;

        private Process? _proceso;
        private readonly int _puerto;
        private readonly HttpClient _http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(2));
        private readonly SemaphoreSlim _inicio = new(1, 1);
        private CancellationTokenSource? _ctsSupervisor;
        private Task? _tareaSupervisor;

        public bool EstaEnLinea { get; private set; }
        public int TotalBloques { get; private set; }
        public string? UltimoError { get; private set; }
        public string UrlServidor => $"http://127.0.0.1:{_puerto}";

        /// <summary>
        /// Numero de relanzamientos consecutivos del supervisor. Acota el bucle
        /// cuando el script falla de forma repetida (p. ej. ledger corrupto).
        /// </summary>
        private int _relanzamientosConsecutivos;

        public ServidorBlockchainOficial(int puerto = PuertoPorDefecto)
        {
            _puerto = puerto;
        }

        /// <summary>
        /// Comprueba si el servidor ya está activo o lo levanta si no lo está.
        /// </summary>
        public async Task<bool> IniciarAsync(CancellationToken ct = default)
        {
            if (Environment.GetEnvironmentVariable("WVP_DISABLE_BLOCKCHAIN") == "1")
            {
                VisorLog.Info("[Blockchain] Desactivado por WVP_DISABLE_BLOCKCHAIN=1.");
                return false;
            }
            // No basta con la bandera cacheada: el proceso Python pudo morir o
            // quedarse bloqueado. Verificar el puerto antes de devolver exito.
            if (EstaEnLinea && await ConsultarSaludAsync()) return true;

            // Varias llamadas del arranque (registro de eventos y entrada al mundo)
            // pueden coincidir; solo una debe sondear y lanzar el proceso.
            await _inicio.WaitAsync(ct);
            try
            {
                if (EstaEnLinea && await ConsultarSaludAsync()) return true;

                // 1. Salud primero: si ya responde, no se toca ningún proceso.
                if (await ConsultarSaludConEsperaAsync(ct))
                {
                    UltimoError = null;
                    VisorLog.Info($"[Blockchain] Servidor oficial ya activo en {UrlServidor} (Bloques: {TotalBloques})");
                    return true;
                }

                // 2. Solo sin respuesta se limpian huérfanos de ejecuciones previas
                LimpiarHuerfano();

                // 3. Localizar python y script oficial
                string? pyExe = BuscarPython();
                if (string.IsNullOrEmpty(pyExe) || !File.Exists(pyExe))
                {
                    UltimoError = "No se localizó el intérprete de Python para arrancar el servidor blockchain.";
                    VisorLog.Error($"[Blockchain] {UltimoError}");
                    return false;
                }

                string? scriptPath = BuscarScriptServidor();
                if (string.IsNullOrEmpty(scriptPath) || !File.Exists(scriptPath))
                {
                    // Otra instancia pudo levantarlo mientras se buscaba el script:
                    // el puerto manda sobre la ruta.
                    if (await ConsultarSaludConEsperaAsync(ct))
                    {
                        UltimoError = null;
                        VisorLog.Info($"[Blockchain] Servidor oficial activo en {UrlServidor} (levantado por otra instancia).");
                        return true;
                    }
                    UltimoError = $"No se encontró el script del servidor oficial ({scriptPath ?? "nulo"}).";
                    VisorLog.Error($"[Blockchain] {UltimoError}");
                    return false;
                }

                string logDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WoldVirtualP2P3D");
                Directory.CreateDirectory(logDir);
                string logFile = Path.Combine(logDir, "servidor_oficial.log");

                try
                {
                    // El servidor se lanza DESACOPLADO del visor (sin tuberias
                    // heredadas): si el visor se cierra, el Python no recibe un
                    // pipe roto y la blockchain sigue viva y disponible. Su
                    // salida va al fichero de registro, que es el mismo que se
                    // puede leer luego.
                    var psi = new ProcessStartInfo
                    {
                        FileName = pyExe,
                        Arguments = $"\"{scriptPath}\" --puerto {_puerto} --sin-cuota-ubicacion --log \"{logFile}\"",
                        WorkingDirectory = Path.GetDirectoryName(scriptPath) ?? "",
                        UseShellExecute = false,
                        CreateNoWindow = true,
                        WindowStyle = ProcessWindowStyle.Hidden,
                        RedirectStandardOutput = false,
                        RedirectStandardError = false
                    };

                    VisorLog.Info($"[Blockchain] Arrancando servidor oficial: {psi.FileName} {psi.Arguments}");
                    _proceso = Process.Start(psi);

                    if (_proceso != null && !_proceso.HasExited)
                    {
                        TunnelProcessRegistry.Persistir(SlotPid, _proceso.Id);

                        // El primer arranque en un equipo nuevo puede tardar en importar
                        // numpy/SBSTM; esperar hasta 30 segundos a que responda /status.
                        for (int i = 0; i < 60; i++)
                        {
                            if (ct.IsCancellationRequested) break;
                            await Task.Delay(500, ct);

                            if (await ConsultarSaludAsync())
                            {
                                EstaEnLinea = true;
                                VisorLog.Info($"[Blockchain] Servidor oficial listo en {UrlServidor} (Bloques: {TotalBloques})");
                                return true;
                            }

                            if (_proceso.HasExited)
                            {
                                UltimoError = $"El proceso de Python terminó prematuramente (código: {_proceso.ExitCode}).";
                                VisorLog.Error($"[Blockchain] {UltimoError}");
                                return false;
                            }
                        }
                    }
                }
                catch (Exception ex)
                {
                    UltimoError = $"Error al lanzar el servidor oficial: {ex.Message}";
                    VisorLog.Error($"[Blockchain] {UltimoError}");
                    return false;
                }

                EstaEnLinea = await ConsultarSaludConEsperaAsync(ct);
                return EstaEnLinea;
            }
            finally
            {
                _inicio.Release();
            }
        }

        /// <summary>
        /// Sondea /status con reintentos cortos: el servidor puede estar ocupado
        /// minando o atendiendo otra petición en el instante de la comprobación.
        /// </summary>
        private async Task<bool> ConsultarSaludConEsperaAsync(CancellationToken ct)
        {
            for (int intento = 0; intento < 3; intento++)
            {
                if (await ConsultarSaludAsync()) return true;
                if (intento < 2)
                {
                    try { await Task.Delay(400, ct); }
                    catch (OperationCanceledException) { return false; }
                }
            }
            return false;
        }

        /// <summary>
        /// Subrutina de persistencia: vigila el servidor oficial y lo vuelve a
        /// levantar si se cae, para que la blockchain local permanezca encendida
        /// y disponible aunque el visor se cierre o el script falle.
        ///
        /// El servidor se lanza desacoplado (sin tuberias heredadas), de modo que
        /// sobrevive al cierre del visor; esta subrutina cubre el otro caso: que
        /// el proceso muera por un error propio.
        /// </summary>
        /// <param name="intervaloSegundos">Periodo de vigilancia.</param>
        /// <param name="maxRelanzamientos">Tope de relanzamientos consecutivos sin respuesta.</param>
        /// <remarks>
        /// Spanish: Subrutina de persistencia que vigila el servidor oficial y lo
        /// vuelve a levantar si se cae, con backoff y tope de relanzamientos.
        /// 
        /// English: Persistence routine that watches the official server and brings
        /// it back up if it dies, with backoff and a relaunch cap.
        /// </remarks>
        public void IniciarSupervisor(int intervaloSegundos = 5, int maxRelanzamientos = 5)
        {
            if (_tareaSupervisor != null && !_tareaSupervisor.IsCompleted) return;

            _ctsSupervisor?.Dispose();
            _ctsSupervisor = new CancellationTokenSource();
            CancellationToken ct = _ctsSupervisor.Token;

            _tareaSupervisor = Task.Run(async () =>
            {
                while (!ct.IsCancellationRequested)
                {
                    try { await Task.Delay(TimeSpan.FromSeconds(intervaloSegundos), ct); }
                    catch (OperationCanceledException) { break; }

                    if (ct.IsCancellationRequested) break;
                    if (await ConsultarSaludAsync())
                    {
                        _relanzamientosConsecutivos = 0;
                        continue;
                    }

                    // El servidor no responde: se relevanta. El backoff evita un
                    // bucle de relanzamientos si el script falla siempre.
                    if (_relanzamientosConsecutivos >= maxRelanzamientos)
                    {
                        VisorLog.Error(
                            $"[Blockchain] Se abandona el supervisor tras {_relanzamientosConsecutivos} " +
                            $"reintentos sin respuesta en {UrlServidor}. {UltimoError ?? "sin detalle"}");
                        break;
                    }

                    _relanzamientosConsecutivos++;
                    int espera = Math.Min(30, 2 * _relanzamientosConsecutivos);
                    VisorLog.Warn(
                        $"[Blockchain] El servidor oficial no responde; se relanza " +
                        $"(intento {_relanzamientosConsecutivos}, espera {espera}s).");
                    try { await Task.Delay(TimeSpan.FromSeconds(espera), ct); }
                    catch (OperationCanceledException) { break; }
                    if (ct.IsCancellationRequested) break;

                    await IniciarAsync(ct);
                }
            }, ct);
        }

        /// <summary>Detiene la subrutina de persistencia (no apaga el servidor).</summary>
        public void DetenerSupervisor()
        {
            try { _ctsSupervisor?.Cancel(); } catch { }
            _ctsSupervisor?.Dispose();
            _ctsSupervisor = null;
            _tareaSupervisor = null;
        }

        public async Task<bool> ConsultarSaludAsync()
        {
            try
            {
                var resp = await _http.GetAsync($"{UrlServidor}/status", HttpCompletionOption.ResponseHeadersRead);
                if (resp.IsSuccessStatusCode)
                {
                    string json = await HttpClientesVisor.LeerTextoAcotado(
                        _http, resp, LimitesEntrada.MaxCuerpoApi);
                    using var doc = LimitesEntrada.ParsearJson(json);
                    if (doc.RootElement.TryGetProperty("total_bloques", out var tb))
                    {
                        TotalBloques = tb.GetInt32();
                    }
                    EstaEnLinea = true;
                    return true;
                }
            }
            catch
            {
                // Puerto cerrado o timeout
            }

            EstaEnLinea = false;
            return false;
        }

        /// <summary>
        /// Deja el servidor oficial ENCENDIDO. La blockchain local es un
        /// servicio persistente: sobrevive al cierre del visor para que el
        /// ledger y el puerto 8545 sigan disponibles, y el supervisor vuelve a
        /// levantarlo si se cae. Use <see cref="DetenerDefinitivo"/> para
        /// apagarlo de verdad.
        /// </summary>
        /// <remarks>
        /// Spanish: Deja el servidor oficial encendido (servicio persistente).
        /// English: Leaves the official server running (persistent service).
        /// </remarks>
        public void Detener()
        {
            DetenerSupervisor();
            try
            {
                if (_proceso != null && !_proceso.HasExited)
                    VisorLog.Info(
                        "[Blockchain] El servidor oficial sigue encendido: la blockchain local " +
                        "es persistente y queda disponible en el puerto.");
            }
            catch (Exception ex)
            {
                VisorLog.Error("ServidorBlockchainOficial: error al soltar el servidor", ex);
            }
            finally
            {
                _proceso = null;
                EstaEnLinea = false;
            }
        }

        /// <summary>
        /// Apaga de verdad el servidor oficial (apagado explicito del servicio).
        /// </summary>
        public void DetenerDefinitivo()
        {
            DetenerSupervisor();
            try
            {
                if (_proceso != null && !_proceso.HasExited)
                {
                    VisorLog.Info("[Blockchain] Deteniendo servidor oficial...");
                    _proceso.Kill(entireProcessTree: true);
                    _proceso.WaitForExit(3000);
                }
            }
            catch { /* intencional: detención del servidor best-effort */ }
            finally
            {
                _proceso = null;
                TunnelProcessRegistry.Olvidar(SlotPid);
                EstaEnLinea = false;
            }
        }

        private static void LimpiarHuerfano()
        {
            try
            {
                string carp = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D");
                string arch = Path.Combine(carp, $"tunnel-{SlotPid}.pid");
                if (!File.Exists(arch)) return;

                string txt = File.ReadAllText(arch).Trim();
                TunnelProcessRegistry.Olvidar(SlotPid);

                var partes = txt.Split('|');
                if (partes.Length >= 1 && int.TryParse(partes[0], out int pid))
                {
                    var p = Process.GetProcessById(pid);
                    if (p.ProcessName.ToLowerInvariant().Contains("python"))
                    {
                        p.Kill(entireProcessTree: true);
                    }
                }
            }
            catch { /* intencional: limpieza de huérfano best-effort */ }
        }

        /// <summary>
        /// ES: Localiza el intérprete de Python priorizando el entorno aislado en .dev/.python.
        /// EN: Locates the Python interpreter, prioritizing the isolated environment in .dev/.python.
        /// </summary>
        private static string? BuscarPython()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string projectDir = GodotConfig.GetProjectPath();
            string? srcDir = Directory.GetParent(Directory.GetParent(projectDir)?.FullName ?? "")?.FullName;
            string? construccionDir = srcDir != null ? Directory.GetParent(Directory.GetParent(srcDir)?.FullName ?? "")?.FullName : null;

            string[] candidatos =
            {
                // 1. ES: Entorno Python aislado en CONTRUCCION/.dev/.python
                //    EN: Isolated Python environment in CONTRUCCION/.dev/.python
                construccionDir != null ? Path.Combine(construccionDir, ".dev", ".python", "python.exe") : "",
                Path.GetFullPath(Path.Combine(baseDir, "..", "..", "..", "..", "..", ".dev", ".python", "python.exe")),
                // 2. Python embebido en LC_STM (árbol activo y archivo de versiones)
                GodotConfig.GetPythonExePath() ?? "",
                srcDir != null ? Path.Combine(srcDir, "LC_STM", "python", "python.exe") : "",
                Path.GetFullPath(Path.Combine(baseDir, "..", "..", "..", "LC_STM", "python", "python.exe")),
                Path.GetFullPath(Path.Combine(baseDir, "..", "..", "..", "..", "LC_STM", "python", "python.exe")),
                Path.Combine(baseDir, "LC_STM", "python", "python.exe"),
                Path.Combine(baseDir, "python", "python.exe"),
                Environment.GetEnvironmentVariable("WVP_PYTHON") ?? "",
                @"C:\Python314\python.exe",
                @"C:\Python313\python.exe",
                @"C:\Python312\python.exe",
                @"C:\Python311\python.exe",
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python", "Python313", "python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python", "Python312", "python.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "Python", "Python311", "python.exe"),
            };

            foreach (var c in candidatos)
            {
                if (!string.IsNullOrWhiteSpace(c) && File.Exists(c))
                    return c;
            }

            // Buscar en PATH del sistema
            try
            {
                var p = Process.Start(new ProcessStartInfo
                {
                    FileName = "where",
                    Arguments = "python",
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    CreateNoWindow = true
                });
                if (p != null)
                {
                    string salida = p.StandardOutput.ReadLine() ?? "";
                    p.WaitForExit(1000);
                    if (!string.IsNullOrWhiteSpace(salida) && File.Exists(salida))
                        return salida;
                }
            }
            catch { /* intencional: búsqueda en PATH opcional; sin python se sigue */ }

            return null;
        }

        private static string? BuscarScriptServidor()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string projectDir = GodotConfig.GetProjectPath();
            string? srcDir = Directory.GetParent(Directory.GetParent(projectDir)?.FullName ?? "")?.FullName;

            var candidatos = new List<string>
            {
                // Rutas.json fija el servidor en STM_BKCH\stm_bkch1 desde la reorganización
                srcDir != null ? Path.Combine(srcDir, "STM_BKCH", "stm_bkch1", "servidor_oficial.py") : "",
                srcDir != null ? Path.Combine(srcDir, "STM_BKCH", "servidor_oficial.py") : "",
                Path.GetFullPath(Path.Combine(baseDir, "..", "..", "..", "STM_BKCH", "servidor_oficial.py")),
                Path.GetFullPath(Path.Combine(baseDir, "..", "..", "..", "..", "STM_BKCH", "servidor_oficial.py")),
                Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "STM_BKCH", "servidor_oficial.py"),
                Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "servidor_oficial.py")
            };
            foreach (string src in GodotConfig.SrcCandidatos())
            {
                candidatos.Add(Path.Combine(src, "STM_BKCH", "stm_bkch1", "servidor_oficial.py"));
                candidatos.Add(Path.Combine(src, "STM_BKCH", "servidor_oficial.py"));
            }

            // El exe descargado de GitHub es un único archivo y no trae STM_BKCH
            // al lado. El runtime de LucIA embebe el cierre mínimo de la blockchain
            // bajo src/ y usa su Python aislado.
            candidatos.Add(Path.Combine(AppExtractor.LuciaDir, "src", "STM_BKCH", "stm_bkch1", "servidor_oficial.py"));
            candidatos.Add(Path.Combine(AppExtractor.LuciaDir, "src", "STM_BKCH", "servidor_oficial.py"));

            foreach (var c in candidatos)
            {
                if (!string.IsNullOrWhiteSpace(c) && File.Exists(c))
                    return c;
            }

            return null;
        }

        public void Dispose()
        {
            // Detener() deja el servidor oficial ENCENDIDO (servicio persistente):
            // la blockchain local sobrevive al cierre del visor.
            Detener();
            _http.Dispose();
            _inicio.Dispose();
        }
    }
}
