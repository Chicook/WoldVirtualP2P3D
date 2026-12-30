// ============================================================
//  P2PTunnelSupervisor.cs
//  Proyecto : Wold Virtual P2P 3D  (WPF + Godot)
//  Namespace: Visor3D.RedP2P
//
//  Propósito (F1 · T2-01 a T2-06):
//    Supervisor unificado de TODOS los túneles del ecosistema:
//      - "p2p"     : API P2P local (puerto 7890)
//      - "webnodo" : Portal metaverso (puerto 8082 / 8083)
//      - "dao"     : Conexión DAO 3D (puerto 7892)
//      - "mundo"   : WebSocket del motor Godot (puerto 8911). Sin este túnel
//                    ningún usuario remoto entra al mundo 3D (plan F0.2).
//
//    Características:
//      - Centraliza PIDs en TunnelProcessRegistry (T2-02).
//      - Observabilidad unificada en %LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log (T2-04).
//      - Detección segura de cloudflared en %LOCALAPPDATA%\WoldVirtualP2P3D\bin\ (T2-01).
//      - Watchdog con reconexión automática y backoff exponencial para WebNodo y p2p (T2-03).
//      - Detección y reporte de «Modo degradado (SSH gratuito)» vs «Cloudflare» para UI (T2-06).
// ============================================================
#nullable enable

