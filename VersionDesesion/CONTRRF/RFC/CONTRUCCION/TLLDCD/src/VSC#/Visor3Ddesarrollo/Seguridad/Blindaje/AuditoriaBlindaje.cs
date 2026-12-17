using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;

namespace Visor3D.Seguridad.Blindaje
{
    public sealed class EventoBlindaje
    {
        public DateTime Utc { get; init; }
        public string Categoria { get; init; } = "";
        public string Evento { get; init; } = "";
        public string Detalle { get; init; } = "";
        public bool Amenaza { get; init; }
    }

    /// <summary>
    /// Unified and bounded registry of blindness events. Used so that security rejections
    /// and anomalies are traced without flooding the logs.
    /// </summary>
    /// <remarks>
    /// Spanish: Registro unificado y acotado de eventos del blindaje. Se usa para que
    /// rechazos y anomalías de seguridad queden trazados sin inundar los logs.
    /// 
    /// English: Unified and bounded registry of blindness events. Used so that security rejections
    /// and anomalies are traced without flooding the logs.
    /// </remarks>
    public static class AuditoriaBlindaje
    {
        private const int MaxEventos = 512;
        private static readonly object Gate = new();
        private static readonly Queue<EventoBlindaje> Eventos = new();
        private static long _total;
        private static long _amenazas;

        public static long TotalEventos => System.Threading.Interlocked.Read(ref _total);
        public static long TotalAmenazas => System.Threading.Interlocked.Read(ref _amenazas);

        public static void Registrar(string categoria, string evento, string? detalle = null)
        {
            Agregar(categoria, evento, detalle, amenaza: false);
        }

        public static void Amenaza(string categoria, string evento, string? detalle = null)
        {
            Agregar(categoria, evento, detalle, amenaza: true);
            System.Diagnostics.Debug.WriteLine($"[Blindaje] AMENAZA {categoria}/{evento}: {LimitesEntrada.Recortar(detalle, 240)}");
        }

        private static void Agregar(string categoria, string evento, string? detalle, bool amenaza)
        {
            var item = new EventoBlindaje
            {
                Utc = DateTime.UtcNow,
                Categoria = LimitesEntrada.Recortar(categoria, 48),
                Evento = LimitesEntrada.Recortar(evento, 80),
                Detalle = LimitesEntrada.Recortar(detalle, 256),
                Amenaza = amenaza
            };
            System.Threading.Interlocked.Increment(ref _total);
            if (amenaza) System.Threading.Interlocked.Increment(ref _amenazas);
            lock (Gate)
            {
                Eventos.Enqueue(item);
                while (Eventos.Count > MaxEventos) Eventos.Dequeue();
            }
        }

        public static IReadOnlyList<EventoBlindaje> Recientes(int maximo = 50)
        {
            lock (Gate)
            {
                int n = Math.Clamp(maximo, 1, MaxEventos);
                return Eventos.Skip(Math.Max(0, Eventos.Count - n)).ToArray();
            }
        }

        public static void Limpiar()
        {
            lock (Gate) Eventos.Clear();
            System.Threading.Interlocked.Exchange(ref _total, 0);
            System.Threading.Interlocked.Exchange(ref _amenazas, 0);
        }
    }
}
