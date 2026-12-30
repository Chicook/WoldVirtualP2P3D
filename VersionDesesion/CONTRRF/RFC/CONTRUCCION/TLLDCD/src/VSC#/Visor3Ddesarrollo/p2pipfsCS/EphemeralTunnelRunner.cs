using System;
using Visor3D.Services;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Services.P2PIPFS
{
    internal sealed record EphemeralTunnelResult(string Url, Process Process);

    internal static class EphemeralTunnelRunner
    {
        /// <summary>
        /// Arranca un cliente de túnel y espera a que publique su URL.
        /// Si <paramref name="slot"/> no es nulo, el PID del proceso se persiste en el
        /// registro de túneles en cuanto arranca (no tras validarlo el llamador): así el
        /// barrido de huérfanos puede recuperarlo aunque el visor muera en mitad de la
        /// validación. Si el cliente no llega a publicar, el PID se olvida aquí mismo.
        /// </summary>
        public static async Task<EphemeralTunnelResult?> StartAsync(
            string exe,
            string args,
            string urlPattern,
            int timeoutMs,
            CancellationToken token,
            string? slot = null,
            Action<string>? onDiagnostic = null)
        {
            Process? process = null;
            string? found = null;
            var diagnostics = new ConcurrentQueue<string>();

            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = exe,
                    Arguments = args,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };
                if (Path.GetFileNameWithoutExtension(exe).Contains("cloudflared", StringComparison.OrdinalIgnoreCase))
                    Visor3D.RedP2P.Tuneles.EstadoSesionTunel.AplicarPerfilEfimero(psi);
                process = Process.Start(psi);
                if (process == null) return null;

                if (slot is { Length: > 0 }) TunnelProcessRegistry.Persistir(slot, process.Id);

                using var scanCts = CancellationTokenSource.CreateLinkedTokenSource(token);
                scanCts.CancelAfter(timeoutMs);

                async Task Scan(StreamReader reader, string label)
                {
                    try
                    {
                        while (!scanCts.IsCancellationRequested && !process.HasExited)
                        {
                            string? line = await reader.ReadLineAsync();
                            if (line == null) break;

                            Debug.WriteLine($"[{label}] {line}");
                            diagnostics.Enqueue(line.Trim());
                            while (diagnostics.Count > 12) diagnostics.TryDequeue(out _);
                            try { onDiagnostic?.Invoke(line.Trim()); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                            var match = Regex.Match(line, urlPattern);
                            if (match.Success)
                            {
                                string matched = match.Value;
                                if (!matched.StartsWith("http://") && !matched.StartsWith("https://"))
                                {
                                    matched = "http://" + matched;
                                }

                                found = matched;
                                scanCts.Cancel();
                                return;
                            }
                        }
                    }
                    catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                }

                Task scanOut = Scan(process.StandardOutput, exe);
                Task scanErr = Scan(process.StandardError, exe);
                await Task.WhenAny(
                    scanOut,
                    scanErr,
                    Task.Delay(timeoutMs + 1000, scanCts.Token).ContinueWith(_ => { })
                );

                if (!string.IsNullOrEmpty(found) && !process.HasExited)
                {
                    // Continuar drenando stdout y stderr para que los búferes de tubería del SO
                    // no se llenen y bloqueen el proceso del túnel mientras esté activo
                    _ = Task.Run(async () =>
                    {
                        try
                        {
                            while (!process.HasExited)
                            {
                                var l = await process.StandardOutput.ReadLineAsync().ConfigureAwait(false);
                                if (l == null) break;
                            }
                        }
                        catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                    });
                    _ = Task.Run(async () =>
                    {
                        try
                        {
                            while (!process.HasExited)
                            {
                                var l = await process.StandardError.ReadLineAsync().ConfigureAwait(false);
                                if (l == null) break;
                            }
                        }
                        catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                    });

                    return new EphemeralTunnelResult(found, process);
                }

                bool exited = process.HasExited;
                int exitCode = exited ? process.ExitCode : -1;
                if (!exited) StopProcess(process);
                try { await Task.WhenAll(scanOut, scanErr); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }

                string detail = string.Join(" | ", diagnostics.ToArray().TakeLast(5));
                if (string.IsNullOrWhiteSpace(detail))
                    detail = exited
                        ? $"El proceso terminó sin publicar una URL (código {exitCode})."
                        : $"No publicó una URL en {timeoutMs / 1000} s.";
                try { onDiagnostic?.Invoke(detail); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                if (exited) StopProcess(process);
            }
            catch(Exception ex){
                Debug.WriteLine($"[EphemeralTunnelRunner] {exe}: {ex.Message}");
                try { onDiagnostic?.Invoke($"{Path.GetFileName(exe)}: {ex.Message}"); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                StopProcess(process);
            }

            // Sin URL (o excepción): el proceso se mata y su PID no debe quedar persistido.
            if (slot is { Length: > 0 }) TunnelProcessRegistry.Olvidar(slot);
            return null;
        }

        private static void StopProcess(Process? process)
        {
            try
            {
                process?.Kill(entireProcessTree: true);
                process?.Dispose();
            }
            catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
        }
    }
}

