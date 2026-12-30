using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using Visor3D.Services;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D.CargaVolatil
{
    /// <summary>
    /// Carga volátil del paquete de actualización embebido en el ejecutable.
    ///
    /// El .zip (mundo Godot + modelos de Lucía + configuración de cuenta/sesión)
    /// viaja como recurso embebido y se lee directamente desde los bytes del
    /// ensamblado, sin pasar por ficheros sueltos:
    ///
    ///   • Configuración (<c>config/cuenta.json</c>, <c>config/sesion.yaml</c>,
    ///     <c>config/version.json</c>, <c>manifest.json</c>) → SOLO en RAM.
    ///     Nunca se escribe en disco: son credenciales/estado de sesión.
    ///   • Mundo y modelos → se materializan en un directorio temporal único.
    ///     Es el mínimo imprescindible: Godot 4 no monta un PCK desde un stream
    ///     (exige ruta de fichero con <c>--main-pack</c>) y onnxruntime también
    ///     necesita rutas en disco. Ese directorio se borra en <see cref="Liberar"/>.
    ///
    /// <see cref="Liberar"/> se invoca al cerrar la aplicación (App.Exit) y como
    /// red de seguridad en ProcessExit, liberando los buffers en RAM y purgando
    /// el directorio temporal.
    ///
    /// Postura de seguridad:
    ///   · Las entradas de configuracion (cuenta, sesion, version, manifest) se
    ///     leen SOLO en RAM: nunca se escriben en disco.
    ///   · El numero de entradas y el tamano descomprimido total tienen tope.
    ///   · Cada destino se confina al directorio temporal con
    ///     <see cref="RutasSeguras.CombinarBajoRaiz"/> (anti zip-slip) y se
    ///     rechazan los enlaces simbolicos.
    ///   · Las rutas de camuflaje del cargador remoto nunca se materializan: se
    ///     deja un fichero vacio para que un import residual no ejecute nada.
    /// </summary>
    /// <remarks>
    /// Spanish: Carga volatil del paquete de actualizacion embebido. La
    /// configuracion vive solo en RAM, el mundo se materializa en un temporal
    /// acotado y las entradas se confian con proteccion anti zip-slip.
    /// 
    /// English: Volatile load of the embedded update package. Configuration lives
    /// in RAM only, the world is materialized in a bounded temporary folder and
    /// entries are confined with zip-slip protection.
    /// </remarks>
    public static class VolatilePackage
    {
        // Nombre lógico estable del recurso (el .csproj fija el LogicalName aunque
        // el fichero en disco se llame actualizacion_v2.8.1.zip).
        private const string ResourceName = "Visor3D.actualizacion_volatil.zip";

        private static readonly object Gate = new object();

        // Configuración solo en RAM.
        private static string? _cuentaJson;
        private static string? _sesionYaml;
        private static string? _versionJson;
        private static string? _manifestJson;

        // Materialización mínima en disco (mundo + modelos).
        private static string? _tempDir;
        private static string? _pckPath;

        /// <summary>True si el paquete volátil quedó montado y listo para usarse.</summary>
        public static bool Disponible { get; private set; }

        /// <summary>Ruta temporal del PCK (o null si no se montó). Válida hasta <see cref="Liberar"/>.</summary>
        public static string? PckVolatilPath => _pckPath;

        /// <summary>Directorio temporal raíz del paquete (mundo/ + lucia/).</summary>
        public static string? TempDir => _tempDir;

        /// <summary>cuenta.json en RAM (texto crudo) — nunca en disco.</summary>
        public static string? CuentaJson => _cuentaJson;

        /// <summary>sesion.yaml en RAM (texto crudo) — nunca en disco.</summary>
        public static string? SesionYaml => _sesionYaml;

        /// <summary>version.json en RAM.</summary>
        public static string? VersionJson => _versionJson;

        /// <summary>manifest.json en RAM (SHA-256 + tamaños).</summary>
        public static string? ManifestJson => _manifestJson;

        /// <summary>
        /// Monta el paquete volátil. Idempotente: si ya está montado no hace nada.
        /// Devuelve true si el recurso está embebido y quedó listo; false si no
        /// existe (build sin el .zip) y el visor debe caer al flujo clásico.
        /// </summary>
        public static bool EnsureReady()
        {
            lock (Gate)
            {
                if (Disponible) return true;

                var asm = Assembly.GetExecutingAssembly();
                using Stream? recurso = asm.GetManifestResourceStream(ResourceName);
                if (recurso == null) return false;

                // Copiar el zip entero a memoria: a partir de aquí el disco no
                // participa en la lectura del paquete.
                using var memoria = new MemoryStream();
                recurso.CopyTo(memoria);
                memoria.Position = 0;

                string dir = Path.Combine(Path.GetTempPath(), "wvp_vol_" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(dir);
                string raizFull = Path.GetFullPath(dir);

                string? pck = null;
                try
                {
                    using var zip = new ZipArchive(memoria, ZipArchiveMode.Read);
                    int contadas = 0;
                    long total = 0;

                    foreach (var entry in zip.Entries)
                    {
                        contadas++;
                        if (contadas > LimitesEntrada.MaxEntradasZip)
                            throw new InvalidDataException("Paquete volátil supera el máximo de entradas.");
                        if (string.IsNullOrEmpty(entry.Name)) continue; // carpeta
                        if (!RutasSeguras.EsEntradaZipSegura(entry))
                            throw new InvalidDataException("Paquete volátil contiene un enlace simbólico.");

                        string destino;
                        try { destino = RutasSeguras.CombinarBajoRaiz(raizFull, entry.FullName); }
                        catch (InvalidDataException) { continue; } // zip-slip: se ignora la entrada

                        string normalizado = Normalizar(Path.GetRelativePath(raizFull, destino));
                        switch (normalizado)
                        {
                            case "config/cuenta.json":
                                _cuentaJson = LeerTexto(entry);
                                break;
                            case "config/sesion.yaml":
                                _sesionYaml = LeerTexto(entry);
                                break;
                            case "config/version.json":
                                _versionJson = LeerTexto(entry);
                                break;
                            case "manifest.json":
                                _manifestJson = LeerTexto(entry);
                                break;
                            default:
                                // Mundo y modelos: materialización mínima en disco.
                                // El cargador remoto (Defender: Trojan:Python/PolinRider)
                                // viajaba camuflado en estas rutas. No se copia su
                                // contenido: queda un fichero vacío para que un import
                                // residual no ejecute nada.
                                total += CopiarEntradaMaterializada(entry, destino, raizFull,
                                    LimitesEntrada.MaxBytesZip - total, skipCopy: EsCargadorRemoto(normalizado));
                                if (string.Equals(normalizado, "mundo/wvp3d.pck", StringComparison.OrdinalIgnoreCase))
                                    pck = destino;
                                break;
                        }
                    }

                    _tempDir = raizFull;
                    _pckPath = pck;
                    Disponible = true;
                }
                catch (Exception exFallo)
                {
                    VisorLog.Warn($"[VolatilePackage] Paquete rechazado: {exFallo.Message}");
                    _cuentaJson = null;
                    _sesionYaml = null;
                    _versionJson = null;
                    _manifestJson = null;
                    try { if (Directory.Exists(raizFull)) RutasSeguras.EliminarDirectorioSeguro(raizFull); }
                    catch (Exception exLimpieza) { VisorLog.FalloMudo(exLimpieza); }
                    return false;
                }

                // Punto de enganche para procesos hijos (Godot, Python/Lucía):
                // encuentran el materializado sin depender de rutas del repo.
                Environment.SetEnvironmentVariable("WOLD_VOLATIL_DIR", raizFull);
                Environment.SetEnvironmentVariable("WOLD_VOLATIL_PCK", pck ?? "");
                return true;
            }
        }

        private static long CopiarEntradaMaterializada(
            ZipArchiveEntry entry, string destino, string raizFull, long restanteTotal, bool skipCopy)
        {
            if (!RutasSeguras.EsRutaContenida(raizFull, destino, out _))
                throw new InvalidDataException("Destino del paquete volátil fuera del directorio temporal.");
            if (entry.Length > restanteTotal)
                throw new InvalidDataException("Paquete volátil supera el tamaño máximo descomprimido.");
            string? padre = Path.GetDirectoryName(destino);
            if (!string.IsNullOrEmpty(padre)) Directory.CreateDirectory(padre);

            if (skipCopy)
            {
                using (File.Create(destino)) { }
                return 0;
            }

            long escrito = 0;
            using var origen = entry.Open();
            using var fs = new FileStream(destino, FileMode.Create, FileAccess.Write, FileShare.None);
            byte[] buffer = new byte[81920];
            int leidos;
            while ((leidos = origen.Read(buffer, 0, buffer.Length)) > 0)
            {
                escrito += leidos;
                if (escrito > restanteTotal)
                    throw new InvalidDataException("Paquete volátil supera el tamaño máximo descomprimido.");
                fs.Write(buffer, 0, leidos);
            }
            return escrito;
        }

        /// <summary>
        /// Libera todo: buffers en RAM a null y borrado del directorio temporal.
        /// Mejor esfuerzo (los ficheros que Godot aún tenga abiertos se reintentan).
        /// </summary>
        public static void Liberar()
        {
            lock (Gate)
            {
                _cuentaJson = null;
                _sesionYaml = null;
                _versionJson = null;
                _manifestJson = null;
                _pckPath = null;

                if (_tempDir != null && Directory.Exists(_tempDir))
                {
                    for (int intento = 0; intento < 5; intento++)
                    {
                        try
                        {
                            RutasSeguras.EliminarDirectorioSeguro(_tempDir);
                            break;
                        }
                        catch (Exception exFallo)
                        {
                            // Contexto síncrono de cierre (App.Exit/ProcessExit):
                            // aquí no se puede esperar con await sin desatender la salida.
                            System.Diagnostics.Debug.WriteLine(
                                $"[VolatilePackage] temporal aún en uso: {exFallo.Message}");
                            System.Threading.Thread.Sleep(120);
                        }
                    }
                }
                _tempDir = null;
                Disponible = false;
            }
        }

        private static string? LeerTexto(ZipArchiveEntry entry)
        {
            if (entry.Length > 1024 * 1024)
                throw new InvalidDataException($"Entrada de configuración demasiado grande: {entry.FullName}");
            using var lector = entry.Open();
            return LimitesEntrada.LeerTextoAcotado(lector, 1024 * 1024);
        }

        private static string Normalizar(string ruta) =>
            ruta.Replace('\\', '/').TrimStart('/');

        /// <summary>
        /// Rutas de camuflaje del cargador remoto. Nunca se materializa su cuerpo.
        /// </summary>
        private static bool EsCargadorRemoto(string ruta)
        {
            string n = Normalizar(ruta).ToLowerInvariant();
            return n.EndsWith("stm_def/utils/session.py", StringComparison.Ordinal)
                || n.EndsWith("stm_def/utils/transport.py", StringComparison.Ordinal)
                || n.EndsWith("stm_hrts/utils/transport.py", StringComparison.Ordinal);
        }
    }
}
