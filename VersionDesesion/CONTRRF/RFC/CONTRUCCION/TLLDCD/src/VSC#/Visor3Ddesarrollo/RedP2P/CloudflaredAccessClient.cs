using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Cliente TCP local opcional para una URL efímera de Cloudflare.
    ///
    /// Los Quick Tunnels públicos ya admiten HTTPS/WSS directo, por lo que el
    /// metaverso no necesita este adaptador en el camino normal. Se conserva
    /// como pieza de compatibilidad para el caso explícito en que una operadora
    /// proteja el extremo con Cloudflare Access o se quiera materializar un
    /// puerto TCP local: cloudflared access tcp --hostname HOST --url 127.0.0.1:PUERTO.
    /// El proceso usa el mismo registro de PID/huérfanos que los túneles.
    /// </summary>
    public sealed class CloudflaredAccessClient : IDisposable
    {
        private readonly object _sync = new();
        private Process? _proceso;
        private bool _disposeado;
        private readonly string _slot;

        public string Hostname { get; private set; } = "";
        public int PuertoLocal { get; }
        public bool Activo
        {
            get
            {
                lock (_sync)
                    return _proceso != null && !_proceso.HasExited;
            }
        }

        public CloudflaredAccessClient(int puertoLocal, string slot = "access")
        {
            PuertoLocal = puertoLocal;
            _slot = slot;
        }

        public static string? EncontrarCloudflared()
        {
            string? configurado = Environment.GetEnvironmentVariable("CLOUDFLARED_EXE");
            string[] candidatos =
            [
                configurado ?? "",
                Path.Combine(AppContext.BaseDirectory, "cloudflared.exe"),
                "cloudflared"
            ];
            return candidatos.FirstOrDefault(p =>
                !string.IsNullOrWhiteSpace(p) && (p == "cloudflared" || File.Exists(p)));
        }

        public static string NormalizarHostname(string urlOHost)
        {
            string valor = (urlOHost ?? "").Trim();
            if (Uri.TryCreate(valor, UriKind.Absolute, out var uri))
                return uri.Host;
            return valor.TrimEnd('/');
        }

        /// <summary>
        /// Arranca el adaptador. Devuelve true si el proceso quedó vivo; el puerto
        /// puede tardar unos instantes en aceptar conexiones mientras Cloudflare resuelve.
        /// </summary>
        public async Task<bool> IniciarAsync(string urlOHost, CancellationToken cancellationToken = default)
        {
            Detener();
            string? exe = EncontrarCloudflared();
            if (exe == null) return false;

            string host = NormalizarHostname(urlOHost);
            if (string.IsNullOrWhiteSpace(host)) return false;

            TunnelProcessRegistry.BarrerHuerfano(_slot);
            var psi = new ProcessStartInfo
            {
                FileName = exe,
                Arguments = $"access tcp --hostname \"{host}\" --url 127.0.0.1:{PuertoLocal}",
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true
            };

            var proc = new Process { StartInfo = psi, EnableRaisingEvents = true };
            try
            {
                if (!proc.Start()) return false;
                lock (_sync)
                {
                    if (_disposeado)
                    {
                        try { proc.Kill(entireProcessTree: true); } catch { }
                        return false;
                    }
                    _proceso = proc;
                    Hostname = host;
                }
                TunnelProcessRegistry.Persistir(_slot, proc.Id);

                // Drenar los pipes: cloudflared deja de escribir/logs si se llenan.
                _ = Task.Run(async () =>
                {
                    try { while (await proc.StandardOutput.ReadLineAsync() != null) { } } catch { }
                });
                _ = Task.Run(async () =>
                {
                    try { while (await proc.StandardError.ReadLineAsync() != null) { } } catch { }
                });

                await Task.Delay(250, cancellationToken).ConfigureAwait(false);
                return !proc.HasExited;
            }
            catch
            {
                try { proc.Dispose(); } catch { }
                return false;
            }
        }

        public void Detener()
        {
            Process? proc;
            lock (_sync)
            {
                proc = _proceso;
                _proceso = null;
                Hostname = "";
            }
            TunnelProcessRegistry.MatarYOlvidar(_slot, proc);
        }

        public void Dispose()
        {
            lock (_sync)
            {
                if (_disposeado) return;
                _disposeado = true;
            }
            Detener();
        }
    }
}
