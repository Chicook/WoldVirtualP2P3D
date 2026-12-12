using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Visor3D.RedP2P;

/// <summary>
/// Cliente del registro de sesiones P2P.
///
/// Publica la URL del túnel del visor en el servidor de LucIA, mantiene el
/// latido, la retira al cerrar y refresca la lista de sesiones vivas. No abre
/// túneles: solo indexa el que ya existe. El registro es un índice, no un relé.
/// </summary>
public sealed class SesionP2PCliente : IDisposable
{
    public const string ServidorPorDefecto = "http://127.0.0.1:8765";

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private readonly HttpClient _http;
    private readonly string _peerId;
    private readonly string _alias;
    private readonly int _isla;
    private readonly string _region;
    private readonly int _maxPeers;
    private readonly Func<(string? Url, string? Invitacion)> _origen;
    private readonly TimeSpan _intervaloSondeo;
    private readonly TimeSpan _intervaloLatido;

    private CancellationTokenSource? _cts;
    private Task? _bucle;
    private Task? _stream;
    private string? _id;
    private int _epoch;
    private string? _secreto;
    private string? _urlRegistrada;
    private DateTimeOffset _ultimoLatido;

    public SesionP2PCliente(
        Func<(string? Url, string? Invitacion)> origen,
        string alias,
        int isla = 0,
        string region = "LAN",
        int maxPeers = 0,
        string? peerId = null,
        string servidor = ServidorPorDefecto,
        HttpClient? http = null,
        TimeSpan? intervaloSondeo = null,
        TimeSpan? intervaloLatido = null)
    {
        _origen = origen ?? throw new ArgumentNullException(nameof(origen));
        _alias = (alias ?? "").Trim();
        _isla = isla;
        _region = string.IsNullOrWhiteSpace(region) ? "LAN" : region.Trim().ToUpperInvariant();
        _maxPeers = maxPeers;
        var (peerGuardado, epochGuardado) = CargarEstadoPeer();
        _peerId = string.IsNullOrWhiteSpace(peerId) ? peerGuardado : peerId!;
        _epoch = string.IsNullOrWhiteSpace(peerId) ? epochGuardado : 0;
        _http = http ?? new HttpClient { BaseAddress = new Uri(servidor.TrimEnd('/') + "/") };
        if (_http.BaseAddress is null && http is null)
            _http.BaseAddress = new Uri(ServidorPorDefecto + "/");
        _intervaloSondeo = intervaloSondeo ?? TimeSpan.FromSeconds(2);
        _intervaloLatido = intervaloLatido ?? TimeSpan.FromSeconds(15);
    }

    public string PeerId => _peerId;
    public string? SesionId => _id;
    public string? UrlRegistrada => _urlRegistrada;
    public int Epoch => _epoch;
    public bool Activa => _bucle is { IsCompleted: false };

    /// <summary>Se dispara con cada lista refrescada y con los cambios de estado.</summary>
    public event Action<IReadOnlyList<SesionRemota>>? ListaActualizada;

    public void Iniciar()
    {
        if (_bucle is { IsCompleted: false }) return;
        _cts = new CancellationTokenSource();
        _bucle = Task.Run(() => BucleAsync(_cts.Token));
        _stream = Task.Run(() => LeerStreamAsync(_cts.Token));
    }

    public async Task DetenerAsync()
    {
        var cts = _cts;
        if (cts is null) return;
        cts.Cancel();
        try
        {
            await Task.WhenAll(_bucle ?? Task.CompletedTask, _stream ?? Task.CompletedTask)
                .ConfigureAwait(false);
        }
        catch { }
        await BajaAsync(CancellationToken.None).ConfigureAwait(false);
        cts.Dispose();
        _cts = null;
        _bucle = null;
        _stream = null;
    }

    /// <summary>Registra la URL actual; devuelve el id de sesión o null.</summary>
    public async Task<string?> RegistrarAsync(string url, string? invitacion,
        CancellationToken ct = default)
    {
        var nonce = await ObtenerDesafioAsync(ct).ConfigureAwait(false);
        if (string.IsNullOrWhiteSpace(nonce)) return null;

        var siguienteEpoch = _epoch + 1;
        var payload = new Dictionary<string, object?>
        {
            ["peer_id"] = _peerId,
            ["alias"] = _alias,
            ["isla"] = _isla,
            ["region"] = _region,
            ["url"] = url,
            ["invitacion"] = invitacion ?? "",
            ["max_peers"] = _maxPeers,
            ["conexiones"] = 0,
            ["epoch"] = siguienteEpoch,
            ["nonce"] = nonce,
        };

        using var respuesta = await _http.PostAsJsonAsync("api/sesiones", payload, Json, ct)
            .ConfigureAwait(false);
        if (!respuesta.IsSuccessStatusCode) return null;

        var sesion = await respuesta.Content.ReadFromJsonAsync<SesionDto>(Json, ct)
            .ConfigureAwait(false);
        if (sesion is null) return null;

        _id = sesion.Id;
        _secreto = sesion.Secreto;
        _epoch = siguienteEpoch;
        GuardarEstadoPeer(_peerId, _epoch);
        _urlRegistrada = url;
        _ultimoLatido = DateTimeOffset.UtcNow;
        return _id;
    }

