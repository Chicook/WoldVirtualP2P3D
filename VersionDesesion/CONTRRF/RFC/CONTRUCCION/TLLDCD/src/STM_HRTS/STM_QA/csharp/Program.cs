// Consola del subsistema de calidad preventiva STM_QA (lado C#).
//
// Espejo de STM_QA/__main__.py. Uso:
//
//     dotnet run -- catalogo
//     dotnet run -- escanear                 (reglas de convencion)
//     dotnet run -- escanear --rutas <dir>
//     dotnet run -- ingesta <volcado.json>   (normaliza diagnosticos)
//     dotnet run -- puerta                   (paso bloqueante de CI)
//     dotnet run -- puerta --dump <volcado.json>
//     dotnet run -- informe                  (escaneo + diagnosticos)
//     dotnet run -- estado
//
// Codigos de salida: 0 = limpio, 1 = hallazgos/regresiones, 2 = error de uso.
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using StmQa;

var orden = args.Length > 0 ? args[0].ToLowerInvariant() : "";
if (string.IsNullOrEmpty(orden) || orden is "-h" or "--help" or "ayuda")
{
    Ayuda();
    return 2;
}

// Recorta la orden y reparte el resto en opciones y posicionales.
var resto = args.Skip(1).ToList();
var opciones = new Opciones(resto);

try
{
    return orden switch
    {
        "catalogo" => CmdCatalogo(opciones),
        "escanear" => CmdEscanear(opciones),
        "ingesta" => CmdIngesta(opciones),
        "puerta" => CmdPuerta(opciones),
        "informe" => CmdInforme(opciones),
        "estado" => CmdEstado(opciones),
        _ => Uso($"orden desconocida: {orden}"),
    };
}
catch (FileNotFoundException ex)
{
    Console.Error.WriteLine($"no se encontro un recurso necesario: {ex.Message}");
    return 2;
}
catch (JsonException ex)
{
    Console.Error.WriteLine($"volcado JSON invalido: {ex.Message}");
    return 2;
}
catch (ArgumentException ex)
{
    Console.Error.WriteLine($"error: {ex.Message}");
    return 2;
}

// ------------------------------------------------------------------ ordenes
static int CmdCatalogo(Opciones op)
{
    var catalogo = Catalogo.Cargar();
    var datos = new Dictionary<string, object?>
    {
        ["version"] = catalogo.Version,
        ["ruta"] = catalogo.Ruta,
        ["diagnosticos"] = catalogo.Diagnosticos.Select(d => new Dictionary<string, object?>
        {
            ["codigo"] = d.Codigo,
            ["titulo"] = d.Titulo,
            ["categoria"] = d.Categoria,
            ["severidad"] = d.Severidad,
        }).ToList(),
        ["reglas"] = catalogo.Reglas.Select(r => new Dictionary<string, object?>
        {
            ["id"] = r.Id,
            ["categoria"] = r.Categoria,
            ["severidad"] = r.Severidad,
            ["descripcion"] = r.Descripcion,
        }).ToList(),
    };
    if (op.Json)
    {
        ImprimirJson(datos);
        return 0;
    }
    Console.WriteLine($"Catalogo v{datos["version"]}  ({datos["ruta"]})");
    Console.WriteLine($"\nCodigos de diagnostico ({catalogo.Diagnosticos.Count}):");
    foreach (var d in catalogo.Diagnosticos)
    {
        Console.WriteLine($"  [{d.Severidad,-5}] {d.Codigo,-8} {d.Categoria,-12} {d.Titulo}");
    }
    Console.WriteLine($"\nReglas de convencion ({catalogo.Reglas.Count}):");
    foreach (var r in catalogo.Reglas)
    {
        Console.WriteLine($"  [{r.Severidad,-5}] {r.Id,-24} {r.Descripcion}");
    }
    return 0;
}

static int CmdEscanear(Opciones op)
{
    var motor = new MotorCalidad(op.Rutas);
    var reglas = ResolverReglas(op, motor.Catalogo);
    var informe = motor.Escanear(op.Rutas, reglas);
    if (op.Json)
    {
        ImprimirJson(MotorCalidad.InformeADiccionario(informe));
    }
    else
    {
        foreach (var h in informe.Hallazgos)
        {
            Console.WriteLine(h.ComoTexto());
        }
        Console.WriteLine($"\n{informe.Hallazgos.Count} hallazgos | veredicto: {informe.Veredicto()}");
    }
    return informe.Hallazgos.Count == 0 ? 0 : 1;
}

