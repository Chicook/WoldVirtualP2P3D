using System;
using System.IO;
using System.Runtime.CompilerServices;

namespace Visor3D.Tests
{
    /// <summary>
    /// Entorno hermetico compartido por los tests que tocan <see cref="AppExtractor"/>.
    /// La variable se fija antes de que el tipo estatico se inicialice: su
    /// <c>RuntimeDir</c> se captura en la primera inicializacion y no se puede
    /// redirigir despues.
    /// </summary>
    internal static class RuntimeEnv
    {
        public static string Root { get; } =
            Path.Combine(Path.GetTempPath(), "wvp3d-tests-runtime");

        [ModuleInitializer]
        internal static void Init()
        {
            Directory.CreateDirectory(Root);
            Environment.SetEnvironmentVariable("WOLD_RUNTIME_DIR", Root);
        }

        public static void Clean()
        {
            if (Directory.Exists(Root)) Directory.Delete(Root, recursive: true);
            Directory.CreateDirectory(Root);
        }
    }
}
