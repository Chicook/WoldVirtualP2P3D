// Carga del catalogo unico de STM_QA (catalogo.json) desde C#.
//
// El mismo fichero lo lee la implementacion Python (STM_QA/catalogo.py): asi
// los codigos de diagnostico y las reglas de convencion no divergen entre las
// dos mitades del subsistema. El catalogo se localiza subiendo directorios
// desde el ensamblado hasta encontrar STM_QA/catalogo.json, o bien mediante la
// variable de entorno STM_QA_CATALOGO.
using System.Text.Json;
using System.Text.RegularExpressions;

namespace StmQa;

public sealed class Catalogo
{
    private readonly Dictionary<string, CodigoDiagnostico> _porCodigo = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, Regex> _regex = new(StringComparer.Ordinal);

    public string Ruta { get; }
    public string Version { get; }
    public IReadOnlyList<Regla> Reglas { get; }
    public IReadOnlyList<CodigoDiagnostico> Diagnosticos { get; }

    private Catalogo(string ruta, string version, IReadOnlyList<Regla> reglas, IReadOnlyList<CodigoDiagnostico> diagnosticos)
    {
        Ruta = ruta;
        Version = version;
        Reglas = reglas;
        Diagnosticos = diagnosticos;
        foreach (var codigo in diagnosticos)
        {
            _porCodigo[codigo.Codigo] = codigo;
        }
        foreach (var regla in reglas)
        {
            if (!string.IsNullOrEmpty(regla.Patron))
            {
                _regex[regla.Id] = new Regex(regla.Patron, RegexOptions.IgnoreCase | RegexOptions.Compiled);
            }
        }
    }

    // ------------------------------------------------------------- consultas
    public CodigoDiagnostico? Diagnostico(string? codigo) =>
        codigo is not null && _porCodigo.TryGetValue(codigo, out var ficha) ? ficha : null;

    public Regla? Regla(string id)
    {
        foreach (var regla in Reglas)
        {
            if (regla.Id == id)
            {
                return regla;
            }
        }
        return null;
    }

    public Regex? Patron(string id) => _regex.TryGetValue(id, out var rx) ? rx : null;

    //: Raiz "src/" del taller (STM_QA -> STM_HRTS -> src).
    public string RaizSrc => Directory.GetParent(Directory.GetParent(
        Path.GetDirectoryName(Ruta)!)!.FullName)!.FullName;

    // -------------------------------------------------------------- carga
    public static Catalogo Cargar(string? ruta = null)
    {
        var fichero = ruta ?? Localizar();
        using var doc = JsonDocument.Parse(File.ReadAllText(fichero, System.Text.Encoding.UTF8));
        var raiz = doc.RootElement;

        var version = raiz.TryGetProperty("version", out var v) ? v.GetString() ?? "0.0" : "0.0";

        var reglas = new List<Regla>();
        if (raiz.TryGetProperty("reglas", out var arrReglas) && arrReglas.ValueKind == JsonValueKind.Array)
        {
            foreach (var elemento in arrReglas.EnumerateArray())
            {
                reglas.Add(LeerRegla(elemento));
            }
        }

        var diagnosticos = new List<CodigoDiagnostico>();
        if (raiz.TryGetProperty("diagnosticos", out var arrDiag) && arrDiag.ValueKind == JsonValueKind.Array)
        {
            foreach (var elemento in arrDiag.EnumerateArray())
            {
                diagnosticos.Add(LeerCodigo(elemento));
            }
        }

        return new Catalogo(fichero, version, reglas, diagnosticos);
    }

    private static Regla LeerRegla(JsonElement e) => new(
        Id: Texto(e, "id"),
        Categoria: Texto(e, "categoria", "convencion"),
        Severidad: Texto(e, "severidad", Nivel.Info).ToUpperInvariant(),
        Descripcion: Texto(e, "descripcion"),
        Preventivo: Texto(e, "preventivo"),
        Patron: Texto(e, "patron"),
        Extensiones: LeerLista(e, "extensiones", new[] { ".cs" }),
        Excluir: LeerLista(e, "excluir", Array.Empty<string>()));

    private static CodigoDiagnostico LeerCodigo(JsonElement e) => new(
        Codigo: Texto(e, "codigo").ToUpperInvariant(),
        Titulo: Texto(e, "titulo"),
        Categoria: Texto(e, "categoria", "otro"),
        Severidad: Texto(e, "severidad", Nivel.Info).ToUpperInvariant(),
        Preventivo: Texto(e, "preventivo"));

    private static string Texto(JsonElement e, string clave, string porDefecto = "") =>
        e.TryGetProperty(clave, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? porDefecto : porDefecto;

    private static string[] LeerLista(JsonElement e, string clave, string[] porDefecto)
    {
        if (!e.TryGetProperty(clave, out var v) || v.ValueKind != JsonValueKind.Array)
        {
            return porDefecto;
        }
        var lista = new List<string>();
        foreach (var item in v.EnumerateArray())
        {
            if (item.ValueKind == JsonValueKind.String)
            {
                lista.Add(item.GetString() ?? "");
            }
        }
        return lista.Count > 0 ? lista.ToArray() : porDefecto;
    }

    private static string Localizar()
    {
        var varEntorno = Environment.GetEnvironmentVariable("STM_QA_CATALOGO");
        if (!string.IsNullOrWhiteSpace(varEntorno) && File.Exists(varEntorno))
        {
            return varEntorno;
        }
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null)
        {
            var candidato = Path.Combine(dir.FullName, "catalogo.json");
            if (File.Exists(candidato))
            {
                return candidato;
            }
            dir = dir.Parent;
        }
        throw new FileNotFoundException(
            "No se encontro catalogo.json. Define STM_QA_CATALOGO o coloca el fichero en el arbol de STM_QA.");
    }
}
