#nullable enable

using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Motor de la cadena de conexión automática por señal de invitación
    /// (plan DevDAO, fases F0.4 y F0.6).
    ///
    /// Cada nodo emite su propia señal, la sirve en su portal (<c>/api/senal</c>)
    /// y la re-emite a los pares vivos. Al ingerir la señal de un par incorpora
    /// sus <c>peers[]</c> al registro, de modo que el siguiente usuario solo
    /// necesita un enlace: a partir de ahí el descubrimiento es automático.
    ///
    /// Sin servidor central: el latido renueva el TTL, poda los nodos muertos y
    /// reintenta los pares nuevos con espera creciente.
    /// </summary>
    public sealed class MotorCadenaInvitacion : IDisposable
    {
        private const int MaxPeersEnSenal = 20;

        private readonly string _secreto;
        private readonly HttpClient _http;
        private readonly TimeSpan _latido;
        private readonly RegistroNodos _registro;
        private readonly System.Security.Cryptography.ECDsa _claveNodo =
            System.Security.Cryptography.ECDsa.Create(System.Security.Cryptography.ECCurve.NamedCurves.nistP256);
        private readonly object _sync = new();

        private CancellationTokenSource? _cts;
        private Task? _bucle;
        private Func<SenalInvitacion?>? _senalPropia;
        private bool _disposed;

        /// <summary>Identificador de este nodo dentro de la cadena.</summary>
        public string NodoId { get; }

        /// <summary>Registro de nodos conocidos.</summary>
        public RegistroNodos Registro => _registro;

        /// <summary>Se dispara cuando la cadena gana o pierde un nodo (la UI se refresca aquí).</summary>
        public event Action<string>? CadenaCambiada;

        /// <summary>Motivo del último fallo de difusión, para diagnóstico.</summary>
        public string? UltimoFallo { get; private set; }

        public MotorCadenaInvitacion(
            string nodoId,
            string secreto,
            RegistroNodos? registro = null,
            HttpClient? http = null,
            TimeSpan? latido = null)
        {
            NodoId = string.IsNullOrWhiteSpace(nodoId) ? IdNodo.Crear() : nodoId;
            _secreto = secreto ?? string.Empty;
            _registro = registro ?? new RegistroNodos();
            _http = http ?? Visor3D.Services.HttpClientFactory.Crear(TimeSpan.FromSeconds(6));
            _latido = latido ?? TimeSpan.FromSeconds(30);
        }

        /// <summary>Fija la fábrica de la señal propia (se llama antes de cada difusión).</summary>
        public void UsarSenalPropia(Func<SenalInvitacion?> fabrica) => _senalPropia = fabrica;

        /// <summary>Señal propia firmada, o <c>null</c> si aún no hay túnel público.</summary>
        public SenalInvitacion? SenalPropia()
        {
            var senal = _senalPropia?.Invoke();
            if (senal is null) return null;
            if (string.IsNullOrWhiteSpace(senal.NodoId)) senal.NodoId = NodoId;
            if (string.IsNullOrWhiteSpace(senal.FirmaNodo))
                senal.FirmarConClaveNodo(_claveNodo, _secreto);
            return senal;
        }

        /// <summary>
        /// Ingiere la señal recibida de un par. Verifica firma y TTL, deduplica
        /// por <c>nodoId</c> e incorpora sus pares conocidos. Devuelve true si
        /// aceptó la señal.
        /// </summary>
        public bool Ingerir(string? json, DateTimeOffset? ahora = null)
        {
            var senal = SenalInvitacion.Leer(json);
            if (senal is null) return false;
            return Ingerir(senal, ahora);
        }

        /// <summary>Igual que <see cref="Ingerir(string, DateTimeOffset?)"/> con la señal ya leída.</summary>
        public bool Ingerir(SenalInvitacion? senal, DateTimeOffset? ahora = null)
        {
            if (senal is null) return false;
            if (string.Equals(senal.NodoId, NodoId, StringComparison.OrdinalIgnoreCase)) return false;

            var momento = ahora ?? DateTimeOffset.UtcNow;
            if (!senal.Viva(momento)) return false;
            if (!senal.VerificarAutenticidad(_secreto)) return false;

            bool nuevo = _registro.Registrar(senal, momento);
            if (!nuevo) return true;

            Anunciar($"{_registro.Resumen(momento)} (+{senal.NodoId[..Math.Min(8, senal.NodoId.Length)]})");
            return true;
        }

        /// <summary>
        /// Envía la señal propia a todos los pares vivos y a los que aparecen en
        /// <c>peers[]</c>. Devuelve cuántos pares la aceptaron.
        /// </summary>
        public async Task<int> DifundirAsync(CancellationToken ct = default)
        {
            var propia = SenalPropia();
            if (propia is null) return 0;

            string cuerpo = propia.ToJson();
            var destinos = new List<string>(_registro.UrlsVivas(DateTimeOffset.UtcNow));
            foreach (string peer in propia.Peers)
            {
                if (string.IsNullOrWhiteSpace(peer)) continue;
                string limpia = peer.Trim().TrimEnd('/');
                if (!destinos.Contains(limpia, StringComparer.OrdinalIgnoreCase))
                    destinos.Add(limpia);
            }

            int aceptadas = 0;
            foreach (string destino in destinos.Take(MaxPeersEnSenal))
            {
                if (ct.IsCancellationRequested) break;
                if (await EnviarSenalAsync(destino, cuerpo, ct).ConfigureAwait(false)) aceptadas++;
            }
            return aceptadas;
        }

        /// <summary>
        /// Pide la señal a cada par conocido (<c>GET /api/senal</c>, o <c>/senal</c> en
        /// el nodo local) y la ingiere. Es el paso que convierte «conozco una URL»
        /// en «conozco el nodo»: el tercer usuario hereda la malla de <c>peers[]</c>
        /// sin pegar más enlaces (plan F0.6). Devuelve cuántos nodos nuevos aceptó.
        /// </summary>
        public async Task<int> DescubrirAsync(CancellationToken ct = default)
        {
            var destinos = new List<string>(_registro.UrlsVivas(DateTimeOffset.UtcNow));
            foreach (var conocido in _registro.Vivos(DateTimeOffset.UtcNow))
                foreach (string peer in conocido.Peers)
                {
                    if (string.IsNullOrWhiteSpace(peer)) continue;
                    string limpia = peer.Trim().TrimEnd('/');
                    if (!destinos.Contains(limpia, StringComparer.OrdinalIgnoreCase)) destinos.Add(limpia);
                }

            int nuevos = 0;
            foreach (string destino in destinos.Take(MaxPeersEnSenal))
            {
                if (ct.IsCancellationRequested) break;
                string? cuerpo = await PedirSenalAsync(destino, ct).ConfigureAwait(false);
                if (cuerpo is null) continue;
                if (Ingerir(cuerpo)) nuevos++;
            }
            return nuevos;
        }

        /// <summary>
        /// Consulta la señal de un par inicial (<c>GET /api/senal</c>), la ingiere,
        /// descubre sus <c>peers[]</c> y re-emite la señal propia hacia ese par.
        /// </summary>
        public async Task<SenalInvitacion?> ConectarYEncadenarAsync(string urlPar, CancellationToken ct = default)
        {
            if (string.IsNullOrWhiteSpace(urlPar)) return null;
            string destino = urlPar.Trim().TrimEnd('/');
            string? cuerpo = await PedirSenalAsync(destino, ct).ConfigureAwait(false);
            if (string.IsNullOrWhiteSpace(cuerpo)) return null;

            var senal = SenalInvitacion.Leer(cuerpo);
            if (senal is null || !Ingerir(senal)) return null;

            await DescubrirAsync(ct).ConfigureAwait(false);
            await EnviarSenalAsync(destino, ct: ct).ConfigureAwait(false);
            return senal;
        }

        /// <summary>
        /// Normaliza un destino de cadena a HTTP: la señal y la DAO viajan por el
        /// portal/API (http/https), nunca por el WebSocket del mundo. Un destino
        /// LAN sin esquema (<c>ip:puerto</c>) o una URL <c>ws(s)://</c> heredada
        /// del registro se convierten antes de pedir o publicar la señal.
        /// </summary>
        public static string NormalizarDestinoHttp(string destino)
        {
            string limpio = (destino ?? string.Empty).Trim().TrimEnd('/');
            if (limpio.StartsWith("wss://", StringComparison.OrdinalIgnoreCase))
                return "https://" + limpio["wss://".Length..];
            if (limpio.StartsWith("ws://", StringComparison.OrdinalIgnoreCase))
                return "http://" + limpio["ws://".Length..];
            if (!limpio.Contains("://")) return "http://" + limpio;
            return limpio;
        }

        /// <summary>Lee la señal publicada por un nodo. Devuelve null si no responde o no es JSON.</summary>
        private async Task<string?> PedirSenalAsync(string destino, CancellationToken ct)
        {
            string baseHttp = NormalizarDestinoHttp(destino);
            foreach (string ruta in new[] { "/api/senal", "/senal" })
            {
                string url = $"{baseHttp}{ruta}";
                try
                {
                    using var respuesta = await _http.GetAsync(url, ct).ConfigureAwait(false);
                    if (!respuesta.IsSuccessStatusCode) continue;
                    string cuerpo = await respuesta.Content.ReadAsStringAsync(ct).ConfigureAwait(false);
                    if (!string.IsNullOrWhiteSpace(cuerpo) && cuerpo.TrimStart().StartsWith("{")) return cuerpo;
                }
                catch (OperationCanceledException) { throw; }
                catch (HttpRequestException ex) { UltimoFallo = $"{url}: {ex.Message}"; }
                catch (InvalidOperationException ex) { UltimoFallo = $"{url}: {ex.Message}"; }
            }
            return null;
        }

        /// <summary>Publica la señal propia en un nodo concreto (una sola conexión).</summary>
        public async Task<bool> EnviarSenalAsync(string destino, string? cuerpo = null, CancellationToken ct = default)
        {
            if (string.IsNullOrWhiteSpace(destino)) return false;
            cuerpo ??= SenalPropia()?.ToJson();
            if (string.IsNullOrWhiteSpace(cuerpo)) return false;

            // El portal sirve /api/senal y el nodo P2P local /senal: se prueban los dos
            // para que la cadena funcione tanto por túnel como por la red local.
            string baseHttp = NormalizarDestinoHttp(destino);
            foreach (string ruta in new[] { "/api/senal", "/senal" })
            {
                string url = $"{baseHttp}{ruta}";
                try
                {
                    using var contenido = new StringContent(cuerpo, Encoding.UTF8, "application/json");
                    using var respuesta = await _http.PostAsync(url, contenido, ct).ConfigureAwait(false);
                    if (respuesta.IsSuccessStatusCode) return true;
                    UltimoFallo = $"{(int)respuesta.StatusCode} en {url}";
                }
                catch (OperationCanceledException) { throw; }
                catch (HttpRequestException ex) { UltimoFallo = $"{url}: {ex.Message}"; }
                catch (InvalidOperationException ex) { UltimoFallo = $"{url}: {ex.Message}"; }
            }
            return false;
        }

        /// <summary>Arranca el latido: renueva TTL, poda nodos muertos y re-emite.</summary>
        public Task IniciarAsync()
        {
            lock (_sync)
            {
                if (_disposed || _bucle != null) return Task.CompletedTask;
                _cts = new CancellationTokenSource();
                var token = _cts.Token;
                _bucle = Task.Run(() => BucleAsync(token), token);
            }
            return Task.CompletedTask;
        }

        private async Task BucleAsync(CancellationToken token)
        {
            while (!token.IsCancellationRequested)
            {
                try
                {
                    var ahora = DateTimeOffset.UtcNow;
                    _registro.Podar(ahora);
                    await DifundirAsync(token).ConfigureAwait(false);
                    await DescubrirAsync(token).ConfigureAwait(false);
                    _registro.Guardar(RutaRegistro);
                    Anunciar(_registro.Resumen(DateTimeOffset.UtcNow));
                }
                catch (OperationCanceledException) { break; }
                catch (Exception ex)
                {
                    UltimoFallo = ex.Message;
                    Anunciar($"Cadena: reintentando ({ex.Message})");
                }

                try
                {
                    // Jitter para que varios nodos no emitan en sincronía.
                    var espera = CatalogoProveedoresTunel.ConJitter(_latido);
                    await Task.Delay(espera, token).ConfigureAwait(false);
                }
                catch (OperationCanceledException) { break; }
            }
        }

        private void Anunciar(string estado) => CadenaCambiada?.Invoke(estado);

        /// <summary>Fichero de persistencia del registro (por nodo y sesión).</summary>
        public string RutaRegistro => System.IO.Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D",
            $"cadena-{NodoId}.json");

        public void Detener()
        {
            CancellationTokenSource? cts;
            lock (_sync)
            {
                cts = _cts;
                _cts = null;
                _bucle = null;
            }
            try { cts?.Cancel(); } catch { /* cancelacion best-effort */ }
            try { cts?.Dispose(); } catch { /* dispose defensivo */ }
        }

        public void Dispose()
        {
            lock (_sync)
            {
                if (_disposed) return;
                _disposed = true;
            }
            Detener();
            _claveNodo.Dispose();
        }
    }

    /// <summary>Fábrica de identificadores de nodo estables por sesión.</summary>
    public static class IdNodo
    {
        /// <summary>Identificador nuevo de 32 caracteres hexadecimales.</summary>
        public static string Crear() =>
            Convert.ToHexString(System.Security.Cryptography.RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();

        /// <summary>Identificador estable a partir de un texto (URL, nombre de equipo...).</summary>
        public static string DesdeTexto(string? texto)
        {
            if (string.IsNullOrWhiteSpace(texto)) return Crear();
            byte[] hash = System.Security.Cryptography.SHA256.HashData(Encoding.UTF8.GetBytes(texto.Trim()));
            return Convert.ToHexString(hash, 0, 16).ToLowerInvariant();
        }
    }
}
