using System;
using System.IO;
using System.Threading;
using Visor3D.Seguridad;

namespace Visor3D.Services
{
    /// <summary>
    /// Ciclo dinámico de la carpeta semilla de Godot.
    ///
    /// Carpeta fija: %APPDATA%\Godot\app_userdata\WoldVirtualP2P3D
    /// (o la raíz indicada por WVP_GODOT_USERDATA_ROOT en pruebas).
    ///
    /// Al iniciar sesión copia esa semilla a un user:// temporal, la retira de la
    /// ruta fija y redirige APPDATA del proceso Godot. Durante la sesión el motor
    /// escribe solo en el temporal. Al cerrar sesión se restaura la carpeta fija
    /// mediante copia a staging + reemplazo, con reintentos ante archivos bloqueados.
    /// </summary>
    public sealed class SesionSemillaManager
    {
        private readonly string _raizTrabajoBase;
        private bool _sesionActiva;

        public string RutaSemillaFija { get; }
        public string RaizAppDataSesion { get; private set; } = "";
        public string UserDataSesion { get; private set; } = "";
        public bool SesionActiva => _sesionActiva;
        public string UserDataActiva => _sesionActiva && !string.IsNullOrWhiteSpace(UserDataSesion)
            ? UserDataSesion
            : RutaSemillaFija;
        public string? UltimoError { get; private set; }

        public SesionSemillaManager(string? rutaSemillaFija = null, string? raizTrabajoBase = null)
        {
            RutaSemillaFija = rutaSemillaFija ?? PerfilUsuario.GodotUserDataDir;
            _raizTrabajoBase = raizTrabajoBase ?? Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "WoldVirtualP2P3D", "sesiones_semilla");
        }

        /// <summary>
        /// Prepara el user:// temporal. Si la semilla existe, primero se copia al
        /// temporal y después se elimina de la ruta fija. Si el borrado queda
        /// bloqueado, la sesión sigue aislada (el motor nunca escribirá ahí) y el
        /// cierre reintentará el reemplazo.
        /// </summary>
        public bool PrepararSesion()
        {
            if (_sesionActiva) return true;
            UltimoError = null;
            try
            {
                string id = $"{DateTime.UtcNow:yyyyMMdd-HHmmss}-{Environment.ProcessId}-{Guid.NewGuid():N}";
                RaizAppDataSesion = Path.Combine(_raizTrabajoBase, id);
                UserDataSesion = Path.Combine(RaizAppDataSesion, "Godot", "app_userdata", "WoldVirtualP2P3D");
                Directory.CreateDirectory(UserDataSesion);

                if (Directory.Exists(RutaSemillaFija))
                {
                    CopiarArbol(RutaSemillaFija, UserDataSesion);
                    ResguardarCuentaOficial();
                }

                if (Directory.Exists(RutaSemillaFija) && !EliminarConReintentos(RutaSemillaFija, 12, 180))
                    UltimoError = "La carpeta semilla fija siguió bloqueada; la sesión continúa aislada y se reintentará al cerrar.";

                _sesionActiva = true;
                return true;
            }
            catch (Exception ex)
            {
                UltimoError = ex.Message;
                return false;
            }
        }

        /// <summary>
        /// Genera de nuevo la carpeta semilla fija con el estado de la sesión.
        /// Debe llamarse después de detener Godot para minimizar handles abiertos.
        /// </summary>
        public bool FinalizarSesion()
        {
            if (!_sesionActiva) return true;
            UltimoError = null;
            try
            {
                string? parent = Path.GetDirectoryName(RutaSemillaFija);
                if (string.IsNullOrWhiteSpace(parent))
                    throw new InvalidOperationException("La carpeta semilla no tiene directorio padre.");
                Directory.CreateDirectory(parent);

                string staging = Path.Combine(parent, ".WoldVirtualP2P3D-restaurando-" + Guid.NewGuid().ToString("N"));
                try
                {
                    Directory.CreateDirectory(staging);
                    if (Directory.Exists(UserDataSesion))
                        CopiarArbol(UserDataSesion, staging);

                    if (Directory.Exists(RutaSemillaFija))
                        EliminarConReintentos(RutaSemillaFija, 10, 180);

                    if (Directory.Exists(RutaSemillaFija))
                        throw new IOException("La carpeta semilla antigua sigue bloqueada y no pudo reemplazarse.");

                    Directory.Move(staging, RutaSemillaFija);
                    ResguardarCuentaOficial();
                }
                finally
                {
                    try { if (Directory.Exists(staging)) Directory.Delete(staging, true); } catch { }
                }

                _sesionActiva = false;
                LimpiarRaizSesion();
                return true;
            }
            catch (Exception ex)
            {
                UltimoError = ex.Message;
                return false;
            }
        }

