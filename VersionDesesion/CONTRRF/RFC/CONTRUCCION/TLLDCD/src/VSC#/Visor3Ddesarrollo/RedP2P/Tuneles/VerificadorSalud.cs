using System;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>
    /// Comprueba que la URL pública de un túnel responde antes de anunciarla.
    ///
    /// Un túnel sano no garantiza un 200: 401/403/404 significan que el túnel está vivo.
    /// <c>429</c> es rate-limit (Cloudflare): fallo con cuarentena, nunca salud OK (E3).
    /// 5xx o timeout son fallos reales. Porta el <c>VerificadorSalud</c> de TNLC# con
    /// captura de <c>Retry-After</c> y distinción de DNS pendiente.
    /// </summary>
    public sealed class VerificadorSalud : IDisposable
    {
        private readonly HttpClient _http;

        /// <param name="timeout">Timeout por comprobación (8 s por defecto).</param>
        /// <param name="handler">Handler inyectable para pruebas; si es null se crea uno propio.</param>
        public VerificadorSalud(TimeSpan? timeout = null, HttpMessageHandler? handler = null)
        {
            _http = handler is null ? new HttpClient() : new HttpClient(handler);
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
                TimeSpan? retryAfter = LeerRetryAfter(respuesta);

                // Algunos servidores no implementan HEAD: se reintenta con GET.
                if (codigo == 405)
                {
                    using HttpResponseMessage get = await _http
                        .GetAsync(url, HttpCompletionOption.ResponseHeadersRead, token)
                        .ConfigureAwait(false);
                    codigo = (int)get.StatusCode;
                    retryAfter = LeerRetryAfter(get) ?? retryAfter;
                }

                return Clasificar(codigo, retryAfter);
            }
            catch (OperationCanceledException) when (!token.IsCancellationRequested)
            {
                return new ResultadoSalud(false, "timeout", null);
            }
            catch (HttpRequestException ex) when (ex.InnerException is System.Net.Sockets.SocketException sock &&
                (sock.SocketErrorCode == System.Net.Sockets.SocketError.HostNotFound ||
                 sock.SocketErrorCode == System.Net.Sockets.SocketError.TryAgain))
            {
                return new ResultadoSalud(false, "dns-pendiente", null);
            }
            catch (Exception ex)
            {
                return new ResultadoSalud(false, "error:" + ex.GetType().Name, null);
            }
        }

        private static TimeSpan? LeerRetryAfter(HttpResponseMessage respuesta)
        {
            var ra = respuesta.Headers.RetryAfter;
            if (ra is null) return null;
            if (ra.Delta is { } delta) return delta;
            if (ra.Date is { } fecha)
            {
                var espera = fecha - DateTimeOffset.UtcNow;
                return espera > TimeSpan.Zero ? espera : TimeSpan.Zero;
            }
            return null;
        }

        private static ResultadoSalud Clasificar(int codigo, TimeSpan? retryAfter) => codigo switch
        {
            >= 200 and < 400 => new ResultadoSalud(true, "ok", codigo),
            401 or 403 => new ResultadoSalud(true, "protegido", codigo),
            404 => new ResultadoSalud(true, "sin-ruta", codigo),
            429 => new ResultadoSalud(false, "limite-429", codigo, retryAfter),
            >= 500 => new ResultadoSalud(false, "servidor-" + codigo, codigo, retryAfter),
            _ => new ResultadoSalud(false, "http-" + codigo, codigo)
        };

        public void Dispose() => _http.Dispose();
    }
}