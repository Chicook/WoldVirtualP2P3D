using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Visor3D.Tests.Comun;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Pruebas del subsistema de túneles efímeros (FT4 del
    /// <c>plan_desarrollo_tuneles_efimeros_2026-12-07.md</c>):
    ///  · TT-21: barrido de huérfanos sin matar procesos ajenos y slots de PID independientes.
    ///  · TT-22: ciclo de vida seguro del gestor (arranque/parada idempotentes).
    ///  · C7: barrido con PID reciclado real, slots por puerto frente al legado, backoff de
    ///    reconexión desincronizado (E-FT2) y turno por proveedor (serializa los intentos).
    /// También cubre el catálogo único de proveedores (jitter y orden de preferencia).
    ///
    /// Ningún test toca el perfil real del usuario: los ficheros de PID van a un directorio
    /// temporal propio vía <c>WVP_TUNNEL_PID_DIR</c>.
    /// </summary>
    [Collection("Tuneles")]
    public sealed class TunelTests : IDisposable
    {
        private readonly DirectorioTemporal _dirPids = new("wvp3d_tunel");
        private readonly string? _envDirPrevio;
        private readonly string? _envProveedorPrevio;

        public TunelTests()
        {
            _envDirPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PID_DIR");
            _envProveedorPrevio = Environment.GetEnvironmentVariable("WVP_TUNNEL_PROVIDER");
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", _dirPids.Ruta);
        }

        public void Dispose()
        {
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PID_DIR", _envDirPrevio);
            Environment.SetEnvironmentVariable("WVP_TUNNEL_PROVIDER", _envProveedorPrevio);
            _dirPids.Dispose();
        }

        private string RutaPid(string slot) => _dirPids.De($"tunnel-{slot}.pid");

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

        [Fact]
        public void Barrido_mata_el_huerfano_y_respeta_un_PID_reciclado()
        {
            // El barrido solo considera procesos cuyo nombre contiene ssh/cloudflared. Para probar
            // la guarda de hora de arranque sin depender de un túnel real, se lanza una copia del
            // intérprete de comandos renombrada como un cliente de túnel.
            string shell = Environment.GetEnvironmentVariable("ComSpec")
                           ?? Path.Combine(Environment.SystemDirectory, "cmd.exe");
            Assert.True(File.Exists(shell), "Se esperaba el intérprete de comandos del sistema.");

            string falso = _dirPids.De("cloudflared-fake.exe");
            File.Copy(shell, falso, overwrite: true);

            Process? proc = null;
            string slot = "test-reciclado-" + Guid.NewGuid().ToString("N");
            try
            {
                proc = Process.Start(new ProcessStartInfo(falso, "/c ping -n 30 127.0.0.1 >nul")
                {
                    UseShellExecute = false,
                    CreateNoWindow = true
                });
                Assert.NotNull(proc);
                Assert.Contains("cloudflared", proc!.ProcessName.ToLowerInvariant());

                // (1) PID reciclado: el registro apunta a este PID pero con una hora de arranque
                //     ajena. El barrido NO debe matarlo (sería un proceso ajeno con el PID reusado).
                long ticksAjenos = proc.StartTime.ToUniversalTime().Ticks - TimeSpan.FromHours(1).Ticks;
                File.WriteAllText(RutaPid(slot), $"{proc.Id}|{ticksAjenos}");
                TunnelProcessRegistry.BarrerHuerfano(slot);

                Assert.False(proc.HasExited, "El barrido no debe matar un PID reciclado cuya hora no coincide.");
                Assert.False(File.Exists(RutaPid(slot)), "El barrido siempre olvida el registro.");

                // (2) Huérfano real: el registro apunta a este PID con su hora de arranque correcta.
                //     El barrido SÍ debe matarlo, con el árbol completo de procesos.
                TunnelProcessRegistry.Persistir(slot, proc.Id);
                TunnelProcessRegistry.BarrerHuerfano(slot);

                Assert.True(proc.WaitForExit(5000), "El barrido debía matar el huérfano con nombre de túnel.");
            }
            finally
            {
                try { if (proc is { HasExited: false }) proc.Kill(entireProcessTree: true); }
                catch { /* intencional: limpieza best-effort del proceso de prueba */ }
                try { proc?.Dispose(); } catch { /* intencional: dispose defensivo del proceso de prueba */ }
                try { if (File.Exists(falso)) File.Delete(falso); }
                catch { /* intencional: limpieza best-effort del ejecutable de prueba */ }
                TunnelProcessRegistry.Olvidar(slot);
            }
        }

        [Fact]
        public void Slot_legado_p2p_no_colisiona_con_los_slots_por_puerto()
        {
            // C2 (migración tolerante): el slot legado compartido "p2p" es un fichero distinto del
            // de cada puerto, así que barrer el legado no borra el registro del puerto real.
            TunnelProcessRegistry.Persistir("p2p", Environment.ProcessId);
            TunnelProcessRegistry.Persistir("p2p-7890", Environment.ProcessId);
            Assert.True(File.Exists(RutaPid("p2p")));
            Assert.True(File.Exists(RutaPid("p2p-7890")));

            TunnelProcessRegistry.Olvidar("p2p");

            Assert.False(File.Exists(RutaPid("p2p")));
            Assert.True(File.Exists(RutaPid("p2p-7890")), "Olvidar el slot legado no debe borrar el del puerto.");
            TunnelProcessRegistry.Olvidar("p2p-7890");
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

        [Fact]
        public void Backoff_de_reconexion_desincroniza_instancias()
        {
            // E-FT2: el retardo entre reintentos se calcula con jitter (misma fórmula que el bucle
            // del gestor), de modo que varias instancias no reconectan al unísono. Se comprueba el
            // tope del backoff y que la distribución tenga dispersión real (más de un valor).
            var vistos = new HashSet<int>();
            for (int intento = 1; intento <= 8; intento++)
            {
                int baseSeg = (int)Math.Min(30, Math.Pow(2, Math.Min(intento, 5)));
                int minimo = (int)Math.Floor(baseSeg * 0.8);
                int maximo = (int)Math.Ceiling(baseSeg * 1.2);
                for (int i = 0; i < 200; i++)
                {
                    int v = CatalogoProveedoresTunel.ConJitter(baseSeg);
                    Assert.InRange(v, Math.Max(1, minimo), maximo);
                    vistos.Add(v);
                }
            }
            Assert.True(vistos.Count > 1, "El jitter debe producir retardos distintos entre instancias.");
        }

        [Fact]
        public async Task Turno_por_proveedor_serializa_los_intentos()
        {
            // El turno por proveedor impide que dos intentos del MISMO proveedor coincidan en el
            // tiempo (respeta el límite 1-túnel/IP de localhost.run y evita el "thundering herd").
            string clave = "test-turno-" + Guid.NewGuid().ToString("N");

            using (var primero = await CatalogoProveedoresTunel
                       .AdquirirTurnoAsync(clave, TimeSpan.FromSeconds(1), CancellationToken.None))
            {
                Assert.NotNull(primero);

                var bloqueado = await CatalogoProveedoresTunel
                    .AdquirirTurnoAsync(clave, TimeSpan.FromMilliseconds(100), CancellationToken.None);
                Assert.Null(bloqueado);
            }

            var libre = await CatalogoProveedoresTunel
                .AdquirirTurnoAsync(clave, TimeSpan.FromSeconds(1), CancellationToken.None);
            Assert.NotNull(libre);
            libre!.Dispose();
        }
    }
}
