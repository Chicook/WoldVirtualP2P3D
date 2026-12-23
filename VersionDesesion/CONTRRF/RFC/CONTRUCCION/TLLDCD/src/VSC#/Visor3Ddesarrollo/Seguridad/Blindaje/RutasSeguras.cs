using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Route confinement: file names, routes under a root, ZIP entries (zip-slip,
    /// symbolic links and reserved devices) and safe deletion of temporary directories.
    /// </summary>
    /// <remarks>
    /// Spanish: Confinamiento de rutas: nombres de archivo, rutas bajo una raíz, entradas
    /// ZIP (zip-slip, enlaces simbólicos y dispositivos reservados) y borrado
    /// seguro de directorios temporales.
    /// 
    /// English: Route confinement: file names, routes under a root, ZIP entries (zip-slip,
    /// symbolic links and reserved devices) and safe deletion of temporary directories.
    /// </remarks>
    public static class RutasSeguras
    {
        private static readonly StringComparison Comparador =
            OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal;

        private static readonly HashSet<string> DispositivosReservados = new(StringComparer.OrdinalIgnoreCase)
        {
            "CON", "PRN", "AUX", "NUL",
            "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
            "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
        };

        public static bool EsNombreArchivoSeguro(string? nombre)
        {
            if (string.IsNullOrWhiteSpace(nombre)) return false;
            if (nombre.Length > LimitesEntrada.MaxNombre) return false;
            if (nombre == "." || nombre == "..") return false;
            if (nombre.EndsWith(" ", StringComparison.Ordinal) || nombre.EndsWith(".", StringComparison.Ordinal)) return false;
            if (nombre.IndexOf('/') >= 0 || nombre.IndexOf('\\') >= 0 || nombre.IndexOf(':') >= 0) return false;
            foreach (char c in nombre)
            {
                if (c < 32 || c == '<' || c == '>' || c == '"' || c == '|' || c == '?' || c == '*')
                    return false;
            }
            if (EsDispositivoReservado(nombre)) return false;
            return true;
        }

        public static string SanearNombreArchivo(string? nombre, string predeterminado = "archivo")
        {
            if (string.IsNullOrWhiteSpace(nombre)) return predeterminado;
            string baseNombre = nombre.Trim();
            int sep = baseNombre.LastIndexOfAny(new[] { '/', '\\' });
            if (sep >= 0) baseNombre = baseNombre[(sep + 1)..];
            if (!EsNombreArchivoSeguro(baseNombre)) return predeterminado;
            return baseNombre;
        }

        public static bool EsDispositivoReservado(string nombre)
        {
            string sinExtension = nombre;
            int punto = sinExtension.IndexOf('.');
            if (punto >= 0) sinExtension = sinExtension[..punto];
            return DispositivosReservados.Contains(sinExtension.Trim());
        }

        /// <summary>Resuelve una ruta relativa dentro de una raíz, rechazando escapes.</summary>
        public static string CombinarBajoRaiz(string raiz, string relativa)
        {
            if (string.IsNullOrWhiteSpace(raiz))
                throw new InvalidDataException("Raíz vacía.");
            if (string.IsNullOrWhiteSpace(relativa))
                throw new InvalidDataException("Ruta relativa vacía.");
            if (relativa.IndexOf('\0') >= 0)
                throw new InvalidDataException("Ruta con carácter nulo.");

            string normalizada = relativa.Replace('\\', '/');
            if (normalizada.StartsWith("/", StringComparison.Ordinal) ||
                normalizada.Contains(':') ||
                Path.IsPathRooted(normalizada))
                throw new InvalidDataException($"Ruta absoluta o inválida: {relativa}");

            string[] segmentos = normalizada.Split('/', StringSplitOptions.RemoveEmptyEntries);
            if (segmentos.Length == 0)
                throw new InvalidDataException($"Ruta vacía: {relativa}");
            foreach (string segmento in segmentos)
            {
                if (segmento == "." || segmento == "..")
                    throw new InvalidDataException($"Segmento de travesía rechazado: {relativa}");
                if (segmento.Length > 255 || segmento.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
                    throw new InvalidDataException($"Segmento con caracteres inválidos: {segmento}");
                if (EsDispositivoReservado(segmento))
                    throw new InvalidDataException($"Nombre de dispositivo reservado: {segmento}");
                foreach (char c in segmento)
                {
                    if (c < 32 || c == '<' || c == '>' || c == '"' || c == '|' || c == '?' || c == '*')
                        throw new InvalidDataException($"Carácter inválido en ruta: {relativa}");
                }
            }

            string raizFull = Path.GetFullPath(raiz);
            string raizConSeparador = Path.EndsInDirectorySeparator(raizFull)
                ? raizFull
                : raizFull + Path.DirectorySeparatorChar;
            string rutaRelativa = string.Join(Path.DirectorySeparatorChar, segmentos);
            string destino = Path.GetFullPath(Path.Combine(raizFull, rutaRelativa));
            if (!destino.StartsWith(raizConSeparador, Comparador) ||
                destino.Equals(raizFull, Comparador))
                throw new InvalidDataException($"Ruta fuera de la raíz permitida: {relativa}");
            return destino;
        }

        public static bool EsRutaContenida(string raiz, string ruta, out string rutaCompleta)
        {
            rutaCompleta = "";
            try
            {
                if (string.IsNullOrWhiteSpace(raiz) || string.IsNullOrWhiteSpace(ruta)) return false;
                string raizFull = Path.GetFullPath(raiz);
                string rutaFull = Path.GetFullPath(ruta);
                string raizConSeparador = Path.EndsInDirectorySeparator(raizFull)
                    ? raizFull
                    : raizFull + Path.DirectorySeparatorChar;
                rutaCompleta = rutaFull;
                return rutaFull.StartsWith(raizConSeparador, Comparador);
            }
            catch
            {
                return false;
            }
        }

        public static bool EsEntradaZipSegura(ZipArchiveEntry entrada)
        {
            if (entrada == null) return false;
            // Modo Unix: bits S_IFLNK (0xA000) indican enlace simbólico.
            int modo = (entrada.ExternalAttributes >> 16) & 0xFFFF;
            if ((modo & 0xF000) == 0xA000) return false;
            return true;
        }

        public static string ResolverEntradaZip(string destDir, string entryName) =>
            CombinarBajoRaiz(destDir, entryName);

        /// <summary>Extrae un ZIP completo con límites de tamaño, número de entradas y rutas confinadas.</summary>
        public static long ExtraerZipSeguro(
            Stream zipStream,
            string destDir,
            long maxTotalBytes = LimitesEntrada.MaxBytesZip,
            long maxEntryBytes = LimitesEntrada.MaxBytesZip,
            int maxEntries = LimitesEntrada.MaxEntradasZip,
            CancellationToken ct = default)
        {
            ArgumentNullException.ThrowIfNull(zipStream);
            if (maxTotalBytes <= 0 || maxEntryBytes <= 0 || maxEntries <= 0)
                throw new ArgumentOutOfRangeException(nameof(maxTotalBytes));

            string raiz = Path.GetFullPath(destDir);
            Directory.CreateDirectory(raiz);
            long total = 0;
            int contadas = 0;

            using var zip = new ZipArchive(zipStream, ZipArchiveMode.Read, leaveOpen: true);
            foreach (var entrada in zip.Entries)
            {
                ct.ThrowIfCancellationRequested();
                contadas++;
                if (contadas > maxEntries)
                    throw new InvalidDataException($"ZIP supera el máximo de {maxEntries} entradas.");
                if (!EsEntradaZipSegura(entrada))
                    throw new InvalidDataException($"Entrada sospechosa (enlace simbólico): {entrada.FullName}");
                if (string.IsNullOrEmpty(entrada.Name))
                    continue; // directorio

                string destino = CombinarBajoRaiz(raiz, entrada.FullName);
                if (entrada.Length > maxEntryBytes)
                    throw new InvalidDataException($"Entrada ZIP demasiado grande: {entrada.FullName}");

                string? padre = Path.GetDirectoryName(destino);
                if (!string.IsNullOrEmpty(padre)) Directory.CreateDirectory(padre);

                using var origen = entrada.Open();
                using var fs = new FileStream(destino, FileMode.Create, FileAccess.Write, FileShare.None);
                byte[] buffer = new byte[81920];
                long escrito = 0;
                while (true)
                {
                    int n = origen.Read(buffer, 0, buffer.Length);
                    if (n <= 0) break;
                    escrito += n;
                    total += n;
                    if (escrito > maxEntryBytes)
                        throw new InvalidDataException($"Entrada ZIP excede el límite: {entrada.FullName}");
                    if (total > maxTotalBytes)
                        throw new InvalidDataException("Contenido ZIP supera el límite total permitido.");
                    fs.Write(buffer, 0, n);
                }
            }
            return total;
        }

        /// <summary>Indica si la ruta o alguno de sus componentes existentes es un punto de reparseo (junction/symlink).</summary>
        public static bool TienePuntoReparseo(string? ruta)
        {
            if (string.IsNullOrWhiteSpace(ruta)) return true;
            try
            {
                string? actual = Path.GetFullPath(ruta);
                while (!string.IsNullOrEmpty(actual))
                {
                    if (File.Exists(actual) || Directory.Exists(actual))
                    {
                        FileAttributes attr = File.GetAttributes(actual);
                        if ((attr & FileAttributes.ReparsePoint) != 0) return true;
                    }
                    string? padre = Path.GetDirectoryName(actual);
                    if (string.IsNullOrEmpty(padre) || string.Equals(padre, actual, StringComparison.Ordinal))
                        break;
                    actual = padre;
                }
                return false;
            }
            catch
            {
                return true;
            }
        }

        /// <summary>Comprueba que un directorio es seguro para borrado recursivo (no raíz, no sistema, sin reparseo).</summary>
        public static bool EsDirectorioSeguroParaBorrado(string? ruta, out string rutaCompleta)
        {
            rutaCompleta = "";
            if (string.IsNullOrWhiteSpace(ruta)) return false;
            try
            {
                string full = Path.GetFullPath(ruta).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                string? root = Path.GetPathRoot(full)?.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                if (string.IsNullOrWhiteSpace(full)) return false;
                if (!string.IsNullOrEmpty(root) && full.Equals(root, StringComparison.OrdinalIgnoreCase)) return false;
                if (full.IndexOfAny(new[] { '\0', '\r', '\n' }) >= 0) return false;
                if (TienePuntoReparseo(full)) return false;

                string[] prohibidas =
                {
                    Environment.GetFolderPath(Environment.SpecialFolder.Windows),
                    Environment.GetFolderPath(Environment.SpecialFolder.System),
                    Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                    Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
                    Environment.GetFolderPath(Environment.SpecialFolder.UserProfile)
                };
                foreach (string p in prohibidas)
                {
                    if (string.IsNullOrWhiteSpace(p)) continue;
                    string pf = Path.GetFullPath(p).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                    if (full.Equals(pf, StringComparison.OrdinalIgnoreCase)) return false;
                }
                rutaCompleta = full;
                return true;
            }
            catch
            {
                return false;
            }
        }

        public static void EliminarDirectorioSeguro(string ruta)
        {
            if (!EsDirectorioSeguroParaBorrado(ruta, out string full))
                throw new InvalidDataException($"Directorio rechazado para borrado seguro: {ruta}");
            if (Directory.Exists(full)) Directory.Delete(full, recursive: true);
        }
    }
}
