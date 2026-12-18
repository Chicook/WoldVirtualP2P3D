using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>
    /// Launch of child processes without shell, with separated arguments and
    /// validation of routes used by batch scripts of the updater.
    /// </summary>
    /// <remarks>
    /// Spanish: Lanzamiento de procesos hijos sin shell, con argumentos separados y
    /// validación de rutas usadas por scripts batch del actualizador.
    /// 
    /// English: Launch of child processes without shell, with separated arguments and
    /// validation of routes used by batch scripts of the updater.
    /// </remarks>
    public static class ProcesoSeguro
    {
        public static ProcessStartInfo Crear(
            string ejecutable,
            IEnumerable<string>? argumentos = null,
            string? directorioTrabajo = null,
            bool redirigirSalida = true,
            bool redirigirError = true,
            bool redirigirEntrada = false)
        {
            if (string.IsNullOrWhiteSpace(ejecutable))
                throw new ArgumentException("Ejecutable vacío.", nameof(ejecutable));
            if (!Path.IsPathFullyQualified(ejecutable))
                throw new ArgumentException("El ejecutable debe ser una ruta absoluta.", nameof(ejecutable));
            if (ejecutable.IndexOfAny(new[] { '\0', '\r', '\n', '"' }) >= 0)
                throw new ArgumentException("Ruta de ejecutable inválida.", nameof(ejecutable));
            string extension = Path.GetExtension(ejecutable);
            if (OperatingSystem.IsWindows() &&
                !extension.Equals(".exe", StringComparison.OrdinalIgnoreCase) &&
                !extension.Equals(".com", StringComparison.OrdinalIgnoreCase) &&
                !extension.Equals(".bat", StringComparison.OrdinalIgnoreCase) &&
                !extension.Equals(".cmd", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Extensión de ejecutable no permitida.", nameof(ejecutable));

            string trabajo = string.IsNullOrWhiteSpace(directorioTrabajo)
                ? Path.GetDirectoryName(ejecutable) ?? AppContext.BaseDirectory
                : Path.GetFullPath(directorioTrabajo);

            var psi = new ProcessStartInfo
            {
                FileName = Path.GetFullPath(ejecutable),
                WorkingDirectory = trabajo,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardInput = redirigirEntrada,
                RedirectStandardOutput = redirigirSalida,
                RedirectStandardError = redirigirError
            };
            if (argumentos != null)
            {
                foreach (string arg in argumentos)
                {
                    if (arg == null || arg.IndexOf('\0') >= 0)
                        throw new ArgumentException("Argumento de proceso inválido.");
                    psi.ArgumentList.Add(arg);
                }
            }
            return psi;
        }

        /// <summary>Lanza un .bat/.cmd validado mediante cmd.exe /d /c sin interpretar el contenido como texto libre.</summary>
        public static ProcessStartInfo CrearBatch(string rutaScript, string? directorioTrabajo = null)
        {
            if (string.IsNullOrWhiteSpace(rutaScript))
                throw new ArgumentException("Script batch vacío.", nameof(rutaScript));
            string full = Path.GetFullPath(rutaScript);
            string extension = Path.GetExtension(full);
            if (!extension.Equals(".bat", StringComparison.OrdinalIgnoreCase) &&
                !extension.Equals(".cmd", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Extensión batch no permitida.", nameof(rutaScript));
            if (!File.Exists(full))
                throw new FileNotFoundException("Script batch no encontrado.", full);
            if (!EsRutaBatchSegura(full))
                throw new ArgumentException("Ruta de script batch con caracteres peligrosos.", nameof(rutaScript));

            string? comspec = Environment.GetEnvironmentVariable("ComSpec");
            if (string.IsNullOrWhiteSpace(comspec) || !Path.IsPathFullyQualified(comspec))
                comspec = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), "cmd.exe");

            var psi = new ProcessStartInfo
            {
                FileName = comspec,
                WorkingDirectory = string.IsNullOrWhiteSpace(directorioTrabajo)
                    ? Path.GetDirectoryName(full) ?? AppContext.BaseDirectory
                    : Path.GetFullPath(directorioTrabajo),
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = false,
                RedirectStandardError = false,
                RedirectStandardInput = false
            };
            psi.ArgumentList.Add("/d");
            psi.ArgumentList.Add("/c");
            psi.ArgumentList.Add(full);
            return psi;
        }

        /// <summary>
        /// Rutas que van a interpolarse en el .bat del actualizador: rechaza metacaracteres
        /// de cmd y de expansión de variables.
        /// </summary>
        public static bool EsRutaBatchSegura(string? ruta)
        {
            if (string.IsNullOrWhiteSpace(ruta)) return false;
            if (ruta.Length > 1024) return false;
            if (ruta.IndexOfAny(new[] { '\0', '\r', '\n' }) >= 0) return false;
            foreach (char c in ruta)
            {
                if (c < 32) return false;
                if (c == '%' || c == '!' || c == '"' || c == '^' || c == '&' || c == '|' || c == '<' || c == '>' ||
                    c == '(' || c == ')' || c == '`')
                    return false;
            }
            if (!Path.IsPathFullyQualified(ruta)) return false;
            return true;
        }
    }
}
