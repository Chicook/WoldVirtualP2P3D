using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Coordina el nodo de control local, su túnel efímero y la sincronización
    /// entre pares. El plano de datos del metaverso sigue usando el WebSocket de
    /// Godot; este servicio mantiene presencia, descubrimiento y réplicas de estado.
    /// </summary>
    public class RedP2PServicio : IDisposable
    {
        private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(8) };

        private bool _disposed;
        private CancellationTokenSource? _ctsSync;
        private Task? _bucleSync;
        private readonly string _nombreUsuario;
        private readonly bool _iniciarTunelPropio;
        private string _urlControlPropia = "";
        private int _senalEmitida;

        public P2PNodo Nodo { get; }
        public P2PTunnelManager Tunel { get; }

        /// <summary>Cadena de señales firmadas del nodo (un nodo = una señal enlazada).</summary>
        public CadenaSenales Cadena => Nodo.Cadena;

        public string? UrlPublicaPropia => Tunel.UrlPublica;
        public string? UltimoFalloTunel => Tunel.UltimoFallo;
        public bool TunnelActivo => UrlPublicaPropia != null;
        public int UsuariosActivos => Nodo.UsuariosActivos;
        public string HuellaEstado => Nodo.HuellaEstado;

        /// <summary>Invitación de sesión exigida por el proxy /p2p del portal remoto.</summary>
        public string TokenInvitacion { get; set; } = "";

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

        /// <summary>Disparado cuando se registra una señal nueva en la cadena (local o remota).</summary>
        public event Action<SenalP2P>? SenalCadenaNueva;

        public RedP2PServicio(string nombreUsuario, int puertoLocal = 7890, bool iniciarTunelPropio = true)
        {
            _nombreUsuario = nombreUsuario;
            _iniciarTunelPropio = iniciarTunelPropio;
            Nodo = new P2PNodo(puertoLocal, nombreUsuario);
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
            Nodo.Cadena.SenalNueva += s => SenalCadenaNueva?.Invoke(s);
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
        /// Arranca únicamente el nodo HTTP local y la sincronización, sin abrir un
        /// segundo túnel propio (el enlace público único lo publica el portal WebNodo).
        /// </summary>
        public static RedP2PServicio CrearSinTunelPropio(string nombreUsuario, int puertoLocal)
            => new(nombreUsuario, puertoLocal, iniciarTunelPropio: false);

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

        /// <summary>
        /// Conecta con un par inicial leyendo su señal pública (<c>GET /api/senal</c>),
        /// ingiriendo sus <c>peers[]</c> y re-emitiendo la señal propia si ya existe túnel.
        /// </summary>
        public Task<SenalInvitacion?> ConectarYEncadenarAsync(string urlPar, CancellationToken ct = default)
        {
            if (Cadena == null || string.IsNullOrWhiteSpace(urlPar))
                return Task.FromResult<SenalInvitacion?>(null);
            return Cadena.ConectarYEncadenarAsync(urlPar, ct);
        }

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
                // La invitación privada nunca viaja en la señal pública: el par la
                // recibe por el enlace que el usuario comparte, no por la malla.
                Invitacion = null,
                Peers = new List<string>(Registro.UrlsVivas(DateTimeOffset.UtcNow))
            };
            return senal;
        }

        /// <summary>Arranca únicamente el nodo HTTP local (cuando el túnel único lo gestiona WebNodo).</summary>
        public Task IniciarSoloNodoAsync() => IniciarAsync(abrirTunel: false);

        /// <summary>Reinicia solo el túnel público y deja el nodo local atendiendo.</summary>
        public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();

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

            // Importa primero la cadena del par; así la señal propia enlaza con su cabeza
            // y no arranca una rama suelta (encadenamiento usuario 1 → usuario 2 → …).
            await SincronizarParAsync(baseControl, CancellationToken.None).ConfigureAwait(false);
            EmitirSenalLocal();
            return true;
        }

        /// <summary>
        /// Emite la señal local de este nodo (una sola vez), encadenada a la cabeza
        /// conocida de la cadena. Requiere tener ya una URL de control pública.
        /// </summary>
        public SenalP2P? EmitirSenalLocal()
        {
            if (string.IsNullOrWhiteSpace(_urlControlPropia)) return null;
            if (Interlocked.Exchange(ref _senalEmitida, 1) == 1) return null;
            SenalP2P senal = Cadena.EmitirLocal(_urlControlPropia);
            VisorLog.Info($"CadenaSenales: señal local #{senal.Secuencia} emitida ({senal.Id[..Math.Min(12, senal.Id.Length)]}…)");
            return senal;
        }

        public static string NormalizarUrlBase(string url)
        {
            string valor = (url ?? "").Trim();
            if (Uri.TryCreate(valor, UriKind.Absolute, out var uri))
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
            if (string.IsNullOrWhiteSpace(par)) return;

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
                        string body = await resp.Content.ReadAsStringAsync(ct).ConfigureAwait(false);
                        using var doc = JsonDocument.Parse(body);
                        if (doc.RootElement.TryGetProperty("estado_huella", out var h))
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
                    string body = await resp.Content.ReadAsStringAsync(ct).ConfigureAwait(false);
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("replicas", out var arr) && arr.ValueKind == JsonValueKind.Array)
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

            await SincronizarSenalesAsync(par, ct).ConfigureAwait(false);
        }

        /// <summary>
        /// Gossip de la cadena de señales: importa las señales del par y le envía las
        /// locales que aún no conoce, de modo que la cadena converge en todos los nodos.
        /// </summary>
        private async Task SincronizarSenalesAsync(string par, CancellationToken ct)
        {
            var conocidasPorPar = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            try
            {
                using var mensaje = CrearMensaje(HttpMethod.Get, $"{par}/senal");
                using var resp = await Http.SendAsync(mensaje, ct).ConfigureAwait(false);
                if (resp.IsSuccessStatusCode)
                {
                    string body = await LimitesEntrada.LeerRespuestaAsync(
                        resp.Content, LimitesEntrada.MaxRespuestaProxy, ct).ConfigureAwait(false);
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("senales", out var arr) && arr.ValueKind == JsonValueKind.Array)
                    {
                        foreach (var item in arr.EnumerateArray())
                        {
                            var senal = item.Deserialize<SenalP2P>();
                            if (senal == null || string.IsNullOrWhiteSpace(senal.Id)) continue;
                            Nodo.Cadena.Importar(senal);
                            conocidasPorPar.Add(senal.Id);
                        }
                    }
                }
            }
            catch (OperationCanceledException) { throw; }
            catch { }

            foreach (var senal in Nodo.Cadena.ObtenerSenales())
            {
                if (conocidasPorPar.Contains(senal.Id)) continue;
                try
                {
                    var payload = new StringContent(JsonSerializer.Serialize(senal), Encoding.UTF8, "application/json");
                    using var mensaje = CrearMensaje(HttpMethod.Post, $"{par}/senal");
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
            try { _ctsSync?.Cancel(); } catch { }
            try { Cadena?.Detener(); } catch { }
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
            try { Cadena?.Dispose(); } catch { }
            Tunel.Dispose();
            Nodo.Dispose();
            try { _ctsSync?.Dispose(); } catch { }
        }
    }
}