using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Logger centralizado para observabilidad de túneles (T2-04).
    /// Escribe en %LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log.
    /// </summary>
    public static class TunnelLogger
    {
        private static readonly object _sync = new();
        private static readonly string LogDir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D",
            "logs");

        public static string LogPath => Path.Combine(LogDir, "tunnel.log");

        static TunnelLogger()
        {
            try
            {
                if (!Directory.Exists(LogDir))
                    Directory.CreateDirectory(LogDir);
            }
            catch { /* intencional: creación best-effort del directorio de logs */ }
        }

        public static void Escribir(string slot, string mensaje, string nivel = "INFO")
        {
            string stamp = DateTimeOffset.Now.ToString("yyyy-MM-dd HH:mm:ss.fff zzz");
            string linea = $"[{stamp}] [{slot.ToUpperInvariant()}] [{nivel}] {mensaje}";
            Debug.WriteLine(linea);

            lock (_sync)
            {
                try
                {
                    if (!Directory.Exists(LogDir))
                        Directory.CreateDirectory(LogDir);

                    // Rotación básica si el log supera los 10 MB
                    var fi = new FileInfo(LogPath);
                    if (fi.Exists && fi.Length > 10 * 1024 * 1024)
                    {
                        string old = Path.Combine(LogDir, "tunnel.log.old");
                        if (File.Exists(old)) File.Delete(old);
                        File.Move(LogPath, old);
                    }

                    File.AppendAllText(LogPath, linea + Environment.NewLine, Encoding.UTF8);
                }
                catch (Exception ex)
                {
                    Debug.WriteLine($"[TunnelLogger] Fallo al escribir log: {ex.Message}");
                }
            }
        }
    }

    /// <summary>
    /// Información pública del estado de un slot bajo supervisión.
    /// </summary>
    public sealed class TunnelSlotInfo
    {
        public string Slot { get; init; } = string.Empty;
        public int PuertoLocal { get; init; }
        public bool Activo { get; init; }
        public string? UrlPublica { get; init; }
        public string Proveedor { get; init; } = "Desconectado";
        public bool EsModoDegradado { get; init; }
        public int Reconexiones { get; init; }
        public string? UltimoFallo { get; init; }
        public DateTimeOffset UltimaActividad { get; init; }
    }

    /// <summary>
    /// Supervisor unificado y watchdog central de túneles efímeros (T2-01 a T2-06).
    /// </summary>
    public sealed class P2PTunnelSupervisor : IDisposable
    {
        private static readonly Lazy<P2PTunnelSupervisor> _instancia =
            new(() => new P2PTunnelSupervisor());

        public static P2PTunnelSupervisor Instancia => _instancia.Value;

        /// <summary>API P2P local. La usa el anuncio de pares y la cadena de invitación.</summary>
        public const string SlotP2P = "p2p";

        /// <summary>Portal WebNodo, donde se sirve la señal de la sesión.</summary>
        public const string SlotWebNodo = "webnodo";

        /// <summary>Puente IPC de la DAO.</summary>
        public const string SlotDao = "dao";

        /// <summary>WebSocket del motor Godot (8911): el túnel que abre el mundo 3D.</summary>
        public const string SlotMundo = "mundo";

        private const int BackoffInicialSeg = 5;
        private const int BackoffMaxSeg = 30;
        private const int TimeoutUrlMs = 25_000;

        private readonly object _sync = new();
        private readonly Dictionary<string, SlotInterno> _slots = new(StringComparer.OrdinalIgnoreCase);
        private CancellationTokenSource? _cts;
        private bool _disposed;
        private bool _iniciado;

        public event Action<string, string>? UrlObtenida;
        public event Action<string>? TunnelCaido;
        public event Action<string, bool>? ModoDegradadoCambiado;

        private sealed class SlotInterno
        {
            public string Slot { get; }
            public int PuertoLocal { get; set; }
            public bool DeseadoActivo { get; set; }
            public bool Activo { get; set; }
            public string? UrlPublica { get; set; }
            public string Proveedor { get; set; } = "Desconectado";
            public bool EsModoDegradado { get; set; }
            public int Reconexiones { get; set; }
            public string? UltimoFallo { get; set; }
            public DateTimeOffset UltimaActividad { get; set; } = DateTimeOffset.UtcNow;
            public Process? Proceso { get; set; }
            public Task? Bucle { get; set; }

            public SlotInterno(string slot, int puertoLocal)
            {
                Slot = slot;
                PuertoLocal = puertoLocal;
            }

            public TunnelSlotInfo ToSnapshot() => new()
            {
                Slot = Slot,
                PuertoLocal = PuertoLocal,
                Activo = Activo,
                UrlPublica = UrlPublica,
                Proveedor = Proveedor,
                EsModoDegradado = EsModoDegradado,
                Reconexiones = Reconexiones,
                UltimoFallo = UltimoFallo,
                UltimaActividad = UltimaActividad
            };
        }

        public P2PTunnelSupervisor()
        {
            RegistrarSlot(SlotP2P, ConfigRed.PuertoApiP2P);
            RegistrarSlot(SlotWebNodo, 8082);
            RegistrarSlot(SlotDao, 7892);
            RegistrarSlot(SlotMundo, ConfigRed.PuertoMotorWs);
            TunnelLogger.Escribir("supervisor", "Supervisor unificado instanciado correctamente.");
        }

        public void RegistrarSlot(string slot, int puertoLocal)
        {
            lock (_sync)
            {
                if (!_slots.ContainsKey(slot))
                {
                    _slots[slot] = new SlotInterno(slot, puertoLocal);
                    TunnelProcessRegistry.BarrerHuerfano(slot);
                }
                else
                {
                    _slots[slot].PuertoLocal = puertoLocal;
                }
            }
        }

        public Task IniciarSupervisorAsync(CancellationToken ct = default)
        {
            lock (_sync)
            {
                if (_disposed || _iniciado) return Task.CompletedTask;
                _iniciado = true;
                _cts = new CancellationTokenSource();
            }

            TunnelLogger.Escribir("supervisor", "Iniciando bucles de supervisión de slots...");
            lock (_sync)
            {
                var token = _cts.Token;
                foreach (var kvp in _slots)
                {
                    var slot = kvp.Value;
                    if (slot.DeseadoActivo && slot.Bucle == null)
                    {
                        slot.Bucle = Task.Run(() => BucleSlotAsync(slot, token), token);
                    }
                }
            }

            return Task.CompletedTask;
        }

        public Task ActivarSlotAsync(string nombreSlot, int? puertoLocal = null)
        {
            SlotInterno slot;
            CancellationToken token;

            lock (_sync)
            {
                if (!_slots.TryGetValue(nombreSlot, out slot!))
                {
                    slot = new SlotInterno(nombreSlot, puertoLocal ?? 7890);
                    _slots[nombreSlot] = slot;
                }

                if (puertoLocal.HasValue)
                    slot.PuertoLocal = puertoLocal.Value;

                slot.DeseadoActivo = true;

                if (_cts == null || _cts.IsCancellationRequested)
                    _cts = new CancellationTokenSource();

                token = _cts.Token;

                if (slot.Bucle == null || slot.Bucle.IsCompleted)
                {
                    slot.Bucle = Task.Run(() => BucleSlotAsync(slot, token), token);
                }
            }

            TunnelLogger.Escribir(nombreSlot, $"Activación de slot solicitada en puerto {slot.PuertoLocal}.");
            return Task.CompletedTask;
        }

        public void DetenerSlot(string nombreSlot)
        {
            SlotInterno? slot;
            lock (_sync)
            {
                if (!_slots.TryGetValue(nombreSlot, out slot)) return;
                slot.DeseadoActivo = false;
                slot.Activo = false;
                slot.UrlPublica = null;
                slot.Proveedor = "Detenido";
            }

            TunnelLogger.Escribir(nombreSlot, "Deteniendo proceso de slot...");
            MatarProcesoSlot(slot);
            TunnelProcessRegistry.Olvidar(nombreSlot);
        }

        private async Task BucleSlotAsync(SlotInterno slot, CancellationToken token)
        {
            TunnelProcessRegistry.BarrerHuerfano(slot.Slot);
            TunnelLogger.Escribir(slot.Slot, $"Bucle supervisor activo para {slot.Slot}:{slot.PuertoLocal}.");

            int intento = 0;
            int sshIdx = 0;

            while (!token.IsCancellationRequested)
            {
                lock (_sync)
                {
                    if (!slot.DeseadoActivo) break;
                }

                bool publicado = false;

                // Candidatos unificados desde CatalogoProveedoresTunel (QA-TUNEL-MOTOR-UNICO)
                var candidatos = CatalogoProveedoresTunel.ObtenerCandidatos();
                var cfCand = candidatos.FirstOrDefault(c => c.EsCloudflare);
                if (!string.IsNullOrWhiteSpace(cfCand.Ejecutable))
