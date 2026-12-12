// =============================================================================
// HttpClientFactory.cs
// Namespace : Visor3D.Services
// Proyecto  : Visor3D — fábrica central de clientes HTTP
// =============================================================================

using System;
using System.Net.Http;

namespace Visor3D.Services
{
    /// <summary>
    /// Fábrica central de <see cref="HttpClient"/>. Reutiliza un único
    /// <see cref="SocketsHttpHandler"/> compartido por todo el proceso, de modo
    /// que los clientes de vida corta (creados y descartados por operación) no
    /// agoten los puertos efímeros (estado TIME_WAIT), tal como recomienda
    /// Microsoft en .NET 8+. Cada cliente puede fijar su propio timeout sin
    /// dejar de compartir el pool de conexiones del handler.
    ///
    /// El handler nunca se descarta al liberar el cliente (<c>disposeHandler:false</c>),
    /// por lo que sobrevive a los <c>using var</c> habituales del resto del código.
    /// </summary>
    public static class HttpClientFactory
    {
        // Recicla conexiones cada 5 minutos para respetar cambios de DNS sin
        // perder el reuso (PooledConnectionLifetime recomendado por Microsoft).
        private static readonly SocketsHttpHandler HandlerCompartido = new()
        {
            PooledConnectionLifetime = TimeSpan.FromMinutes(5),
        };

        // Variante que no sigue redirecciones (validación de códigos 301/302).
        private static readonly SocketsHttpHandler HandlerSinRedireccion = new()
        {
            PooledConnectionLifetime = TimeSpan.FromMinutes(5),
            AllowAutoRedirect = false,
        };

        /// <summary>Crea un cliente sobre el handler compartido.</summary>
        /// <param name="timeout">Timeout opcional; si es <c>null</c> se usa el de .NET (100 s).</param>
        public static HttpClient Crear(TimeSpan? timeout = null)
            => Construir(HandlerCompartido, timeout);

        /// <summary>Crea un cliente compartido que no sigue redirecciones.</summary>
        public static HttpClient CrearSinRedireccion(TimeSpan? timeout = null)
            => Construir(HandlerSinRedireccion, timeout);

        /// <summary>
        /// Crea un cliente sobre un handler externo (p. ej. con pinning de
        /// certificado en pruebas); el handler no se descarta al liberar el cliente.
        /// </summary>
        public static HttpClient Crear(HttpMessageHandler handler, TimeSpan? timeout = null)
            => Construir(handler, timeout);

        private static HttpClient Construir(HttpMessageHandler handler, TimeSpan? timeout)
        {
            var cliente = new HttpClient(handler, disposeHandler: false);
            if (timeout.HasValue)
                cliente.Timeout = timeout.Value;
            return cliente;
        }
    }
}
