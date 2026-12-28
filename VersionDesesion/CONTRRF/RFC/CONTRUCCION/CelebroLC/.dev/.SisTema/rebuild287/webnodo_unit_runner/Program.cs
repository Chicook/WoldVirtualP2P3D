using System.Reflection;
using System.IO;

var asm = Assembly.LoadFrom(args[0]);
if (args.Length > 2 && args[1] == "--extraer-pck")
{
    using var origen = asm.GetManifestResourceStream("Visor3D.wvp3d.pck") ?? throw new InvalidOperationException("PCK no incrustado");
    using var destino = File.Create(args[2]);
    origen.CopyTo(destino);
    Console.WriteLine($"PCK extraído: {origen.Length} bytes");
    return 0;
}
var tipo = asm.GetType("Visor3D.Services.WebNodoService", true)!;
var flags = BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public;
object Invocar(string nombre, params object[] valores) => tipo.GetMethod(nombre, flags)!.Invoke(null, valores)!;
int fallos = 0;
void Comprobar(string nombre, bool ok)
{
    Console.WriteLine($"[{(ok ? "OK" : "FALLO")}] {nombre}");
    if (!ok) fallos++;
}
var local = ("DAO-preview.exe", "", "—", "2.8.7");
foreach (var caso in new[] { ("v2.8.6", false), (" V2.8.7 ", true), ("v2.9.0", true), ("desconocida", false) })
{
    var remota = ("DAO.exe", "https://example.invalid/official", "20", caso.Item1);
    var elegido = ((string, string, string, string))Invocar("SeleccionarRelease", local, remota, "2.8.7");
    Comprobar("Selección " + caso.Item1, elegido == (caso.Item2 ? remota : local));
}
Comprobar("Misma versión acepta prefijo", (bool)Invocar("EsVersionInstalada", " V2.8.7 ", "2.8.7"));
Comprobar("Nueva versión no sirve bytes locales", !(bool)Invocar("EsVersionInstalada", "2.9.0", "2.8.7"));
var actual = ("Nuevo.exe", "https://example.invalid/new", "20", "3.1.0");
Comprobar("Anuncio vigente no retrocede", ((string, string, string, string))Invocar("SeleccionarRelease", actual,
    ("Anterior.exe", "https://example.invalid/old", "10", "3.0.0"), "2.8.7") == actual);
var normalizado = ((string, string, string, string))Invocar("NormalizarReleaseLocal", ("Antiguo.exe", "https://example.invalid/old", "1", "0.0.0"));
var instalada = (string)tipo.GetProperty("VersionInstalada", flags)!.GetValue(null)!;
Comprobar("Semilla obsoleta reemplazada por runtime", normalizado.Item4 == instalada && normalizado.Item1 != "Antiguo.exe" && normalizado.Item2 == "");
var carpeta = Path.GetDirectoryName(Path.GetFullPath(args[0]))!;
var fixture = Path.Combine(carpeta, "webnodo_release_fixture.json");
File.WriteAllText(fixture, "{\"version\":\"2.9.1\",\"assets\":[{\"name\":\"DAO.exe\",\"url\":\"https://example.invalid/asset\",\"size\":1048576}]}");
try
{
    var lectura = ((string, string, string, string))Invocar("LeerReleaseParaPrueba", fixture);
    Comprobar("Release JSON conserva versión y asset", lectura.Item1 == "DAO.exe" && lectura.Item4 == "2.9.1" && lectura.Item3 == "1.0");
}
finally { File.Delete(fixture); }
var portal = Path.Combine(carpeta, "webnodo_portal_fixture.json");
try
{
    Invocar("GuardarReleasePortal", portal);
    using var documento = System.Text.Json.JsonDocument.Parse(File.ReadAllText(portal));
    var raiz = documento.RootElement;
    Comprobar("Anuncio auxiliar coincide con runtime", raiz.GetProperty("version_instalada").GetString() == instalada && raiz.GetProperty("version").GetString() == (string)tipo.GetProperty("ExeVersion", flags)!.GetValue(null)!);
    Comprobar("Token API sin credencial P2P", raiz.GetProperty("api_token").GetString()!.Length == 32 && !raiz.TryGetProperty("invitacion", out _));
}
finally { File.Delete(portal); }
if (args.Length > 1 && args[1] == "--lucia")
{
    var tipoLucia = asm.GetType("Visor3D.Services.ServidorLucIAOficial", true)!;
    using var servicio = (IDisposable)Activator.CreateInstance(tipoLucia, 18765)!;
    var inicio = (Task<bool>)tipoLucia.GetMethod("IniciarAsync")!.Invoke(servicio, new object[] { CancellationToken.None })!;
    Comprobar("C# inicia cerebro real por lanzador", inicio.GetAwaiter().GetResult());
    Comprobar("Cerebro responde saludo en puerto solicitado", (bool)tipoLucia.GetMethod("EstaListo")!.Invoke(servicio, null)!);
}
if (args.Length > 2 && args[1] == "--paquete")
{
    using var incrustado = asm.GetManifestResourceStream("Visor3D.wvp3d.pck")!;
    using var esperado = File.OpenRead(args[2]);
    Comprobar("Mundo incrustado coincide con paquete probado", System.Security.Cryptography.SHA256.HashData(incrustado).SequenceEqual(System.Security.Cryptography.SHA256.HashData(esperado)));
}
Console.WriteLine($"Resultado: {fallos} fallos");
return fallos == 0 ? 0 : 1;
