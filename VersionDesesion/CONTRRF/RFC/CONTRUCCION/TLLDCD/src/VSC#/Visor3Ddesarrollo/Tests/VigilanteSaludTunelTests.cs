using System;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.RedP2P;
using Xunit;

namespace Visor3D.Tests
{
    /// <summary>
    /// Vigilante de salud del túnel público (TT-15): declara muerto tras N fallos consecutivos,
    /// reinicia el contador al primer éxito, trata una excepción de la sonda como fallo y
    /// respeta la cancelación. Los sondeos se inyectan, así que no hay red ni procesos.
    /// </summary>
    public class VigilanteSaludTunelTests
    {
        private static readonly TimeSpan Intervalo = TimeSpan.FromMilliseconds(1);

        [Fact]
        public async Task Declara_muerto_tras_el_umbral_de_fallos_consecutivos()
        {
            int llamadas = 0;

            bool muerto = await VigilanteSaludTunel.VigilarAsync(
                _ => { Interlocked.Increment(ref llamadas); return Task.FromResult(false); },
                Intervalo, 3, CancellationToken.None);

            Assert.True(muerto);
            Assert.Equal(3, llamadas);   // deja de sondear en cuanto alcanza el umbral
        }

        [Fact]
        public async Task Un_exito_reinicia_el_contador_de_fallos()
        {
            int llamadas = 0;
            using var cts = new CancellationTokenSource();
            // false, false, true, false, false, true → nunca tres fallos consecutivos.
            bool[] secuencia = { false, false, true, false, false, true };

            bool muerto = await VigilanteSaludTunel.VigilarAsync(ct =>
            {
                int i = llamadas++;
                if (i >= secuencia.Length)
                {
                    cts.Cancel();
                    return Task.FromResult(false);
                }
                return Task.FromResult(secuencia[i]);
            }, Intervalo, 3, cts.Token);

            Assert.False(muerto);
            Assert.True(llamadas >= secuencia.Length);
        }

        [Fact]
        public async Task Sonda_siempre_viva_no_declara_muerte_y_respeta_la_cancelacion()
        {
            using var cts = new CancellationTokenSource();
            Task<bool> tarea = VigilanteSaludTunel.VigilarAsync(
                _ => Task.FromResult(true), Intervalo, 3, cts.Token);

            await Task.Delay(40);
            cts.Cancel();

            Assert.False(await tarea);
        }

        [Fact]
        public async Task Una_excepcion_en_la_sonda_cuenta_como_fallo()
        {
            int llamadas = 0;

            bool muerto = await VigilanteSaludTunel.VigilarAsync(
                _ => { Interlocked.Increment(ref llamadas); throw new InvalidOperationException("fallo de sonda"); },
                Intervalo, 2, CancellationToken.None);

            Assert.True(muerto);
            Assert.Equal(2, llamadas);
        }

        [Fact]
        public async Task Umbral_menor_que_uno_se_normaliza_a_uno()
        {
            bool muerto = await VigilanteSaludTunel.VigilarAsync(
                _ => Task.FromResult(false), Intervalo, 0, CancellationToken.None);

            Assert.True(muerto);
        }

        [Fact]
        public async Task Sonda_nula_lanza_argument_null()
        {
            await Assert.ThrowsAsync<ArgumentNullException>(() =>
                VigilanteSaludTunel.VigilarAsync(null!, CancellationToken.None));
        }
    }
}
