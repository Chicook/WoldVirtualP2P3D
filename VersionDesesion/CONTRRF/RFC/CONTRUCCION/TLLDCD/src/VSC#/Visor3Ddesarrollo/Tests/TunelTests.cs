using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using Visor3D.RedP2P;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Pruebas del subsistema de túneles efímeros (FT4 del
    /// <c>plan_desarrollo_tuneles_efimeros_2026-12-07.md</c>):
    ///  · TT-21: barrido de huérfanos sin matar procesos ajenos y slots de PID independientes.
    ///  · TT-22: ciclo de vida seguro del gestor (arranque/parada idempotentes).
    /// También cubre el catálogo único de proveedores (jitter y orden de preferencia).
    ///
    /// Ningún test toca el perfil real del usuario: los ficheros de PID van a un directorio
    /// temporal propio vía <c>WVP_TUNNEL_PID_DIR</c>.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class TunelTests : IDisposable
    {
        private readonly string _dirPids;
        private readonly string? _envDirPrevio;
        private readonly string? _envProveedorPrevio;

        public TunelTests()
        {
            _dirPids = Path.Combine(Path.GetTempPath(), "wvp3d_tunel_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(_dirPids);
            _envDirPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            _envProveedorPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PROVIDER");
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", _dirPids);
        }

        public void Dispose()
        {
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", _envDirPrevio);
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PROVIDER", _envProveedorPrevio);
            try { if (Directory.Exists(_dirPids)) Directory.Delete(_dirPids, true); }
            catch { /* intencional: limpieza de temporales best-effort en pruebas */ }
        }

        private string RutaPid(string slot) => Path.Combine(_dirPids, $"tunnel-{slot}.pid");

        // ── TT-21: barrido de huérfanos ────────────────────────────────────────────────

        [Fact]
        public void Barrido_no_mata_un_proceso_ajeno_y_limpia_el_archivo()
        {
            string slot = "test-ajeno-" + Guid.NewGuid().ToString("N");
            int pid = Environment.ProcessId;
            TunnelProcessRegistry.Persistir(slot, pid);
            Assert.True(File.Exists(RutaPid(slot)));

            TunnelProcessRegistry.BarrerHuerfano(slot);

            // El proceso de prueba no es ssh/cloudflared: no debe tocarse.
            Assert.False(Process.GetCurrentProcess().HasExited);
            // El barrido siempre olvida el registro.
            Assert.False(File.Exists(RutaPid(slot)));
        }

        [Fact]
        public void Slots_de_PID_son_independientes()
        {
            string slotA = "test-a-" + Guid.NewGuid().ToString("N");
            string slotB = "test-b-" + Guid.NewGuid().ToString("N");

            TunnelProcessRegistry.Persistir(slotA, Environment.ProcessId);
            TunnelProcessRegistry.Persistir(slotB, Environment.ProcessId);
            Assert.True(File.Exists(RutaPid(slotA)));
            Assert.True(File.Exists(RutaPid(slotB)));

            // Olvidar un slot no debe afectar al otro (evita el bug H-01 de slot compartido).
            TunnelProcessRegistry.Olvidar(slotA);
            Assert.False(File.Exists(RutaPid(slotA)));
            Assert.True(File.Exists(RutaPid(slotB)));

            TunnelProcessRegistry.Olvidar(slotB);
            Assert.False(File.Exists(RutaPid(slotB)));
        }

        // ── TT-22: ciclo de vida seguro del gestor ─────────────────────────────────────

        [Fact]
        public void Detener_es_idempotente_y_no_deja_tunel_activo()
        {
            var gestor = new P2PTunnelManager(puertoLocal: 0);
            Assert.False(gestor.Activo);

            gestor.Detener();   // antes de arrancar: no debe lanzar
            gestor.Detener();   // repetido: idempotente
            gestor.Dispose();
            gestor.Dispose();   // Dispose repetido: idempotente

            Assert.False(gestor.Activo);
        }

        // ── F0.2: túnel del motor (8911) ───────────────────────────────────────────────

        [Fact]
        public void El_supervisor_registra_el_tunel_del_motor_en_el_puerto_8911()
        {
            using var supervisor = new P2PTunnelSupervisor();

            var slot = supervisor.ObtenerSlot(P2PTunnelSupervisor.SlotMundo);

            Assert.NotNull(slot);
            Assert.Equal(8911, slot!.PuertoLocal);
            // Sin este slot, un invitado no puede llegar al WebSocket del motor.
            Assert.NotNull(supervisor.ObtenerSlot(P2PTunnelSupervisor.SlotP2P));
            Assert.NotNull(supervisor.ObtenerSlot(P2PTunnelSupervisor.SlotWebNodo));
        }

        // ── Catálogo único de proveedores ──────────────────────────────────────────────

        [Fact]
        public void Jitter_respeta_el_margen_del_20_por_ciento()
        {
            for (int i = 0; i < 500; i++)
            {
                int v = CatalogoProveedoresTunel.ConJitter(30, 0.2);
                Assert.InRange(v, 24, 36);
            }
            Assert.True(CatalogoProveedoresTunel.ConJitter(0) <= 0);
            Assert.True(CatalogoProveedoresTunel.ConJitter(1) >= 1);
        }

        [Fact]
        public void Forzar_ssh_excluye_cloudflare_y_conserva_el_orden_ssh()
        {
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PROVIDER", "ssh");

            var claves = CatalogoProveedoresTunel.ObtenerCandidatos().Select(c => c.Clave).ToArray();

            Assert.DoesNotContain(CatalogoProveedoresTunel.ClaveCloudflare, claves);
            Assert.Contains(CatalogoProveedoresTunel.ClaveLocalhostRun, claves);
            Assert.Contains(CatalogoProveedoresTunel.ClaveServeo, claves);
            Assert.True(Array.IndexOf(claves, CatalogoProveedoresTunel.ClaveLocalhostRun)
                        < Array.IndexOf(claves, CatalogoProveedoresTunel.ClaveServeo));
        }

        [Fact]
        public void Forzar_cloudflare_lo_coloca_primero()
        {
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PROVIDER", "cloudflare");

            var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();

            Assert.NotEmpty(candidatos);
            Assert.Equal(CatalogoProveedoresTunel.ClaveCloudflare, candidatos[0].Clave);
            Assert.True(candidatos[0].EsCloudflare);
        }
    }
}
