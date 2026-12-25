#nullable enable
using System;
using System.Collections.Concurrent;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Mutex lógico por proveedor. Evita dos conexiones simultáneas contra el mismo servicio
    /// (localhost.run admite 1 túnel por IP) y el «thundering herd» entre slots.
    /// </summary>
    public static class TurnoProveedor
    {
        private static readonly ConcurrentDictionary<string, SemaphoreSlim> Turnos =
            new(StringComparer.OrdinalIgnoreCase);

        /// <summary>
        /// Adquiere el turno de <paramref name="clave"/>. Devuelve <c>null</c> si no se consigue
        /// en <paramref name="esperaMax"/>: el llamador continúa en modo best-effort.
        /// </summary>
        public static async Task<IDisposable?> AdquirirAsync(
            string clave, TimeSpan esperaMax, CancellationToken token)
        {
            if (string.IsNullOrWhiteSpace(clave)) return null;

            SemaphoreSlim sem = Turnos.GetOrAdd(clave, _ => new SemaphoreSlim(1, 1));
            try
            {
                if (!await sem.WaitAsync(esperaMax, token).ConfigureAwait(false)) return null;
            }
            catch (OperationCanceledException) { return null; }

            return new Liberador(sem);
        }

        /// <summary>Libera el turno exactamente una vez.</summary>
        private sealed class Liberador : IDisposable
        {
            private SemaphoreSlim? _sem;
            public Liberador(SemaphoreSlim sem) => _sem = sem;

            public void Dispose()
            {
                SemaphoreSlim? s = Interlocked.Exchange(ref _sem, null);
                if (s is null) return;
                try { s.Release(); } catch { /* liberación best-effort */ }
            }
        }
    }
}
