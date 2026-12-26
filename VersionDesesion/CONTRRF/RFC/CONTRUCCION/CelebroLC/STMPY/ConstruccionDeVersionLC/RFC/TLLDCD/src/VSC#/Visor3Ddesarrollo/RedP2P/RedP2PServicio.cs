using System;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Coordina el nodo local y el túnel efímero.
    /// Se instancia una sola vez al entrar al mundo 3D y se destruye al cerrar sesión.
    /// </summary>
    public class RedP2PServicio : IDisposable
    {
        private bool _disposed;

        public P2PNodo     Nodo    { get; }
        public P2PTunnelManager Tunel { get; }

        public string? UrlPublicaPropia  => Tunel.UrlPublica;
        public string? UltimoFalloTunel => Tunel.UltimoFallo;
        public bool    TunnelActivo      => UrlPublicaPropia != null;

        /// <summary>Disparado cuando el túnel ya tiene URL pública lista.</summary>
        public event Action<string>? UrlTunnelLista;

        /// <summary>Disparado cuando se descubre / conecta un nuevo par.</summary>
        public event Action<string>? NuevoPar;

        /// <summary>Disparado cuando el túnel se ha caído y va a reconectarse (host afectado).</summary>
        public event Action<string>? TunelCaido;

        /// <summary>Disparado cuando un proveedor de túnel falla y se registra el motivo.</summary>
        public event Action<string>? FalloTunel;

        /// <summary>Disparado antes de cada reintento de reconexión (intento, segundos de espera).</summary>
        public event Action<int, int>? TunelReintentando;

        /// <summary>Motor de la cadena automática por señal de invitación (plan F0.4).</summary>
        public MotorCadenaInvitacion? Cadena { get; private set; }

        /// <summary>Registro de nodos vivos que conoce este visor.</summary>
        public RegistroNodos Registro { get; } = new();

        /// <summary>Identificador de este nodo dentro de la cadena.</summary>
        public string NodoId { get; } = IdNodo.Crear();

        public RedP2PServicio(string nombreUsuario, int puertoLocal = ConfigRed.PuertoApiP2P)
        {
            Nodo  = new P2PNodo(puertoLocal, nombreUsuario);
            Tunel = new P2PTunnelManager(puertoLocal);

            Tunel.UrlObtenida += url =>
            {
                UrlTunnelLista?.Invoke(url);
            };

            Tunel.TunnelMuerto += host => TunelCaido?.Invoke(host);
            Tunel.Reintentando += (intento, espera) => TunelReintentando?.Invoke(intento, espera);
            Tunel.FalloConexion += detalle => FalloTunel?.Invoke(detalle);

            Nodo.NuevoPar += url => NuevoPar?.Invoke(url);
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

        /// <summary>
        /// Si el usuario pegó la URL de un amigo, intenta hacer ping y luego anuncio.
        /// </summary>
        public async Task<bool> ConectarConParAsync(string urlPar)
        {
            if (string.IsNullOrWhiteSpace(urlPar)) return false;

            bool vivo = await P2PNodo.PingParAsync(urlPar).ConfigureAwait(false);
            if (vivo && UrlPublicaPropia != null)
                await Nodo.AnunciarseAlParAsync(urlPar, UrlPublicaPropia).ConfigureAwait(false);

            return vivo;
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
        }
    }
}
