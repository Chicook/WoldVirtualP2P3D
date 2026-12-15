using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D
{
    /// <summary>
    /// Resuelve la base inmutable 2.8.6 para el PCK delta 2.8.7.
    /// La base original nunca se reescribe: se reutiliza el runtime instalado o se
    /// extrae una copia de mundo/wvp3d.pck desde el ZIP de la carpeta 2.8.6.
    ///
    /// Postura de seguridad:
    ///   · La ruta de la base puede redirigirse con <c>WOLD_BASE_PCK_CACHE</c>,
    ///     pero solo se acepta una ruta absoluta sin caracteres de control que no
    ///     sea una raiz/unidad ni contenga puntos de reparseo.
    ///   · La entrada ZIP se valida (no es un enlace simbolico) y su tamano se
    ///     acota; la extraccion se escribe en un fichero <c>.part</c> y solo se
    ///     publica con un renombrado atomico tras validar el PCK resultante.
    /// </summary>
    /// <remarks>
    /// Spanish: Resuelve la base inmutable 2.8.6 para el PCK delta. Ruta
    /// validada, entrada ZIP acotada y sin enlaces simbolicos, escritura en .part
    /// y publicacion atomica solo tras validar el PCK.
    /// 
    /// English: Resolves the immutable 2.8.6 base for the delta PCK. Validated
    /// path, bounded and symlink-free ZIP entry, .part write and atomic publish
    /// only after validating the PCK.
    /// </remarks>
    public static class DeltaPackManager
    {
        private const string VersionBase = "2.8.6";
        private const long TamanoMinimoPck = 100L * 1024 * 1024;
        private const long TamanoMaximoPck = LimitesEntrada.MaxBytesZip;

        public static string BasePckPath
        {
            get
            {
                string porDefecto = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D", "base_packs", VersionBase, "wvp3d.pck");
                string? cache = Environment.GetEnvironmentVariable("WOLD_BASE_PCK_CACHE");
                if (!string.IsNullOrWhiteSpace(cache))
                {
                    try
                    {
                        string limpia = cache.Trim();
                        if (Path.IsPathFullyQualified(limpia) &&
                            limpia.IndexOfAny(new[] { '\0', '\r', '\n' }) < 0)
                        {
                            string fullDir = Path.GetFullPath(limpia);
                            string? root = Path.GetPathRoot(fullDir);
                            bool esRaiz = root != null &&
                                fullDir.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
                                    .Equals(root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar),
                                            StringComparison.OrdinalIgnoreCase);
                            if (!esRaiz && !RutasSeguras.TienePuntoReparseo(fullDir))
                                return RutasSeguras.CombinarBajoRaiz(fullDir, "wvp3d.pck");
                        }
                    }
                    catch (Exception exFallo) { Services.VisorLog.FalloMudo(exFallo); }
                }
                return Path.GetFullPath(porDefecto);
            }
        }

        public static bool EnsureBasePackAvailable()
        {
            try
            {
                string destino = BasePckPath;
                string? dirDestino = Path.GetDirectoryName(destino);
                if (string.IsNullOrWhiteSpace(dirDestino)) return false;
                if (RutasSeguras.TienePuntoReparseo(destino)) return false;
                if (EsPckValido(destino)) return true;

                string runtimeAnterior = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D", "runtime", VersionBase, "wvp3d.pck");
                if (!RutasSeguras.TienePuntoReparseo(runtimeAnterior) && EsPckValido(runtimeAnterior))
                {
                    CopiarPck(runtimeAnterior, destino);
                    return EsPckValido(destino);
                }

                string? archivoBase = BuscarPaqueteBase();
                if (archivoBase == null) return false;
                if (RutasSeguras.TienePuntoReparseo(archivoBase)) return false;

                Directory.CreateDirectory(dirDestino);
                if (RutasSeguras.TienePuntoReparseo(dirDestino)) return false;

                string parcial = destino + ".part-" + Guid.NewGuid().ToString("N");
                try
                {
                    using var stream = new FileStream(archivoBase, FileMode.Open, FileAccess.Read, FileShare.Read);
                    using var zip = new ZipArchive(stream, ZipArchiveMode.Read);
                    var entrada = zip.Entries.FirstOrDefault(e =>
                        string.Equals(e.FullName.Replace('\\', '/'), "mundo/wvp3d.pck",
                            StringComparison.OrdinalIgnoreCase));
                    if (entrada == null ||
                        !RutasSeguras.EsEntradaZipSegura(entrada) ||
                        entrada.Length < TamanoMinimoPck ||
                        entrada.Length > TamanoMaximoPck)
                        return false;

                    using (var entradaStream = entrada.Open())
                    using (var salida = new FileStream(parcial, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                    {
                        byte[] buffer = new byte[81920];
                        long total = 0;
                        int leidos;
                        while ((leidos = entradaStream.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            total += leidos;
                            if (total > TamanoMaximoPck)
                                throw new InvalidDataException("La base PCK supera el tamaño máximo permitido.");
                            salida.Write(buffer, 0, leidos);
                        }
                        salida.Flush();
                    }

                    if (!EsPckValido(parcial)) return false;
                    if (RutasSeguras.TienePuntoReparseo(destino)) return false;
                    File.Move(parcial, destino, overwrite: true);
                    return EsPckValido(destino);
                }
                finally
                {
                    try { if (File.Exists(parcial)) File.Delete(parcial); }
                    catch (Exception exFallo) { Services.VisorLog.FalloMudo(exFallo); }
                }
            }
            catch (Exception ex)
            {
                Services.VisorLog.Warn($"[Delta DAO] No se pudo preparar la base 2.8.6: {ex.Message}");
                return false;
            }
        }

        private static bool EsPckValido(string ruta)
        {
            try
            {
                if (!File.Exists(ruta) || RutasSeguras.TienePuntoReparseo(ruta)) return false;
                var info = new FileInfo(ruta);
                return info.Length >= TamanoMinimoPck && info.Length <= TamanoMaximoPck;
            }
            catch
            {
                return false;
            }
        }

        private static void CopiarPck(string origen, string destino)
        {
            string? dir = Path.GetDirectoryName(destino);
            if (string.IsNullOrWhiteSpace(dir)) throw new InvalidDataException("Destino de base PCK inválido.");
            Directory.CreateDirectory(dir);
            if (RutasSeguras.TienePuntoReparseo(dir) || RutasSeguras.TienePuntoReparseo(destino))
                throw new InvalidDataException("Ruta de base PCK con punto de reparseo.");
            if (!EsPckValido(origen)) throw new InvalidDataException("Base PCK de origen inválida.");

            string parcial = destino + ".copy-" + Guid.NewGuid().ToString("N");
            try
            {
                File.Copy(origen, parcial, overwrite: false);
                if (!EsPckValido(parcial)) throw new InvalidDataException("Copia de base PCK incompleta.");
                File.Move(parcial, destino, overwrite: true);
            }
            finally
            {
                try { if (File.Exists(parcial)) File.Delete(parcial); }
                catch (Exception exFallo) { Services.VisorLog.FalloMudo(exFallo); }
            }
        }

        private static string? BuscarPaqueteBase()
        {
            string? actual = AppContext.BaseDirectory;
            for (int i = 0; i < 10 && actual != null; i++)
            {
                string vecino = Path.Combine(actual,
                    $"LCDMWoldVirtualP2P3Dv{VersionBase}", "actualizacion_v2.8.4.zip");
                if (File.Exists(vecino)) return vecino;
                actual = Directory.GetParent(actual)?.FullName;
            }

            string? src = GodotConfig.SrcActivo();
            if (src != null)
            {
                string respaldo = Path.Combine(src, "VSC#", "Visor3Ddesarrollo",
                    "CopiaDeSeguridad", "actualizacion_v2.8.4.zip");
                if (File.Exists(respaldo)) return respaldo;
            }
            return null;
        }
    }
}