    private async Task<string?> ObtenerDesafioAsync(CancellationToken ct)
    {
        var payload = new Dictionary<string, object?> { ["peer_id"] = _peerId };
        using var respuesta = await _http.PostAsJsonAsync("api/sesiones/desafio", payload, Json, ct)
            .ConfigureAwait(false);
        if (!respuesta.IsSuccessStatusCode) return null;
        var desafio = await respuesta.Content.ReadFromJsonAsync<DesafioDto>(Json, ct)
            .ConfigureAwait(false);
        return desafio?.Nonce;
    }

    public async Task<bool> LatidoAsync(CancellationToken ct = default)
    {
        if (_id is null || string.IsNullOrWhiteSpace(_secreto)) return false;
        using var peticion = new HttpRequestMessage(
            HttpMethod.Post, $"api/sesiones/{_id}/latido");
        peticion.Headers.Add("X-Sesion-Secreto", _secreto);
        using var respuesta = await _http.SendAsync(peticion, ct).ConfigureAwait(false);
        if (respuesta.IsSuccessStatusCode) _ultimoLatido = DateTimeOffset.UtcNow;
        return respuesta.IsSuccessStatusCode;
    }

    public async Task BajaAsync(CancellationToken ct = default)
    {
        var id = _id;
        var secreto = _secreto;
        _id = null;
        _secreto = null;
        _urlRegistrada = null;
        if (id is null || string.IsNullOrWhiteSpace(secreto)) return;
        try
        {
            using var peticion = new HttpRequestMessage(
                HttpMethod.Delete, $"api/sesiones/{id}");
            peticion.Headers.Add("X-Sesion-Secreto", secreto);
            using var respuesta = await _http.SendAsync(peticion, ct).ConfigureAwait(false);
        }
        catch
        {
            // La poda del servidor (TTL 45 s) retira la sesión si esta baja falla.
        }
    }

    /// <summary>Obtiene URL e invitación de una sesión viva para unirse.</summary>
    public async Task<UnionSesion?> ObtenerUnionAsync(string id, CancellationToken ct = default)
    {
        using var respuesta = await _http.GetAsync($"api/sesiones/{id}/union", ct)
            .ConfigureAwait(false);
        if (!respuesta.IsSuccessStatusCode) return null;
        return await respuesta.Content.ReadFromJsonAsync<UnionSesion>(Json, ct)
            .ConfigureAwait(false);
    }

    public async Task<IReadOnlyList<SesionRemota>> ListarAsync(
        string? isla = null, string? region = null, int pagina = 1, int tamano = 50,
        CancellationToken ct = default)
    {
        var consulta = $"api/sesiones?page={pagina}&tamano={tamano}";
        if (!string.IsNullOrWhiteSpace(isla)) consulta += $"&isla={Uri.EscapeDataString(isla)}";
        if (!string.IsNullOrWhiteSpace(region)) consulta += $"&region={Uri.EscapeDataString(region)}";

        var lista = await _http.GetFromJsonAsync<ListaDto>(consulta, Json, ct).ConfigureAwait(false);
        return lista?.Items is { } items
            ? items
            : (IReadOnlyList<SesionRemota>)Array.Empty<SesionRemota>();
    }

    private static string RutaEstadoPeer() =>
        Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D", "peer_state.json");

    public static (string PeerId, int Epoch) CargarEstadoPeer()
    {
        try
        {
            var ruta = RutaEstadoPeer();
            if (File.Exists(ruta))
            {
                using var doc = JsonDocument.Parse(File.ReadAllText(ruta));
                var id = doc.RootElement.TryGetProperty("peer_id", out var p)
                    ? p.GetString() : null;
                var epoch = doc.RootElement.TryGetProperty("epoch", out var e) &&
                    e.TryGetInt32(out var n) ? n : 0;
                if (!string.IsNullOrWhiteSpace(id) && EsPeerIdValido(id!))
                    return (id!, epoch);
            }
        }
        catch
        {
            // Estado corrupto: se regenera identidad efimera.
        }
        return (CargarOCrearPeerId(), 0);
    }

    private static void GuardarEstadoPeer(string peerId, int epoch)
    {
        try
        {
            var ruta = RutaEstadoPeer();
            Directory.CreateDirectory(Path.GetDirectoryName(ruta)!);
            File.WriteAllText(
                ruta, JsonSerializer.Serialize(new { peer_id = peerId, epoch }));
        }
        catch
        {
            // Sin permisos: la epoca vive solo en memoria.
        }
    }

