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
    ///
    /// Postura de seguridad:
    ///   · Escucha EXCLUSIVAMENTE en loopback (localhost + 127.0.0.1): el acceso
    ///     externo lo hace el proxy /p2p del portal WebNodo, que exige la
    ///     invitación de sesión antes de reenviar nada.
    ///   · Todas las rutas exigen la credencial de sesión (<see cref="TokenSesion"/>),
    ///     comparada en tiempo constante y fail-closed. No hay ruta anónimo.
    ///   · Los cuerpos se leen con cota estricta (<see cref="LimitesEntrada"/>)
    ///     y las URLs de par se validan contra SSRF (<see cref="UrlSegura"/>).
    ///   · La lista de pares, la presencia y la caché de réplicas tienen topes
    ///     máximos, de modo que un par hostil no puede agotar la memoria.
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
        private string _tokenSesion = CriptoSegura.NuevoTokenHex();

        public int Puerto { get; }

        /// <summary>Lista de URLs base de pares descubiertos remotamente.</summary>
        public List<string> Pares { get; } = new();

        /// <summary>
        /// Credencial de sesión exigida por la API local. Nunca queda vacía y solo
        /// admite el formato canónico (32 hexadecimales): una credencial débil o
        /// mal formada se rechaza y se conserva la anterior, que ya era válida.
        /// </summary>
        /// <remarks>
        /// Spanish: Credencial de sesión exigida por la API local. Nunca queda vacía y
        /// solo admite el formato canónico (32 hexadecimales).
        /// 
        /// English: Session credential required by the local API. Never empty and only
        /// accepts the canonical format (32 hexadecimal characters).
        /// </remarks>
        public string TokenSesion
        {
            get { lock (_sync) return _tokenSesion; }
            set
            {
                string? normalizado = SesionSegura.NormalizarTokenSesion(value);
                if (normalizado == null)
                {
                    // Fail-closed: se conserva la credencial válida previa.
                    SesionSegura.AuditarCredencialInvalida(
                        "P2PNodo", "token_sesion_mal_formado", $"longitud={value?.Length ?? 0}");
                    return;
                }
                lock (_sync) _tokenSesion = normalizado;
            }
        }

        /// <summary>Disparado cuando se registra un nuevo par.</summary>
        public event Action<string>? NuevoPar;

        /// <summary>Disparado cuando llega una réplica nueva o más reciente.</summary>
        public event Action<ReplicaEstadoMundo>? ReplicaNueva;

        /// <summary>Disparado cuando cambia el número estimado de usuarios activos.</summary>
        public event Action<int>? UsuariosActivosCambiado;

        /// <summary>
        /// Señal de invitación propia, en JSON. La sirve <c>GET /senal</c> para
        /// que otro nodo de la red local la ingiera sin pasar por el portal.
        /// </summary>
        public string? SenalPropia { get; set; }

        /// <summary>
        /// Proveedor dinámico de señal propia; si se define, se evalúa en cada <c>GET /senal</c>.
        /// </summary>
        public Func<string?>? ProveedorSenalPropia { get; set; }

        /// <summary>Disparado al recibir la señal de otro nodo en <c>POST /senal</c>.</summary>
        public event Action<string?>? SenalRecibida;

        public P2PNodo(int puerto, string nombreUsuario)
        {
            Puerto = puerto;
            _nombreUsuario = LimitesEntrada.Recortar(nombreUsuario, LimitesEntrada.MaxNombre);
            Cadena = new CadenaSenales(_nombreUsuario);
        }

        /// <summary>
        /// Cadena de señales firmadas de este nodo: cada nodo que abre túnel emite una
        /// señal que enlaza con la anterior, formando la cadena P2P sin servidor central.
        /// </summary>
        public CadenaSenales Cadena { get; }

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

                if (!CabecerasSeguras.TokenValido(req, TokenSesion, "invitacion"))
                {
                    AuditoriaBlindaje.Amenaza("P2PNodo", "token_invalido", $"{req.RemoteEndPoint} {ruta}");
                    await ResponderAsync(res, 403, new { error = "forbidden" }).ConfigureAwait(false);
                    return;
                }

                if (ruta == "/ping")
                {
                    await ResponderAsync(res, 200, new
                    {
                        status = "pong",
                        usuarios_activos = UsuariosActivos
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/info")
                {
                    await ResponderAsync(res, 200, new
                    {
                        nodo = _nombreUsuario,
                        version = "0.2.0",
                        puerto = Puerto,
                        pares = Pares.Count,
                        usuarios_activos = UsuariosActivos,
                        estado_huella = HuellaEstado,
                        replicas = _replicas.Count,
                        cadena = Cadena.Longitud
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/peer" && req.HttpMethod == "POST")
                {
                    try
                    {
                        string body = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoPresencia, CancellationToken.None).ConfigureAwait(false);
                        using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxCuerpoPresencia);
                        if (LimitesEntrada.EsObjetoJson(doc.RootElement) &&
                            doc.RootElement.TryGetProperty("url", out var urlProp) &&
                            urlProp.ValueKind == JsonValueKind.String)
                        {
                            RegistrarPar(urlProp.GetString() ?? "", "");
                        }
                    }
                    catch (EntradaInvalidaException ex)
                    {
                        AuditoriaBlindaje.Amenaza("P2PNodo", "cuerpo_invalido", $"/peer {ex.Message}");
                        await ResponderAsync(res, 413, new { error = "payload_invalid" }).ConfigureAwait(false);
                        return;
                    }
                    catch (Exception ex)
                    {
                        VisorLog.Error("P2PNodo: error procesando /peer", ex);
                    }

                    await ResponderAsync(res, 200, new
                    {
                        status = "ok",
                        pares = ObtenerPares(),
                        usuarios_activos = UsuariosActivos
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/presencia" && req.HttpMethod == "POST")
                {
                    string body;
                    try
                    {
                        body = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoPresencia, CancellationToken.None).ConfigureAwait(false);
                    }
                    catch (EntradaInvalidaException)
                    {
                        await ResponderAsync(res, 413, new { error = "payload_too_large" }).ConfigureAwait(false);
                        return;
                    }
                    RegistrarPar(LeerCadenaJson(body, "url"), LeerCadenaJson(body, "usuario"));
                    await ResponderAsync(res, 200, new
                    {
                        status = "ok",
                        usuarios_activos = UsuariosActivos,
                        estado_huella = HuellaEstado
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/salida" && req.HttpMethod == "POST")
                {
                    string body;
                    try
                    {
                        body = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoPresencia, CancellationToken.None).ConfigureAwait(false);
                    }
                    catch (EntradaInvalidaException)
                    {
                        await ResponderAsync(res, 413, new { error = "payload_too_large" }).ConfigureAwait(false);
                        return;
                    }
                    RegistrarSalida(LeerCadenaJson(body, "url"));
                    await ResponderAsync(res, 200, new { status = "ok" }).ConfigureAwait(false);
                }
                else if (ruta == "/estado" && req.HttpMethod == "GET")
                {
                    await ResponderAsync(res, 200, new
                    {
                        formato = 1,
                        estado_huella = HuellaEstado,
                        replicas = ObtenerReplicas()
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/estado" && req.HttpMethod == "POST")
                {
                    bool ok = false;
                    try
                    {
                        string body = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoApi, CancellationToken.None).ConfigureAwait(false);
                        using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxCuerpoApi);
                        if (LimitesEntrada.EsObjetoJson(doc.RootElement))
                        {
                            var replica = doc.RootElement.Deserialize<ReplicaEstadoMundo>();
                            ok = replica != null && ImportarReplica(replica);
                        }
                    }
                    catch (EntradaInvalidaException)
                    {
                        await ResponderAsync(res, 413, new { error = "payload_invalid" }).ConfigureAwait(false);
                        return;
                    }
                    catch { }
                    await ResponderAsync(res, 200, new { status = ok ? "updated" : "ok" }).ConfigureAwait(false);
                }
                else if (ruta == "/senal" && req.HttpMethod == "GET")
                {
                    await ResponderAsync(res, 200, new
                    {
                        formato = CadenaSenales.FormatoActual,
                        longitud = Cadena.Longitud,
                        senales = Cadena.ObtenerSenales()
                    }).ConfigureAwait(false);
                }
                else if (ruta == "/senal" && req.HttpMethod == "POST")
                {
                    bool ok = false;
                    try
                    {
                        string body = await LimitesEntrada.LeerTextoAsync(
                            req.InputStream, LimitesEntrada.MaxCuerpoApi, CancellationToken.None).ConfigureAwait(false);
                        using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxCuerpoApi);
                        if (LimitesEntrada.EsObjetoJson(doc.RootElement))
                        {
                            var senal = doc.RootElement.Deserialize<SenalP2P>();
                            ok = senal != null && Cadena.Importar(senal);
                        }
                    }
                    catch (EntradaInvalidaException)
                    {
                        await ResponderAsync(res, 413, new { error = "payload_invalid" }).ConfigureAwait(false);
                        return;
                    }
                    catch (Exception ex)
                    {
                        VisorLog.Error("P2PNodo: error procesando /senal", ex);
                    }
                    await ResponderAsync(res, 200, new { status = ok ? "updated" : "ok" }).ConfigureAwait(false);
                }
                else
                {
                    await ResponderAsync(res, 404, new { error = "not_found" }).ConfigureAwait(false);
                }
            }
            catch (Exception ex)
            {
                VisorLog.Error("P2PNodo: error procesando petición", ex);
                try { res.StatusCode = 500; }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }
            finally
            {
                try { res.Close(); }
                catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
            }
        }

        private static async Task ResponderAsync(HttpListenerResponse res, int codigo, object payload)
        {
            byte[] bytes = JsonSerializer.SerializeToUtf8Bytes(payload);
            res.StatusCode = codigo;
            res.ContentType = "application/json; charset=utf-8";
            res.ContentLength64 = bytes.Length;
            await res.OutputStream.WriteAsync(bytes, 0, bytes.Length).ConfigureAwait(false);
        }

        /// <summary>Responde un cuerpo JSON ya serializado (p. ej. la señal propia firmada).</summary>
        private static async Task ResponderTextoAsync(HttpListenerResponse res, int codigo, string json)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(json);
            res.StatusCode = codigo;
            res.ContentType = "application/json; charset=utf-8";
            res.ContentLength64 = bytes.Length;
            await res.OutputStream.WriteAsync(bytes, 0, bytes.Length).ConfigureAwait(false);
        }

        private static string LeerCadenaJson(string body, string propiedad)
        {
            try
            {
                using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxCuerpoPresencia);
                if (!LimitesEntrada.EsObjetoJson(doc.RootElement)) return "";
                return doc.RootElement.TryGetProperty(propiedad, out var prop) && prop.ValueKind == JsonValueKind.String
                    ? prop.GetString() ?? ""
                    : "";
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
                urlPar = NormalizarUrl(urlPar);
                if (!UrlSegura.EsUrlParPermitida(urlPar, out _)) return;
                if (!UrlSegura.EsUrlParPermitida(NormalizarUrl(miUrlPublica), out _)) return;
                using var http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(8));
                using var mensaje = new HttpRequestMessage(HttpMethod.Post, $"{urlPar}/peer");
                string credencial = !string.IsNullOrWhiteSpace(invitacion) ? invitacion : TokenSesion;
                if (!string.IsNullOrWhiteSpace(credencial))
                    mensaje.Headers.TryAddWithoutValidation(UrlSegura.CabeceraInvitacion, credencial);
                mensaje.Content = new StringContent(
                    JsonSerializer.Serialize(new
                    {
                        url = NormalizarUrl(miUrlPublica),
                        usuario = _nombreUsuario
                    }),
                    Encoding.UTF8, "application/json");
                using var resp = await http.SendAsync(mensaje).ConfigureAwait(false);
            }
            catch { /* el par puede no estar disponible aún */ }
        }

        /// <summary>Verifica si el par en <paramref name="urlPar"/> responde al ping.</summary>
        public static async Task<bool> PingParAsync(string urlPar, string invitacion = "")
        {
            try
            {
                urlPar = NormalizarUrl(urlPar);
                if (!UrlSegura.EsUrlParPermitida(urlPar, out _)) return false;
                using var http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(5));
                using var mensaje = new HttpRequestMessage(HttpMethod.Get, $"{urlPar}/ping");
                if (!string.IsNullOrWhiteSpace(invitacion))
                    mensaje.Headers.TryAddWithoutValidation(UrlSegura.CabeceraInvitacion, invitacion);
                using var resp = await http.SendAsync(mensaje).ConfigureAwait(false);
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
            Cadena.Dispose();
        }
    }
}
