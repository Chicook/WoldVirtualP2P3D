using System;
using System.Net;
using System.Net.Sockets;
using System.Threading.Tasks;

namespace Visor3D.Tests.Comun
{
    /// <summary>
    /// Servidor HTTP de bucle local (127.0.0.1) para pruebas: reserva un puerto
    /// libre, atiende un número fijo de peticiones y se cierra al liberar.
    ///
    /// Evita repetir en cada prueba la reserva de puerto + el bucle de
    /// <see cref="HttpListener"/>. La respuesta se decide por índice de petición,
    /// de modo que una prueba puede encadenar una respuesta sana y otra errónea
    /// de forma determinista (sin depender de variables mutables compartidas).
    /// </summary>
    public sealed class ServidorHttpPrueba : IDisposable
    {
        private readonly HttpListener _listener;
        private readonly Task _servidor;

        /// <summary>Respuesta que se emite en una petición.</summary>
        public readonly record struct Respuesta(int Codigo, byte[] Cuerpo, string? Tipo = null);

        /// <summary>Puerto TCP asignado por el sistema operativo.</summary>
        public int Puerto { get; }

        /// <param name="peticiones">Número de peticiones que se atenderán.</param>
        /// <param name="responder">Respuesta a emitir para cada índice de petición (0-based).</param>
        public ServidorHttpPrueba(int peticiones, Func<int, Respuesta> responder)
        {
            Puerto = PuertoLibre();
            _listener = new HttpListener();
            _listener.Prefixes.Add($"http://127.0.0.1:{Puerto}/");
            _listener.Start();

            _servidor = Task.Run(async () =>
            {
                for (int i = 0; i < peticiones; i++)
                {
                    HttpListenerContext ctx;
                    try { ctx = await _listener.GetContextAsync(); }
                    catch { return; } // intencional: listener cerrado al liberar el recurso

                    Respuesta r = responder(i);
                    ctx.Response.StatusCode = r.Codigo;
                    if (!string.IsNullOrEmpty(r.Tipo)) ctx.Response.ContentType = r.Tipo;
                    ctx.Response.ContentLength64 = r.Cuerpo.Length;
                    await ctx.Response.OutputStream.WriteAsync(r.Cuerpo, 0, r.Cuerpo.Length);
                    ctx.Response.Close();
                }
            });
        }

        /// <summary>URL absoluta para una ruta relativa dentro del servidor.</summary>
        public string Url(string ruta = "") => $"http://127.0.0.1:{Puerto}/" + ruta.TrimStart('/');

        private static int PuertoLibre()
        {
            var sonda = new TcpListener(IPAddress.Loopback, 0);
            sonda.Start();
            int puerto = ((IPEndPoint)sonda.LocalEndpoint).Port;
            sonda.Stop();
            return puerto;
        }

        public void Dispose()
        {
            try { _listener.Stop(); } catch { /* intencional: cierre best-effort */ }
            try { _listener.Close(); } catch { /* intencional: cierre best-effort */ }
            try { Task.WhenAny(_servidor, Task.Delay(1000)).GetAwaiter().GetResult(); }
            catch { /* intencional: el servidor de prueba termina con el listener cerrado */ }
        }
    }
}
