using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Servidor HTTP embebido que actúa como plano de control P2P del visor.
    /// Además del descubrimiento de pares mantiene presencia (usuarios activos)
    /// y una caché de réplicas del estado del mundo, ordenada por propietario.
    /// </summary>
    public class P2PNodo : IDisposable
    {
        private static readonly TimeSpan ExpiracionPresencia = TimeSpan.FromSeconds(28);

        private sealed class PresenciaPar
        {
            public string Url = "";
            public string Usuario = "";
            public DateTime UltimoLatidoUtc;
        }

        private HttpListener? _listener;
        private CancellationTokenSource? _cts;
        private bool _disposed;
        private readonly string _nombreUsuario;
        private readonly object _sync = new();
        private readonly Dictionary<string, PresenciaPar> _presencia = new(StringComparer.OrdinalIgnoreCase);
        private readonly Dictionary<string, ReplicaEstadoMundo> _replicas = new(StringComparer.OrdinalIgnoreCase);
        private string _urlPropia = "";

        public int Puerto { get; }

        private readonly List<string> _pares = new();

        /// <summary>Instantánea de las URLs de pares descubiertos remotamente.</summary>
        public IReadOnlyList<string> Pares
        {
            get
            {
                lock (_gatePares) return _pares.ToArray();
            }
        }

        /// <summary>Guarda las mutaciones de <see cref="Pares"/>: las peticiones se atienden en paralelo.</summary>
        private readonly object _gatePares = new();

        /// <summary>Disparado cuando se registra un nuevo par.</summary>
        public event Action<string>? NuevoPar;

        /// <summary>Disparado cuando llega una réplica nueva o más reciente.</summary>
        public event Action<ReplicaEstadoMundo>? ReplicaNueva;

        /// <summary>Disparado cuando cambia el número estimado de usuarios activos.</summary>
        public event Action<int>? UsuariosActivosCambiado;

        public P2PNodo(int puerto, string nombreUsuario)
        {
            Puerto = puerto;
            _nombreUsuario = nombreUsuario;
        }

        public int UsuariosActivos
        {
            get
            {
                lock (_sync)
                {
                    DepurarPresenciaBloqueado();
                    return 1 + _presencia.Count;
                }
            }
        }

        public string HuellaEstado
        {
            get
            {
                lock (_sync)
                {
                    string texto = string.Join("\n", _replicas.Values
                        .OrderBy(r => r.Origen, StringComparer.OrdinalIgnoreCase)
                        .Select(r => $"{r.Origen}|{r.Version}|{r.Huella}"));
                    return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(texto))).ToLowerInvariant();
                }
            }
        }

        public void EstablecerUrlPropia(string url)
        {
            lock (_sync) _urlPropia = NormalizarUrl(url);
        }

        public List<string> ObtenerPares()
        {
            lock (_sync) return Pares.ToList();
        }

        public List<ReplicaEstadoMundo> ObtenerReplicas()
        {
            lock (_sync) return _replicas.Values.Select(r => r.Clonar()).ToList();
        }

        public static string NormalizarUrl(string url) => (url ?? "").Trim().TrimEnd('/');

        public bool RegistrarPar(string url, string usuario = "")
        {
            url = NormalizarUrl(url);
            if (string.IsNullOrWhiteSpace(url)) return false;
            bool nuevo = false;
            int activos;
            lock (_sync)
            {
                if (!string.IsNullOrWhiteSpace(_urlPropia) &&
                    url.Equals(_urlPropia, StringComparison.OrdinalIgnoreCase))
                    return false;

                if (!Pares.Contains(url, StringComparer.OrdinalIgnoreCase))
                {
                    Pares.Add(url);
                    nuevo = true;
                }

                _presencia[url] = new PresenciaPar
                {
                    Url = url,
                    Usuario = usuario ?? "",
                    UltimoLatidoUtc = DateTime.UtcNow
                };
                DepurarPresenciaBloqueado();
                activos = 1 + _presencia.Count;
            }
            if (nuevo) NuevoPar?.Invoke(url);
            UsuariosActivosCambiado?.Invoke(activos);
            return nuevo;
        }

        public void RegistrarSalida(string url)
        {
            url = NormalizarUrl(url);
            int activos;
            lock (_sync)
            {
                _presencia.Remove(url);
                activos = 1 + _presencia.Count;
            }
            UsuariosActivosCambiado?.Invoke(activos);
        }

        /// <summary>Publica/actualiza la réplica local en la caché del nodo.</summary>
        public bool PublicarReplica(ReplicaEstadoMundo replica)
        {
            if (string.IsNullOrWhiteSpace(replica.Origen) || string.IsNullOrWhiteSpace(replica.Json)) return false;
            lock (_sync)
            {
                if (_replicas.TryGetValue(replica.Origen, out var actual) &&
                    actual.Huella == replica.Huella && actual.Version >= replica.Version)
                    return false;
                _replicas[replica.Origen] = replica.Clonar();
            }
            ReplicaNueva?.Invoke(replica.Clonar());
            return true;
        }

        /// <summary>Mezcla una réplica remota si es más reciente que la conocida.</summary>
        public bool ImportarReplica(ReplicaEstadoMundo replica)
        {
            if (string.IsNullOrWhiteSpace(replica.Origen) || string.IsNullOrWhiteSpace(replica.Json)) return false;
            bool aceptada = false;
            lock (_sync)
            {
                if (!_replicas.TryGetValue(replica.Origen, out var actual) ||
                    replica.Version > actual.Version ||
                    (replica.Version == actual.Version && replica.Huella != actual.Huella))
                {
                    _replicas[replica.Origen] = replica.Clonar();
                    aceptada = true;
                }
            }
            if (aceptada) ReplicaNueva?.Invoke(replica.Clonar());
            return aceptada;
        }

        public Task IniciarAsync()
        {
            _cts = new CancellationTokenSource();
            _listener = new HttpListener();
            _listener.Prefixes.Add($"http://localhost:{Puerto}/");
            _listener.Prefixes.Add($"http://127.0.0.1:{Puerto}/");

            try
            {
                _listener.Start();
            }
            catch (HttpListenerException ex)
            {
                System.Diagnostics.Debug.WriteLine($"[P2PNodo] No se pudo iniciar listener: {ex.Message}");
                return Task.CompletedTask;
            }

            Task.Run(() => BucleEscuchaAsync(_cts.Token), _cts.Token);
            return Task.CompletedTask;
        }

        private async Task BucleEscuchaAsync(CancellationToken ct)
        {
            while (!ct.IsCancellationRequested && (_listener?.IsListening ?? false))
            {
                try
                {
                    var ctx = await _listener!.GetContextAsync().ConfigureAwait(false);
                    _ = ProcesarPeticionAsync(ctx);
                }
                catch (ObjectDisposedException) { break; }
                catch (HttpListenerException) { break; }
                catch (Exception ex)
                {
                    VisorLog.Error("P2PNodo: error en bucle de escucha", ex);
                    break;
                }
            }
        }

        private async Task ProcesarPeticionAsync(HttpListenerContext ctx)
        {
            try
            {
                await AtenderPeticionAsync(ctx).ConfigureAwait(false);
            }
            catch (Exception ex)
            {
                // La petición se lanza sin esperar: sin esto la excepción queda sin
                // observar y la respuesta se queda colgada hasta que el cliente agota el tiempo.
                System.Diagnostics.Debug.WriteLine($"[P2PNodo] Petición fallida: {ex.GetType().Name}: {ex.Message}");
                try { ctx.Response.Abort(); } catch { }
            }
        }

        private async Task AtenderPeticionAsync(HttpListenerContext ctx)
        {
            string ruta = ctx.Request.Url?.AbsolutePath.ToLowerInvariant() ?? "/";
            ctx.Response.ContentType = "application/json; charset=utf-8";
            ctx.Response.Headers["Access-Control-Allow-Origin"] = "*";

            byte[] respuesta;

            if (ruta == "/ping")
            {
                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
                {
                    status = "pong",
                    usuarios_activos = UsuariosActivos
                }));
            }
            else if (ruta == "/info")
            {
                ctx.Response.StatusCode = 200;
                int totalPares;
                lock (_gatePares) totalPares = _pares.Count;
                var info = new
                {
                    nodo    = _nombreUsuario,
                    version = "0.1.0",
                    puerto  = Puerto,
                    pares   = totalPares
                };
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(info));
            }
            else if (ruta == "/peer" && ctx.Request.HttpMethod == "POST")
            {
                // Registrar par remoto
                using var reader = new System.IO.StreamReader(ctx.Request.InputStream, Encoding.UTF8);
                string body = await reader.ReadToEndAsync().ConfigureAwait(false);
                try
                {
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("url", out var urlProp))
                    {
                        string? urlPar = urlProp.GetString();
                        bool nuevo = false;
                        if (!string.IsNullOrWhiteSpace(urlPar))
                        {
                            lock (_gatePares)
                            {
                                if (!_pares.Contains(urlPar!))
                                {
                                    _pares.Add(urlPar!);
                                    nuevo = true;
                                }
                            }
                        }
                        // Fuera del lock: el suscriptor puede llamar de vuelta al nodo.
                        if (nuevo) NuevoPar?.Invoke(urlPar!);
                    }
                }
                catch (Exception ex)
                {
                    VisorLog.Error("P2PNodo: error procesando /peer", ex);
                }

                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
                {
                    status = "ok",
                    pares = ObtenerPares(),
                    usuarios_activos = UsuariosActivos
                }));
            }
            else if (ruta == "/presencia" && ctx.Request.HttpMethod == "POST")
            {
                string body = await LeerCuerpo(ctx).ConfigureAwait(false);
                RegistrarPar(LeerCadenaJson(body, "url"), LeerCadenaJson(body, "usuario"));
                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
                {
                    status = "ok",
                    usuarios_activos = UsuariosActivos,
                    estado_huella = HuellaEstado
                }));
            }
            else if (ruta == "/salida" && ctx.Request.HttpMethod == "POST")
            {
                string body = await LeerCuerpo(ctx).ConfigureAwait(false);
                RegistrarSalida(LeerCadenaJson(body, "url"));
                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes("{\"status\":\"ok\"}");
            }
            else if (ruta == "/estado" && ctx.Request.HttpMethod == "GET")
            {
                ctx.Response.StatusCode = 200;
                respuesta = JsonSerializer.SerializeToUtf8Bytes(new
                {
                    formato = 1,
                    estado_huella = HuellaEstado,
                    replicas = ObtenerReplicas()
                });
            }
            else if (ruta == "/estado" && ctx.Request.HttpMethod == "POST")
            {
                string body = await LeerCuerpo(ctx).ConfigureAwait(false);
                bool ok = false;
                try
                {
                    var replica = JsonSerializer.Deserialize<ReplicaEstadoMundo>(body);
                    ok = replica != null && ImportarReplica(replica);
                }
                catch { }
                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new { status = ok ? "updated" : "ok" }));
            }
            else
            {
                ctx.Response.StatusCode = 404;
                respuesta = Encoding.UTF8.GetBytes("{\"error\":\"not found\"}");
            }

            await ctx.Response.OutputStream.WriteAsync(respuesta).ConfigureAwait(false);
            ctx.Response.Close();
        }

        private static async Task<string> LeerCuerpo(HttpListenerContext ctx)
        {
            using var reader = new StreamReader(ctx.Request.InputStream, Encoding.UTF8);
            return await reader.ReadToEndAsync().ConfigureAwait(false);
        }

        private static string LeerCadenaJson(string body, string propiedad)
        {
            try
            {
                using var http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(8));
                var payload = new StringContent(
                    JsonSerializer.Serialize(new { url = miUrlPublica }),
                    Encoding.UTF8, "application/json");
                using var respuesta = await http.SendAsync(mensaje).ConfigureAwait(false);
                if (respuesta.IsSuccessStatusCode)
                {
                    string body = await respuesta.Content.ReadAsStringAsync().ConfigureAwait(false);
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("pares", out var pares) && pares.ValueKind == JsonValueKind.Array)
                    {
                        foreach (var item in pares.EnumerateArray())
                        {
                            string? url = item.GetString();
                            if (!string.IsNullOrWhiteSpace(url)) RegistrarPar(url);
                        }
                    }
                }
            }
            catch { /* el par puede no estar disponible aún */ }
        }

        /// <summary>Verifica si el par en <paramref name="urlPar"/> responde al ping.</summary>
        public static async Task<bool> PingParAsync(string urlPar, string invitacion = "")
        {
            try
            {
                using var http = HttpClientesVisor.Obtener(TimeSpan.FromSeconds(5));
                var resp = await http.GetAsync($"{urlPar.TrimEnd('/')}/ping").ConfigureAwait(false);
                return resp.IsSuccessStatusCode;
            }
            catch { return false; }
        }

        public void Detener()
        {
            _cts?.Cancel();
            try
            {
                _listener?.Stop();
            }
            catch (Exception ex)
            {
                VisorLog.Error("P2PNodo: error al detener listener", ex);
            }
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            Detener();
            _listener?.Close();
        }
    }
}
