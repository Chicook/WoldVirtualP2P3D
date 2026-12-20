using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Servidor HTTP embebido que actúa como plano de control P2P del visor.
    /// Además del descubrimiento de pares mantiene presencia (usuarios activos)
    /// y una caché de réplicas del estado del mundo, ordenada por propietario.
    /// </summary>
    /// <remarks>
    /// Spanish: Servidor HTTP embebido que actúa como plano de control P2P del visor.
    /// Escucha solo en loopback, exige credencial de sesión en todas las rutas
    /// (fail-closed, comparación en tiempo constante), acota los cuerpos de entrada
    /// y valida las URLs de par contra SSRF.
    /// 
    /// English: Embedded HTTP server acting as the viewer's P2P control plane.
    /// Listens on loopback only, requires a session credential on every route
    /// (fail-closed, constant-time comparison), bounds input bodies and validates
    /// peer URLs against SSRF.
    /// </remarks>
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

        /// <summary>Lista de URLs base de pares descubiertos remotamente.</summary>
        public List<string> Pares { get; } = new();

        /// <summary>Disparado cuando se registra un nuevo par.</summary>
        public event Action<string>? NuevoPar;

        /// <summary>Disparado cuando llega una réplica nueva o más reciente.</summary>
        public event Action<ReplicaEstadoMundo>? ReplicaNueva;

        /// <summary>Disparado cuando cambia el número estimado de usuarios activos.</summary>
        public event Action<int>? UsuariosActivosCambiado;

        public P2PNodo(int puerto, string nombreUsuario)
        {
            Puerto = puerto;
            _nombreUsuario = LimitesEntrada.Recortar(nombreUsuario, LimitesEntrada.MaxNombre);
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
            if (!UrlSegura.EsUrlParPermitida(url, out _))
            {
                AuditoriaBlindaje.Amenaza("P2PNodo", "url_par_rechazada", url);
                return false;
            }
            usuario = LimitesEntrada.Recortar(usuario, LimitesEntrada.MaxNombre);

            bool nuevo = false;
            int activos;
            lock (_sync)
            {
                if (!string.IsNullOrWhiteSpace(_urlPropia) &&
                    url.Equals(_urlPropia, StringComparison.OrdinalIgnoreCase))
                    return false;

                if (!Pares.Contains(url, StringComparer.OrdinalIgnoreCase))
                {
                    if (Pares.Count >= LimitesEntrada.MaxPares)
                    {
                        AuditoriaBlindaje.Amenaza("P2PNodo", "limite_pares", $"max={LimitesEntrada.MaxPares}");
                        return false;
                    }
                    Pares.Add(url);
                    nuevo = true;
                }

                if (!_presencia.ContainsKey(url) && _presencia.Count >= LimitesEntrada.MaxPresencias)
                {
                    DepurarPresenciaBloqueado();
                    if (_presencia.Count >= LimitesEntrada.MaxPresencias)
                        return false;
                }

                _presencia[url] = new PresenciaPar
                {
                    Url = url,
                    Usuario = usuario,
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
            if (string.IsNullOrWhiteSpace(url) || url.Length > LimitesEntrada.MaxUrl) return;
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
            if (!ReplicaValida(replica)) return false;
            lock (_sync)
            {
                if (!_replicas.ContainsKey(replica.Origen) && _replicas.Count >= LimitesEntrada.MaxReplicas)
                    return false;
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
            if (!ReplicaValida(replica)) return false;
            bool aceptada = false;
            lock (_sync)
            {
                if (!_replicas.ContainsKey(replica.Origen) && _replicas.Count >= LimitesEntrada.MaxReplicas)
                    return false;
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

        private static bool ReplicaValida(ReplicaEstadoMundo? replica)
        {
            if (replica == null) return false;
            if (string.IsNullOrWhiteSpace(replica.Origen) || string.IsNullOrWhiteSpace(replica.Json)) return false;
            if (replica.Origen.Length > 512 || (replica.Huella?.Length ?? 0) > 256) return false;
            if (replica.Json.Length > LimitesEntrada.MaxReplicaJson) return false;
            if (Encoding.UTF8.GetByteCount(replica.Json) > LimitesEntrada.MaxReplicaJson) return false;
            return true;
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
                catch { /* intencional: error de escucha transitorio; el bucle continua */ }
            }
        }

        private async Task ProcesarPeticionAsync(HttpListenerContext ctx)
        {
            var req = ctx.Request;
            var res = ctx.Response;
            try
            {
                CabecerasSeguras.AplicarApi(res);
                res.ContentType = "application/json; charset=utf-8";

                string ruta = req.Url?.AbsolutePath.ToLowerInvariant() ?? "/";
                if (!UrlSegura.EsRutaWebPermitida(ruta) || ruta.Length > 64)
                {
                    await ResponderAsync(res, 400, new { error = "bad_request" }).ConfigureAwait(false);
                    return;
                }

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
                var info = new
                if (!CabecerasSeguras.TokenValido(req, TokenSesion, "invitacion"))
                {
                    AuditoriaBlindaje.Amenaza("P2PNodo", "token_invalido", $"{req.RemoteEndPoint} {ruta}");
                    await ResponderAsync(res, 403, new { error = "forbidden" }).ConfigureAwait(false);
                    return;
                }

                if (ruta == "/ping")
                {
                    nodo = _nombreUsuario,
                    version = "0.2.0",
                    puerto = Puerto,
                    pares = Pares.Count,
                    usuarios_activos = UsuariosActivos,
                    estado_huella = HuellaEstado,
                    replicas = _replicas.Count
                };
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(info));
            }
            else if (ruta == "/peer" && ctx.Request.HttpMethod == "POST")
            {
                string body = await LeerCuerpo(ctx).ConfigureAwait(false);
                string url = LeerCadenaJson(body, "url");
                string usuario = LeerCadenaJson(body, "usuario");
                RegistrarPar(url, usuario);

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
            }
            else if (ruta == "/peer" && ctx.Request.HttpMethod == "POST")
            {
                string body = await LeerCuerpo(ctx).ConfigureAwait(false);
                string url = LeerCadenaJson(body, "url");
                string usuario = LeerCadenaJson(body, "usuario");
                RegistrarPar(url, usuario);

                ctx.Response.StatusCode = 200;
                respuesta = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
                {
                    status = "ok",
                    pares = ObtenerPares(),
                    usuarios_activos = UsuariosActivos
                }));
            }
            finally
            {
                try { res.Close(); }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }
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
                using var doc = JsonDocument.Parse(body);
                return doc.RootElement.TryGetProperty(propiedad, out var prop) ? prop.GetString() ?? "" : "";
            }
            catch { return ""; }
        }

        private void DepurarPresenciaBloqueado()
        {
            var limite = DateTime.UtcNow - ExpiracionPresencia;
            foreach (var clave in _presencia.Where(p => p.Value.UltimoLatidoUtc < limite).Select(p => p.Key).ToList())
                _presencia.Remove(clave);
        }

        /// <summary>Intenta contactar al par en <paramref name="urlPar"/> para anunciarse.</summary>
        public async Task AnunciarseAlParAsync(string urlPar, string miUrlPublica, string invitacion = "")
        {
            try
            {
                using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(8) };
                using var mensaje = new HttpRequestMessage(HttpMethod.Post, $"{NormalizarUrl(urlPar)}/peer");
                if (!string.IsNullOrWhiteSpace(invitacion))
                    mensaje.Headers.TryAddWithoutValidation("X-WVP-Invitacion", invitacion);
                mensaje.Content = new StringContent(
                    JsonSerializer.Serialize(new { url = NormalizarUrl(miUrlPublica), usuario = _nombreUsuario }),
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
                using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(5) };
                using var mensaje = new HttpRequestMessage(HttpMethod.Get, $"{NormalizarUrl(urlPar)}/ping");
                if (!string.IsNullOrWhiteSpace(invitacion))
                    mensaje.Headers.TryAddWithoutValidation("X-WVP-Invitacion", invitacion);
                var resp = await http.SendAsync(mensaje).ConfigureAwait(false);
                if (!resp.IsSuccessStatusCode) return false;
                string body = await resp.Content.ReadAsStringAsync().ConfigureAwait(false);
                return body.Contains("\"pong\"", StringComparison.OrdinalIgnoreCase);
            }
            catch { return false; }
        }

        public void Detener()
        {
            _cts?.Cancel();
            try { _listener?.Stop(); } catch { /* intencional: parada del listener best-effort */ }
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