    public static string CargarOCrearPeerId(string? ruta = null)
    {
        var destino = ruta ?? Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D", "peer_id.txt");

        try
        {
            if (File.Exists(destino))
            {
                var existente = File.ReadAllText(destino).Trim();
                if (EsPeerIdValido(existente)) return existente;
            }
        }
        catch
        {
            // Sin permisos: se usa un id efímero para esta sesión.
        }

        var nuevo = "wvp-" + Convert.ToHexString(RandomNumberGenerator.GetBytes(6)).ToLowerInvariant();
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(destino)!);
            File.WriteAllText(destino, nuevo);
        }
        catch
        {
            // Id efímero aceptado.
        }
        return nuevo;
    }

    private static bool EsPeerIdValido(string valor) =>
        valor.Length is >= 4 and <= 64 &&
        valor.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_');

    private async Task LeerStreamAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try
            {
                using var respuesta = await _http.GetAsync(
                    "api/sesiones/stream", HttpCompletionOption.ResponseHeadersRead, ct)
                    .ConfigureAwait(false);
                if (!respuesta.IsSuccessStatusCode)
                {
                    await Task.Delay(TimeSpan.FromSeconds(5), ct).ConfigureAwait(false);
                    continue;
                }

                await using var flujo = await respuesta.Content.ReadAsStreamAsync(ct)
                    .ConfigureAwait(false);
                using var lector = new StreamReader(flujo);

                while (!ct.IsCancellationRequested)
                {
                    string? linea = await lector.ReadLineAsync(ct).ConfigureAwait(false);
                    if (linea is null) break;
                    if (!linea.StartsWith("data:", StringComparison.Ordinal)) continue;

                    ListaDto? lista;
                    try
                    {
                        lista = JsonSerializer.Deserialize<ListaDto>(
                            linea["data:".Length..].Trim(), Json);
                    }
                    catch (JsonException)
                    {
                        continue;
                    }

                    if (lista?.Items is { } items) ListaActualizada?.Invoke(items);
                }
            }
            catch (OperationCanceledException) when (ct.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[sesiones/stream] {ex.Message}");
            }

            if (ct.IsCancellationRequested) break;
            try { await Task.Delay(TimeSpan.FromSeconds(3), ct).ConfigureAwait(false); }
            catch (OperationCanceledException) { break; }
        }
    }

    private async Task BucleAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try
            {
                var (url, invitacion) = _origen();

                if (string.IsNullOrWhiteSpace(url))
                {
                    if (_id is not null) await BajaAsync(ct).ConfigureAwait(false);
                }
                else if (!string.Equals(url, _urlRegistrada, StringComparison.Ordinal))
                {
                    await BajaAsync(ct).ConfigureAwait(false);
                    await RegistrarAsync(url!, invitacion, ct).ConfigureAwait(false);
                }
                else if (DateTimeOffset.UtcNow - _ultimoLatido >= _intervaloLatido)
                {
                    await LatidoAsync(ct).ConfigureAwait(false);
                }

                var lista = await ListarAsync(ct: ct).ConfigureAwait(false);
                ListaActualizada?.Invoke(lista);
            }
            catch (OperationCanceledException) when (ct.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[sesiones] {ex.Message}");
            }

            try { await Task.Delay(_intervaloSondeo, ct).ConfigureAwait(false); }
            catch (OperationCanceledException) { break; }
        }
    }

    public void Dispose()
    {
        try { Task.Run(() => DetenerAsync()).Wait(TimeSpan.FromSeconds(3)); }
        catch { }
        try
        {
            _cts?.Cancel();
        }
        catch { }
        _cts?.Dispose();
        _cts = null;
        _http.Dispose();
    }

    public sealed record SesionRemota(
        [property: JsonPropertyName("id")] string Id,
        [property: JsonPropertyName("peerId")] string PeerId,
        [property: JsonPropertyName("alias")] string Alias,
        [property: JsonPropertyName("isla")] int Isla,
        [property: JsonPropertyName("region")] string Region,
        [property: JsonPropertyName("url")] string Url,
        [property: JsonPropertyName("estado")] string Estado,
        [property: JsonPropertyName("maxPeers")] int MaxPeers,
        [property: JsonPropertyName("conexiones")] int Conexiones,
        [property: JsonPropertyName("epoch")] int Epoch,
        [property: JsonPropertyName("expiraEn")] int ExpiraEn)
    {
        public override string ToString() =>
            $"{(string.IsNullOrWhiteSpace(Alias) ? PeerId : Alias)} · isla {Isla} · {Estado}";
    }

    public sealed record UnionSesion(
        [property: JsonPropertyName("url")] string Url,
        [property: JsonPropertyName("invitacion")] string Invitacion);

    private sealed record SesionDto(
        [property: JsonPropertyName("id")] string Id,
        [property: JsonPropertyName("epoch")] int Epoch,
        [property: JsonPropertyName("secreto")] string? Secreto);

    private sealed record DesafioDto(
        [property: JsonPropertyName("nonce")] string Nonce);

    private sealed record ListaDto(
        [property: JsonPropertyName("total")] int Total,
        [property: JsonPropertyName("items")] List<SesionRemota> Items);
}