static int CmdIngesta(Opciones op)
{
    if (op.Posicionales.Count == 0)
    {
        return Uso("ingesta requiere al menos un fichero de volcado");
    }
    var catalogo = Catalogo.Cargar();
    var diagnosticos = op.Posicionales.SelectMany(f => Ingesta.Cargar(f, catalogo)).ToList();
    var resumen = Ingesta.Resumen(diagnosticos);
    if (op.Json)
    {
        ImprimirJson(resumen);
        return 0;
    }
    foreach (var d in diagnosticos)
    {
        Console.WriteLine(d.ComoTexto());
    }
    Console.WriteLine($"\n{resumen["total"]} diagnosticos  |  por severidad: {Formato(resumen["por_severidad"])}");
    if (resumen["no_catalogados"] is Dictionary<string, int> noCat && noCat.Count > 0)
    {
        Console.WriteLine($"  codigos no catalogados: {Formato(noCat)}");
    }
    return diagnosticos.Count == 0 ? 0 : 1;
}

static int CmdPuerta(Opciones op)
{
    var motor = new MotorCalidad(op.Rutas);
    var reglas = ResolverReglas(op, motor.Catalogo);
    var resultado = motor.Puerta(op.Rutas, op.Dumps, op.SeveridadMinima, reglas);
    if (op.Json)
    {
        ImprimirJson(resultado);
        return (bool)resultado["bloquea"]! ? 1 : 0;
    }
    var detalle = (Dictionary<string, object?>)resultado["detalle"]!;
    var escaneoResumen = (Dictionary<string, object?>)detalle["escaneo"]!;
    var diagResumen = (Dictionary<string, object?>)detalle["diagnosticos"]!;
    Console.WriteLine($"Escaneo      : {escaneoResumen["total"]} hallazgos");
    Console.WriteLine($"Diagnosticos : {diagResumen["total"]} entradas");
    if (resultado["reglas"] is List<string> alcance)
    {
        Console.WriteLine($"Alcance      : {string.Join(", ", alcance)}");
    }
    Console.WriteLine($"Puntuacion   : {resultado["puntos"]} | veredicto {resultado["veredicto"]}");
    var incompleto = (bool)resultado["incompleto"]!;
    var bloquea = (bool)resultado["bloquea"]!;
    if (incompleto)
    {
        // Un barrido truncado nunca se presenta como "sin conflictos" (plan §9.3).
        Console.WriteLine("Cobertura    : INCOMPLETA (inventario por encima del limite)");
    }
    if (bloquea)
    {
        Console.WriteLine("\nPUERTA: BLOQUEADA");
    }
    else if (incompleto)
    {
        Console.WriteLine("\nPUERTA: ABIERTA (cobertura incompleta, revise los motivos)");
    }
    else
    {
        Console.WriteLine("\nPUERTA: ABIERTA (sin regresiones)");
    }
    foreach (var motivo in (List<string>)resultado["motivos"]!)
    {
        Console.WriteLine($"  - {motivo}");
    }
    return bloquea ? 1 : 0;
}

static int CmdInforme(Opciones op)
{
    var motor = new MotorCalidad(op.Rutas);
    var reglas = ResolverReglas(op, motor.Catalogo);
    var informe = motor.Informe(op.Rutas, op.Dumps, reglas);
    if (op.Json)
    {
        ImprimirJson(MotorCalidad.InformeADiccionario(informe));
    }
    else
    {
        foreach (var h in informe.Hallazgos)
        {
            Console.WriteLine(h.ComoTexto());
        }
        foreach (var d in informe.Diagnosticos)
        {
            Console.WriteLine(d.ComoTexto());
        }
        Console.WriteLine("\n--- resumen ---");
        ImprimirJson(informe.Resumen);
    }
    return informe.Puntos() == 0 ? 0 : 1;
}

static int CmdEstado(Opciones op)
{
    var datos = new MotorCalidad().Estado();
    if (op.Json)
    {
        ImprimirJson(datos);
        return 0;
    }
    Console.WriteLine($"Catalogo  : {datos["catalogo"]} (v{datos["version_catalogo"]})");
    Console.WriteLine($"Contenido : {datos["reglas"]} reglas, {datos["codigos"]} codigos");
    var existencia = (Dictionary<string, bool>)datos["raices_existen"]!;
    foreach (var raiz in (List<string>)datos["raices"]!)
    {
        var marca = existencia.GetValueOrDefault(raiz) ? "ok " : "FALTA";
        Console.WriteLine($"{marca,-5} {raiz}");
    }
    return 0;
}

