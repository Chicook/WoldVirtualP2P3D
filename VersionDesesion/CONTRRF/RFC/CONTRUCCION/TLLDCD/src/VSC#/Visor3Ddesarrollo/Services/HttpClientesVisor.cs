using System;
using System.Collections.Concurrent;
using System.Net.Http;
using System.Threading;

namespace Visor3D.Services
{
    /// <summary>
    /// Fábrica única de <see cref="HttpClient"/> (deuda R-03).
    ///
    /// Por qué existe: cada <c>new HttpClient</c> crea su propio
    /// <c>SocketsHttpHandler</c> y, con él, su propio pool de conexiones.
    /// Disponer ese cliente tras cada petición cierra sockets que quedan en
    /// TIME_WAIT; con uso continuado se agotan («socket exhaustion») y las
    /// llamadas siguientes fallan con errores de red espurios.
    ///
    /// Qué hace: devuelve un <c>HttpClient</c> barato que comparte UN único
    /// <c>SocketsHttpHandler</c> (y por tanto un único pool de sockets) durante
    /// toda la vida del proceso.
    ///
    /// El cliente devuelto <b>sí se puede disponer</b> con <c>using</c>: lo que
    /// no se dispone es el manejador compartido. Por eso los call sites conservan
    /// su <c>using var http = ...</c> y solo cambia la parte derecha.
    ///
    /// Regla: no instancies <c>HttpClient</c> a mano; pasa por aquí para que
    /// timeout, User-Agent y token opcional vivan en un solo sitio.
    /// </summary>
    public static class HttpClientesVisor
    {
        /// <summary>
        /// Pool de sockets compartido por todo el visor.
        /// <c>PooledConnectionLifetime</c> evita quedarse con un registro DNS
        /// obsoleto tras cambiar de red (Wi-Fi/VPN): la conexión se recicla al
        /// volver al pool, nunca corta una petición en curso.
        /// </summary>
        private static readonly Lazy<SocketsHttpHandler> ManejadorCompartido = new(
            () => new SocketsHttpHandler
            {
                PooledConnectionLifetime = TimeSpan.FromMinutes(10)
            },
            LazyThreadSafetyMode.ExecutionAndPublication);

        /// <summary>
        /// Variante sin redirecciones automáticas: la usan las comprobaciones que
        /// deben ver el 302/403 en crudo en lugar de seguirlo.
        /// </summary>
        private static readonly Lazy<SocketsHttpHandler> ManejadorSinRedireccion = new(
            () => new SocketsHttpHandler
            {
                AllowAutoRedirect = false,
                PooledConnectionLifetime = TimeSpan.FromMinutes(10)
            },
            LazyThreadSafetyMode.ExecutionAndPublication);

        /// <summary>
        /// User-Agent por defecto. Se deriva del número de versión del ensamblado
        /// en ejecución, así no hay que duplicar la versión del .csproj aquí
        /// (fuente única de verdad: <c>&lt;Version&gt;</c>).
        /// </summary>
        public static string UserAgentPorDefecto { get; } = string.Concat(
            "WoldVirtualP2P3D/",
            typeof(HttpClientesVisor).Assembly.GetName().Version?.ToString(3) ?? "0.0.0");

        /// <summary>
        /// Devuelve un cliente nuevo con el timeout indicado, apoyado en el pool
        /// compartido. El caller lo dispone con <c>using</c> sin apagar el pool.
        /// </summary>
        /// <param name="timeout">Timeout del cliente; cada valor distinto queda aislado.</param>
        /// <param name="userAgent">
        /// User-Agent propio; si se omite se usa <see cref="UserAgentPorDefecto"/>.
        /// Pásalo cuando el destino exija uno concreto (p. ej. GitHub).
        /// </param>
        public static HttpClient Obtener(TimeSpan timeout, string? userAgent = null)
        {
            var http = new HttpClient(ManejadorCompartido.Value, disposeHandler: false)
            {
                Timeout = timeout
            };
            AsignarUserAgent(http, userAgent);
            return http;
        }

        /// <summary>
        /// Igual que <see cref="Obtener"/> pero sin seguir redirecciones.
        /// Para comprobaciones que necesitan leer el código de estado real.
        /// </summary>
        public static HttpClient ObtenerSinRedireccion(TimeSpan timeout, string? userAgent = null)
        {
            var http = new HttpClient(ManejadorSinRedireccion.Value, disposeHandler: false)
            {
                Timeout = timeout
            };
            AsignarUserAgent(http, userAgent);
            return http;
        }

        /// <summary>
        /// Envuelve un <paramref name="handler"/> propiedad del caller (p. ej. uno
        /// con un proxy o un handler de progreso). El caller sigue siendo dueño
        /// del manejador: no se dispone aquí, igual que antes.
        /// </summary>
        public static HttpClient Crear(TimeSpan timeout, HttpMessageHandler handler, string? userAgent = null)
        {
            if (handler == null) throw new ArgumentNullException(nameof(handler));

            var http = new HttpClient(handler, disposeHandler: false)
            {
                Timeout = timeout
            };
            AsignarUserAgent(http, userAgent);
            return http;
        }

        /// <summary>
        /// Añade el token de GitHub como Bearer si <c>GITHUB_TOKEN</c> está
        /// definido en el entorno. Sube el límite de la API de 60 a 5000
        /// peticiones/hora. Si no hay token, no toca nada.
        /// </summary>
        public static void AplicarTokenGithub(HttpClient http)
        {
            if (http == null) throw new ArgumentNullException(nameof(http));

            string? token = Environment.GetEnvironmentVariable("GITHUB_TOKEN");
            if (string.IsNullOrWhiteSpace(token)) return;

            http.DefaultRequestHeaders.Authorization =
                new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", token);
        }

        /// <summary>
        /// Fija un único User-Agent. Si el caller ya trae uno, sustituye al
        /// por defecto en lugar de acumular dos cabeceras (lo que algunos
        /// servidores rechazan).
        /// </summary>
        private static void AsignarUserAgent(HttpClient http, string? userAgent)
        {
            http.DefaultRequestHeaders.UserAgent.ParseAdd(userAgent ?? UserAgentPorDefecto);
        }
    }
}
