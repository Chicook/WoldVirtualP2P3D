#nullable enable
using System;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Utilidades de temporización compartidas por el rotador y el supervisor.
    /// </summary>
    public static class Tiempo
    {
        /// <summary>
        /// Aplica un jitter de ±<paramref name="fraccion"/> (por defecto ±20 %) a una espera en
        /// segundos para que varias instancias no reconecten en sincronía («thundering herd»).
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
            return TimeSpan.FromMilliseconds(
                ConJitter((int)Math.Ceiling(espera.TotalMilliseconds), fraccion));
        }

        /// <summary>Backoff exponencial acotado: 5 s, 10 s, 20 s, 30 s, 30 s…</summary>
        public static TimeSpan BackoffExponencial(int intento, int inicialSeg = 5, int maxSeg = 30)
        {
            if (intento < 1) intento = 1;
            double seg = Math.Min(maxSeg, inicialSeg * Math.Pow(2, Math.Min(intento - 1, 4)));
            return TimeSpan.FromSeconds(seg);
        }
    }
}
