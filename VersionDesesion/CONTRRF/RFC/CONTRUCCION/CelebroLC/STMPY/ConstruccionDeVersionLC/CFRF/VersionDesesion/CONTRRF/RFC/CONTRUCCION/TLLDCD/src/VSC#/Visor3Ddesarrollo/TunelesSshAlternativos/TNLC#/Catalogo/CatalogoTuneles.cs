#nullable enable
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Catálogo de proveedores en orden de preferencia y resolución de ejecutables.
    ///
    /// Orden: Cloudflare → srv.us → Pinggy → localhost.run → serveo.net → zrok.
    /// Solo la BCL: se puede enlazar desde el visor o desde el Servidor sin dependencias extra.
    /// Las plantillas están en una sola línea, sin <c>^</c>, listas para
    /// <see cref="ProcessStartInfo.Arguments"/>.
    /// </summary>
    public static class CatalogoTuneles
    {
        // ── Claves estables ─────────────────────────────────────────────────────────────
        public const string ClaveCloudflare = "cloudflare";
        public const string ClaveSrvUs = "srv.us";
        public const string ClavePinggy = "pinggy";
        public const string ClaveLocalhostRun = "localhost.run";
        public const string ClaveServeo = "serveo.net";
        public const string ClaveZrok = "zrok";

        // ── Opciones SSH comunes ─────────────────────────────────────────────────────────
        // Riesgo MITM aceptado y documentado (decisión D4) SOLO para túneles efímeros.
        private const string OpcionesSsh =
            "-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL " +
            "-o ServerAliveInterval=30 -o ServerAliveCountMax=3 " +
            "-o TCPKeepAlive=yes -o ConnectTimeout=15 -o ExitOnForwardFailure=yes";

        // ── Patrones de URL ─────────────────────────────────────────────────────────────
        public const string PatronCloudflare = @"https://[\w\-]+\.trycloudflare\.com";
        public const string PatronSrvUs = @"https?://(?:[\w\-]+\.)+srv\.us";
        public const string PatronPinggy = @"https?://[\w\-]+(?:\.[\w\-]+)?\.(?:pinggy\.link|pinggy-free\.link)";
        public const string PatronLocalhostRun = @"https?://[\w\-]+\.lhr\.life";
        // serveo excluye el host del panel web (console.serveo.net).
        public const string PatronServeo =
            @"https?://(?!console\b)[\w\-]+\.serveo\.net|https?://[\w\-]+\.serveousercontent\.com";
        public const string PatronZrok = @"https?://[\w\-]+\.shares\.zrok\.io";

        // ── Tiempos ─────────────────────────────────────────────────────────────────────
        public const int TimeoutCloudflareMs = 25_000;
        public const int TimeoutSshMs = 25_000;
        public const int TimeoutZrokMs = 30_000;

        /// <summary>
        /// Devuelve el catálogo por defecto ya en orden de rotación.
        /// Los ejecutables se resuelven aquí; si no existen, la entrada se conserva con la ruta
        /// simbólica del PATH para que el supervisor pueda reportar un error claro.
        /// </summary>
        public static IReadOnlyList<ProveedorTunel> Predeterminados()
        {
            string? cloudflared = ResolverCloudflared();
            string ssh = ResolverSsh();
            string zrok = ResolverZrok();

            return new List<ProveedorTunel>
            {
                new(
                    ClaveCloudflare,
                    "Cloudflare Quick Tunnel",
                    TipoProveedor.Cloudflare,
                    cloudflared ?? "cloudflared",
                    "tunnel --no-autoupdate --http-host-header 127.0.0.1:{0} --url http://127.0.0.1:{0}",
                    PatronCloudflare,
                    TimeoutCloudflareMs),

                new(
                    ClaveSrvUs,
                    "srv.us",
                    TipoProveedor.Ssh,
                    ssh,
                    $"{OpcionesSsh} -R 1:localhost:{{0}} srv.us",
                    PatronSrvUs,
                    TimeoutSshMs),

                new(
                    ClavePinggy,
                    "Pinggy",
                    TipoProveedor.Ssh,
                    ssh,
                    $"-p 443 {OpcionesSsh} -R0:localhost:{{0}} free.pinggy.io",
                    PatronPinggy,
                    TimeoutSshMs,
                    VidaMaxima: TimeSpan.FromMinutes(60),
                    RenovarAntes: TimeSpan.FromMinutes(5)),

                new(
                    ClaveLocalhostRun,
                    "localhost.run",
                    TipoProveedor.Ssh,
                    ssh,
                    $"{OpcionesSsh} -R 80:localhost:{{0}} nokey@localhost.run",
                    PatronLocalhostRun,
                    TimeoutSshMs),

                new(
                    ClaveServeo,
                    "serveo.net",
                    TipoProveedor.Ssh,
                    ssh,
                    $"{OpcionesSsh} -R 80:localhost:{{0}} serveo.net",
                    PatronServeo,
                    TimeoutSshMs),

                new(
                    ClaveZrok,
                    "zrok",
                    TipoProveedor.Agente,
                    zrok,
                    "share public 127.0.0.1:{0} --headless",
                    PatronZrok,
                    TimeoutZrokMs)
            };
        }

        /// <summary>Busca <c>cloudflared.exe</c> en las ubicaciones habituales. No descarga nada.</summary>
        public static string? ResolverCloudflared()
        {
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string appBase = AppContext.BaseDirectory;
            string? configurado = Environment.GetEnvironmentVariable("CLOUDFLARED_EXE");

            string[] candidatos =
            {
                configurado ?? "",
                "cloudflared",
                Path.Combine(appBase, "cloudflared.exe"),
                Path.Combine(localApp, "WoldVirtualP2P3D", "bin", "cloudflared.exe"),
                Path.Combine(localApp, "WoldVirtualP2P3D", "cloudflared.exe"),
                Path.Combine(Path.GetTempPath(), "cloudflared.exe"),
                Path.Combine(localApp, "Programs", "cloudflared", "cloudflared.exe"),
                Path.Combine(progFiles, "Cloudflare", "cloudflared.exe"),
                @"C:\ProgramData\chocolatey\bin\cloudflared.exe",
                Path.Combine(localApp, "Microsoft", "WinGet", "Links", "cloudflared.exe")
            };

            foreach (string loc in candidatos)
            {
                if (string.IsNullOrWhiteSpace(loc)) continue;
                try
                {
                    if (loc != "cloudflared" && File.Exists(loc)) return loc;
                    if (loc == "cloudflared" && EjecutaVersion(loc)) return loc;
                }
                catch { /* candidato no válido: se prueba el siguiente */ }
            }

            // .dev\CS\runtime\cloudflared\cloudflared.exe subiendo desde AppBase
            try
            {
                string? dir = appBase;
                for (int i = 0; i < 10 && dir != null; i++)
                {
                    string devCf = Path.Combine(dir, ".dev", "CS", "runtime", "cloudflared", "cloudflared.exe");
                    if (File.Exists(devCf)) return devCf;
                    dir = Directory.GetParent(dir)?.FullName;
                }
            }
            catch { /* búsqueda opcional en árbol de desarrollo */ }

            return null;
        }

        /// <summary>Resuelve el cliente OpenSSH de Windows, con <c>ssh</c> del PATH como último recurso.</summary>
        public static string ResolverSsh()
        {
            string ssh = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.Windows),
                "System32", "OpenSSH", "ssh.exe");
            return File.Exists(ssh) ? ssh : "ssh";
        }

        /// <summary>Resuelve el agente de zrok, con <c>zrok</c> del PATH como último recurso.</summary>
        public static string ResolverZrok()
            => EjecutaVersion("zrok") ? "zrok" : "zrok";

        private static bool EjecutaVersion(string exe)
        {
            try
            {
                using var p = Process.Start(new ProcessStartInfo
                {
                    FileName = exe,
                    Arguments = "--version",
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                });
                return p is not null && p.WaitForExit(3000) && p.ExitCode == 0;
            }
            catch { return false; }
        }
    }
}
