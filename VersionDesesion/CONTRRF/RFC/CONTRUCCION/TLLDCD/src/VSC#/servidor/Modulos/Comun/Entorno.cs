namespace WoldVirtual.Servidor.Modulos.Comun;

/// <summary>Lectura uniforme de la configuración por variables de entorno.</summary>
public static class Entorno
{
    public static string Texto(string clave, string porDefecto = "") =>
        Environment.GetEnvironmentVariable(clave) is { Length: > 0 } valor ? valor : porDefecto;

    public static bool Booleano(string clave, bool porDefecto = false)
    {
        var valor = Environment.GetEnvironmentVariable(clave);
        if (string.IsNullOrWhiteSpace(valor)) return porDefecto;
        return valor.Trim().ToLowerInvariant() is "1" or "true" or "si" or "sí" or "on";
    }

    public static int Entero(string clave, int porDefecto, int minimo, int maximo)
    {
        var valor = Environment.GetEnvironmentVariable(clave);
        return int.TryParse(valor?.Trim(), out var numero) && numero >= minimo && numero <= maximo
            ? numero
            : porDefecto;
    }

    public static int Puerto(string clave, int porDefecto) => Entero(clave, porDefecto, 1, 65535);
}
