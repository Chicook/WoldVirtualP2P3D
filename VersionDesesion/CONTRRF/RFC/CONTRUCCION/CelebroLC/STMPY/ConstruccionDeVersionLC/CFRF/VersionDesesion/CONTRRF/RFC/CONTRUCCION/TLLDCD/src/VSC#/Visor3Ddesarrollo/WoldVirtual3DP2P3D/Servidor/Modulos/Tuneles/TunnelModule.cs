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
        // Slot por instancia (puerto): evita colisiones entre varios servidores y permite el barrido selectivo.
        _slot = $"servidor-{localPort}";
        // Mata cualquier proceso de túnel huérfano dejado por una ejecución anterior del servidor.
        TunnelProcessRegistry.BarrerHuerfano(_slot);
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _loop = Task.Run(() => RunLoopAsync(localPort, _stop.Token));
        TunelLog.Info("[tunel] Módulo iniciado; buscando proveedores (cloudflared/OpenSSH).");
        return Task.CompletedTask;
    }

    public async Task DetenerAsync()
    {
        if (_stop is null) return;
        try { _stop.Cancel(); } catch { /* intencional: cancelación best-effort del token */ }
        Process? process;
        lock (_gate) { process = _process; _process = null; _publicUrl = null; }
        // Mata el árbol del proceso y olvida su PID (cierre limpio: no debe quedar huérfano).
        TunnelProcessRegistry.MatarYOlvidar(_slot, process);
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
                lock (_gate) { _process = process; _provider = cand.Nombre; _error = null; _publicUrl = null; }

                var timeout = Task.Delay(cand.TimeoutMs, ct);
                var completed = await Task.WhenAny(urlSource.Task, process.WaitForExitAsync(ct), timeout);
                if (completed == urlSource.Task)
                {
                    var url = await urlSource.Task;
                    lock (_gate) _publicUrl = url;
                    // Persistir el PID mientras el túnel está vivo (permite barrer el huérfano tras un crash).
                    TunnelProcessRegistry.Persistir(_slot, process.Id);
                    // Turno liberado en cuanto la URL está publicada.
                    turno?.Dispose(); turno = null;
                    TunelLog.Info($"[tunel] Host público disponible ({cand.Nombre}): {url}");
                    await process.WaitForExitAsync(ct);
                }
                else if (!ct.IsCancellationRequested) SetError("El proveedor no publicó una URL; se reintentará.");
                try { if (!process.HasExited) process.Kill(entireProcessTree: true); } catch { /* intencional: mata el proceso de túnel tras reintento; best-effort */ }
                process.Dispose();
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

    private void SetError(string value) { lock (_gate) { _error = value; _publicUrl = null; } }
    private static async Task PauseAsync(TimeSpan delay, CancellationToken ct) { try { await Task.Delay(delay, ct); } catch (OperationCanceledException) { /* intencional: pausa cancelada; es el camino normal de salida */ } }
}

public static class TunnelEndpoints
{
    public static IEndpointRouteBuilder MapTunnelEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/tunnel/status", (TunnelModule tunnel) => Results.Ok(tunnel.Estado));
        return endpoints;
    }
}
