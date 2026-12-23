using System;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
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

        /// <summary>Disparado cuando cambia el conteo estimado de usuarios activos.</summary>
        public event Action<int>? UsuariosActivosCambiado;

        /// <summary>Disparado cuando una réplica del mundo es nueva o más reciente.</summary>
        public event Action<ReplicaEstadoMundo>? ReplicaMundoNueva;

        public RedP2PServicio(string nombreUsuario, int puertoLocal = 7890, bool iniciarTunelPropio = true)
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
        /// Define la URL base por la que otros pares pueden llamar a este plano de
        /// control. Puede ser el túnel directo del puerto 7890 o el portal WebNodo
        /// con el prefijo /p2p (preferido porque es el enlace que ya se comparte).
        /// </summary>
        public void EstablecerUrlControlPropia(string url)
        {
            _urlControlPropia = NormalizarUrlBase(url);
            Nodo.EstablecerUrlPropia(_urlControlPropia);
        }

        /// <summary>Arranca el nodo HTTP local, el túnel y la sincronización periódica.</summary>
        public async Task IniciarAsync()
        {
            await Nodo.IniciarAsync().ConfigureAwait(false);
            // En visor3D.exe el enlace público ya lo da el túnel del portal WebNodo
            // (/p2p lo reenvía aquí); no hace falta un segundo cloudflared al 7890.
            if (_iniciarTunelPropio)
                await Tunel.IniciarAsync().ConfigureAwait(false);
            _ctsSync = new CancellationTokenSource();
            _bucleSync = Task.Run(() => BucleSincronizacionAsync(_ctsSync.Token));
        }

        /// <summary>
        /// Acepta tanto una URL directa del API P2P como la URL del portal WebNodo.
        /// En el portal el plano de control está detrás del prefijo /p2p.
        /// </summary>
        public async Task<bool> ConectarConParAsync(string urlPar)
        {
            string? baseControl = await ResolverBaseControlAsync(urlPar).ConfigureAwait(false);
            if (baseControl == null) return false;

            Nodo.RegistrarPar(baseControl);
            if (!string.IsNullOrWhiteSpace(_urlControlPropia))
                await Nodo.AnunciarseAlParAsync(baseControl, _urlControlPropia, TokenInvitacion).ConfigureAwait(false);
            _ = Task.Run(() => SincronizarParAsync(baseControl, CancellationToken.None));
            return true;
        }

        public static string NormalizarUrlBase(string url)
        {
            string valor = (url ?? "").Trim();
            if (!UrlSegura.EsUrlParPermitida(valor, out Uri? uri) || uri == null)
                return "";
            valor = uri.GetLeftPart(UriPartial.Path);
            return valor.TrimEnd('/');
        }

        private async Task<string?> ResolverBaseControlAsync(string urlPar)
        {
            string baseUrl = NormalizarUrlBase(urlPar);
            if (string.IsNullOrWhiteSpace(baseUrl)) return null;

            var candidatos = baseUrl.EndsWith("/p2p", StringComparison.OrdinalIgnoreCase)
                ? new[] { baseUrl }
                : new[] { baseUrl, baseUrl + "/p2p" };

            foreach (string candidato in candidatos)
            {
                if (await P2PNodo.PingParAsync(candidato, TokenInvitacion).ConfigureAwait(false))
                    return candidato;
            }
            return null;
        }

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

        public void Detener()
        {
            try { _ctsSync?.Cancel(); } catch { }
            try
            {
                var salida = AnunciarSalidaAsync();
                Task.WhenAny(salida, Task.Delay(450)).GetAwaiter().GetResult();
            }
            catch { }
            Tunel.Detener();
            Nodo.Detener();
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            Detener();
            Tunel.Dispose();
            Nodo.Dispose();
            try { _ctsSync?.Dispose(); } catch { }
        }
    }
}
