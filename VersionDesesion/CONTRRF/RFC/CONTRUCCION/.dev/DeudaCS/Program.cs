// DeudaCS — analizador estatico de deuda tecnica C# del taller WoldVirtualP2P3D.
// Parte C# del subsistema de reduccion de deuda (.dev/DeudaCS + .dev/modulos/deuda.py).
// Emite un informe JSON que el lado Python consume para el registro unificado.
// No es una puerta: es un medidor. Las puertas y estados viven en Python.
using System.Text.Json;
using System.Text.RegularExpressions;

var devDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
if (!File.Exists(Path.Combine(devDir, "gestor_entorno.py")))
    devDir = Directory.GetCurrentDirectory();

string objetivo = args.Length > 0 ? args[0] : Path.Combine(devDir, "..", "TLLDCD", "src");
string salida = args.Length > 1 ? args[1] : Path.Combine(devDir, "deuda_reporte_cs.json");
objetivo = Path.GetFullPath(objetivo);
salida = Path.GetFullPath(salida);

var marcadores = new[] { "TODO", "FIXME", "HACK", "XXX" };
var detalle = new List<Dictionary<string, object>>();
int archivosCs = 0;

var rxAsyncVoid = new Regex(@"async\s+void\s+\w+\s*\([^)]*\)", RegexOptions.Compiled);
var rxCatch = new Regex(@"catch\s*(\([^)]*\))?\s*\{", RegexOptions.Compiled);
var rxMarcador = new Regex(string.Join("|", marcadores.Select(Regex.Escape)), RegexOptions.Compiled);

foreach (var ruta in Directory.EnumerateFiles(objetivo, "*.cs", SearchOption.AllDirectories))
{
    if (ruta.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}") ||
        ruta.Contains($"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}"))
        continue;
    archivosCs++;
    string texto;
    try { texto = File.ReadAllText(ruta); }
    catch (IOException) { continue; }

    string rel = Path.GetRelativePath(objetivo, ruta);

    foreach (Match m in rxAsyncVoid.Matches(texto))
    {
        string? cuerpo = ExtraerCuerpo(texto, m.Index + m.Length);
        if (cuerpo is not null && !cuerpo.Contains("try"))
            detalle.Add(Hallazgo(rel, texto, m.Index, "async_void_sin_try", m.Value));
    }
    foreach (Match m in rxCatch.Matches(texto))
    {
        string? cuerpo = ExtraerCuerpo(texto, m.Index + m.Length);
        if (cuerpo is not null && string.IsNullOrWhiteSpace(QuitarComentarios(cuerpo)))
            detalle.Add(Hallazgo(rel, texto, m.Index, "catch_vacio", "catch { }"));
    }
    foreach (Match m in rxMarcador.Matches(texto))
    {
        string linea = LineaDe(texto, m.Index).Trim();
        if (!linea.StartsWith("// DeudaCS") && !linea.Contains("marcadores"))
            detalle.Add(Hallazgo(rel, texto, m.Index, $"marcador:{m.Value}", linea[..Math.Min(linea.Length, 120)]));
    }
}

var informe = new Dictionary<string, object>
{
    ["generado_utc"] = DateTime.UtcNow.ToString("o"),
    ["objetivo"] = objetivo,
    ["archivos_cs"] = archivosCs,
    ["totales"] = new Dictionary<string, int>
    {
        ["async_void_sin_try"] = detalle.Count(d => (string)d["tipo"] == "async_void_sin_try"),
        ["catch_vacio"] = detalle.Count(d => (string)d["tipo"] == "catch_vacio"),
        ["marcadores"] = detalle.Count(d => ((string)d["tipo"]).StartsWith("marcador:")),
    },
    ["detalle"] = detalle.Take(500).ToList(),
};

Directory.CreateDirectory(Path.GetDirectoryName(salida)!);
File.WriteAllText(salida, JsonSerializer.Serialize(informe, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine($"[DeudaCS] {archivosCs} archivos .cs | " +
    $"async_void_sin_try={((Dictionary<string, int>)informe["totales"])["async_void_sin_try"]} " +
    $"catch_vacio={((Dictionary<string, int>)informe["totales"])["catch_vacio"]} " +
    $"marcadores={((Dictionary<string, int>)informe["totales"])["marcadores"]}");
Console.WriteLine($"[DeudaCS] informe: {salida}");
return 0;

static Dictionary<string, object> Hallazgo(string archivo, string texto, int indice, string tipo, string fragmento) =>
    new()
    {
        ["archivo"] = archivo,
        ["linea"] = texto[..indice].Count(c => c == '\n') + 1,
        ["tipo"] = tipo,
        ["fragmento"] = fragmento,
    };

static string LineaDe(string texto, int indice)
{
    int ini = texto.LastIndexOf('\n', indice) + 1;
    int fin = texto.IndexOf('\n', indice);
    return texto.Substring(ini, (fin < 0 ? texto.Length : fin) - ini);
}

static string? ExtraerCuerpo(string texto, int desde)
{
    int apertura = texto.IndexOf('{', desde);
    if (apertura < 0) return null;
    int profundidad = 0;
    for (int i = apertura; i < texto.Length; i++)
    {
        if (texto[i] == '{') profundidad++;
        else if (texto[i] == '}' && --profundidad == 0)
            return texto.Substring(apertura + 1, i - apertura - 1);
    }
    return null;
}

static string QuitarComentarios(string cuerpo) =>
    Regex.Replace(cuerpo, @"(//[^\n]*|/\*[\s\S]*?\*/)", string.Empty);
