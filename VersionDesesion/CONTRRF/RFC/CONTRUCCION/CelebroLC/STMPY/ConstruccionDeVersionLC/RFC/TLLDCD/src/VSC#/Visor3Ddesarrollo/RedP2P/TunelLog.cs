using System;
using System.IO;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Registro de diagnóstico del subsistema de túneles efímeros, a fichero.
    ///
    /// El visor se distribuye como WinExe (sin consola) y sus <c>Debug.WriteLine</c>/
    /// <c>Console.WriteLine</c> se pierden en producción; este log conserva la causa real
    /// de cada fallo (TT-20) para poder diagnosticar el túnel tras el hecho.
    /// Escribe en <c>%LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log</c>.
    ///
    /// Archivo compartido (vía &lt;Compile Include&gt;) con el ensamblado del Servidor; solo
    /// depende de la BCL.
    /// </summary>
    internal static class TunelLog
    {
        private static readonly object Candado = new();
        private static readonly string Carpeta = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D", "logs");

        private static string Ruta => Path.Combine(Carpeta, "tunnel.log");

        /// <summary>Registra un evento informativo del ciclo del túnel.</summary>
        public static void Info(string mensaje) => Escribir("INFO", mensaje);

        /// <summary>Registra un fallo del túnel con su causa.</summary>
        public static void Error(string mensaje) => Escribir("ERROR", mensaje);

        private static void Escribir(string nivel, string mensaje)
        {
            try
            {
                lock (Candado)
                {
                    Directory.CreateDirectory(Carpeta);
                    string linea = $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} [{nivel}] {mensaje}{Environment.NewLine}";
                    File.AppendAllText(Ruta, linea);
                }
            }
            catch { /* intencional: log best-effort; nunca debe romper el túnel */ }
        }
    }
}
