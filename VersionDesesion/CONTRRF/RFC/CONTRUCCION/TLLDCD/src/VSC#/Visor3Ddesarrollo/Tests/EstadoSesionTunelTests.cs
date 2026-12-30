using System;
using System.Diagnostics;
using System.IO;
using Visor3D.RedP2P;
using Visor3D.RedP2P.Tuneles;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Aisla todas las rutas persistidas de la sesión (perfil, Godot, canal local, PID de
    /// túneles, identidad, perfil cloudflared) en un directorio temporal para que las pruebas
    /// que cierran sesión nunca toquen los datos reales del usuario.
    /// </summary>
    internal sealed class EntornoAisladoSesion : IDisposable
    {
        private static readonly string[] Nombres =
        {
            "WVP_TUNNEL_PID_DIR", "WVP_IDENTIDAD_RUTA", "WVP_PROFILE_ROOT",
            "WVP_GODOT_USERDATA_ROOT", "WVP_CANAL_LOCAL_RUTA", "WVP_CLOUDFLARE_HOME",
            "WVP_CLOUDFLARE_SESION_DIR"
        };

        private readonly string?[] _previos = new string?[Nombres.Length];

        public string Raiz { get; }
        public string Perfil => Path.Combine(Raiz, "perfil");
        public string GodotRoot => Path.Combine(Raiz, "godotroot");
        public string Usuario => Path.Combine(Raiz, "usuario");
        public string PidDir => Path.Combine(Raiz, "pids");
        public string Canal => Path.Combine(Raiz, "canal_local.json");
        public string Identidad => Path.Combine(Raiz, "identidad_nodo.json");
        public string CloudflareSesion => Path.Combine(Raiz, "cf-sesion");
        public string P2PSessionLocal => Path.Combine(Perfil, "WoldVirtualP2P3D", "user", "p2p_session.json");
        public string P2PSessionGodot => Path.Combine(GodotRoot, "Godot", "app_userdata", "WoldVirtualP2P3D", "p2p_session.json");

        public EntornoAisladoSesion()
        {
            Raiz = Path.Combine(Path.GetTempPath(), "wvp_sesion_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(Raiz);
            for (int i = 0; i < Nombres.Length; i++)
                _previos[i] = Environment.GetEnvironmentVariable(Nombres[i]);
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", PidDir);
            Environment.SetEnvironmentVariable("WVP_IDENTIDAD_RUTA", Identidad);
            Environment.SetEnvironmentVariable("WVP_PROFILE_ROOT", Perfil);
            Environment.SetEnvironmentVariable("WVP_GODOT_USERDATA_ROOT", GodotRoot);
            Environment.SetEnvironmentVariable("WVP_CANAL_LOCAL_RUTA", Canal);
            Environment.SetEnvironmentVariable("WVP_CLOUDFLARE_HOME", Usuario);
            Environment.SetEnvironmentVariable("WVP_CLOUDFLARE_SESION_DIR", CloudflareSesion);
        }

        public void Dispose()
        {
            try { EstadoSesionTunel.LimpiarHistorialSesion(); } catch { }
            for (int i = 0; i < Nombres.Length; i++)
                Environment.SetEnvironmentVariable(Nombres[i], _previos[i]);
            try { Directory.Delete(Raiz, true); } catch { }
        }
    }

    /// <summary>
    /// Historial de sesión efímero: cloudflared arranca con un perfil aislado por sesión y al
    /// cerrar sesión se borra todo (perfil cloudflared, PID de túneles, identidad del nodo,
    /// canal_local.json, p2p_session.json) para que la siguiente sesión no herede nada y
    /// Cloudflare no reconozca el mismo PC.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class EstadoSesionTunelTests
    {
        [Fact]
        public void Perfil_cloudflared_de_la_sesion_queda_aislado_del_usuario()
        {
            using var entorno = new EntornoAisladoSesion();

            var psi = new ProcessStartInfo { FileName = "cloudflared", UseShellExecute = false };
            EstadoSesionTunel.AplicarPerfilEfimero(psi);

            string dir = EstadoSesionTunel.CarpetaCloudflareSesion();
            Assert.StartsWith(entorno.Raiz, dir, StringComparison.OrdinalIgnoreCase);
            Assert.Equal(dir, psi.Environment["HOME"]);
            Assert.Equal(dir, psi.Environment["USERPROFILE"]);
            Assert.Equal(Path.Combine(dir, "AppData", "Roaming"), psi.Environment["APPDATA"]);
            Assert.Equal(Path.Combine(dir, "AppData", "Local"), psi.Environment["LOCALAPPDATA"]);
            Assert.True(Directory.Exists(dir));
            Assert.True(Directory.Exists(psi.Environment["APPDATA"]));
            Assert.True(Directory.Exists(psi.Environment["LOCALAPPDATA"]));
            Assert.DoesNotContain(".cloudflared", dir);

            // Dos llamadas dentro de la misma sesión comparten carpeta.
            Assert.Equal(dir, EstadoSesionTunel.CarpetaCloudflareSesion());
        }

        [Fact]
        public void Limpiar_historial_borra_todo_lo_persistido_y_rota_la_identidad()
        {
            using var entorno = new EntornoAisladoSesion();

            // Perfil efímero de cloudflared con contenido.
            string cfDir = EstadoSesionTunel.CarpetaCloudflareSesion();
            File.WriteAllText(Path.Combine(cfDir, "cache.txt"), "sesion-anterior");

            // Resto heredado .cloudflared en el perfil del usuario (simulado).
            string cfHeredado = Path.Combine(entorno.Usuario, ".cloudflared");
            Directory.CreateDirectory(cfHeredado);
            File.WriteAllText(Path.Combine(cfHeredado, "cert.pem"), "heredado");

            // PID de túneles persistidos.
            int pid = Process.GetCurrentProcess().Id;
            TunnelProcessRegistry.Persistir("p2p", pid);
            TunnelProcessRegistry.Persistir("webnodo", pid);
            Assert.True(File.Exists(Path.Combine(entorno.PidDir, "tunnel-p2p.pid")));
            Assert.True(File.Exists(Path.Combine(entorno.PidDir, "tunnel-webnodo.pid")));

            // Identidad del nodo persistida y en caché.
            using (var primera = IdentidadNodo.CargarOCrear(null))
                Assert.True(File.Exists(entorno.Identidad));
            string nodoIdAnterior = IdentidadNodo.Compartida.NodoId;

            // Canal local y sesión P2P.
            File.WriteAllText(entorno.Canal, "{\"secreto\":\"x\"}");
            Directory.CreateDirectory(Path.GetDirectoryName(entorno.P2PSessionLocal)!);
            File.WriteAllText(entorno.P2PSessionLocal, "{}");
            Directory.CreateDirectory(Path.GetDirectoryName(entorno.P2PSessionGodot)!);
            File.WriteAllText(entorno.P2PSessionGodot, "{}");

            var eliminados = EstadoSesionTunel.LimpiarHistorialSesion();

            Assert.NotEmpty(eliminados);
            Assert.False(Directory.Exists(cfDir));
            Assert.False(Directory.Exists(cfHeredado));
            Assert.False(File.Exists(Path.Combine(entorno.PidDir, "tunnel-p2p.pid")));
            Assert.False(File.Exists(Path.Combine(entorno.PidDir, "tunnel-webnodo.pid")));
            Assert.False(File.Exists(entorno.Identidad));
            Assert.False(File.Exists(entorno.Canal));
            Assert.False(File.Exists(entorno.P2PSessionLocal));
            Assert.False(File.Exists(entorno.P2PSessionGodot));

            // La sesión siguiente estrena identidad: Cloudflare no ve el mismo nodo.
            string nodoIdNuevo = IdentidadNodo.Compartida.NodoId;
            Assert.NotEqual(nodoIdAnterior, nodoIdNuevo);

            // Idempotente: sin restos, no devuelve nada.
            Assert.Empty(EstadoSesionTunel.LimpiarHistorialSesion());
        }

        [Fact]
        public void Limpiar_historial_conserva_el_binario_cloudflared_y_no_toca_el_resto_del_perfil()
        {
            using var entorno = new EntornoAisladoSesion();

            string binario = Path.Combine(entorno.Perfil, "WoldVirtualP2P3D", "cloudflared.exe");
            Directory.CreateDirectory(Path.GetDirectoryName(binario)!);
            File.WriteAllText(binario, "binario");
            string nota = Path.Combine(entorno.Usuario, "notas.txt");
            Directory.CreateDirectory(Path.GetDirectoryName(nota)!);
            File.WriteAllText(nota, "no tocar");

            EstadoSesionTunel.LimpiarHistorialSesion();

            Assert.True(File.Exists(binario));
            Assert.True(File.Exists(nota));
            Assert.Empty(EstadoSesionTunel.LimpiarHistorialSesion());
        }
    }
}
