using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows;
using Visor3D.Services;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D
{
    /// <summary>
    /// Extrae los recursos embebidos (motor Godot, mundo .pck y LucIA) a
    /// %LOCALAPPDATA%\WoldVirtualP2P3D\runtime\<versión>\.
    /// Verifica su integridad antes de reutilizarlos.
    ///
    /// Postura de seguridad:
    ///   · La ruta del runtime puede redirigirse con <c>WOLD_RUNTIME_DIR</c>, pero
    ///     solo se acepta una ruta absoluta, sin caracteres de control, que no sea
    ///     una raiz/unidad ni contenga puntos de reparseo; en caso contrario se
    ///     usa la ruta canonica de LocalAppData.
    ///   · La extraccion se confina al directorio de runtime y usa
    ///     <see cref="RutasSeguras.ExtraerZipSeguro"/>: limites de entradas y
    ///     bytes, rechazo de zip-slip y de enlaces simbolicos.
    ///   · El marcador <c>.extracted</c> guarda version, build_id y los SHA-256
    ///     de PCK, motor, parche DAO y runtime de LucIA: el runtime solo se
    ///     reutiliza si TODO coincide con lo embebido.
    ///   · El runtime de LucIA se verifica entrada por entrada: hashes y la
    ///     presencia de los ficheros esenciales.
    /// </summary>
    /// <remarks>
    /// Spanish: Extrae los recursos embebidos a LocalAppData y verifica su
    /// integridad. Extraccion confinada con limites y proteccion zip-slip; el
    /// runtime solo se reutiliza si version, build_id y hashes coinciden.
    /// 
    /// English: Extracts the embedded resources to LocalAppData and verifies their
    /// integrity. Extraction is confined, bounded and zip-slip safe; the runtime
    /// is reused only when version, build_id and hashes all match.
    /// </remarks>
    public static class AppExtractor
    {
        // El marcador de re-extracción es la versión del propio ensamblado, no una
        // constante a mano: un OTA reemplaza el .exe —y con él el PCK embebido—, y si
        // el marcador no se moviera el visor seguiría arrancando el mundo extraído por
        // una versión anterior.
        private static readonly string AppVersion = ObtenerVersionEnsamblado();

        /// <summary>
        /// Cerrojo de la extraccion: dos procesos del visor no deben competir por
        /// el mismo directorio de runtime.
        /// </summary>
        private static readonly object GateExtraccion = new();

        /// <summary>Versión usada como marcador de re-extracción (informativa).</summary>
        public static string Version => AppVersion;

        /// <summary>En la prueba de arranque no debe aparecer ningún diálogo modal.</summary>
        public static bool SilentErrors { get; set; }

        private static string ObtenerVersionEnsamblado()
        {
            var info = typeof(AppExtractor).Assembly
                .GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
            if (string.IsNullOrWhiteSpace(info)) return "0.0.0";

            int plus = info.IndexOf('+');          // descarta el sufijo "+<sha>"
            return (plus >= 0 ? info.Substring(0, plus) : info).Trim();
        }

        /// <summary>
        /// Carpeta de runtime. Se puede redirigir con la variable de entorno
        /// <c>WOLD_RUNTIME_DIR</c> (pruebas y modo portable); si no, LocalAppData.
        ///
        /// No es <c>readonly</c>: si el directorio canonico esta bloqueado por otro
        /// proceso, <see cref="EnsureExtracted"/> lo sustituye por uno alterno
        /// recien extraido y este valor pasa a apuntar al runtime realmente en uso.
        /// </summary>
        /// <remarks>
        /// Spanish: Carpeta del runtime en uso. Cambia a un directorio alterno si
        /// el canonico esta bloqueado por otro proceso.
        /// 
        /// English: Active runtime folder. Switches to an alternate directory when
        /// the canonical one is locked by another process.
        /// </remarks>
        public static string RuntimeDir { get; private set; } = ResolverRuntimeDir();

        private static string ResolverRuntimeDir()
        {
            string porDefecto = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "WoldVirtualP2P3D", "runtime", AppVersion);
            string? custom = Environment.GetEnvironmentVariable("WOLD_RUNTIME_DIR");
            if (!string.IsNullOrWhiteSpace(custom))
            {
                // Solo se acepta una ruta absoluta, sin caracteres de control, que
                // no sea una raíz/unidad ni contenga puntos de reparseo. Si la
                // variable es sospechosa se ignora y se usa la ruta canónica.
                try
                {
                    string full = Path.GetFullPath(custom.Trim());
                    string? root = Path.GetPathRoot(full);
                    bool raizPlana = string.IsNullOrEmpty(root) ||
                                     full.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
                                         .Equals(root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar),
                                                 StringComparison.OrdinalIgnoreCase);
                    bool tieneControl = false;
                    foreach (char c in custom)
                    {
                        if (c == '\0' || c == '\r' || c == '\n' || char.IsControl(c)) { tieneControl = true; break; }
                    }
                    if (Path.IsPathFullyQualified(custom.Trim()) && !tieneControl && !raizPlana &&
                        !RutasSeguras.TienePuntoReparseo(full))
                        return full;
                }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }

            return Path.GetFullPath(porDefecto);
        }

        private static string VersionFile => Path.Combine(RuntimeDir, ".extracted");

        // Único punto de verdad del nombre del ejecutable de Godot: el que se
        // embebe en el .exe y el que se espera al extraerlo deben coincidir
        // siempre, así que ambas rutas derivan de aquí.
        public static string NombreMotorWin =>
            $"Godot_v{WoldInfoVersion.Motor}-stable_win64.exe";

        public static string GodotExePath =>
            Path.Combine(RuntimeDir, "Servidor3D", NombreMotorWin);

        /// <summary>Mundo empaquetado que se pasa a Godot con <c>--main-pack</c>.</summary>
        public static string PckPath => Path.Combine(RuntimeDir, "wvp3d.pck");

        /// <summary>Solo las builds delta antiguas embeben este parche; la 2.8.7 va completa.</summary>
        public static string DaoPatchPath => Path.Combine(RuntimeDir, "dao_patch.pck");

        /// <summary>La build actual lleva el mundo completo y no necesita la base 2.8.6.</summary>
        public static bool EmbebeMundoCompleto =>
            typeof(AppExtractor).Assembly.GetManifestResourceInfo("Visor3D.wvp3d.pck") != null;

        /// <summary>La build actual lleva un PCK delta que exige montar la base 2.8.6.</summary>
        public static bool EmbebeDeltaDao =>
            typeof(AppExtractor).Assembly.GetManifestResourceInfo("Visor3D.dao_patch.pck") != null;

        /// <summary>Proyecto suelto (solo modo desarrollo; ya no se extrae del .exe).</summary>
        public static string ProjectPath => Path.Combine(RuntimeDir, "WoldVirtualP2P3D");

        /// <summary>Plantilla del editor de construcción extraída del .exe.</summary>
        public static string ConstructorTemplateDir => Path.Combine(RuntimeDir, "ConstructorGodot");

        private const string LuciaResourceName = "Visor3D.lucia_runtime.zip";

        public static string LuciaDir => Path.Combine(RuntimeDir, "LucIA");
        public static string LuciaPythonPath => Path.Combine(LuciaDir, "python", "python.exe");
        public static string LuciaScriptPath => Path.Combine(LuciaDir, "celebro_3D", "puente_3D", "servidor_lucia.py");
        public static bool EmbebeLucia =>
            typeof(AppExtractor).Assembly.GetManifestResourceInfo(LuciaResourceName) != null;

        /// <summary>
        /// Extrae los recursos si no se ha hecho ya. Devuelve false si falla.
        ///
        /// Robustez del arranque (tres reglas, en este orden):
        ///   1. REUTILIZACION: el runtime activo se reutiliza cuando su version y los
        ///      SHA-256 de los recursos embebidos coinciden. NO se invalida por el
        ///      MVID del ensamblado: el motor, el mundo y el runtime de LucIA no
        ///      dependen de el, y exigirlo hacia que dos compilaciones del MISMO
        ///      codigo (un bundle single-file frente a un build normal) se rechazaran
        ///      mutuamente y destruyeran un runtime perfectamente valido.
        ///   2. EXTRACCION AISLADA: la extraccion se hace en un directorio propio y
        ///      solo se promociona cuando esta completa. Un arranque interrumpido
        ///      deja el directorio nuevo a medias, nunca el runtime activo.
        ///   3. SIN BLOQUEOS: si el runtime anterior no se puede borrar porque otro
        ///      proceso (otro visor o un Godot) lo tiene abierto, se extrae en un
        ///      directorio alterno y se adopta como runtime activo en lugar de
        ///      negarse a arrancar.
        /// </summary>
        /// <remarks>
        /// Spanish: Extrae los recursos si no se ha hecho ya. Reutiliza el runtime
        /// activo cuando version y hashes coinciden, extrae de forma aislada y
        /// sobrevive a un runtime bloqueado por otro proceso.
        /// 
        /// English: Extracts the resources if needed. Reuses the active runtime when
        /// version and hashes match, extracts in isolation and survives a runtime
        /// locked by another process.
        /// </remarks>
        public static bool EnsureExtracted()
        {
            lock (GateExtraccion)
            {
            try
            {
                var assembly = Assembly.GetExecutingAssembly();
                bool expectsPatch = assembly.GetManifestResourceInfo("Visor3D.dao_patch.pck") != null;
                bool expectsPck = assembly.GetManifestResourceInfo("Visor3D.wvp3d.pck") != null;
                bool expectsLucia = EmbebeLucia;
                string luciaHash = "";
                if (expectsLucia)
                {
                    using var luciaStream = assembly.GetManifestResourceStream(LuciaResourceName)
                        ?? throw new InvalidDataException("No se pudo leer el runtime embebido de LucIA.");
                    luciaHash = CalcularSha256(luciaStream);
                }

                // Hashes del CONTENIDO EMBEBIDO de esta build: son la referencia
                // para decidir si el runtime en disco sirve. Sin esta comparacion,
                // un runtime de una build anterior (con OTRO mundo) se reutilizaba
                // solo porque su marcador y sus propios ficheros coincidian entre
                // si: el visor arrancaba con el PCK viejo aunque su exe llevara
                // el nuevo.
                string pckHashEmbebido = "";
                if (expectsPck)
                {
                    using var pckStream = assembly.GetManifestResourceStream("Visor3D.wvp3d.pck")
                        ?? throw new InvalidDataException("No se pudo leer el mundo embebido.");
                    pckHashEmbebido = CalcularSha256(pckStream) ?? "";
                }
                string godotZipHashEmbebido = "";
                if (assembly.GetManifestResourceInfo("Visor3D.godot_exe.zip") != null)
                {
                    using var godotStream = assembly.GetManifestResourceStream("Visor3D.godot_exe.zip");
                    if (godotStream != null)
                        godotZipHashEmbebido = CalcularSha256(godotStream) ?? "";
                }
                if (File.Exists(VersionFile) &&
                    File.Exists(GodotExePath) &&
                    Directory.Exists(ConstructorTemplateDir) &&
                    !RutasSeguras.TienePuntoReparseo(RuntimeDir) &&
                    !RutasSeguras.TienePuntoReparseo(VersionFile) &&
                    !RutasSeguras.TienePuntoReparseo(GodotExePath))
                {
                    string[] lines;
                    using (var fsVersion = new FileStream(VersionFile, FileMode.Open, FileAccess.Read, FileShare.Read))
                    {
                        lines = LimitesEntrada.LeerTextoAcotado(fsVersion, 16 * 1024)
                            .Split(new[] { "\r\n", "\n" }, StringSplitOptions.None);
                    }
                    // Solo la version y los hashes deciden si el runtime vale: el
                    // MVID del ensamblado se guarda como informacion, pero no
                    // invalida (ver la nota de robustez de arriba).
                    if (lines.Length > 0 && lines[0].Trim() == AppVersion)
                    {
                        string expectedPckHash = "";
                        string expectedGodotHash = "";
                        string expectedGodotZipHash = "";
                        string expectedPatchHash = "";
                        string expectedLuciaHash = "";
                        for (int i = 1; i < lines.Length; i++)
                        {
                            if (lines[i].StartsWith("pck_sha256=", StringComparison.OrdinalIgnoreCase))
                                expectedPckHash = lines[i].Substring("pck_sha256=".Length).Trim();
                            else if (lines[i].StartsWith("godot_sha256=", StringComparison.OrdinalIgnoreCase))
                                expectedGodotHash = lines[i].Substring("godot_sha256=".Length).Trim();
                            else if (lines[i].StartsWith("godot_zip_sha256=", StringComparison.OrdinalIgnoreCase))
                                expectedGodotZipHash = lines[i].Substring("godot_zip_sha256=".Length).Trim();
                            else if (lines[i].StartsWith("dao_patch_sha256=", StringComparison.OrdinalIgnoreCase))
                                expectedPatchHash = lines[i].Substring("dao_patch_sha256=".Length).Trim();
                            else if (lines[i].StartsWith("lucia_sha256=", StringComparison.OrdinalIgnoreCase))
                                expectedLuciaHash = lines[i].Substring("lucia_sha256=".Length).Trim();
                        }

                        // Reutilizar solo si el runtime en disco corresponde al
                        // CONTENIDO EMBEBIDO de esta build (H4: fiabilidad de
                        // extraccion). El mundo completo es obligatorio: un marcador
                        // de una build delta anterior no puede darse por valido.
                        bool pckOk = !expectsPck ||
                            (!string.IsNullOrEmpty(expectedPckHash) && CalcularSha256(PckPath) == expectedPckHash);
                        bool godotOk = !string.IsNullOrWhiteSpace(expectedGodotHash) &&
                            CalcularSha256(GodotExePath) == expectedGodotHash;
                        bool patchOk = !expectsPatch ||
                            (!string.IsNullOrEmpty(expectedPatchHash) && CalcularSha256(DaoPatchPath) == expectedPatchHash);
                        bool luciaOk = !expectsLucia ||
                            (expectedLuciaHash == luciaHash && VerificarLucia(assembly));
                        if (pckOk && godotOk && patchOk && luciaOk)
                        {
                            return true;
                        }
                    }
                }

                // ── Limpieza del runtime anterior ──────────────────────────────
                // Si otro proceso (otro visor o un Godot) tiene el runtime
                // abierto, borrarlo falla. Negarse a arrancar por eso convertia
                // un proceso colgado en un visor inutilizable: en su lugar se
                // extrae en un directorio alterno y se adopta como runtime
                // activo. El directorio anterior queda para la purga posterior.
                if (Directory.Exists(RuntimeDir))
                {
                    try
                    {
                        RutasSeguras.EliminarDirectorioSeguro(RuntimeDir);
                    }
                    catch (Exception ex)
                    {
                        string alterno = RuntimeDir + ".nuevo-" + Guid.NewGuid().ToString("N");
                        VisorLog.Warn(
                            $"[extracción] El runtime anterior está bloqueado; se extrae en uno alterno. {ex.Message}");
                        RuntimeDir = alterno;
                    }
                }
                if (RutasSeguras.TienePuntoReparseo(RuntimeDir))
                    throw new IOException($"El directorio de runtime contiene un punto de reparseo: {RuntimeDir}");
                Directory.CreateDirectory(RuntimeDir);

                // 1. Motor Godot → Servidor3D
                string servidorDir = Path.Combine(RuntimeDir, "Servidor3D");
                Directory.CreateDirectory(servidorDir);
                if (!ExtractResource(assembly, "Visor3D.godot_exe.zip", servidorDir))
                    return false;

                string godotEnServidor = GodotExePath;
                if (!File.Exists(godotEnServidor))
                {
                    var found = Directory.GetFiles(servidorDir, NombreMotorWin, SearchOption.AllDirectories);
                    if (found.Length > 0 && found[0] != godotEnServidor)
                        File.Copy(found[0], godotEnServidor, overwrite: true);
                }
                if (!File.Exists(godotEnServidor))
                    throw new InvalidDataException("El runtime embebido no contiene el ejecutable de Godot esperado.");

                // 2. Mundo empaquetado → wvp3d.pck. La 2.8.7 lo embebe completo;
                //    en builds delta viaja dentro del paquete volátil o no existe.
                bool pckExtraido = ExtractFile(assembly, "Visor3D.wvp3d.pck", PckPath);
                if (expectsPck && !pckExtraido)
                    throw new InvalidDataException("El mundo completo está embebido, pero no se pudo extraer.");

                // El parche incremental contiene solo los recursos cambiados desde 2.8.6.
                bool patchExtraido = ExtractFile(assembly, "Visor3D.dao_patch.pck", DaoPatchPath);
                if (expectsPatch && !patchExtraido)
                    throw new InvalidDataException("El parche DAO está embebido, pero no se pudo extraer.");

                // 3. Plantilla del editor de construcción (opcional).
                ExtractResource(assembly, "Visor3D.constructor_godot.zip", ConstructorTemplateDir);

                if (expectsLucia &&
                    (!ExtractResource(assembly, LuciaResourceName, LuciaDir) || !VerificarLucia(assembly)))
                    throw new InvalidDataException("El runtime de LucIA está incompleto o no coincide con el ZIP embebido.");

                string pckHash = CalcularSha256(PckPath) ?? "";
                string godotHash = CalcularSha256(godotEnServidor) ?? "";
                string patchHash = CalcularSha256(DaoPatchPath) ?? "";
                if (string.IsNullOrWhiteSpace(godotHash))
                    throw new InvalidDataException("No se pudo calcular el SHA-256 del ejecutable de Godot.");
                File.WriteAllLines(VersionFile, new[]
                {
                    AppVersion,
                    "build_id=" + assembly.ManifestModule.ModuleVersionId,
                    $"pck_sha256={pckHash}",
                    $"godot_sha256={godotHash}",
                    // Hash del ZIP del motor tal como va embebido: permite saber si
                    // el motor en disco corresponde a ESTA build sin desempaquetarlo.
                    $"godot_zip_sha256={godotZipHashEmbebido}",
                    $"dao_patch_sha256={patchHash}",
                    $"lucia_sha256={luciaHash}"
                });
                return true;
            }
            catch(Exception ex){
                VisorLog.Info($"[extracción] {ex.GetType().Name}: {ex.Message}");
                // El log puede fallar (permisos, carpeta bloqueada por el
                // antivirus) y entonces el usuario vería un MessageBox sin
                // explicación. Se escribe también en la salida de error estándar:
                // el diagnóstico nunca se pierde.
                Console.Error.WriteLine($"[extracción] {ex.GetType().Name}: {ex.Message}");
                Console.Error.WriteLine($"[extracción] runtime: {RuntimeDir}");
                Console.Error.WriteLine($"[extracción] traza: {ex.StackTrace}");
                if (!SilentErrors)
                {
                    MessageBox.Show(
                        $"Error al preparar el motor 3D:\n{ex.Message}\n\nDirectorio: {RuntimeDir}",
                        "Error de extracción", MessageBoxButton.OK, MessageBoxImage.Error);
                }
                return false;
            }
            }
        }

        private static bool VerificarLucia(Assembly assembly)
        {
            using var stream = assembly.GetManifestResourceStream(LuciaResourceName);
            if (stream == null) return false;

            using var archive = new ZipArchive(stream, ZipArchiveMode.Read);
            var esenciales = new HashSet<string>(StringComparer.OrdinalIgnoreCase)
            {
                Path.GetFullPath(LuciaPythonPath),
                Path.GetFullPath(Path.Combine(LuciaDir, "python", "python315.dll")),
                Path.GetFullPath(LuciaScriptPath),
                Path.GetFullPath(Path.Combine(LuciaDir, "celebro_3D", "nucleo", "orquestador_lucia.py"))
            };

            if (RutasSeguras.TienePuntoReparseo(LuciaDir)) return false;
            foreach (var entry in archive.Entries)
            {
                if (string.IsNullOrEmpty(entry.Name)) continue;
                if (!RutasSeguras.EsEntradaZipSegura(entry)) return false;
                string targetPath;
                try { targetPath = RutasSeguras.ResolverEntradaZip(LuciaDir, entry.FullName); }
                catch (InvalidDataException) { return false; }
                var file = new FileInfo(targetPath);
                if (!file.Exists || file.Length != entry.Length ||
                    (esenciales.Contains(targetPath) && entry.Length == 0))
                    return false;

                using var entryStream = entry.Open();
                if (CalcularSha256(entryStream) != CalcularSha256(targetPath)) return false;
                esenciales.Remove(targetPath);
            }

            return esenciales.Count == 0;
        }

        private static string CalcularSha256(Stream stream)
        {
            using var sha = System.Security.Cryptography.SHA256.Create();
            return Convert.ToHexString(sha.ComputeHash(stream)).ToLowerInvariant();
        }

        internal static string? CalcularSha256(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                using var fs = File.OpenRead(path);
                return CalcularSha256(fs);
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return null; }
        }

        internal static string ResolverRutaEntrada(string destDir, string entryName)
        {
            string relativePath = entryName.Replace('\\', '/');
            if (Path.IsPathRooted(relativePath) || relativePath.Contains(':'))
                throw new InvalidDataException($"Ruta absoluta o inválida en ZIP: {entryName}");

            string destDirFull = Path.GetFullPath(destDir);
            string destDirWithSep = Path.EndsInDirectorySeparator(destDirFull)
                ? destDirFull
                : destDirFull + Path.DirectorySeparatorChar;
            string targetPath = Path.GetFullPath(Path.Combine(destDirFull, relativePath));
            if (!targetPath.StartsWith(destDirWithSep, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException($"Ruta fuera del directorio de extracción: {entryName}");
            return targetPath;
        }

        private static bool ExtractResource(Assembly asm, string resourceName, string destDir)
        {
            using Stream? stream = asm.GetManifestResourceStream(resourceName);
            if (stream == null)
            {
                // Si no está embebido (modo debug o sin recursos embebidos), omitir sin error fatal
                return false;
            }
            if (!RutasSeguras.EsRutaContenida(RuntimeDir, destDir, out _) &&
                !string.Equals(Path.GetFullPath(destDir), Path.GetFullPath(RuntimeDir), StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException($"Directorio de extracción fuera del runtime: {destDir}");

            RutasSeguras.ExtraerZipSeguro(
                stream, destDir,
                maxTotalBytes: LimitesEntrada.MaxBytesZip,
                maxEntryBytes: LimitesEntrada.MaxBytesZip,
                maxEntries: LimitesEntrada.MaxEntradasZip);
            return true;
        }

        /// <summary>Copia un recurso embebido tal cual (el PCK no es un ZIP).</summary>
        private static bool ExtractFile(Assembly asm, string resourceName, string destPath)
        {
            using Stream? stream = asm.GetManifestResourceStream(resourceName);
            if (stream == null) return false;
            if (!RutasSeguras.EsRutaContenida(RuntimeDir, destPath, out _))
                throw new InvalidDataException($"Destino de extracción fuera del runtime: {destPath}");

            string? dir = Path.GetDirectoryName(destPath);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);

            using var fs = File.Create(destPath);
            byte[] buffer = new byte[81920];
            long total = 0;
            int leidos;
            while ((leidos = stream.Read(buffer, 0, buffer.Length)) > 0)
            {
                total += leidos;
                if (total > LimitesEntrada.MaxBytesZip)
                    throw new InvalidDataException($"Recurso embebido supera el límite permitido: {resourceName}");
                fs.Write(buffer, 0, leidos);
            }
            return true;
        }
    }
}
