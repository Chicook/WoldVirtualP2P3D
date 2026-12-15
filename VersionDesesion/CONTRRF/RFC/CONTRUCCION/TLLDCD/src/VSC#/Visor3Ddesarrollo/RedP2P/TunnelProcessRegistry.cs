using System;
using Visor3D.Services;
using System.Diagnostics;
using System.IO;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Persiste en disco el PID del proceso del túnel efímero y elimina los restos
    /// (procesos huérfanos) de ejecuciones anteriores.
    ///
    /// Motivación: el visor se distribuye como un único .exe. Si el usuario lo finaliza
    /// desde el Administrador de tareas, o el sistema lo mata, el evento de cierre nunca
    /// se ejecuta y los procesos hijos del túnel (<c>ssh.exe</c> / <c>cloudflared.exe</c>)
    /// quedan vivos: el puerto local sigue ocupado y el túnel público permanece activo en
    /// segundo plano. Al persistir el PID y validar el nombre del proceso y su hora de
    /// arranque, podemos matar exactamente ese proceso en el siguiente arranque sin riesgo
    /// de matar un proceso ajeno que hubiera reciclado el mismo PID.
    ///
    /// Se usa un "<c>slot</c>" por túnel para poder gestionar varios a la vez
    /// (p. ej. "p2p" para la API P2P y "webnodo" para el portal del metaverso).
    ///
    /// Postura de seguridad:
    ///   · La carpeta de PID puede redirigirse con <c>WVP_TUNNEL_PID_DIR</c>, pero
    ///     la variable se lee EN CADA LLAMADA y solo se acepta si es una ruta
    ///     absoluta, sin caracteres de control, que no sea una raiz/unidad y que no
    ///     contenga puntos de reparseo; en caso contrario se usa la ruta canonica
    ///     de LocalAppData.
    ///   · El nombre del slot se sanea antes de construir el nombre de fichero,
    ///     de modo que un slot manipulado no escapa de la carpeta.
    ///   · El barrido solo mata procesos cuyo nombre corresponde a un tunel
    ///     (ssh/cloudflared) Y cuya hora de arranque coincide con la guardada:
    ///     un PID reciclado por un proceso ajeno nunca se mata.
    /// </summary>
    /// <remarks>
    /// Spanish: Persiste el PID del tunel y barre los procesos huerfanos. La carpeta
    /// se valida en cada llamada, el slot se sanea, y el barrido solo mata procesos
    /// de tunel con hora de arranque coincidente (nunca un PID reciclado).
    /// 
    /// English: Persists the tunnel PID and sweeps orphan processes. The folder is
    /// validated on every call, the slot is sanitized, and the sweep only kills
    /// tunnel processes whose start time matches (never a recycled PID).
    /// </remarks>
    internal static class TunnelProcessRegistry
    {
        private static string CarpetaActual()
        {
            string porDefecto = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "WoldVirtualP2P3D");
            string? custom = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            if (!string.IsNullOrWhiteSpace(custom))
            {
                try
                {
                    string limpia = custom.Trim();
                    bool control = false;
                    foreach (char c in limpia)
                    {
                        if (c == '\0' || c == '\r' || c == '\n' || char.IsControl(c)) { control = true; break; }
                    }
                    if (Path.IsPathFullyQualified(limpia) && !control)
                    {
                        string full = Path.GetFullPath(limpia);
                        string? root = Path.GetPathRoot(full);
                        bool esRaiz = root != null &&
                            full.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
                                .Equals(root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar),
                                        StringComparison.OrdinalIgnoreCase);
                        if (!esRaiz && !Visor3D.Seguridad.Blindaje.RutasSeguras.TienePuntoReparseo(full))
                            return full;
                    }
                }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }
            return Path.GetFullPath(porDefecto);
        }

        private static string Archivo(string slot)
        {
            string carpeta = CarpetaActual();
            try
            {
                Directory.CreateDirectory(carpeta);
            }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error creando carpeta", ex);
            }
            string nombreSlot = string.IsNullOrWhiteSpace(slot)
                ? "default"
                : Visor3D.Seguridad.Blindaje.RutasSeguras.SanearNombreArchivo(slot, "default");
            return Path.Combine(carpeta, $"tunnel-{nombreSlot}.pid");
        }

        /// <summary>Registra el PID y su hora de arranque para poder validarlo más adelante.</summary>
        public static void Persistir(string slot, int pid)
        {
            try
            {
                long ticks = 0;
                try
                {
                    ticks = Process.GetProcessById(pid).StartTime.ToUniversalTime().Ticks;
                }
                catch (Exception ex)
                {
                    VisorLog.Error("TunnelProcessRegistry: error obteniendo StartTime de PID", ex);
                }
                File.WriteAllText(Archivo(slot), $"{pid}|{ticks}");
            }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error persistiendo PID", ex);
            }
        }

        /// <summary>Olvida el PID registrado (tras un cierre limpio).</summary>
        public static void Olvidar(string slot)
        {
            try
            {
                string ruta = Archivo(slot);
                if (File.Exists(ruta)) File.Delete(ruta);
            }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error olvidando PID", ex);
            }
        }

        /// <summary>
        /// Mata el proceso de túnel dejado por una ejecución anterior, validando que sea
        /// realmente un proceso de túnel (ssh/cloudflared) y que la hora de arranque
        /// coincida, para no matar un proceso ajeno con el PID reciclado.
        /// </summary>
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
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); return; }   // el proceso ya no existe

                string nombre = viejo.ProcessName.ToLowerInvariant();
                bool esTunel = nombre.Contains("ssh") || nombre.Contains("cloudflared");
                if (!esTunel) return;

                if (partes.Length >= 2 && long.TryParse(partes[1], out long ticks) && ticks > 0)
                {
                    long real = viejo.StartTime.ToUniversalTime().Ticks;
                    if (Math.Abs(real - ticks) > TimeSpan.FromSeconds(5).Ticks) return; // PID reciclado
                }

                viejo.Kill(entireProcessTree: true);
                Debug.WriteLine($"[Túnel] Proceso huérfano '{nombre}' (PID {pid}) eliminado al arrancar.");
            }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error barriendo huérfano", ex);
            }
        }

        /// <summary>Mata un proceso de túnel de forma defensiva, lo libera y olvida su PID.</summary>
        public static void MatarYOlvidar(string slot, Process? proc)
        {
            try
            {
                if (proc != null && !proc.HasExited)
                    proc.Kill(entireProcessTree: true);
            }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error matando proceso en MatarYOlvidar", ex);
            }
            try { proc?.Dispose(); }
            catch (Exception ex)
            {
                VisorLog.Error("TunnelProcessRegistry: error disposing proceso en MatarYOlvidar", ex);
            }
            Olvidar(slot);
        }
    }
}