// -------------------------------------------------------------------- util
/// <summary>
/// Resuelve --reglas contra el catalogo. Un id desconocido lanza
/// <see cref="ArgumentException"/>: un typo no debe vaciar el gate de CI
/// (exito por ausencia) en vez de bloquearlo.
/// </summary>
static HashSet<string>? ResolverReglas(Opciones op, Catalogo catalogo)
{
    if (op.Reglas is null || op.Reglas.Count == 0)
    {
        return null;
    }
    var conocidas = new HashSet<string>(catalogo.Reglas.Select(r => r.Id), StringComparer.Ordinal);
    var desconocidas = op.Reglas.Where(r => !conocidas.Contains(r))
        .OrderBy(r => r, StringComparer.Ordinal).ToList();
    if (desconocidas.Count > 0)
    {
        throw new ArgumentException(
            $"regla(s) desconocida(s): {string.Join(", ", desconocidas)}; " +
            $"disponibles: {string.Join(", ", conocidas.OrderBy(r => r, StringComparer.Ordinal))}");
    }
    return new HashSet<string>(op.Reglas, StringComparer.Ordinal);
}

static int Uso(string mensaje)
{
    Console.Error.WriteLine($"error: {mensaje}");
    Ayuda();
    return 2;
}

static void Ayuda()
{
    Console.WriteLine(
        "Subsistema de calidad preventiva STM_QA.\n\n" +
        "  stm-qa catalogo                 lista codigos y reglas\n" +
        "  stm-qa escanear [--rutas <r>..]  reglas de convencion\n" +
        "  stm-qa ingesta <volcado.json>   normaliza diagnosticos\n" +
        "  stm-qa puerta [--dump <f>..]     paso bloqueante de CI\n" +
        "  stm-qa informe [--dump <f>..]    pasada completa\n" +
        "  stm-qa estado                    panorama del subsistema\n\n" +
        "Opciones: --json | --rutas <ruta>.. | --dump <fichero>.. | --severidad-minima MEDIA|ALTA\n" +
        "          --reglas <id,id>  (alcance del gate; p. ej. QA-MARCADOR-CONFLICTO)");
}

static void ImprimirJson(object? datos)
{
    var opciones = new JsonSerializerOptions
    {
        WriteIndented = true,
        Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
    };
    Console.WriteLine(JsonSerializer.Serialize(datos, opciones));
}

static string Formato(object? valor)
{
    if (valor is Dictionary<string, int> mapa)
    {
        return "{" + string.Join(", ", mapa.Select(kv => $"{kv.Key}: {kv.Value}")) + "}";
    }
    return valor?.ToString() ?? "";
}

// --------------------------------------------------------- parser de opciones
internal sealed class Opciones
{
    public bool Json { get; private set; }
    public List<string>? Rutas { get; private set; }
    public List<string> Dumps { get; } = new();
    public List<string>? Reglas { get; private set; }
    public string SeveridadMinima { get; private set; } = Nivel.Media;
    public List<string> Posicionales { get; } = new();

    public Opciones(List<string> args)
    {
        for (var i = 0; i < args.Count; i++)
        {
            switch (args[i])
            {
                case "--json":
                    Json = true;
                    break;
                case "--rutas":
                    Rutas = new List<string>();
                    while (i + 1 < args.Count && !args[i + 1].StartsWith("--"))
                    {
                        Rutas.Add(args[++i]);
                    }
                    break;
                case "--dump":
                    if (i + 1 < args.Count)
                    {
                        Dumps.Add(args[++i]);
                    }
                    break;
                case "--reglas":
                    if (i + 1 < args.Count && !args[i + 1].StartsWith("--"))
                    {
                        Reglas = args[++i]
                            .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
                            .ToList();
                    }
                    break;
                case "--severidad-minima":
                    if (i + 1 < args.Count)
                    {
                        SeveridadMinima = args[++i].ToUpperInvariant();
                    }
                    break;
                default:
                    if (args[i].StartsWith("--"))
                    {
                        continue;
                    }
                    Posicionales.Add(args[i]);
                    break;
            }
        }
    }
}
