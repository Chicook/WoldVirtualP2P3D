// Modelos de datos del subsistema de calidad preventiva STM_QA (lado C#).
//
// Espejo exacto de STM_QA/modelos.py: mismos nombres, mismas severidades y
// misma clasificacion, para que las dos mitades del subsistema produzcan
// informes comparables a partir del catalogo unico (catalogo.json).
namespace StmQa;

/// <summary>Severidades y su puntuacion, de mayor a menor gravedad.</summary>
public static class Nivel
{
    public const string Alta = "ALTA";
    public const string Media = "MEDIA";
    public const string Baja = "BAJA";
    public const string Info = "INFO";
    public const string Limpio = "LIMPIO";

    private static readonly Dictionary<string, int> Pesos = new()
    {
        [Alta] = 40,
        [Media] = 15,
        [Baja] = 5,
        [Info] = 0,
    };

    /// <summary>Peso por defecto de una severidad (0 si es desconocida).</summary>
    public static int Peso(string? severidad) =>
        severidad is not null && Pesos.TryGetValue(severidad, out var peso) ? peso : 0;

    /// <summary>Traduce una puntuacion a un veredicto cualitativo.</summary>
    public static string Clasificar(int puntos) =>
        puntos >= 60 ? Alta : puntos >= 25 ? Media : puntos > 0 ? Baja : Limpio;
}

/// <summary>Convencion del proyecto expresada como expresion regular.</summary>
public sealed record Regla(
    string Id,
    string Categoria,
    string Severidad,
    string Descripcion,
    string Preventivo,
    string Patron,
    string[] Extensiones,
    string[] Excluir)
{
    public int PesoEfectivo() => Nivel.Peso(Severidad);
}

/// <summary>Ficha de un codigo de Roslyn (CS*, CA*, IDE*) con su guia preventiva.</summary>
public sealed record CodigoDiagnostico(
    string Codigo,
    string Titulo,
    string Categoria,
    string Severidad,
    string Preventivo);

/// <summary>Entrada normalizada de un volcado de la extension C# de VS Code.</summary>
public sealed class Diagnostico
{
    public required string Codigo { get; init; }
    public required string Severidad { get; init; }
    public string Mensaje { get; init; } = "";
    public string Archivo { get; init; } = "";
    public int Linea { get; init; }
    public int Columna { get; init; }
    public string Origen { get; init; } = "";
    public bool Conocido { get; init; }
    public string Preventivo { get; init; } = "";

    public string ComoTexto()
    {
        var ubicacion = string.IsNullOrEmpty(Archivo) ? "(sin fichero)" : Archivo;
        if (Linea > 0)
        {
            ubicacion = $"{ubicacion}:{Linea}";
        }
        var guia = string.IsNullOrEmpty(Preventivo) ? "" : $"  ->  {Preventivo}";
        var marca = Conocido ? "" : "  [codigo no catalogado]";
        return $"[{Severidad}] {Codigo}  {ubicacion}  {Mensaje}{marca}{guia}";
    }
}

/// <summary>Coincidencia de una regla de convencion sobre el codigo fuente.</summary>
public sealed class HallazgoCalidad
{
    public required string Id { get; init; }
    public required string Severidad { get; init; }
    public string Descripcion { get; init; } = "";
    public string Origen { get; init; } = "";
    public int Linea { get; init; }
    public string Fragmento { get; init; } = "";
    public string Preventivo { get; init; } = "";

    public string ComoTexto()
    {
        var ubicacion = string.IsNullOrEmpty(Origen) ? "(memoria)" : Origen;
        if (Linea > 0)
        {
            ubicacion = $"{ubicacion}:{Linea}";
        }
        var guia = string.IsNullOrEmpty(Preventivo) ? "" : $"  ->  {Preventivo}";
        return $"[{Severidad}] {Id}  {ubicacion}  {Descripcion}{guia}";
    }
}

/// <summary>
/// Hallazgos de un barrido junto con las senales de cobertura del inventario.
/// <c>Incompleto</c> es la senal que exige el gate (plan §9.3): si el inventario
/// supera el limite de ficheros, el barrido se trunca y el informe NUNCA debe
/// presentarse como "sin conflictos".
/// </summary>
public sealed record ResultadoEscaneo(
    List<HallazgoCalidad> Hallazgos,
    int Inventario,
    int Limite,
    bool Incompleto,
    List<string> Motivos)
{
    public Dictionary<string, object?> ComoDiccionario() => new()
    {
        ["inventario"] = Inventario,
        ["limite"] = Limite,
        ["incompleto"] = Incompleto,
        ["motivos"] = Motivos,
    };
}

/// <summary>Resultado agregado de una pasada del motor de calidad.</summary>
public sealed class InformeCalidad
{
    public List<HallazgoCalidad> Hallazgos { get; } = new();
    public List<Diagnostico> Diagnosticos { get; } = new();
    public Dictionary<string, object?> Resumen { get; } = new();

    /// <summary>El barrido no cubrio todo el inventario (nunca se reporta como limpio).</summary>
    public bool Incompleto { get; set; }

    /// <summary>Motivos de cobertura, p. ej. el truncado del inventario.</summary>
    public List<string> Motivos { get; } = new();

    /// <summary>Puntos: peso de las reglas + peso de las severidades ingeridas.</summary>
    public int Puntos()
    {
        var total = Hallazgos.Sum(h => Nivel.Peso(h.Severidad));
        total += Diagnosticos.Sum(d => Nivel.Peso(d.Severidad));
        return total;
    }

    public string Veredicto() => Nivel.Clasificar(Puntos());
}
