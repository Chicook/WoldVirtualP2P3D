using System.Reflection;

namespace WoldVirtual.Servidor;

/// <summary>
/// Versión única del servidor. Se deriva del ensamblado (definida en
/// <c>WoldVirtual.Servidor.csproj</c>) para no repetir el literal en la raíz,
/// <c>/api/health</c>, el bloque génesis de la cadena y el puente IPC.
/// </summary>
public static class VersionInfo
{
    /// <summary>Versión publicada, p. ej. <c>2.9.5</c>.</summary>
    public static string ProductVersion { get; } = Resolver();

    /// <summary>
    /// Namespace estable de los datos locales del servidor (cadena e IPC).
    /// No debe cambiar al subir <see cref="ProductVersion"/>: hacerlo dejaría
    /// huérfanos los datos de instalaciones anteriores.
    /// </summary>
    public const string DataDirVersion = "2.9.3";

    private static string Resolver()
    {
        var asm = typeof(VersionInfo).Assembly;
        var info = asm.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion;
        if (!string.IsNullOrWhiteSpace(info))
        {
            int plus = info.IndexOf('+'); // descarta metadatos "+<sha>"
            return plus >= 0 ? info[..plus] : info;
        }

        var v = asm.GetName().Version;
        return v is null ? "0.0.0" : $"{v.Major}.{v.Minor}.{v.Build}";
    }
}
