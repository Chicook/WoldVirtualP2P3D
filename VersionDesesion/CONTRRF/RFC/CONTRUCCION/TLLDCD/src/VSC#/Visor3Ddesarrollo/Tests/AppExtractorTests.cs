using System;
using System.IO;
using System.Reflection;
using Visor3D;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Extraccion del runtime embebido: la cache solo se reutiliza si el marcador
    /// y los hashes cuadran, y ninguna entrada de ZIP puede salirse del
    /// directorio de extraccion (zip-slip). Todo ocurre bajo un directorio
    /// temporal fijado por <see cref="RuntimeEnv"/>.
    /// </summary>
    public sealed class AppExtractorTests : IDisposable
    {
        private static readonly string Marker = Path.Combine(RuntimeEnv.Root, ".extracted");

        public AppExtractorTests()
        {
            AppExtractor.SilentErrors = true;
            RuntimeEnv.Clean();
        }

        public void Dispose()
        {
            try { if (Directory.Exists(RuntimeEnv.Root)) Directory.Delete(RuntimeEnv.Root, recursive: true); } catch { }
        }

        [Fact]
        public void RuntimeDir_RespetaLaVariableDeEntornoDePruebas()
        {
            Assert.Equal(
                Path.GetFullPath(RuntimeEnv.Root),
                Path.GetFullPath(AppExtractor.RuntimeDir));
        }

        [Theory]
        [InlineData("motor/godot.exe")]
        [InlineData("sub/dir/archivo.txt")]
        public void ResolverRutaEntrada_PermiteRutasRelativas(string entrada)
        {
            string destino = RuntimeEnv.Root;
            string ruta = ResolverRutaEntrada(destino, entrada);

            Assert.StartsWith(Path.GetFullPath(destino), Path.GetFullPath(ruta));
        }

        [Theory]
        [InlineData("../fuera.txt")]
        [InlineData("..\\fuera.txt")]
        [InlineData("a/../../fuera.txt")]
        [InlineData("C:\\Windows\\fuera.txt")]
        public void ResolverRutaEntrada_RechazaEscapeDelDirectorio(string entrada)
        {
            Assert.Throws<InvalidDataException>(
                () => ResolverRutaEntrada(RuntimeEnv.Root, entrada));
        }

        [Fact]
        public void CalcularSha256_CoincideConElValorConocido()
        {
            string archivo = Path.Combine(RuntimeEnv.Root, "abc.bin");
            File.WriteAllText(archivo, "abc");

            Assert.Equal(
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
                CalcularSha256(archivo));
        }

        [Fact]
        public void CalcularSha256_DeArchivoAusente_DevuelveNull()
        {
            Assert.Null(CalcularSha256(Path.Combine(RuntimeEnv.Root, "no-existe.bin")));
        }

        [Fact]
        public void CacheValida_SeReutilizaSinExtraer()
        {
            EscribirMarcadorValido();

            Assert.True(AppExtractor.EnsureExtracted());
            Assert.True(File.Exists(Marker));
        }

        [Fact]
        public void CacheConHashManipulado_SeDescartaYSeIntentaExtraer()
        {
            EscribirMarcadorValido();
            File.WriteAllText(AppExtractor.GodotExePath, "manipulado");

            Assert.False(AppExtractor.EnsureExtracted());
            Assert.False(File.Exists(Marker));
            Assert.True(Directory.Exists(AppExtractor.RuntimeDir));
        }

        private static string ResolverRutaEntrada(string destDir, string entryName)
        {
            var metodo = typeof(AppExtractor).GetMethod(
                "ResolverRutaEntrada",
                BindingFlags.NonPublic | BindingFlags.Static)
                ?? throw new InvalidOperationException("AppExtractor.ResolverRutaEntrada no encontrado");
            try
            {
                return (string)metodo.Invoke(null, new object[] { destDir, entryName })!;
            }
            catch (TargetInvocationException ex) when (ex.InnerException != null)
            {
                throw ex.InnerException;
            }
        }

        private static string? CalcularSha256(string path)
        {
            var metodo = typeof(AppExtractor).GetMethod(
                "CalcularSha256",
                BindingFlags.NonPublic | BindingFlags.Static,
                binder: null,
                types: new[] { typeof(string) },
                modifiers: null)
                ?? throw new InvalidOperationException("AppExtractor.CalcularSha256(string) no encontrado");
            return (string?)metodo.Invoke(null, new object[] { path });
        }

        private static void EscribirMarcadorValido()
        {
            Directory.CreateDirectory(Path.GetDirectoryName(AppExtractor.GodotExePath)!);
            Directory.CreateDirectory(AppExtractor.ConstructorTemplateDir);
            File.WriteAllText(AppExtractor.GodotExePath, "motor-falso");

            string buildId = typeof(AppExtractor).Assembly.ManifestModule.ModuleVersionId.ToString();
            string godotHash = CalcularSha256(AppExtractor.GodotExePath) ?? "";
            File.WriteAllLines(Marker, new[]
            {
                AppExtractor.Version,
                "build_id=" + buildId,
                "pck_sha256=",
                "godot_sha256=" + godotHash,
                "dao_patch_sha256=",
                "lucia_sha256="
            });
        }
    }
}
