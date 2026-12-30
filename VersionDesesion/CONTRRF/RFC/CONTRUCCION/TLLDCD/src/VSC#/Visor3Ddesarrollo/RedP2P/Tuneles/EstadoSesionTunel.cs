using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using Visor3D.Services;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>
    /// Aísla y purga el estado local de cada sesión de túnel para que una sesión nueva no
    /// herede nada de la anterior y Cloudflare no reconozca el mismo PC:
    ///  · cloudflared se lanza con un perfil efímero propio de la sesión
    ///    (HOME/USERPROFILE/APPDATA/LOCALAPPDATA → carpeta temporal de sesión), así no lee
    ///    ni escribe <c>%USERPROFILE%\.cloudflared</c> ni comparte configuración entre sesiones.
    ///  · Al cerrar sesión se borran: la carpeta efímera de cloudflared, cualquier resto
    ///    heredado en <c>%USERPROFILE%\.cloudflared</c> / <c>%LOCALAPPDATA%\cloudflared</c>,
    ///    los PID persistidos de túneles, la identidad del nodo, <c>canal_local.json</c> y
    ///    <c>p2p_session.json</c>. El binario <c>cloudflared.exe</c> se conserva (no es identidad).
    /// </summary>
    public static class EstadoSesionTunel
    {
        private static readonly object _sync = new();
        private static string? _carpetaCloudflare;

        private static string? Env(string nombre)
        {
            string? valor = Environment.GetEnvironmentVariable(nombre);
            return string.IsNullOrWhiteSpace(valor) ? null : valor!.Trim();
        }

        private static string RaizPerfil => Env("WVP_PROFILE_ROOT")
            ?? Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

        private static string RaizGodot => Env("WVP_GODOT_USERDATA_ROOT")
            ?? Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);

        private static string RaizUsuario => Env("WVP_CLOUDFLARE_HOME")
            ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);

        /// <summary>Carpeta efímera del perfil cloudflared de esta sesión (una por proceso).</summary>
        public static string CarpetaCloudflareSesion()
        {
            string? fija = Env("WVP_CLOUDFLARE_SESION_DIR");
            lock (_sync)
            {
                if (_carpetaCloudflare != null) return _carpetaCloudflare;
                string dir = fija ?? Path.Combine(
                    Path.GetTempPath(), "WoldVirtualP2P3D", "cf-sesion-" + Guid.NewGuid().ToString("N"));
                try { Directory.CreateDirectory(dir); }
                catch (Exception ex) { VisorLog.FalloMudo(ex); }
                _carpetaCloudflare = dir;
                return dir;
            }
        }

        /// <summary>
        /// Redirige el proceso hijo de cloudflared a un perfil efímero: no lee la configuración
        /// ni credenciales del usuario y todo lo que escriba cae en la carpeta de sesión,
        /// que se elimina al cerrar.
        /// </summary>
        public static void AplicarPerfilEfimero(ProcessStartInfo psi)
        {
            if (psi == null) return;
            string dir = CarpetaCloudflareSesion();
            string roaming = Path.Combine(dir, "AppData", "Roaming");
            string local = Path.Combine(dir, "AppData", "Local");
            try
            {
                Directory.CreateDirectory(roaming);
                Directory.CreateDirectory(local);
            }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
            psi.Environment["HOME"] = dir;
            psi.Environment["USERPROFILE"] = dir;
            psi.Environment["APPDATA"] = roaming;
            psi.Environment["LOCALAPPDATA"] = local;
        }

        /// <summary>
        /// Borra todo el historial local de la sesión: perfil cloudflared efímero y heredado,
        /// PID de túneles, identidad del nodo, <c>canal_local.json</c> y <c>p2p_session.json</c>.
        /// Idempotente y best-effort; devuelve las rutas eliminadas.
        /// </summary>
        public static IReadOnlyList<string> LimpiarHistorialSesion()
        {
            var eliminados = new List<string>();
            try
            {
                string? dirSesion;
                lock (_sync)
                {
                    dirSesion = _carpetaCloudflare;
                    _carpetaCloudflare = null;
                }
                dirSesion ??= Env("WVP_CLOUDFLARE_SESION_DIR");
                if (dirSesion != null) BorrarCarpeta(dirSesion, eliminados);

                BorrarCarpeta(Path.Combine(RaizUsuario, ".cloudflared"), eliminados);
                if (Env("WVP_CLOUDFLARE_HOME") == null)
                    BorrarCarpeta(Path.Combine(RaizPerfil, "cloudflared"), eliminados);

                eliminados.AddRange(TunnelProcessRegistry.OlvidarTodos());

                string? rutaId = IdentidadNodo.OlvidarCompartida();
                if (rutaId != null) eliminados.Add(rutaId);

                BorrarArchivo(CanalLocal.RutaPorDefecto, eliminados);
                BorrarArchivo(Path.Combine(RaizPerfil, "WoldVirtualP2P3D", "user", "p2p_session.json"), eliminados);
                BorrarArchivo(Path.Combine(RaizGodot, "Godot", "app_userdata", "WoldVirtualP2P3D", "p2p_session.json"), eliminados);
                // El anfitrión de sesión y la copia de p2p_session.json en la raíz del
                // proyecto Godot tampoco deben sobrevivir: un destino viejo ahí forzaba
                // al arranque siguiente a entrar como cliente de un anfitrión muerto.
                BorrarArchivo(Path.Combine(RaizGodot, "Godot", "app_userdata", "WoldVirtualP2P3D", "session_host.txt"), eliminados);
                try
                {
                    string pDir = GodotConfig.GetProjectPath();
                    if (!string.IsNullOrWhiteSpace(pDir))
                        BorrarArchivo(Path.Combine(pDir, "p2p_session.json"), eliminados);
                }
                catch (Exception ex) { VisorLog.FalloMudo(ex); }
            }
            catch (Exception ex)
            {
                VisorLog.FalloMudo(ex);
            }
            return eliminados;
        }

        private static void BorrarCarpeta(string? ruta, List<string> eliminados)
        {
            if (string.IsNullOrWhiteSpace(ruta)) return;
            try
            {
                if (Directory.Exists(ruta))
                {
                    Directory.Delete(ruta, true);
                    eliminados.Add(ruta!);
                }
            }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }

        private static void BorrarArchivo(string? ruta, List<string> eliminados)
        {
            if (string.IsNullOrWhiteSpace(ruta)) return;
            try
            {
                if (File.Exists(ruta))
                {
                    File.Delete(ruta);
                    eliminados.Add(ruta!);
                }
            }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
        }
    }
}
