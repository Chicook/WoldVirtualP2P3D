// ============================================================
//  P2PTunnelSupervisor.cs
//  Proyecto : Wold Virtual P2P 3D  (WPF + Godot)
//  Namespace: Visor3D.RedP2P
//
//  Propósito (F1 · T2-01 a T2-06; F3 · E4/D-A motor único):
//    Fachada de supervisión de TODOS los túneles del ecosistema:
//      - "p2p"     : API P2P local (ConfigRed.PuertoApiP2PInstancia)
//      - "webnodo" : Portal metaverso (ConfigRed.PuertoWebNodoInstancia)
//      - "dao"     : Puente IPC de la DAO (ConfigRed.PuertoDaoPuenteInstancia)
//      - "mundo"   : WebSocket del motor Godot (ConfigRed.PuertoMotorInstancia)
//
//    El dueño de los procesos es P2PTunnelManager (uno por slot): arranque,
//    health-check con clasificación 429, cuarentena/rotación, backoff con
//    jitter y barrido de huérfanos. Este supervisor ya NO lanza procesos ni
//    duplica plantillas: solo agrega estado, eventos y observabilidad por slot.
// ============================================================
#nullable enable

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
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
    /// Supervisor unificado de túneles efímeros (T2-01 a T2-06). Fachada sobre
    /// <see cref="P2PTunnelManager"/>: un único motor de procesos por slot, sin
    /// plantillas ni lanzadores duplicados (QA-TUNEL-MOTOR-UNICO).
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

        /// <summary>WebSocket del motor Godot: el túnel que abre el mundo 3D.</summary>
        public const string SlotMundo = "mundo";

        private readonly object _sync = new();
        private readonly Dictionary<string, SlotInterno> _slots = new(StringComparer.OrdinalIgnoreCase);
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
            public P2PTunnelManager? Gestor { get; set; }
            public bool EstabaActivo { get; set; }
            public int Reconexiones { get; set; }
            public DateTimeOffset UltimaActividad { get; set; } = DateTimeOffset.UtcNow;

            public SlotInterno(string slot, int puertoLocal)
            {
                Slot = slot;
                PuertoLocal = puertoLocal;
            }

            public TunnelSlotInfo ToSnapshot() => new()
            {
                Slot = Slot,
                PuertoLocal = PuertoLocal,
                Activo = Gestor?.Activo ?? false,
                UrlPublica = Gestor?.UrlPublica,
                Proveedor = DeseadoActivo
                    ? (Gestor?.ProveedorActual ?? "Desconectado")
                    : "Detenido",
                EsModoDegradado = Gestor?.EsModoDegradado ?? false,
                Reconexiones = Reconexiones,
                UltimoFallo = Gestor?.UltimoFallo,
                UltimaActividad = UltimaActividad
            };
        }

        public P2PTunnelSupervisor()
        {
            RegistrarSlot(SlotP2P, ConfigRed.PuertoApiP2PInstancia);
            RegistrarSlot(SlotWebNodo, ConfigRed.PuertoWebNodoInstancia);
            RegistrarSlot(SlotDao, ConfigRed.PuertoDaoPuenteInstancia);
            RegistrarSlot(SlotMundo, ConfigRed.PuertoMotorInstancia);
            TunnelLogger.Escribir("supervisor", "Supervisor unificado instanciado correctamente.");
        }

        public void RegistrarSlot(string slot, int puertoLocal)
        {
            lock (_sync)
            {
                if (!_slots.TryGetValue(slot, out var interno))
                {
                    _slots[slot] = new SlotInterno(slot, puertoLocal);
                    TunnelProcessRegistry.BarrerHuerfano(slot);
                }
                else
                {
                    interno.PuertoLocal = puertoLocal;
                    if (interno.Gestor != null && interno.Gestor.PuertoLocal != puertoLocal)
                    {
                        interno.Gestor.Dispose();
                        interno.Gestor = null;
                    }
                }
            }
        }

        public Task IniciarSupervisorAsync(CancellationToken ct = default)
        {
            lock (_sync)
            {
                if (_disposed || _iniciado) return Task.CompletedTask;
                _iniciado = true;

                TunnelLogger.Escribir("supervisor", "Iniciando supervisión de slots...");
                foreach (var slot in _slots.Values)
                {
                    if (slot.DeseadoActivo)
                        ArrancarGestor(slot);
                }
            }
            return Task.CompletedTask;
        }

        public Task ActivarSlotAsync(string nombreSlot, int? puertoLocal = null)
        {
            lock (_sync)
            {
                if (_disposed) return Task.CompletedTask;

                if (!_slots.TryGetValue(nombreSlot, out var slot))
                {
                    slot = new SlotInterno(nombreSlot, puertoLocal ?? ConfigRed.PuertoApiP2PInstancia);
                    _slots[nombreSlot] = slot;
                    TunnelProcessRegistry.BarrerHuerfano(nombreSlot);
                }

                if (puertoLocal.HasValue)
                {
                    slot.PuertoLocal = puertoLocal.Value;
                    if (slot.Gestor != null && slot.Gestor.PuertoLocal != puertoLocal.Value)
                    {
                        slot.Gestor.Dispose();
                        slot.Gestor = null;
                    }
                }

                slot.DeseadoActivo = true;
                ArrancarGestor(slot);
                TunnelLogger.Escribir(nombreSlot, $"Activación de slot solicitada en puerto {slot.PuertoLocal}.");
            }
            return Task.CompletedTask;
        }

        /// <summary>Crea (si falta) el gestor del slot y suscribe la observabilidad. Bajo _sync.</summary>
        private void ArrancarGestor(SlotInterno slot)
        {
            if (slot.Gestor == null)
            {
                var gestor = new P2PTunnelManager(slot.PuertoLocal, slot.Slot, "/");

                gestor.UrlObtenida += url =>
                {
                    lock (_sync)
                    {
                        slot.EstabaActivo = true;
                        slot.UltimaActividad = DateTimeOffset.UtcNow;
                    }
                    string modo = gestor.EsModoDegradado ? "Modo degradado (SSH gratuito)" : "Cloudflare Túnel";
                    TunnelLogger.Escribir(slot.Slot, $"Túnel ACTIVO ({gestor.ProveedorActual}): {url} [{modo}]");
                    UrlObtenida?.Invoke(slot.Slot, url);
                    ModoDegradadoCambiado?.Invoke(slot.Slot, gestor.EsModoDegradado);
                };

                gestor.TunnelMuerto += _ =>
                {
                    bool eraActivo;
                    lock (_sync)
                    {
                        eraActivo = slot.EstabaActivo;
                        slot.EstabaActivo = false;
                        slot.UltimaActividad = DateTimeOffset.UtcNow;
                    }
                    if (eraActivo)
                    {
                        TunnelLogger.Escribir(slot.Slot, "Túnel cayó. Notificando TunnelCaido.", "WARN");
                        TunnelCaido?.Invoke(slot.Slot);
                    }
                };

                gestor.Reintentando += (intento, espera) =>
                {
                    lock (_sync)
                    {
                        slot.Reconexiones++;
                        slot.UltimaActividad = DateTimeOffset.UtcNow;
                    }
                    TunnelLogger.Escribir(slot.Slot, $"Reintento #{intento} programado en {espera}s...");
                };

                slot.Gestor = gestor;
            }

            _ = slot.Gestor.IniciarAsync();
        }

        public void DetenerSlot(string nombreSlot)
        {
            lock (_sync)
            {
                if (!_slots.TryGetValue(nombreSlot, out var slot)) return;
                slot.DeseadoActivo = false;
                slot.EstabaActivo = false;
                slot.Gestor?.Detener();
            }

            TunnelLogger.Escribir(nombreSlot, "Deteniendo proceso de slot...");
            TunnelProcessRegistry.Olvidar(nombreSlot);
        }

        /// <summary>Ruta de cloudflared según el catálogo único (sin listas duplicadas).</summary>
        public static string? ObtenerRutaCloudflared() => CatalogoProveedoresTunel.ResolverCloudflared();

        public static string ObtenerRutaSsh()
        {
            string sysSsh = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.Windows),
                "System32", "OpenSSH", "ssh.exe");
            return File.Exists(sysSsh) ? sysSsh : "ssh";
        }

        public TunnelSlotInfo? ObtenerSlot(string nombreSlot)
        {
            lock (_sync)
            {
                return _slots.TryGetValue(nombreSlot, out var s) ? s.ToSnapshot() : null;
            }
        }

        public bool EsCualquierSlotDegradado()
        {
            lock (_sync)
            {
                return _slots.Values.Any(s => s.Gestor is { Activo: true, EsModoDegradado: true });
            }
        }

        public string ObtenerEstadoModoGlobal()
        {
            lock (_sync)
            {
                var activos = _slots.Values.Where(s => s.Gestor is { Activo: true }).ToList();
                if (activos.Count == 0) return "Túneles desconectados";
                if (activos.Any(s => s.Gestor!.EsModoDegradado)) return "Modo degradado (SSH gratuito)";
                return "Cloudflare Túnel";
            }
        }

        public string ObtenerEstadoJson()
        {
            List<TunnelSlotInfo> lista;
            lock (_sync)
            {
                lista = _slots.Values.Select(s => s.ToSnapshot()).ToList();
            }

            var sb = new StringBuilder();
            sb.AppendLine("{");
            sb.AppendLine($"  \"timestamp\": \"{DateTimeOffset.UtcNow:O}\",");
            sb.AppendLine($"  \"modoGlobal\": \"{ObtenerEstadoModoGlobal()}\",");
            sb.AppendLine("  \"slots\": [");

            for (int i = 0; i < lista.Count; i++)
            {
                var s = lista[i];
                sb.AppendLine("    {");
                sb.AppendLine($"      \"slot\": \"{s.Slot}\",");
                sb.AppendLine($"      \"puertoLocal\": {s.PuertoLocal},");
                sb.AppendLine($"      \"activo\": {(s.Activo ? "true" : "false")},");
                sb.AppendLine($"      \"urlPublica\": {(s.UrlPublica != null ? $"\"{s.UrlPublica}\"" : "null")},");
                sb.AppendLine($"      \"proveedor\": \"{s.Proveedor}\",");
                sb.AppendLine($"      \"esModoDegradado\": {(s.EsModoDegradado ? "true" : "false")},");
                sb.AppendLine($"      \"reconexiones\": {s.Reconexiones},");
                sb.AppendLine($"      \"ultimoFallo\": {(s.UltimoFallo != null ? $"\"{s.UltimoFallo}\"" : "null")},");
                sb.AppendLine($"      \"ultimaActividad\": \"{s.UltimaActividad:O}\"");
                sb.Append("    }");
                if (i < lista.Count - 1) sb.AppendLine(",");
                else sb.AppendLine();
            }

            sb.AppendLine("  ]");
            sb.Append("}");
            return sb.ToString();
        }

        public void Detener()
        {
            lock (_sync)
            {
                _iniciado = false;
                foreach (var s in _slots.Values)
                {
                    s.DeseadoActivo = false;
                    s.EstabaActivo = false;
                    s.Gestor?.Detener();
                    TunnelProcessRegistry.Olvidar(s.Slot);
                }
            }
            TunnelLogger.Escribir("supervisor", "Supervisor de túneles detenido por completo.");
        }

        public void Dispose()
        {
            lock (_sync)
            {
                if (_disposed) return;
                _disposed = true;
                foreach (var s in _slots.Values)
                {
                    s.Gestor?.Dispose();
                    s.Gestor = null;
                }
            }
            Detener();
        }
    }
}