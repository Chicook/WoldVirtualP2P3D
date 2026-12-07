// Ingesta de diagnosticos de VS Code / Roslyn para STM_QA (lado C#).
//
// Normaliza el volcado que exporta la extension C# de VS Code (un array JSON
// con resource/code/severity/message/startLineNumber...) a una lista de
// Diagnostico homogenea. Cada entrada se contrasta con el catalogo para
// adjuntar su guia preventiva.
using System.Text.Json;

namespace StmQa;

public static class Ingesta
{
    //: Severidad numerica del volcado (bitflags de la extension C#): 8=error, 4=warning, 2=info, 1=oculto.
    private static readonly Dictionary<long, string> SeveridadNum = new()
    {
        [8] = Nivel.Alta,
        [4] = Nivel.Media,
        [2] = Nivel.Info,
        [1] = Nivel.Info,
    };

    private static readonly Dictionary<string, string> SeveridadTexto = new(StringComparer.OrdinalIgnoreCase)
    {
        ["error"] = Nivel.Alta,
        ["warning"] = Nivel.Media,
        ["warn"] = Nivel.Media,
        ["info"] = Nivel.Info,
        ["information"] = Nivel.Info,
        ["hint"] = Nivel.Baja,
        ["hidden"] = Nivel.Info,
    };

    private static readonly string[] ClavesFichero = { "resource", "file", "uri", "path", "fileName" };
    private static readonly string[] ClavesLinea = { "startLineNumber", "line", "startLine", "lineNumber" };
    private static readonly string[] ClavesColumna = { "startColumn", "column", "col", "startCol" };

    /// <summary>Traduce la severidad cruda (int o string) a una severidad de STM_QA.</summary>
    public static string NormalizarSeveridad(JsonElement valor)
    {
        switch (valor.ValueKind)
        {
            case JsonValueKind.Number when valor.TryGetInt64(out var numero):
                return SeveridadNum.TryGetValue(numero, out var porNumero) ? porNumero : Nivel.Info;
            case JsonValueKind.String:
                var texto = (valor.GetString() ?? "").Trim().ToLowerInvariant();
                if (long.TryParse(texto, out var comoNumero))
                {
                    return SeveridadNum.TryGetValue(comoNumero, out var porNumeroTexto) ? porNumeroTexto : Nivel.Info;
                }
                return SeveridadTexto.TryGetValue(texto, out var porTexto) ? porTexto : Nivel.Info;
            default:
                return Nivel.Info;
        }
    }

    /// <summary>Lee un volcado JSON y devuelve los diagnosticos normalizados.</summary>
    public static List<Diagnostico> Cargar(string ruta, Catalogo catalogo)
    {
        using var doc = JsonDocument.Parse(File.ReadAllText(ruta, System.Text.Encoding.UTF8));
        var lista = new List<Diagnostico>();
        foreach (var entrada in ExtraerLista(doc.RootElement))
        {
            lista.Add(ADiagnostico(entrada, catalogo, ruta));
        }
        return lista;
    }

    private static IEnumerable<JsonElement> ExtraerLista(JsonElement raiz)
    {
        if (raiz.ValueKind == JsonValueKind.Array)
        {
            return raiz.EnumerateArray().Where(e => e.ValueKind == JsonValueKind.Object).ToList();
        }
        if (raiz.ValueKind == JsonValueKind.Object)
        {
            foreach (var clave in new[] { "diagnostics", "Diagnostics", "items", "entries", "problems" })
            {
                if (raiz.TryGetProperty(clave, out var valor) && valor.ValueKind == JsonValueKind.Array)
                {
                    return valor.EnumerateArray().Where(e => e.ValueKind == JsonValueKind.Object).ToList();
                }
            }
        }
        return Array.Empty<JsonElement>();
    }

    private static Diagnostico ADiagnostico(JsonElement e, Catalogo catalogo, string ruta)
    {
        var codigo = PrimeroTexto(e, new[] { "code", "Code", "id" }).ToUpperInvariant();
        var ficha = catalogo.Diagnostico(codigo);
        return new Diagnostico
        {
            Codigo = string.IsNullOrEmpty(codigo) ? "(sin-codigo)" : codigo,
            Severidad = e.TryGetProperty("severity", out var sev) ? NormalizarSeveridad(sev)
                : e.TryGetProperty("Severity", out var sev2) ? NormalizarSeveridad(sev2) : Nivel.Info,
            Mensaje = PrimeroTexto(e, new[] { "message", "Message", "text" }).Trim(),
            Archivo = PrimeroTexto(e, ClavesFichero).Trim(),
            Linea = (int)PrimeroNumero(e, ClavesLinea),
            Columna = (int)PrimeroNumero(e, ClavesColumna),
            Origen = ruta,
            Conocido = ficha is not null,
            Preventivo = ficha?.Preventivo ?? "",
        };
    }

    private static string PrimeroTexto(JsonElement e, string[] claves)
    {
        foreach (var clave in claves)
        {
            if (e.TryGetProperty(clave, out var v) && v.ValueKind == JsonValueKind.String)
            {
                var texto = v.GetString();
                if (!string.IsNullOrEmpty(texto))
                {
                    return texto;
                }
            }
        }
        return "";
    }

    private static long PrimeroNumero(JsonElement e, string[] claves)
    {
        foreach (var clave in claves)
        {
            if (e.TryGetProperty(clave, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetInt64(out var numero))
            {
                return numero;
            }
        }
        return 0;
    }

    /// <summary>Cuenta diagnosticos por severidad, por codigo y detecta los no catalogados.</summary>
    public static Dictionary<string, object?> Resumen(IEnumerable<Diagnostico> diagnosticos)
    {
        var lista = diagnosticos.ToList();
        var porSeveridad = new Dictionary<string, int>();
        var porCodigo = new Dictionary<string, int>();
        var noCatalogados = new Dictionary<string, int>();
        foreach (var d in lista)
        {
            porSeveridad[d.Severidad] = porSeveridad.GetValueOrDefault(d.Severidad) + 1;
            porCodigo[d.Codigo] = porCodigo.GetValueOrDefault(d.Codigo) + 1;
            if (!d.Conocido)
            {
                noCatalogados[d.Codigo] = noCatalogados.GetValueOrDefault(d.Codigo) + 1;
            }
        }
        return new Dictionary<string, object?>
        {
            ["total"] = lista.Count,
            ["por_severidad"] = porSeveridad,
            ["por_codigo"] = porCodigo.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key)
                .ToDictionary(kv => kv.Key, kv => kv.Value),
            ["no_catalogados"] = noCatalogados,
        };
    }
}
