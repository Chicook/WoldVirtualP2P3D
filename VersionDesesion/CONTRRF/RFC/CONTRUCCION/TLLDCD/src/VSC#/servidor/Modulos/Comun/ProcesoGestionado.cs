using System.Diagnostics;
using System.Text;

namespace WoldVirtual.Servidor.Modulos.Comun;

/// <summary>
/// Proceso Python supervisado por el servidor: arranque, parada del árbol de
/// procesos y cola de log en memoria (últimas líneas de stdout/stderr).
/// </summary>
public sealed class ProcesoGestionado
{
    private const int MaxLineasLog = 60;
    private readonly object _gate = new();
    private readonly Queue<string> _log = new();
    private Process? _proceso;
    private int? _pid;
    private string _script = "";
    private string _ultimoError = "";

    public bool Activo { get { lock (_gate) return _proceso is { HasExited: false }; } }
    public int? Pid { get { lock (_gate) return Activo ? _pid : null; } }
    public string Script { get { lock (_gate) return _script; } }
    public string UltimoError { get { lock (_gate) return _ultimoError; } }
    public IReadOnlyList<string> Log { get { lock (_gate) return _log.ToArray(); } }

    public void RegistrarError(string mensaje) { lock (_gate) _ultimoError = mensaje; }

    public bool Iniciar(string python, string script, IEnumerable<string> argumentos, string? directorioTrabajo)
    {
        lock (_gate)
        {
            if (_proceso is { HasExited: false }) return true;
            _proceso?.Dispose();
            _proceso = null;
            _pid = null;
            _ultimoError = "";
            _script = script;
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = python,
                    WorkingDirectory = directorioTrabajo ?? Path.GetDirectoryName(script) ?? "",
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    StandardOutputEncoding = Encoding.UTF8,
                    StandardErrorEncoding = Encoding.UTF8
                };
                foreach (var argumento in argumentos) psi.ArgumentList.Add(argumento);
                psi.Environment["PYTHONDONTWRITEBYTECODE"] = "1";
                psi.Environment["PYTHONIOENCODING"] = "utf-8";

                var proceso = new Process { StartInfo = psi, EnableRaisingEvents = true };
                proceso.OutputDataReceived += (_, e) => Anotar(e.Data);
                proceso.ErrorDataReceived += (_, e) => Anotar(e.Data);
                if (!proceso.Start())
                {
                    _ultimoError = "No se pudo iniciar el proceso.";
                    proceso.Dispose();
                    return false;
                }
                _pid = proceso.Id;
                _proceso = proceso;
                Anotar($"[servidor] proceso {proceso.Id} iniciado: {Path.GetFileName(script)}");
                proceso.BeginOutputReadLine();
                proceso.BeginErrorReadLine();
                return true;
            }
            catch (Exception ex)
            {
                _ultimoError = $"No se pudo iniciar {Path.GetFileName(script)}: {ex.Message}";
                return false;
            }
        }
    }

    private void Anotar(string? linea)
    {
        if (string.IsNullOrWhiteSpace(linea)) return;
        lock (_gate)
        {
            _log.Enqueue(linea);
            while (_log.Count > MaxLineasLog) _log.Dequeue();
        }
    }

    public void Detener()
    {
        Process? proceso;
        lock (_gate)
        {
            proceso = _proceso;
            _proceso = null;
            _pid = null;
        }
        if (proceso is null) return;
        try
        {
            if (!proceso.HasExited)
            {
                proceso.Kill(entireProcessTree: true);
                proceso.WaitForExit(3000);
            }
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[procesos] catch Detener: {ex.GetType().Name}: {ex.Message}");
        }
        finally
        {
            proceso.Dispose();
        }
    }
}
