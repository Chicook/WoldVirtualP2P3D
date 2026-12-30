#nullable enable
using System;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>
    /// Comprueba que la URL pública de un túnel responde antes de anunciarla.
    ///
    /// Un túnel sano no garantiza un 200: 401/403/404 significan que el túnel está vivo.
    /// <c>429</c> es el límite de Cloudflare; 5xx o timeout son fallos reales.
    /// </summary>
    public sealed class VerificadorSalud : IDisposable
    {
        private readonly HttpClient _http;
        private readonly bool _propio;

        /// <param name="timeout">Timeout por comprobación (8 s por defecto).</param>
        /// <param name="handler">
        /// Handler inyectable para pruebas. Si es null se crea un <see cref="HttpClientHandler"/>.
        /// </param>
        public VerificadorSalud(TimeSpan? timeout = null, HttpMessageHandler? handler = null)
        {
            _http = handler is null ? new HttpClient() : new HttpClient(handler);
            _propio = true; // este objeto posee el HttpClient y lo libera
            _http.Timeout = timeout ?? TimeSpan.FromSeconds(8);
        }

        /// <summary>Comprueba la URL y clasifica el resultado sin lanzar por fallos de red.</summary>
        public async Task<ResultadoSalud> ComprobarAsync(string url, CancellationToken token)
        {
            if (string.IsNullOrWhiteSpace(url))
                return new ResultadoSalud(false, "url-vacia", null);

            try
            {
                using var peticion = new HttpRequestMessage(HttpMethod.Head, url);
                using HttpResponseMessage respuesta = await _http
                    .SendAsync(peticion, HttpCompletionOption.ResponseHeadersRead, token)
                    .ConfigureAwait(false);

                int codigo = (int)respuesta.StatusCode;

                // Algunos servidores no implementan HEAD: se reintenta con GET.
                if (codigo == 405)
                {
                    using HttpResponseMessage get = await _http
                        .GetAsync(url, HttpCompletionOption.ResponseHeadersRead, token)
                        .ConfigureAwait(false);
                    codigo = (int)get.StatusCode;
                }

                return Clasificar(codigo);
            }
            catch (OperationCanceledException) when (!token.IsCancellationRequested)
            {
                // Timeout del HttpClient, no cancelación del llamador.
                return new ResultadoSalud(false, "timeout", null);
            }
            catch (Exception ex)
            {
                return new ResultadoSalud(false, "error:" + ex.GetType().Name, null);
            }
        }

        private static ResultadoSalud Clasificar(int codigo) => codigo switch
        {
            >= 200 and < 400 => new ResultadoSalud(true, "ok", codigo),
            401 or 403 => new ResultadoSalud(true, "protegido", codigo),
            404 => new ResultadoSalud(true, "sin-ruta", codigo),
            429 => new ResultadoSalud(false, "limite-429", codigo),
            >= 500 => new ResultadoSalud(false, "servidor-" + codigo, codigo),
            _ => new ResultadoSalud(false, "http-" + codigo, codigo)
        };

        public void Dispose()
        {
            if (_propio) _http.Dispose();
        }
    }
}
