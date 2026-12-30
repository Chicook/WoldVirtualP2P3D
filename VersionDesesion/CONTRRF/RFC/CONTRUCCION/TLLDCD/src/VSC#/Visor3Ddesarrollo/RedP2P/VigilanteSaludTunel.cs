using System;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Vigilante de salud de la URL pública de un túnel efímero (tarea TT-15).
    ///
    /// Sondea la URL a intervalos regulares y declara el túnel <b>muerto</b> tras
    /// <c>umbralFallos</c> fallos <b>consecutivos</b>: un fallo aislado (DNS lento, edge
    /// recalentando) no derriba el túnel, pero una URL muerta de verdad deja de anunciarse.
    /// Cubre el caso que el watchdog de proceso no ve: un cliente que sigue vivo pero ya no
    /// publica (p. ej. Cloudflare muere en silencio sin que el proceso termine).
    ///
    /// No depende de HTTP ni de procesos: la sonda se inyecta como delegado, de modo que la
    /// lógica es determinista y comprobable sin red. Solo usa la BCL.
    /// </summary>
    public static class VigilanteSaludTunel
    {
        /// <summary>Intervalo por defecto entre sondeos (≈20 s, como pide TT-15).</summary>
        public static readonly TimeSpan IntervaloPorDefecto = TimeSpan.FromSeconds(20);

        /// <summary>Fallos consecutivos necesarios para declarar el túnel muerto.</summary>
        public const int UmbralFallosPorDefecto = 3;

        /// <summary>
        /// Sondea periódicamente hasta que la sonda falle <paramref name="umbralFallos"/> veces
        /// seguidas o se cancele <paramref name="token"/>.
        /// </summary>
        /// <param name="sonda">
        /// Comprueba si la URL pública sigue viva; devuelve <c>true</c> si responde. Cualquier
        /// excepción (salvo la cancelación) se cuenta como fallo.
        /// </param>
        /// <param name="intervalo">Espera entre sondeos; si es cero o negativo, no espera.</param>
        /// <param name="umbralFallos">Fallos consecutivos que declaran el túnel muerto (mínimo 1).</param>
        /// <param name="token">Cancelación del ciclo completo.</param>
        /// <returns><c>true</c> si el túnel quedó declarado muerto; <c>false</c> si se canceló.</returns>
        public static async Task<bool> VigilarAsync(
            Func<CancellationToken, Task<bool>> sonda,
            TimeSpan intervalo,
            int umbralFallos,
            CancellationToken token)
        {
            ArgumentNullException.ThrowIfNull(sonda);
            if (umbralFallos < 1) umbralFallos = 1;

            int fallos = 0;
            while (!token.IsCancellationRequested)
            {
                try
                {
                    if (intervalo > TimeSpan.Zero)
                        await Task.Delay(intervalo, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException)
                {
                    return false;
                }

                bool vivo;
                try
                {
                    vivo = await sonda(token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) when (token.IsCancellationRequested)
                {
                    return false;
                }
                catch
                {
                    vivo = false;   // una sonda que revienta cuenta como fallo
                }

                if (vivo)
                {
                    fallos = 0;
                    continue;
                }

                if (++fallos >= umbralFallos)
                    return true;
            }

            return false;
        }

        /// <summary>Sobrecarga con el intervalo y el umbral por defecto.</summary>
        public static Task<bool> VigilarAsync(
            Func<CancellationToken, Task<bool>> sonda, CancellationToken token)
            => VigilarAsync(sonda, IntervaloPorDefecto, UmbralFallosPorDefecto, token);
    }
}
