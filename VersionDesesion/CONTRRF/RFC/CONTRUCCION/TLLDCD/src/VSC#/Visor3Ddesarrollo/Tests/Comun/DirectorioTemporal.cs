using System;
using System.IO;

namespace Visor3D.Tests.Comun
{
    /// <summary>
    /// Carpeta temporal aislada por prueba: reserva un directorio único bajo
    /// <see cref="Path.GetTempPath"/> y lo elimina al liberar.
    ///
    /// Centraliza el patrón «crear + limpiar en finally» que antes se repetía en
    /// cada prueba y garantiza que ninguna prueba toque el perfil real del
    /// usuario. Al ser <see cref="IDisposable"/>, el compilador cierra el ciclo
    /// de vida aunque la prueba lance una excepción.
    /// </summary>
    public sealed class DirectorioTemporal : IDisposable
    {
        /// <summary>Ruta absoluta del directorio temporal.</summary>
        public string Ruta { get; }

        /// <param name="prefijo">Prefijo legible para identificar la prueba en la carpeta temporal.</param>
        /// <param name="crear">
        /// Si es <c>false</c>, se reserva una ruta única pero NO se crea el
        /// directorio: lo necesitan las pruebas que verifican que «todavía no
        /// existe» antes de que el sistema bajo prueba lo genere.
        /// </param>
        public DirectorioTemporal(string prefijo, bool crear = true)
        {
            Ruta = Path.Combine(Path.GetTempPath(), $"{prefijo}_{Guid.NewGuid():N}");
            if (crear) Directory.CreateDirectory(Ruta);
        }

        /// <summary>Compone una ruta dentro del directorio temporal.</summary>
        public string De(params string[] partes)
        {
            string ruta = Ruta;
            foreach (string parte in partes) ruta = Path.Combine(ruta, parte);
            return ruta;
        }

        public void Dispose()
        {
            try
            {
                if (Directory.Exists(Ruta)) Directory.Delete(Ruta, true);
            }
            catch
            {
                /* intencional: limpieza de temporales best-effort en pruebas */
            }
        }
    }
}
