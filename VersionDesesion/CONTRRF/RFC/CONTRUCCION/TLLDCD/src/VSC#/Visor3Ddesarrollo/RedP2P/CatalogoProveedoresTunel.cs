using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Definición inmutable de un proveedor de túnel efímero. Es la única fuente de verdad
    /// de argumentos, patrón de URL y tiempo de espera: la consumen los cuatro motores del
    /// visor (<c>P2PTunnelManager</c>, <c>P2PWebNode</c>, <c>MainWindow</c> y
    /// <c>TunnelModule</c> del Servidor) para evitar parámetros divergentes (hallazgo H-08).
    /// </summary>
    /// <param name="Clave">Identificador corto y estable del proveedor (para el turno por proveedor).</param>
    /// <param name="Nombre">Nombre legible para la UI y los diagnósticos.</param>
    /// <param name="Ejecutable">Ruta resuelta del cliente, o <c>"cloudflared"</c>/<c>"ssh"</c> como último recurso del PATH.</param>
    /// <param name="PlantillaArgs">Argumentos con la marca <c>{0}</c> para el puerto local.</param>
    /// <param name="PatronUrl">Expresión regular que extrae la URL pública de la salida del proceso.</param>
    /// <param name="TimeoutMs">Milisegundos máximos esperando la URL pública.</param>
    /// <param name="EsCloudflare">True si es Cloudflare Quick Tunnel (HTTPS sin página de advertencia).</param>
    /// <param name="VidaMaxima">Duración máxima de la sesión antes de renovar (p. ej. Pinggy 60 min); null = sin límite.</param>
    /// <param name="RenovarAntes">Margen de renovación anticipada respecto a <paramref name="VidaMaxima"/>.</param>
    /// <param name="UmbralFallos">Fallos seguidos antes de entrar en cuarentena.</param>
    /// <param name="Cuarentena">Duración de la cuarentena; null = 10 min.</param>
    public readonly record struct ProveedorTunel(
        string Clave,
        string Nombre,
        string? Ejecutable,
        string PlantillaArgs,
        string PatronUrl,
        int TimeoutMs,
        bool EsCloudflare,
        TimeSpan? VidaMaxima = null,
        TimeSpan? RenovarAntes = null,
        int UmbralFallos = 3,
        TimeSpan? Cuarentena = null)
    {
        /// <summary>Duración de cuarentena efectiva (10 min por defecto).</summary>
        public TimeSpan CuarentenaEfectiva => Cuarentena ?? TimeSpan.FromMinutes(10);

        /// <summary>Margen de renovación efectivo (5 min por defecto).</summary>
        public TimeSpan RenovarAntesEfectivo => RenovarAntes ?? TimeSpan.FromMinutes(5);
    }

    /// <summary>
    /// Catálogo único de proveedores de túnel efímero del proyecto WoldVirtualP2P3D.
    ///
    /// Orden de preferencia: Cloudflare Quick Tunnel → srv.us → Pinggy → localhost.run →
    /// serveo.net → zrok (si su agente está instalado).
    /// Cloudflare va primero porque no impone límite de túneles por IP; los proveedores SSH
    /// (localhost.run limita a 1 túnel por IP) actúan como respaldo. La variable de entorno
    /// <see cref="VariablePreferencia"/> (<c>WVP_TUNNEL_PROVIDER=cloudflare|ssh</c>) fuerza el orden.
    ///
    /// Este archivo se comparte (vía &lt;Compile Include&gt;) entre el ensamblado del visor y el
    /// del Servidor para mantener una sola copia de la lógica. Solo depende de la BCL.
    /// </summary>
    public static class CatalogoProveedoresTunel
    {
        /// <summary>Variable de entorno que fuerza el proveedor preferido ("cloudflare" o "ssh").</summary>
        public const string VariablePreferencia = "WVP_TUNNEL_PROVIDER";

        /// <summary>Tiempo máximo de espera de la URL. Cloudflare Quick Tunnel puede tardar 10-25 s.</summary>
        public const int TimeoutCloudflareMs = 25_000;

        /// <summary>Tiempo máximo de espera de la URL para proveedores SSH.</summary>
        public const int TimeoutSshMs = 25_000;

        // Claves estables de proveedor (usadas también por el turno por proveedor).
        public const string ClaveCloudflare = "cloudflare";
        public const string ClaveSrvUs = "srv.us";
        public const string ClavePinggy = "pinggy";
        public const string ClaveLocalhostRun = "localhost.run";
        public const string ClaveServeo = "serveo.net";
        public const string ClaveZrok = "zrok";

        // ── Plantillas de argumentos (un único lugar para todos los motores) ───────────────
        /// <summary>Argumentos de Cloudflare Quick Tunnel, con <c>{0}</c> para el puerto local.</summary>
        public const string ArgsCloudflare =
            "tunnel --no-autoupdate --http-host-header 127.0.0.1:{0} --url http://127.0.0.1:{0}";

        /// <summary>Política OpenSSH: acepta y guarda la clave la primera vez; si cambia, rechaza (anti-MITM).</summary>
        public const string PoliticaHostKeySsh = "accept-new";

        /// <summary>Archivo persistente de claves conocidas propio del visor.</summary>
        public const string ArchivoKnownHostsSsh = "known_hosts_woldvirtual";

        // OpenSSH: acepta y persiste la clave del primer contacto y rechaza un cambio
        // posterior (StrictHostKeyChecking=accept-new). El archivo no es NUL para que
        // la clave sobreviva entre sesiones. keep-alive TCP + SSH evita URLs muertas.
        private static readonly string OpcionesSsh = ConstruirOpcionesSsh();

        private static string ConstruirOpcionesSsh()
        {
            string ruta = RutaKnownHostsSsh().Replace("\"", "'");
            return $"-o StrictHostKeyChecking={PoliticaHostKeySsh} " +
                   $"-o \"UserKnownHostsFile={ruta}\" " +
                   "-o ServerAliveInterval=30 -o ServerAliveCountMax=3 " +
                   "-o TCPKeepAlive=yes -o ConnectTimeout=15 -o ExitOnForwardFailure=yes";
        }

        /// <summary>Ruta del <c>known_hosts</c> persistente (configurable con <c>WVP_SSH_KNOWN_HOSTS</c>).</summary>
        public static string RutaKnownHostsSsh()
        {
            string? configurada = Environment.GetEnvironmentVariable("WVP_SSH_KNOWN_HOSTS");
            if (!string.IsNullOrWhiteSpace(configurada)) return configurada.Trim();

            string perfil = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            if (string.IsNullOrWhiteSpace(perfil)) perfil = Path.GetTempPath();
            string carpeta = Path.Combine(perfil, ".ssh");
            try { Directory.CreateDirectory(carpeta); }
            catch { /* intencional: ssh informará del error; la ruta sigue siendo válida */ }
            return Path.Combine(carpeta, ArchivoKnownHostsSsh);
        }

        /// <summary>Expresión regular que extrae la URL de Cloudflare Quick Tunnel.</summary>
        public const string PatronCloudflare = @"https://[\w\-]+\.trycloudflare\.com";
        private const string PatronSrvUs = @"https?://(?:[\w\-]+\.)+srv\.us";
        private const string PatronPinggy = @"https?://[\w\-]+(?:\.[\w\-]+)?\.(?:pinggy\.link|pinggy-free\.link)";
        private const string PatronLocalhostRun = @"https?://[\w\-]+\.lhr\.life";
        // serveo.net excluye el host del panel web (console.serveo.net).
        private const string PatronServeo = @"https?://(?!console\b)[\w\-]+\.serveo\.net|https?://[\w\-]+\.serveousercontent\.com";
        private const string PatronZrok = @"https?://[\w\-]+\.shares\.zrok\.io";

        // Turno por proveedor: serializa los intentos de conexión del MISMO proveedor para no
        // chocar con el límite 1-túnel/IP de localhost.run ni provocar "thundering herd".
        private static readonly ConcurrentDictionary<string, SemaphoreSlim> Turnos =
            new(StringComparer.OrdinalIgnoreCase);

        /// <summary>
        /// Devuelve los proveedores disponibles, ya en orden de preferencia y con el ejecutable
        /// resuelto. Cloudflare solo aparece si su cliente está localizable, salvo que la
        /// preferencia lo fuerce explícitamente (en ese caso se incluye para dar un error claro).
        /// </summary>
        public static IReadOnlyList<ProveedorTunel> ObtenerCandidatos()
        {
            string preferencia = (Environment.GetEnvironmentVariable(VariablePreferencia) ?? "").Trim();
            bool forzarSsh = preferencia.Equals("ssh", StringComparison.OrdinalIgnoreCase);
            bool forzarCloudflare = preferencia.Equals("cloudflare", StringComparison.OrdinalIgnoreCase);

            var lista = new List<ProveedorTunel>(3);

            if (!forzarSsh)
            {
                string? cf = ResolverCloudflared();
                if (cf is not null || forzarCloudflare)
                {
                    lista.Add(new ProveedorTunel(
                        ClaveCloudflare, "Cloudflare Quick Tunnel", cf ?? "cloudflared",
                        ArgsCloudflare, PatronCloudflare, TimeoutCloudflareMs, true));
                }
            }

            string ssh = ResolverSsh();
            // IPv4 explícito: el reenvío con "localhost" puede resolver a ::1 mientras el
            // servicio local escucha sólo en 127.0.0.1, y el proveedor devuelve 502.
            lista.Add(new ProveedorTunel(
                ClaveSrvUs, "srv.us", ssh,
                $"{OpcionesSsh} -R 1:127.0.0.1:{{0}} srv.us",
                PatronSrvUs, TimeoutSshMs, false));
            lista.Add(new ProveedorTunel(
                ClavePinggy, "Pinggy", ssh,
                $"-p 443 {OpcionesSsh} -R0:127.0.0.1:{{0}} free.pinggy.io",
                PatronPinggy, TimeoutSshMs, false,
                VidaMaxima: TimeSpan.FromMinutes(60),
                RenovarAntes: TimeSpan.FromMinutes(5)));
            lista.Add(new ProveedorTunel(
                ClaveLocalhostRun, "localhost.run", ssh,
                $"{OpcionesSsh} -R 80:127.0.0.1:{{0}} nokey@localhost.run",
                PatronLocalhostRun, TimeoutSshMs, false));
            lista.Add(new ProveedorTunel(
                ClaveServeo, "serveo.net", ssh,
                $"{OpcionesSsh} -R 80:127.0.0.1:{{0}} serveo.net",
                PatronServeo, TimeoutSshMs, false));

            // zrok solo entra si su agente está instalado: lanzar un binario ausente en cada
            // vuelta gastaría un turno sin posibilidad de éxito.
            string? zrok = ResolverZrok();
            if (zrok is not null)
            {
                lista.Add(new ProveedorTunel(
                    ClaveZrok, "zrok", zrok,
                    "share public 127.0.0.1:{0} --headless",
                    PatronZrok, 30_000, false));
            }

            return lista;
        }

        /// <summary>
        /// Catálogo restringido al flujo de cadena efímera de túneles: solo Cloudflare
        /// Quick Tunnel, sin proveedores SSH de respaldo. El proveedor aparece siempre
        /// (aunque <c>cloudflared.exe</c> aún no esté instalado) porque el motor lo
        /// descarga al primer intento. Al ser el único proveedor, no se le aplica
        /// cuarentena por fallos seguidos (solo un 429 explícito lo enfría brevemente)
        /// para que un fallo transitorio no deje la cadena sin túneles.
        /// </summary>
        public static IReadOnlyList<ProveedorTunel> ObtenerSoloCloudflare()
        {
            string? cf = ResolverCloudflared();
            return new[]
            {
                new ProveedorTunel(
                    ClaveCloudflare, "Cloudflare Quick Tunnel", cf ?? "cloudflared",
                    ArgsCloudflare, PatronCloudflare, TimeoutCloudflareMs, true,
                    UmbralFallos: int.MaxValue,
                    Cuarentena: TimeSpan.FromSeconds(20))
            };
        }

        /// <summary>
        /// Resuelve la ruta de <c>cloudflared.exe</c> buscando en las ubicaciones habituales.
        /// No descarga: la descarga la hacen los módulos que la necesiten (evita efectos de red aquí).
        /// </summary>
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

            foreach (var loc in candidatos)
            {
                if (string.IsNullOrWhiteSpace(loc)) continue;
                try
                {
                    // Ruta concreta existente: se acepta sin ejecutar nada (detección barata).
                    if (loc != "cloudflared" && File.Exists(loc)) return loc;
                    // Búsqueda en PATH: se confirma ejecutando --version.
                    if (loc == "cloudflared" && EjecutaVersion(loc)) return loc;
                }
                catch { /* intencional: candidato no valido; se prueba el siguiente */ }
            }

            // Buscar en .dev\CS\runtime\cloudflared\cloudflared.exe subiendo desde AppBase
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
            catch { /* intencional: búsqueda opcional en árbol de desarrollo */ }

            return null;
        }

        /// <summary>Resuelve el cliente OpenSSH de Windows, con "ssh" del PATH como último recurso.</summary>
        public static string ResolverSsh()
        {
            string ssh = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.Windows),
                "System32", "OpenSSH", "ssh.exe");
            return File.Exists(ssh) ? ssh : "ssh";
        }

        /// <summary>
        /// Busca el agente zrok en el PATH sin ejecutar nada (detección barata por vuelta del
        /// bucle de túnel). Devuelve null si no está instalado.
        /// </summary>
        public static string? ResolverZrok()
        {
            try
            {
                string? configurado = Environment.GetEnvironmentVariable("ZROK_EXE");
                if (!string.IsNullOrWhiteSpace(configurado) && File.Exists(configurado)) return configurado;

                string path = Environment.GetEnvironmentVariable("PATH") ?? "";
                foreach (string dir in path.Split(Path.PathSeparator))
                {
                    if (string.IsNullOrWhiteSpace(dir)) continue;
                    string candidato = Path.Combine(dir.Trim(), "zrok.exe");
                    if (File.Exists(candidato)) return candidato;
                }
            }
            catch { /* intencional: detección best-effort; sin zrok se omite el proveedor */ }
            return null;
        }

        /// <summary>
        /// Aplica un jitter de ±<paramref name="fraccion"/> (por defecto ±20 %) a una espera en
        /// segundos, para que varias instancias no reconecten en sincronía (evita "thundering herd").
        /// </summary>
        public static int ConJitter(int segundos, double fraccion = 0.2)
        {
            if (segundos <= 0) return segundos;
            double factor = 1.0 + (Random.Shared.NextDouble() * 2.0 - 1.0) * fraccion;
            int valor = (int)Math.Round(segundos * factor);
            return Math.Max(1, valor);
        }

        /// <summary>Versión de <see cref="ConJitter(int, double)"/> para <see cref="TimeSpan"/>.</summary>
        public static TimeSpan ConJitter(TimeSpan espera, double fraccion = 0.2)
        {
            if (espera <= TimeSpan.Zero) return espera;
            return TimeSpan.FromMilliseconds(ConJitter((int)Math.Ceiling(espera.TotalMilliseconds), fraccion));
        }

        /// <summary>
        /// Adquiere el turno de conexión de un proveedor (mutex lógico por proveedor). Se libera
        /// soltando el objeto devuelto. Si no se consigue en <paramref name="esperaMax"/>, devuelve
        /// <c>null</c> y el llamador continúa en modo best-effort (no bloquea el bucle de túnel).
        /// </summary>
        public static async Task<IDisposable?> AdquirirTurnoAsync(
            string clave, TimeSpan esperaMax, CancellationToken token)
        {
            if (string.IsNullOrWhiteSpace(clave)) return null;
            var sem = Turnos.GetOrAdd(clave, _ => new SemaphoreSlim(1, 1));
            try
            {
                if (!await sem.WaitAsync(esperaMax, token).ConfigureAwait(false)) return null;
            }
            catch (OperationCanceledException) { return null; }
            return new LiberadorTurno(sem);
        }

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

        /// <summary>Libera el turno del proveedor exactamente una vez.</summary>
        private sealed class LiberadorTurno : IDisposable
        {
            private SemaphoreSlim? _sem;
            public LiberadorTurno(SemaphoreSlim sem) => _sem = sem;
            public void Dispose()
            {
                var s = Interlocked.Exchange(ref _sem, null);
                if (s is null) return;
                try { s.Release(); } catch { /* intencional: liberar turno best-effort */ }
            }
        }
    }
}
