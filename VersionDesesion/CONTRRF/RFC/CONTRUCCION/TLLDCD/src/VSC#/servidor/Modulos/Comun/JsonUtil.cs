using System.Text.Json;

namespace WoldVirtual.Servidor.Modulos.Comun;

/// <summary>Lecturas tolerantes de campos sobre JSON dinámico de los puentes Python.</summary>
public static class JsonUtil
{
    public static string? Texto(JsonElement elemento, string propiedad) =>
        elemento.ValueKind == JsonValueKind.Object && elemento.TryGetProperty(propiedad, out var valor)
            ? valor.ValueKind switch
            {
                JsonValueKind.String => valor.GetString(),
                JsonValueKind.Null or JsonValueKind.Undefined => null,
                _ => valor.ToString()
            }
            : null;

    public static int Entero(JsonElement elemento, string propiedad, int porDefecto = 0) =>
        elemento.ValueKind == JsonValueKind.Object && elemento.TryGetProperty(propiedad, out var valor) &&
        valor.TryGetInt32(out var numero)
            ? numero
            : porDefecto;

    public static long Largo(JsonElement elemento, string propiedad, long porDefecto = 0) =>
        elemento.ValueKind == JsonValueKind.Object && elemento.TryGetProperty(propiedad, out var valor) &&
        valor.TryGetInt64(out var numero)
            ? numero
            : porDefecto;

    public static bool Booleano(JsonElement elemento, string propiedad, bool porDefecto = false) =>
        elemento.ValueKind == JsonValueKind.Object && elemento.TryGetProperty(propiedad, out var valor)
            ? valor.ValueKind switch
            {
                JsonValueKind.True => true,
                JsonValueKind.False => false,
                _ => porDefecto
            }
            : porDefecto;
}
