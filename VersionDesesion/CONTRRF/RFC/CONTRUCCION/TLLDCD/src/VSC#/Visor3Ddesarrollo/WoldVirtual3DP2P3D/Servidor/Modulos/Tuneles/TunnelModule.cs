using System.Diagnostics;
using System.Text.RegularExpressions;
using Visor3D.RedP2P;

namespace WoldVirtual.Servidor.Modulos.Tuneles;

/// <summary>
/// Publica el servidor local con un túnel saliente efímero opcional.
///
/// Delega en <see cref="CatalogoProveedoresTunel"/> la lista de proveedores, sus argumentos,
/// el patrón de URL y el tiempo de espera (una sola fuente de verdad compartida con el visor,
/// hallazgo H-08). Persiste el PID del proceso de túnel con <see cref="TunnelProcessRegistry"/>
/// para poder eliminar un huérfano si el servidor cae sin cierre limpio (efimeridad).
/// </summary>
public sealed class TunnelModule : IAsyncDisposable
{
    private readonly object _gate = new();
    private Process? _process;
    private CancellationTokenSource? _stop;
    private Task? _loop;
    private string? _publicUrl;
    private string _provider = "ninguno";
    private string? _error;
    private string _slot = "servidor";

    /// <summary>Slot del registro de PID: hay un único túnel por instancia de servidor.</summary>
    private const string Slot = "servidor";

    public object Estado
    {
        get { lock (_gate) return new { activo = _publicUrl is not null && _process is { HasExited: false }, url = _publicUrl ?? "", proveedor = _provider, error = _error ?? "" }; }
    }

    public Task IniciarAsync(int localPort, CancellationToken applicationStopping)
    {
        if (Environment.GetEnvironmentVariable("WVP_DISABLE_TUNNEL") == "1")
        {
            _error = "Túnel desactivado para desarrollo local.";
            return Task.CompletedTask;
        }
        if (_loop is not null) return Task.CompletedTask;
        // Mata cualquier cliente de túnel que quedara vivo de una ejecución anterior: si el
        // servidor murió sin pasar por DetenerAsync, el proceso hijo seguiría publicado.
        RegistroPidTunel.BarrerHuerfano(Slot);
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _loop = Task.Run(() => RunLoopAsync(localPort, _stop.Token));
        TunelLog.Info("Módulo de túnel iniciado; buscando cloudflared u OpenSSH.");
        return Task.CompletedTask;
    }

    public async Task DetenerAsync()
    {
        if (_stop is null) return;
        try { _stop.Cancel(); } catch { /* intencional: cancelación best-effort del token */ }
        Process? process;
        lock (_gate) { process = _process; _process = null; _publicUrl = null; }
        RegistroPidTunel.MatarYOlvidar(Slot, process);
        if (_loop is not null) { try { await _loop.WaitAsync(TimeSpan.FromSeconds(3)); } catch { /* intencional: espera acotada del bucle; tiempo agotado tolerable */ } }
        _stop.Dispose(); _stop = null; _loop = null;
    }

    public async ValueTask DisposeAsync() => await DetenerAsync();

