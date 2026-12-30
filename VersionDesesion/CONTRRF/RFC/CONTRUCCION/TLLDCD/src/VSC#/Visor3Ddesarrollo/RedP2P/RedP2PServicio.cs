using System;
using System.Collections.Generic;
using System.Threading.Tasks;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Coordina el nodo de control local, su túnel efímero y la sincronización
    /// entre pares. El plano de datos del metaverso sigue usando el WebSocket de
    /// Godot; este servicio mantiene presencia, descubrimiento y réplicas de estado.
    ///
    /// Postura de seguridad:
    ///   · Toda llamada saliente lleva la credencial de sesión en la cabecera
    ///     <c>X-WVP-Invitacion</c>; el cliente HTTP no sigue redirecciones, de modo
    ///     que un salto no puede desviar la credencial a un destino no previsto.
    ///   · Los destinos de par se validan contra SSRF antes de cualquier petición.
    ///   · Las respuestas se leen con cota estricta y se parsean con límite de
    ///     profundidad, de modo que un par hostil no puede agotar memoria ni
    ///     provocar un desbordamiento de pila al parsear JSON.
    /// </summary>
    /// <remarks>
    /// Spanish: Coordina el nodo de control local, su túnel efímero y la
    /// sincronización entre pares. Toda llamada saliente lleva la credencial de
    /// sesión, los destinos se validan contra SSRF y las respuestas se acotan.
    /// 
    /// English: Coordinates the local control node, its ephemeral tunnel and the
    /// synchronization between peers. Every outgoing call carries the session
    /// credential, destinations are validated against SSRF and responses are bounded.
    /// </remarks>
    public class RedP2PServicio : IDisposable
    {
        private static readonly HttpClient Http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(8));

        private bool _disposed;
        private CancellationTokenSource? _ctsSync;
        private Task? _bucleSync;
        private readonly string _nombreUsuario;
        private readonly bool _iniciarTunelPropio;
        private string _urlControlPropia = "";
        private string _tokenInvitacion = "";

        public P2PNodo Nodo { get; }
        public P2PTunnelManager Tunel { get; }

        public string? UrlPublicaPropia => Tunel.UrlPublica;
        public string? UltimoFalloTunel => Tunel.UltimoFallo;
        public bool TunnelActivo => UrlPublicaPropia != null;
        public int UsuariosActivos => Nodo.UsuariosActivos;
        public string HuellaEstado => Nodo.HuellaEstado;

        /// <summary>
        /// Invitación de sesión exigida por el proxy /p2p del portal remoto.
        /// Solo admite el formato canónico: una invitación vacía o mal formada se
        /// rechaza y se conserva la anterior (fail-closed), de modo que el nodo
        /// nunca queda esperando una credencial que ningún par pueda presentar.
        /// </summary>
        /// <remarks>
        /// Spanish: Invitación de sesión exigida por el proxy /p2p del portal remoto.
        /// Solo admite el formato canónico (32 hexadecimales) y es fail-closed.
        /// 
        /// English: Session invitation required by the remote portal /p2p proxy.
        /// Only accepts the canonical format (32 hex chars) and is fail-closed.
        /// </remarks>
        public string TokenInvitacion
        {
            get => _tokenInvitacion;
            set
            {
                string? normalizado = SesionSegura.NormalizarTokenSesion(value);
                if (normalizado == null)
                {
                    if (!string.IsNullOrWhiteSpace(value))
                        SesionSegura.AuditarCredencialInvalida(
                            "RedP2P", "token_invitacion_mal_formado", $"longitud={value.Length}");
                    return;
                }
                _tokenInvitacion = normalizado;
                Nodo.TokenSesion = normalizado;
            }
        }

        /// <summary>Disparado cuando el túnel ya tiene URL pública lista.</summary>
        public event Action<string>? UrlTunnelLista;

        /// <summary>Disparado cuando se descubre / conecta un nuevo par.</summary>
        public event Action<string>? NuevoPar;

        /// <summary>Disparado cuando el túnel se ha caído y va a reconectarse.</summary>
        public event Action<string>? TunelCaido;

        /// <summary>Disparado cuando un proveedor de túnel falla.</summary>
        public event Action<string>? FalloTunel;

        /// <summary>Disparado antes de cada reintento de reconexión.</summary>
        public event Action<int, int>? TunelReintentando;

        /// <summary>Motor de la cadena automática por señal de invitación (plan F0.4).</summary>
        public MotorCadenaInvitacion? Cadena { get; private set; }

        /// <summary>Registro de nodos vivos que conoce este visor.</summary>
        public RegistroNodos Registro { get; } = new();

        /// <summary>Identificador de este nodo dentro de la cadena.</summary>
        public string NodoId { get; } = IdNodo.Crear();

        public RedP2PServicio(string nombreUsuario, int puertoLocal = ConfigRed.PuertoApiP2P)
        {
            _nombreUsuario = LimitesEntrada.Recortar(nombreUsuario, LimitesEntrada.MaxNombre);
            _iniciarTunelPropio = iniciarTunelPropio;
            Nodo = new P2PNodo(puertoLocal, nombreUsuario);
            TokenInvitacion = Nodo.TokenSesion;
            Tunel = new P2PTunnelManager(puertoLocal);

            Tunel.UrlObtenida += url =>
            {
                if (string.IsNullOrWhiteSpace(_urlControlPropia))
                    EstablecerUrlControlPropia(url);
                UrlTunnelLista?.Invoke(url);
            };

            Tunel.TunnelMuerto += host => TunelCaido?.Invoke(host);
            Tunel.Reintentando += (intento, espera) => TunelReintentando?.Invoke(intento, espera);
            Tunel.FalloConexion += detalle => FalloTunel?.Invoke(detalle);
            Nodo.NuevoPar += url => NuevoPar?.Invoke(url);
            Nodo.UsuariosActivosCambiado += n => UsuariosActivosCambiado?.Invoke(n);
            Nodo.ReplicaNueva += r => ReplicaMundoNueva?.Invoke(r);
        }

        /// <summary>
        /// Arranca el nodo HTTP local y, opcionalmente, su túnel público.
        /// La URL pública llega más tarde vía <see cref="UrlTunnelLista"/>.
        /// </summary>
        public async Task IniciarAsync(bool abrirTunel = true)
        {
            await Nodo.IniciarAsync().ConfigureAwait(false);
            if (abrirTunel)
                await Tunel.IniciarAsync().ConfigureAwait(false);
        }

        /// <summary>Arranca únicamente el nodo HTTP local (cuando el túnel único lo gestiona WebNodo).</summary>
        public Task IniciarSoloNodoAsync() => IniciarAsync(abrirTunel: false);

        /// <summary>Reinicia solo el túnel público y deja el nodo local atendiendo.</summary>
        public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();

        public void PublicarReplicaLocal(ReplicaEstadoMundo replica) => Nodo.PublicarReplica(replica);

        /// <summary>Fuerza una pasada de sincronización inmediata con los pares conocidos.</summary>
        public async Task SincronizarAhoraAsync()
        {
            foreach (string par in Nodo.ObtenerPares())
                await SincronizarParAsync(par, CancellationToken.None).ConfigureAwait(false);
        }

        private async Task BucleSincronizacionAsync(CancellationToken ct)
        {
            while (!ct.IsCancellationRequested)
            {
                try
                {
                    await Task.Delay(TimeSpan.FromSeconds(8), ct).ConfigureAwait(false);
                    foreach (string par in Nodo.ObtenerPares())
                        await SincronizarParAsync(par, ct).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
                catch { }
            }
        }

        private HttpRequestMessage CrearMensaje(HttpMethod metodo, string url)
        {
            var mensaje = new HttpRequestMessage(metodo, url);
            if (!string.IsNullOrWhiteSpace(TokenInvitacion))
                mensaje.Headers.TryAddWithoutValidation("X-WVP-Invitacion", TokenInvitacion);
            return mensaje;
        }

        private async Task SincronizarParAsync(string par, CancellationToken ct)
        {
            par = P2PNodo.NormalizarUrl(par);
            if (string.IsNullOrWhiteSpace(par) || !UrlSegura.EsUrlParPermitida(par, out _)) return;

            string huellaRemota = "";
            if (!string.IsNullOrWhiteSpace(_urlControlPropia))
            {
                try
                {
                    var payload = new StringContent(JsonSerializer.Serialize(new
                    {
                        url = _urlControlPropia,
                        usuario = _nombreUsuario,
                        estado_huella = Nodo.HuellaEstado
                    }), Encoding.UTF8, "application/json");
                    using var mensaje = CrearMensaje(HttpMethod.Post, $"{par}/presencia");
                    mensaje.Content = payload;
                    using var resp = await Http.SendAsync(mensaje, ct).ConfigureAwait(false);
                    if (resp.IsSuccessStatusCode)
                    {
                        Nodo.RegistrarPar(par);
                        string body = await LimitesEntrada.LeerRespuestaAsync(
                            resp.Content, LimitesEntrada.MaxRespuestaProxy, ct).ConfigureAwait(false);
                        using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxRespuestaProxy);
                        if (LimitesEntrada.EsObjetoJson(doc.RootElement) &&
                            doc.RootElement.TryGetProperty("estado_huella", out var h) &&
                            h.ValueKind == JsonValueKind.String)
                            huellaRemota = h.GetString() ?? "";
                    }
                }
                catch (OperationCanceledException) { throw; }
                catch { }
            }

            // Si las huellas agregadas coinciden, ambas cachés ya convergieron y no
            // hace falta mover por el túnel ficheros potencialmente grandes.
            if (!string.IsNullOrWhiteSpace(huellaRemota) &&
                huellaRemota.Equals(Nodo.HuellaEstado, StringComparison.OrdinalIgnoreCase))
                return;

            try
            {
                using var mensaje = CrearMensaje(HttpMethod.Get, $"{par}/estado");
                using var resp = await Http.SendAsync(mensaje, ct).ConfigureAwait(false);
                if (resp.IsSuccessStatusCode)
                {
                    string body = await LimitesEntrada.LeerRespuestaAsync(
                        resp.Content, LimitesEntrada.MaxRespuestaProxy, ct).ConfigureAwait(false);
                    using var doc = LimitesEntrada.ParsearJson(body, LimitesEntrada.MaxRespuestaProxy);
                    if (LimitesEntrada.EsObjetoJson(doc.RootElement) &&
                        doc.RootElement.TryGetProperty("replicas", out var arr) && arr.ValueKind == JsonValueKind.Array)
                    {
                        foreach (var item in arr.EnumerateArray())
                        {
                            var replica = item.Deserialize<ReplicaEstadoMundo>();
                            if (replica != null) Nodo.ImportarReplica(replica);
                        }
                    }
                }
            }
            catch (OperationCanceledException) { throw; }
            catch { }

            foreach (var local in Nodo.ObtenerReplicas())
            {
                try
                {
                    var payload = new StringContent(JsonSerializer.Serialize(local), Encoding.UTF8, "application/json");
                    using var mensaje = CrearMensaje(HttpMethod.Post, $"{par}/estado");
                    mensaje.Content = payload;
                    await Http.SendAsync(mensaje, ct).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { throw; }
                catch { }
            }
        }

        private async Task AnunciarSalidaAsync()
        {
            if (string.IsNullOrWhiteSpace(_urlControlPropia)) return;
            var tareas = Nodo.ObtenerPares().Select(async par =>
            {
                try
                {
                    if (!UrlSegura.EsUrlParPermitida(par, out _)) return;
                    var payload = new StringContent(JsonSerializer.Serialize(new { url = _urlControlPropia }), Encoding.UTF8, "application/json");
                    using var mensaje = CrearMensaje(HttpMethod.Post, $"{par}/salida");
                    mensaje.Content = payload;
                    await Http.SendAsync(mensaje).ConfigureAwait(false);
                }
                catch { }
            }).ToArray();
            await Task.WhenAll(tareas).ConfigureAwait(false);
        }

        /// <summary>
        /// Conecta con un par inicial leyendo su señal pública (<c>GET /api/senal</c>),
        /// ingiriendo sus <c>peers[]</c> y re-emitiendo la señal propia si ya existe túnel.
        /// </summary>
        public Task<SenalInvitacion?> ConectarYEncadenarAsync(string urlPar, System.Threading.CancellationToken ct = default)
        {
            if (Cadena == null || string.IsNullOrWhiteSpace(urlPar))
                return Task.FromResult<SenalInvitacion?>(null);
            return Cadena.ConectarYEncadenarAsync(urlPar, ct);
        }

        /// <summary>
        /// Arranca el motor de la cadena: publica la señal propia, la re-emite a los
        /// pares vivos y acepta las señales que lleguen a la API local (<c>POST /senal</c>).
        /// Idempotente.
        /// </summary>
        public Task<MotorCadenaInvitacion> IniciarCadenaAsync(
            string secreto,
            Func<string?> urlMundo,
            Func<string?> urlPortal,
            Func<string?>? anfitrionRaiz = null)
        {
            if (Cadena != null) return Task.FromResult(Cadena);

            Cadena = new MotorCadenaInvitacion(NodoId, secreto, Registro);
            Cadena.UsarSenalPropia(() => ConstruirSenal(secreto, urlMundo(), urlPortal(), anfitrionRaiz?.Invoke()));
            Nodo.SenalRecibida += cuerpo => Cadena?.Ingerir(cuerpo);
            // La API local evalúa la señal propia dinámicamente en cada GET /senal.
            Nodo.ProveedorSenalPropia = () => Cadena?.SenalPropia()?.ToJson();
            Nodo.SenalPropia = Cadena.SenalPropia()?.ToJson();
            _ = Cadena.IniciarAsync();
            return Task.FromResult(Cadena);
        }

        public Task<MotorCadenaInvitacion> IniciarCadenaAsync(
            string secreto,
            Func<string?> urlMundo,
            Func<string?> urlPortal,
            string? anfitrionRaiz)
            => IniciarCadenaAsync(secreto, urlMundo, urlPortal, () => anfitrionRaiz);

        /// <summary>Señal propia firmada, o null si aún no hay túnel público.</summary>
        public SenalInvitacion? ConstruirSenal(
            string secreto, string? urlMundo, string? urlPortal, string? anfitrionRaiz)
        {
            if (string.IsNullOrWhiteSpace(urlPortal) && string.IsNullOrWhiteSpace(urlMundo)) return null;

            var senal = new SenalInvitacion
            {
                NodoId = NodoId,
                MundoId = IdNodo.DesdeTexto(urlMundo ?? urlPortal),
                UrlMundo = urlMundo ?? string.Empty,
                UrlPortal = urlPortal ?? string.Empty,
                AnfitrionRaiz = string.IsNullOrWhiteSpace(anfitrionRaiz) ? (urlPortal ?? string.Empty) : anfitrionRaiz!,
                Invitacion = null,
                Peers = new List<string>(Registro.UrlsVivas(DateTimeOffset.UtcNow))
            };
            return senal;
        }

        public void Detener()
        {
            Cadena?.Detener();
            Tunel.Detener();
            Nodo.Detener();
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            Detener();
            Cadena?.Dispose();
            Tunel.Dispose();
            Nodo.Dispose();
            try { _ctsSync?.Dispose(); } catch { }
        }
    }
}
