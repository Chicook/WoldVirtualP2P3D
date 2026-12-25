using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Reflection;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Seguridad.SMTPLC;

namespace Visor3D.Services
{
    /// <summary>
    /// Prueba de arranque previa a publicar (<c>--startup-selftest</c>). Comprueba,
    /// sin abrir ventana, lo que rompe una release: recursos embebidos, extracción
    /// del runtime, marcador de versión, portal WebNodo y arranque real del motor
    /// con el PCK. Escribe el resultado en logs\arranque-selftest.log y devuelve
    /// 0 sólo si todo pasa.
    /// </summary>
    public static class StartupSelfTest
    {
        public static int Run()
        {
            var salida = new StringBuilder();
            int fallos = 0;

            void Check(string nombre, bool ok, string detalle = "")
            {
                if (!ok) fallos++;
                string linea = $"[{(ok ? "OK" : "FALLO")}] {nombre}" +
                               (string.IsNullOrWhiteSpace(detalle) ? "" : $" — {detalle}");
                salida.AppendLine(linea);
                VisorLog.Info($"[arranque] {linea}");
            }

            try
            {
                var asm = Assembly.GetExecutingAssembly();
                var recursos = asm.GetManifestResourceNames();

                bool tieneMotor = Array.Exists(recursos, n => n.EndsWith("godot_exe.zip", StringComparison.OrdinalIgnoreCase));
                bool tieneVolatil = Array.Exists(recursos, n => n.EndsWith("actualizacion_volatil.zip", StringComparison.OrdinalIgnoreCase));
                bool tienePatch = Array.Exists(recursos, n => n.EndsWith("dao_patch.pck", StringComparison.OrdinalIgnoreCase));
                bool tienePck = Array.Exists(recursos, n => n.EndsWith("wvp3d.pck", StringComparison.OrdinalIgnoreCase));
                bool modoDelta = tienePatch;
                bool modoCompleto = tienePck && !tienePatch;
                bool tienePaqueteMundo = tienePatch || tieneVolatil || tienePck;
                string etiquetaPaquete = modoDelta ? "parche DAO" : (modoCompleto ? "mundo completo" : "paquete volátil");
                Check("Recursos embebidos (motor + " + etiquetaPaquete + ")",
                      tieneMotor && tienePaqueteMundo,
                      $"motor={tieneMotor} patch={tienePatch} pck={tienePck} volatil={tieneVolatil}");

                if (!tieneMotor || !tienePaqueteMundo)
                    return Cerrar(salida, fallos);

                AppExtractor.SilentErrors = true;
                bool extraido = AppExtractor.EnsureExtracted();
                Check("Extracción del runtime (motor)", extraido, AppExtractor.RuntimeDir);
                Check("Ejecutable del motor", File.Exists(AppExtractor.GodotExePath),
                      Tamano(AppExtractor.GodotExePath));

                if (modoDelta)
                {
                    Check("Parche DAO extraído", File.Exists(AppExtractor.DaoPatchPath), Tamano(AppExtractor.DaoPatchPath));
                    bool baseDisponible = DeltaPackManager.EnsureBasePackAvailable();
                    Check("Base original 2.8.6 disponible", baseDisponible,
                          baseDisponible ? Tamano(DeltaPackManager.BasePckPath) : DeltaPackManager.BasePckPath);
                }
                else if (modoCompleto)
                {
                    Check("Mundo completo extraído", File.Exists(AppExtractor.PckPath), Tamano(AppExtractor.PckPath));
                }
                else
                {
                    bool montado = Visor3D.CargaVolatil.VolatilePackage.EnsureReady();
                    string? pckVol = Visor3D.CargaVolatil.VolatilePackage.PckVolatilPath;
                    long tamPck = !string.IsNullOrEmpty(pckVol) && File.Exists(pckVol)
                        ? new FileInfo(pckVol).Length : 0;
                    Check("Paquete volátil montado (PCK en RAM)", montado && tamPck > 100L * 1024 * 1024,
                          $"pck={tamPck / 1048576.0:0.0} MiB");

                    Check("Configuración en RAM (cuenta)",
                          !string.IsNullOrWhiteSpace(Visor3D.CargaVolatil.VolatilePackage.CuentaJson), "");
                    Check("Configuración en RAM (sesión)",
                          !string.IsNullOrWhiteSpace(Visor3D.CargaVolatil.VolatilePackage.SesionYaml), "");
                }

                string marcador = Path.Combine(AppExtractor.RuntimeDir, ".extracted");
                string versionMarcador = File.Exists(marcador)
                    ? (File.ReadAllLines(marcador).FirstOrDefault()?.Trim() ?? "")
                    : "";
                Check("Marcador de versión", versionMarcador == AppExtractor.Version,
                      $"marcador='{versionMarcador}' esperado='{AppExtractor.Version}'");

                ComprobarPortal(Check);
                ComprobarDescubrimiento(Check);
                ComprobarUmbralVm(Check);
                ComprobarRecolector(Check);

                if (File.Exists(AppExtractor.GodotExePath))
                    ComprobarMotor(Check, modoDelta);
            }
            catch (Exception ex)
            {
                Check("Prueba de arranque", false, $"{ex.GetType().Name}: {ex.Message}");
            }

            return Cerrar(salida, fallos);
        }