        public void AbandonarSinRestaurar()
        {
            _sesionActiva = false;
            LimpiarRaizSesion();
        }

        /// <summary>
        /// La cuenta oficial no es estado del mundo: es identidad de acceso. Antes
        /// de retirar la semilla se resguarda en el perfil del visor para que la UI
        /// siga reconociendo la cuenta mientras user:// permanece ausente.
        /// </summary>
        private void ResguardarCuentaOficial()
        {
            try
            {
                string origen = Path.Combine(RutaSemillaFija, "cuenta.json");
                if (!File.Exists(origen)) return;
                string destino = Path.Combine(PerfilUsuario.BaseDir, "cuenta.json");
                Directory.CreateDirectory(Path.GetDirectoryName(destino)!);
                if (!File.Exists(destino) || File.GetLastWriteTimeUtc(origen) > File.GetLastWriteTimeUtc(destino))
                    File.Copy(origen, destino, true);
            }
            catch { }
        }

        private void LimpiarRaizSesion()
        {
            try
            {
                if (!string.IsNullOrWhiteSpace(RaizAppDataSesion) && Directory.Exists(RaizAppDataSesion))
                    EliminarConReintentos(RaizAppDataSesion, 6, 150);
            }
            catch { }
        }

        internal static void CopiarArbol(string origen, string destino)
        {
            Directory.CreateDirectory(destino);
            foreach (string dir in Directory.EnumerateDirectories(origen, "*", SearchOption.AllDirectories))
            {
                string rel = Path.GetRelativePath(origen, dir);
                Directory.CreateDirectory(Path.Combine(destino, rel));
            }
            foreach (string file in Directory.EnumerateFiles(origen, "*", SearchOption.AllDirectories))
            {
                string rel = Path.GetRelativePath(origen, file);
                string dst = Path.Combine(destino, rel);
                Directory.CreateDirectory(Path.GetDirectoryName(dst)!);
                CopiarArchivoConReintentos(file, dst, 8, 120);
            }
        }

        private static void CopiarArchivoConReintentos(string origen, string destino, int intentos, int esperaMs)
        {
            for (int i = 0; ; i++)
            {
                try
                {
                    File.Copy(origen, destino, true);
                    return;
                }
                catch (IOException) when (i < intentos - 1)
                {
                    Thread.Sleep(esperaMs);
                }
                catch (UnauthorizedAccessException) when (i < intentos - 1)
                {
                    Thread.Sleep(esperaMs);
                }
            }
        }

        internal static bool EliminarConReintentos(string ruta, int intentos = 10, int esperaMs = 150)
        {
            for (int i = 0; i < intentos; i++)
            {
                try
                {
                    if (!Directory.Exists(ruta)) return true;
                    var attrs = File.GetAttributes(ruta);
                    if ((attrs & FileAttributes.ReparsePoint) != 0)
                    {
                        // En un symlink/junction se elimina el enlace, no el objetivo.
                        Directory.Delete(ruta, false);
                    }
                    else
                    {
                        Directory.Delete(ruta, true);
                    }
                    return true;
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
                Thread.Sleep(esperaMs);
            }
            return !Directory.Exists(ruta);
        }
    }
}
