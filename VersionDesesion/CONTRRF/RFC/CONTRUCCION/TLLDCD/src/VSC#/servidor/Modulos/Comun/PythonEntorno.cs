using System.Diagnostics;
using System.Text;
using System.Text.Json;

namespace WoldVirtual.Servidor.Modulos.Comun;

/// <summary>
/// Localiza el intérprete Python, la raíz de <c>src</c> y el puente
/// <c>puente_python.py</c>, y ejecuta comandos del puente en un proceso
/// aislado devolviendo la línea JSON que imprime por stdout.
/// </summary>
public static class PythonEntorno
{
    private static readonly object Gate = new();
    private static string? _src;
    private static string? _python;
    private static bool _srcBuscado;
    private static bool _pythonBuscado;

    public static string? ResolverSrc()
    {
        lock (Gate)
        {
            if (_srcBuscado) return _src;
            _srcBuscado = true;
            _src = BuscarSrc();
            return _src;
        }
    }

    public static string? ResolverPython()
    {
        lock (Gate)
        {
            if (_pythonBuscado) return _python;
            _pythonBuscado = true;
            _python = BuscarPython();
            return _python;
        }
    }

    private static string? BuscarSrc()
    {
        var configurado = Environment.GetEnvironmentVariable("WVP_SRC_DIR");
        if (EsSrc(configurado)) return Path.GetFullPath(configurado!);

        foreach (var inicio in new[] { AppContext.BaseDirectory, Directory.GetCurrentDirectory() })
        {
            DirectoryInfo? dir;
            try { dir = new DirectoryInfo(Path.GetFullPath(inicio)); }
            catch (Exception) { continue; }
            while (dir is not null)
            {
                if (EsSrc(dir.FullName)) return dir.FullName;
                dir = dir.Parent;
            }
        }
        return null;
    }

    private static bool EsSrc(string? ruta)
    {
        if (string.IsNullOrWhiteSpace(ruta) || !Directory.Exists(ruta)) return false;
        return File.Exists(Path.Combine(ruta, "VERSION.json"))
            && File.Exists(Path.Combine(ruta, "STM_BKCH", "stm_bkch1", "servidor_oficial.py"));
    }

    private static string? BuscarPython()
    {
        var candidatos = new List<string?> { Environment.GetEnvironmentVariable("WVP_PYTHON") };
        var src = ResolverSrc();
        if (src is not null)
        {
            var contr = Path.GetFullPath(Path.Combine(src, "..", ".."));
            candidatos.Add(Path.Combine(contr, ".dev", ".python", "python.exe"));
            candidatos.Add(Path.Combine(contr, ".dev", "venv", "Scripts", "python.exe"));
            candidatos.Add(Path.Combine(src, "LC_STM", "python", "python.exe"));
        }
        candidatos.Add(Path.Combine(AppContext.BaseDirectory, "python", "python.exe"));

        foreach (var candidato in candidatos)
            if (!string.IsNullOrWhiteSpace(candidato) && File.Exists(candidato))
                return candidato;

        foreach (var nombre in new[] { "python", "python3" })
        {
            var hallado = BuscarEnPath(nombre);
            if (hallado is not null) return hallado;
        }
        return null;
    }

    private static string? BuscarEnPath(string nombre)
    {
        try
        {
            var psi = new ProcessStartInfo
            {
                FileName = OperatingSystem.IsWindows() ? "where" : "which",
                Arguments = nombre,
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true
            };
            using var proceso = Process.Start(psi);
            if (proceso is null) return null;
            var salida = proceso.StandardOutput.ReadLine();
            if (!proceso.WaitForExit(1500)) { try { proceso.Kill(); } catch (Exception) { } }
            var ruta = (salida ?? "").Trim();
            return ruta.Length > 0 && File.Exists(ruta) ? ruta : null;
        }
        catch (Exception)
        {
            return null;
        }
    }

    /// <summary>Ruta absoluta de un script relativo a <c>src</c>, o null si no existe.</summary>
    public static string? RutaScript(string relativo)
    {
        var src = ResolverSrc();
        if (src is null) return null;
        var ruta = Path.Combine(src, relativo.Replace('/', Path.DirectorySeparatorChar));
        return File.Exists(ruta) ? ruta : null;
    }

    public static string? RutaPuente()
    {
        var enSrc = RutaScript("VSC#/servidor/puente/puente_python.py");
        if (enSrc is not null) return enSrc;
        var junto = Path.Combine(AppContext.BaseDirectory, "puente", "puente_python.py");
        return File.Exists(junto) ? junto : null;
    }

    /// <summary>
    /// Ejecuta <c>puente_python.py</c> con <paramref name="argumentos"/> y devuelve el
    /// JSON de la última línea de stdout. Lanza si Python o el puente no existen o si
    /// no hay JSON (con el stderr recortado como pista).
    /// </summary>
    public static async Task<JsonElement> EjecutarPuenteAsync(IEnumerable<string> argumentos, TimeSpan timeout, CancellationToken ct = default)
    {
        var python = ResolverPython()
            ?? throw new InvalidOperationException("No se localizó el intérprete de Python (define WVP_PYTHON).");
        var puente = RutaPuente()
            ?? throw new InvalidOperationException("No se localizó VSC#/servidor/puente/puente_python.py.");
        var src = ResolverSrc();

        var psi = new ProcessStartInfo
        {
            FileName = python,
            WorkingDirectory = src ?? Path.GetDirectoryName(puente)!,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };
        psi.ArgumentList.Add("-I");
        psi.ArgumentList.Add("-u");
        psi.ArgumentList.Add("-B");
        psi.ArgumentList.Add("-X");
        psi.ArgumentList.Add("utf8");
        psi.ArgumentList.Add(puente);
        if (src is not null)
        {
            psi.ArgumentList.Add("--src");
            psi.ArgumentList.Add(src);
        }
        foreach (var argumento in argumentos) psi.ArgumentList.Add(argumento);
        psi.Environment["PYTHONDONTWRITEBYTECODE"] = "1";

        using var proceso = Process.Start(psi)
            ?? throw new InvalidOperationException("No se pudo iniciar Python.");
        var tareaSalida = proceso.StandardOutput.ReadToEndAsync(CancellationToken.None);
        var tareaError = proceso.StandardError.ReadToEndAsync(CancellationToken.None);

        using var limite = CancellationTokenSource.CreateLinkedTokenSource(ct);
        limite.CancelAfter(timeout);
        try
        {
            await proceso.WaitForExitAsync(limite.Token);
        }
        catch (OperationCanceledException)
        {
            try { if (!proceso.HasExited) proceso.Kill(entireProcessTree: true); } catch (Exception) { }
            if (ct.IsCancellationRequested) throw;
            throw new TimeoutException($"El puente Python no respondió en {timeout.TotalSeconds:0.#} s.");
        }

        var salida = await tareaSalida;
        var error = await tareaError;
        var linea = salida
            .Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .LastOrDefault();
        if (string.IsNullOrEmpty(linea))
            throw new InvalidOperationException($"El puente Python no devolvió JSON. {Recortar(error)}");

        try
        {
            using var documento = JsonDocument.Parse(linea);
            return documento.RootElement.Clone();
        }
        catch (JsonException ex)
        {
            throw new InvalidOperationException($"El puente Python devolvió una línea no JSON ({ex.Message}). {Recortar(error)}");
        }
    }

    private static string Recortar(string texto)
    {
        var limpio = (texto ?? "").Trim().Replace('\r', ' ').Replace('\n', ' ');
        return limpio.Length <= 300 ? limpio : limpio[..300] + "…";
    }
}