    private async Task RunLoopAsync(int port, CancellationToken ct)
    {
        var delay = TimeSpan.FromSeconds(4);
        int idx = 0;
        while (!ct.IsCancellationRequested)
        {
            var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
            if (candidatos.Count == 0)
            {
                SetError("Instala cloudflared o activa OpenSSH para publicar el host.");
                await PauseAsync(CatalogoProveedoresTunel.ConJitter(delay), ct);
                delay = SiguienteBackoff(delay);
                continue;
            }

            var cand = candidatos[idx++ % candidatos.Count];
            if (string.IsNullOrWhiteSpace(cand.Ejecutable))
            {
                SetError($"El proveedor {cand.Nombre} no tiene ejecutable disponible.");
                await PauseAsync(CatalogoProveedoresTunel.ConJitter(delay), ct);
                delay = SiguienteBackoff(delay);
                continue;
            }

            IDisposable? turno = null;
            try
            {
                // Turno por proveedor: serializa los intentos para no chocar con el límite 1-túnel/IP.
                turno = await CatalogoProveedoresTunel.AdquirirTurnoAsync(cand.Clave, TimeSpan.FromSeconds(20), ct).ConfigureAwait(false);

                var urlSource = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
                var start = new ProcessStartInfo(cand.Ejecutable!) { UseShellExecute = false, CreateNoWindow = true };
                start.Arguments = string.Format(cand.PlantillaArgs, port);
                start.RedirectStandardOutput = true;
                start.RedirectStandardError = true;
                var process = new Process { StartInfo = start, EnableRaisingEvents = true };
                process.OutputDataReceived += (_, e) => Scan(e.Data, cand.PatronUrl, urlSource);
                process.ErrorDataReceived += (_, e) => Scan(e.Data, cand.PatronUrl, urlSource);
                if (!process.Start()) throw new InvalidOperationException("No se pudo iniciar el cliente de túnel.");
                process.BeginOutputReadLine(); process.BeginErrorReadLine();
                RegistroPidTunel.Persistir(Slot, process.Id);
                lock (_gate) { _process = process; _provider = launch.Value.Name; _error = null; _publicUrl = null; }

                var timeout = Task.Delay(cand.TimeoutMs, ct);
                var completed = await Task.WhenAny(urlSource.Task, process.WaitForExitAsync(ct), timeout);
                if (completed == urlSource.Task)
                {
                    var url = await urlSource.Task;
                    lock (_gate) _publicUrl = url;
                    TunelLog.Info($"Host público disponible: {url}");
                    await process.WaitForExitAsync(ct);
                }
                else if (!ct.IsCancellationRequested) SetError("El proveedor no publicó una URL; se reintentará.");
                RegistroPidTunel.MatarYOlvidar(Slot, process);
                lock (_gate) { if (ReferenceEquals(_process, process)) _process = null; _publicUrl = null; }
                TunnelProcessRegistry.Olvidar(_slot);
                await PauseAsync(CatalogoProveedoresTunel.ConJitter(delay), ct);
                delay = SiguienteBackoff(delay);
            }
            catch (OperationCanceledException) { break; }
            catch (Exception ex)
            {
                SetError(ex.Message);
                await PauseAsync(CatalogoProveedoresTunel.ConJitter(delay), ct);
                delay = SiguienteBackoff(delay);
            }
            finally
            {
                turno?.Dispose();
            }
        }
    }

    /// <summary>Calcula el siguiente backoff exponencial (máx. 30 s); el jitter se aplica al pausar.</summary>
    private static TimeSpan SiguienteBackoff(TimeSpan actual)
        => TimeSpan.FromSeconds(Math.Min(30, actual.TotalSeconds * 1.5));

    private static void Scan(string? line, string patron, TaskCompletionSource<string> source)
    {
        if (string.IsNullOrWhiteSpace(line) || source.Task.IsCompleted) return;
        var url = Regex.Match(line, patron, RegexOptions.IgnoreCase);
        if (url.Success) source.TrySetResult(url.Value.TrimEnd('/'));
    }

    private static (string Name, string File, Func<int, string[]> Args)? FindCloudflared()
    {
        var env = Environment.GetEnvironmentVariable("CLOUDFLARED_EXE");
        var candidates = new[] { env, Path.Combine(AppContext.BaseDirectory, "cloudflared.exe"), "cloudflared" };
        var found = candidates.FirstOrDefault(path => !string.IsNullOrWhiteSpace(path) && (File.Exists(path) || path == "cloudflared"));
        return found is null ? null : ("Cloudflare Quick Tunnel", found, port => ["tunnel", "--no-autoupdate", "--url", $"http://127.0.0.1:{port}"]);
    }

