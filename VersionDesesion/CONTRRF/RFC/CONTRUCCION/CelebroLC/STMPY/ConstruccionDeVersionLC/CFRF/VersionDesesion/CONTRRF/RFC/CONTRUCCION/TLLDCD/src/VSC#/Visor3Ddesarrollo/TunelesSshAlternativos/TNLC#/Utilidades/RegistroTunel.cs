#nullable enable
using System;
using System.Diagnostics;
using System.IO;
using System.Text;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Registro de observabilidad de la rotación. Escribe en
    /// <c>%LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log</c> con el mismo formato que el
    /// <c>TunnelLogger</c> del visor, y opcionalmente por consola para el prototipo.
    /// </summary>
    public static class RegistroTunel
    {
        private static readonly object Sync = new();
        private static readonly string LogDir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D",
            "logs");

        /// <summary>Ruta completa del log de túneles.</summary>
        public static string LogPath => Path.Combine(LogDir, "tunnel.log");

        /// <summary>Si es true, además de fichero escribe en <see cref="Console"/>.</summary>
        public static bool TambienConsola { get; set; } = true;

        /// <summary>Escribe una línea de log con marca de tiempo y nivel.</summary>
        public static void Escribir(string slot, string mensaje, string nivel = "INFO")
        {
            string stamp = DateTimeOffset.Now.ToString("yyyy-MM-dd HH:mm:ss.fff zzz");
            string linea = $"[{stamp}] [{slot.ToUpperInvariant()}] [{nivel}] {mensaje}";
            Debug.WriteLine(linea);

            if (TambienConsola)
            {
                try { Console.WriteLine(linea); } catch { /* consola no disponible */ }
            }

            lock (Sync)
            {
                try
                {
                    if (!Directory.Exists(LogDir)) Directory.CreateDirectory(LogDir);

                    var fi = new FileInfo(LogPath);
                    if (fi.Exists && fi.Length > 10 * 1024 * 1024)
                    {
                        string old = Path.Combine(LogDir, "tunnel.log.old");
                        if (File.Exists(old)) File.Delete(old);
                        File.Move(LogPath, old);
                    }

                    File.AppendAllText(LogPath, linea + Environment.NewLine, Encoding.UTF8);
                }
                catch (Exception ex)
                {
                    Debug.WriteLine($"[RegistroTunel] Fallo al escribir log: {ex.Message}");
                }
            }
        }
    }
}
