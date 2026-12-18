using System;
using System.IO;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// R-06: el portal WebNodo tiene una única fuente canónica en
    /// <c>VSC#/Visor3Ddesarrollo/webnodo</c> (la referencian <c>Rutas.json</c> y
    /// los <c>.csproj</c> del visor). La carpeta de distribución portable
    /// <c>WoldVirtual3DP2P3D/webnodo</c> es una copia que el ejecutable usa en
    /// tiempo de ejecución junto a sí mismo. Este test fija la paridad byte a
    /// byte para que cualquier cambio se haga en la fuente y no derive la copia.
    /// </summary>
    public class WebNodoParityTests
    {
        private static readonly string[] Recursos =
        {
            "fallback.py",
            Path.Combine("public", "index.html"),
            Path.Combine("public", "metaverso.jpg")
        };

        /// <summary>
        /// Sube desde el directorio del ensamblado de pruebas hasta la carpeta
        /// que contiene a la vez la fuente y la copia de distribución.
        /// </summary>
        private static string LocalizarRaizVisor()
        {
            var dir = new DirectoryInfo(AppContext.BaseDirectory);
            while (dir != null)
            {
                bool fuente = File.Exists(Path.Combine(dir.FullName, "webnodo", "fallback.py"));
                bool copia = File.Exists(Path.Combine(dir.FullName, "WoldVirtual3DP2P3D", "webnodo", "fallback.py"));
                if (fuente && copia) return dir.FullName;
                dir = dir.Parent;
            }

            throw new DirectoryNotFoundException(
                "No se encontro la raiz del visor (webnodo + WoldVirtual3DP2P3D/webnodo) " +
                "desde " + AppContext.BaseDirectory);
        }

        [Fact]
        public void La_copia_de_distribucion_es_identica_a_la_fuente()
        {
            string raiz = LocalizarRaizVisor();
            string fuente = Path.Combine(raiz, "webnodo");
            string copia = Path.Combine(raiz, "WoldVirtual3DP2P3D", "webnodo");

            foreach (string relativo in Recursos)
            {
                string a = Path.Combine(fuente, relativo);
                string b = Path.Combine(copia, relativo);

                Assert.True(File.Exists(a), $"Falta en la fuente: {a}");
                Assert.True(File.Exists(b), $"Falta en la copia de distribucion: {b}");
                Assert.Equal(File.ReadAllBytes(a), File.ReadAllBytes(b));
            }
        }
    }
}