    private static (string Name, string File, Func<int, string[]> Args)? FindSsh()
    {
        var ssh = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows), "System32", "OpenSSH", "ssh.exe");
        if (!File.Exists(ssh)) ssh = "ssh";
        // accept-new fija (TOFU) la clave del host al primer uso y rechaza un cambio posterior;
        // antes era "=no" con UserKnownHostsFile=NUL, que ni verificaba ni recordaba la clave
        // (riesgo de MITM). Se añade keep-alive TCP/SSH para no dejar la URL muerta en silencio.
        return ("OpenSSH localhost.run", ssh, port =>
        [
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=3",
            "-o", "TCPKeepAlive=yes",
            "-o", "ConnectTimeout=15",
            "-o", "ExitOnForwardFailure=yes",
            "-R", $"80:localhost:{port}",
            "nokey@localhost.run"
        ]);
    }

    private void SetError(string value)
    {
        lock (_gate) { _error = value; _publicUrl = null; }
        TunelLog.Error(value);
    }
    private static async Task PauseAsync(TimeSpan delay, CancellationToken ct) { try { await Task.Delay(delay, ct); } catch (OperationCanceledException) { /* intencional: pausa cancelada; es el camino normal de salida */ } }

    /// <summary>
    /// Registro de PID en disco para el cliente de túnel, autocontenido (solo BCL) para no
    /// acoplar el proyecto Servidor a los proyectos del visor. Persiste el PID y su hora de
    /// arranque; el barrido solo mata procesos cuyo nombre corresponde a un túnel
    /// (ssh/cloudflared) Y cuya hora de arranque coincide, de modo que un PID reciclado por
    /// un proceso ajeno nunca se mata.
    /// </summary>
    private static class RegistroPidTunel
    {
        private static string Carpeta =>
            Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR") is { Length: > 0 } propia
                ? propia
                : Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "WoldVirtualP2P3D");

        private static string Archivo(string slot)
        {
            try { Directory.CreateDirectory(Carpeta); } catch { /* intencional: creacion de carpeta best-effort */ }
            return Path.Combine(Carpeta, $"tunnel-{slot}.pid");
        }

        public static void Persistir(string slot, int pid)
        {
            try
            {
                long ticks = 0;
                try { ticks = Process.GetProcessById(pid).StartTime.ToUniversalTime().Ticks; } catch { /* intencional: hora de arranque opcional; queda en 0 */ }
                File.WriteAllText(Archivo(slot), $"{pid}|{ticks}");
            }
            catch { /* intencional: escritura del PID best-effort */ }
        }

        public static void Olvidar(string slot)
        {
            try
            {
                string ruta = Archivo(slot);
                if (File.Exists(ruta)) File.Delete(ruta);
            }
            catch { /* intencional: borrado del PID best-effort */ }
        }

        public static void BarrerHuerfano(string slot)
        {
            try
            {
                string ruta = Archivo(slot);
                if (!File.Exists(ruta)) return;

                string txt = File.ReadAllText(ruta).Trim();
                Olvidar(slot);

                var partes = txt.Split('|');
                if (partes.Length < 1 || !int.TryParse(partes[0], out int pid)) return;

                Process viejo;
                try { viejo = Process.GetProcessById(pid); }
                catch { return; }   // el proceso ya no existe

                string nombre = viejo.ProcessName.ToLowerInvariant();
                if (!nombre.Contains("ssh") && !nombre.Contains("cloudflared")) return;

                if (partes.Length >= 2 && long.TryParse(partes[1], out long ticks) && ticks > 0)
                {
                    long real = viejo.StartTime.ToUniversalTime().Ticks;
                    if (Math.Abs(real - ticks) > TimeSpan.FromSeconds(5).Ticks) return; // PID reciclado
                }

                viejo.Kill(entireProcessTree: true);
            }
            catch { /* intencional: barrido de huerfano best-effort */ }
        }

        public static void MatarYOlvidar(string slot, Process? proc)
        {
            try { if (proc is { HasExited: false }) proc.Kill(entireProcessTree: true); }
            catch { /* intencional: kill best-effort; el proceso puede haber muerto */ }
            try { proc?.Dispose(); } catch { /* intencional: dispose defensivo del proceso */ }
            Olvidar(slot);
        }
    }
}

public static class TunnelEndpoints
{
    public static IEndpointRouteBuilder MapTunnelEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/tunnel/status", (TunnelModule tunnel) => Results.Ok(tunnel.Estado));
        return endpoints;
    }
}