        public static int RunLucia() => Task.Run(RunLuciaAsync).GetAwaiter().GetResult();

        private static async Task<int> RunLuciaAsync()
        {
            const int puerto = 18765;
            var salida = new StringBuilder();
            bool correcto = false;
            bool silentErrorsAnterior = AppExtractor.SilentErrors;
            int turnosCorrectos = 0, turnosConVoz = 0, turnosSinVoz = 0;
            string fase = "runtime embebido";

            void Registrar(string mensaje)
            {
                salida.AppendLine(mensaje);
                VisorLog.Info("[lucia-selftest] " + mensaje);
            }

            void Exigir(bool ok, string detalle)
            {
                if (!ok) throw new InvalidDataException(detalle);
                Registrar("[OK] " + detalle);
            }

            static string Texto(JsonElement evento, string campo) =>
                evento.TryGetProperty(campo, out var valor) && valor.ValueKind == JsonValueKind.String
                    ? valor.GetString() ?? "" : "";

            try
            {
                Registrar($"LucIA selftest: {DateTimeOffset.Now:O}; versión={AppExtractor.Version}; " +
                          $"EXE={Environment.ProcessPath}; build_id={typeof(AppExtractor).Assembly.ManifestModule.ModuleVersionId}");
                Exigir(AppExtractor.EmbebeLucia, "El EXE contiene el runtime de LucIA (sin recurrir al repositorio)");
                AppExtractor.SilentErrors = true;
                fase = "extracción normal";
                Exigir(AppExtractor.EnsureExtracted(), "Extracción normal: " + AppExtractor.RuntimeDir);
                string? python = GodotConfig.GetPythonExePath();
                Exigir(python == AppExtractor.LuciaPythonPath && File.Exists(python),
                    $"Python privado: resuelto={python ?? "no disponible"}; esperado={AppExtractor.LuciaPythonPath}");
                string directorio = Path.GetFullPath(AppExtractor.LuciaDir)
                    .TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
                string script = Path.GetFullPath(AppExtractor.LuciaScriptPath);
                Exigir(File.Exists(script) && script.StartsWith(directorio, StringComparison.OrdinalIgnoreCase),
                    "Servidor existente dentro de LuciaDir: " + script);

                fase = "puerto de prueba";
                Exigir(!IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners().Any(e => e.Port == puerto),
                    $"Puerto {puerto} libre; no se reutiliza un servidor preexistente");
                using (var servicio = new ServidorLucIAOficial(puerto))
                {
                    fase = "arranque de LucIA y diagnóstico Ollama (límite 120 s)";
                    Registrar("Ollama: " + ResumirLucia(Environment.GetEnvironmentVariable("LUCIA_OLLAMA_URL")
                        ?? "http://127.0.0.1:11434"));
                    using (var inicio = new CancellationTokenSource(TimeSpan.FromSeconds(120)))
                    {
                        bool iniciado = await servicio.IniciarAsync(inicio.Token);
                        Exigir(iniciado, "Inicio del servicio real; diagnóstico: " +
                            ResumirLucia(servicio.UltimoError ?? "Ollama y servidor disponibles"));
                    }

                    using var cliente = new TcpClient();
                    fase = "conexión TCP y saludo (límite 10 s)";
                    using var conexion = new CancellationTokenSource(TimeSpan.FromSeconds(10));
                    await cliente.ConnectAsync(IPAddress.Loopback, puerto, conexion.Token);
                    using var flujo = cliente.GetStream();
                    using var lector = new StreamReader(flujo, new UTF8Encoding(false, true));
                    using var escritor = new StreamWriter(flujo, new UTF8Encoding(false))
                    {
                        AutoFlush = true,
                        NewLine = "\n"
                    };
                    using var saludo = await LeerEventoLuciaAsync(lector, conexion.Token);
                    var hola = saludo.RootElement;
                    if (Texto(hola, "tipo") == "error")
                        throw new InvalidDataException("error: " + ResumirLucia(Texto(hola, "mensaje")));
                    Exigir(Texto(hola, "tipo") == "hola" &&
                        hola.TryGetProperty("protocolo", out var protocolo) &&
                        protocolo.ValueKind == JsonValueKind.Number && protocolo.TryGetInt32(out int version) && version == 1,
                        "Saludo hola con protocolo 1");
                    string modelo = Texto(hola, "modelo");
                    Exigir(!string.IsNullOrWhiteSpace(modelo), "Modelo anunciado: " + ResumirLucia(modelo));

                    string[] consultas =
                    {
                        "Hola, Lucía. Preséntate en español y dime en dos frases cómo puedes ayudarme a explorar este mundo virtual.",
                        "Lucía, explícame en español dos consejos sencillos para colaborar de forma segura con otras personas en un mundo virtual."
                    };
                    for (int i = 0; i < consultas.Length; i++)
                    {
                        int turno = i + 1;
                        fase = $"turno {turno} (límite total 180 s)";
                        using var limite = new CancellationTokenSource(TimeSpan.FromSeconds(180));
                        Registrar($"[ENVÍO] Turno {turno}: {consultas[i]}");
                        string consulta = JsonSerializer.Serialize(new { tipo = "consulta", texto = consultas[i] });
                        await escritor.WriteLineAsync(consulta.AsMemory(), limite.Token);
                        bool fin = false;
                        int tokens = 0, avisos = 0;
                        long bytesPcm = 0;
                        var respuesta = new StringBuilder();
                        while (!fin)
                        {
                            limite.Token.ThrowIfCancellationRequested();
                            using var documento = await LeerEventoLuciaAsync(lector, limite.Token);
                            var evento = documento.RootElement;
                            string tipo = Texto(evento, "tipo");
                            switch (tipo)
                            {
                                case "estado":
                                    Registrar($"[EVENTO] Turno {turno}: estado={ResumirLucia(Texto(evento, "estado"))}");
                                    break;
                                case "token":
                                    string fragmento = Texto(evento, "texto");
                                    respuesta.Append(fragmento);
                                    tokens++;
                                    Registrar($"[EVENTO] Turno {turno}: token texto={ResumirLucia(fragmento)}");
                                    break;
                                case "voz":
                                    byte[] pcm = Convert.FromBase64String(Texto(evento, "pcm"));
                                    int rate = evento.GetProperty("rate").GetInt32();
                                    int canales = evento.GetProperty("canales").GetInt32();
                                    Exigir(pcm.Length > 0 && rate > 0 && canales > 0 && pcm.Length % (2L * canales) == 0,
                                        $"Turno {turno}: voz PCM16 recibida, bytes={pcm.Length}, rate={rate}, canales={canales} (sin reproducir)");
                                    bytesPcm += pcm.Length;
                                    break;
                                case "aviso":
                                    string aviso = Texto(evento, "mensaje");
                                    if (string.IsNullOrWhiteSpace(aviso))
                                        throw new InvalidDataException("Evento aviso sin mensaje");
                                    avisos++;
                                    Registrar($"[AVISO] Turno {turno}: {ResumirLucia(aviso)}");
                                    break;
                                case "error":
                                    throw new InvalidDataException("Evento error: " + ResumirLucia(Texto(evento, "mensaje")));
                                case "fin":
                                    string textoFinal = Texto(evento, "texto");
                                    string modeloFinal = Texto(evento, "modelo");
                                    Registrar($"[EVENTO] Turno {turno}: fin modelo={ResumirLucia(modeloFinal)}; texto={ResumirLucia(textoFinal)}");
                                    Exigir(tokens > 0 && !string.IsNullOrWhiteSpace(respuesta.ToString()) &&
                                        !string.IsNullOrWhiteSpace(textoFinal), $"Turno {turno}: texto no vacío en token y fin");
                                    Exigir(modeloFinal == modelo, $"Turno {turno}: fin del modelo anunciado");
                                    Exigir(bytesPcm > 0 || avisos > 0,
                                        $"Turno {turno}: voz PCM={bytesPcm} bytes; avisos={avisos} (se exige PCM o aviso explícito)");
                                    fin = true;
                                    break;
                                default:
                                    throw new InvalidDataException("Evento de protocolo inesperado: " + ResumirLucia(tipo));
                            }
                        }
                        limite.Token.ThrowIfCancellationRequested();
                        turnosCorrectos++;
                        if (bytesPcm > 0) turnosConVoz++;
                        else turnosSinVoz++;
                        Registrar($"[OK] Turno {turno}: respuesta real hasta fin; tokens={tokens}; errores=0; " +
                            (bytesPcm > 0 ? $"VOZ: PCM RECIBIDO ({bytesPcm} bytes)" : "VOZ: SIN PCM, CON AVISO; voz no validada"));
                    }
                    fase = "cierre del servicio propio";
                }
                Exigir(turnosCorrectos == 2, "Dos consultas reales completadas; servicio propio cerrado");
                correcto = true;
            }
            catch (OperationCanceledException)
            {
                Registrar($"[FALLO] {fase}: tiempo agotado; prueba interrumpida sin reintentos");
            }
            catch (Exception ex)
            {
                Registrar($"[FALLO] {fase}: {ex.GetType().Name}: {ResumirLucia(ex.Message)}");
            }
            finally
            {
                AppExtractor.SilentErrors = silentErrorsAnterior;
            }

            string Resultado() => $"RESULTADO LUCIA: {(correcto ? "OK" : "FALLO")}; turnos correctos={turnosCorrectos}/2; " +
                                  $"turnos con PCM={turnosConVoz}; turnos SIN VOZ con aviso={turnosSinVoz}";
            try
            {
                string? dev = Environment.GetEnvironmentVariable("WOLD_DEV_DIR");
                string logDir = string.IsNullOrWhiteSpace(dev) ? VisorLog.Carpeta : Path.Combine(dev, "logs");
                Directory.CreateDirectory(logDir);
                File.WriteAllText(Path.Combine(logDir, "lucia-selftest.log"),
                    salida.ToString() + Resultado() + Environment.NewLine);
            }
            catch (Exception ex)
            {
                correcto = false;
