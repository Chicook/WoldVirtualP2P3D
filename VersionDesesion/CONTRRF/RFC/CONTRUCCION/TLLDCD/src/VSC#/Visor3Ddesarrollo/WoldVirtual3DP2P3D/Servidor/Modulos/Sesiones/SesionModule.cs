using System.Collections.Concurrent;
using System.Net;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace WoldVirtual.Servidor.Modulos.Sesiones;

/// <summary>
/// Registro de sesiones de visor para los túneles efímeros.
///
/// Es un índice, no un relé: cada visor publica su propia URL y los demás
/// eligen a quién conectarse. Con N visores hay N túneles; retirar uno no
/// afecta a los demás. La lista está paginada y filtrable por isla/región.
/// </summary>
public sealed partial class SesionModule : IDisposable
{
    public const int TtlSegundos = 45;
    public const int LatidoSegundos = 15;
    private const int TtlDesafioSegundos = 60;
    private const int MaxRegistros = 200_000;

    private static readonly string[] DominiosPermitidos =
    {
        "trycloudflare.com", "serveo.net", "lhr.life"
    };

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private readonly ConcurrentDictionary<string, SesionRegistro> _sesiones = new(StringComparer.Ordinal);
    private readonly ConcurrentDictionary<string, Desafio> _desafios = new(StringComparer.Ordinal);
    private readonly object _sync = new();
    private readonly Timer _poda;
    private readonly string? _persistencia;
    private int _secuencia;

    public SesionModule() : this(RutaPorDefecto())
    {
    }

    public SesionModule(string? persistencia)
    {
        _persistencia = string.IsNullOrWhiteSpace(persistencia) ? null : Path.GetFullPath(persistencia);
        Cargar();
        _poda = new Timer(_ =>
        {
            try { Purgar(); }
            catch (Exception ex) { Console.Error.WriteLine($"[sesiones] Poda fallida: {ex.Message}"); }
        }, null, TimeSpan.FromSeconds(5), TimeSpan.FromSeconds(5));
    }

    public int Vivas
    {
        get
        {
            Purgar();
            return _sesiones.Count;
        }
    }

    public void Dispose() => _poda.Dispose();

    // ------------------------------------------------------------------ alta

    public ResultadoAlta Alta(AltaSesion solicitud, DateTimeOffset? ahora = null)
    {
        var now = ahora ?? DateTimeOffset.UtcNow;
        var error = Validar(solicitud);
        if (error is not null) return ResultadoAlta.Invalida(error);

        lock (_sync)
        {
            PurgarInterno(now);

            if (string.IsNullOrWhiteSpace(solicitud.Nonce) ||
                !ConsumirDesafio(solicitud.PeerId!, solicitud.Nonce!, now))
            {
                return ResultadoAlta.Invalida("nonce ausente, caducado o ya usado");
            }

            var existente = _sesiones.Values.FirstOrDefault(s => s.PeerId == solicitud.PeerId);
            if (existente is not null && solicitud.Epoch <= existente.Epoch)
            {
                return ResultadoAlta.Conflicto(
                    $"epoch {solicitud.Epoch} no supera el vigente {existente.Epoch}");
            }

            if (existente is not null) _sesiones.TryRemove(existente.Id, out _);
            if (_sesiones.Count >= MaxRegistros)
                return ResultadoAlta.Invalida("registro lleno; reintenta más tarde");

            var id = "s-" + Guid.NewGuid().ToString("N")[..12];
            var secreto = Convert.ToHexString(RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();
            var registro = new SesionRegistro(
                Id: id,
                PeerId: solicitud.PeerId!,
                Alias: (solicitud.Alias ?? "").Trim(),
                Isla: solicitud.Isla,
                Region: (solicitud.Region ?? "").Trim().ToUpperInvariant(),
                Url: solicitud.Url!,
                Invitacion: solicitud.Invitacion!,
                Epoch: solicitud.Epoch,
                MaxPeers: solicitud.MaxPeers,
                Conexiones: solicitud.Conexiones,
                Creado: now,
                UltimoLatido: now,
                Secreto: secreto);

            _sesiones[id] = registro;
            GuardarInterno();
            return ResultadoAlta.Ok(ToVista(registro, now) with { Secreto = secreto }, secreto);
        }
    }

    // ----------------------------------------------------------------- lista

    public ListaSesiones Listar(string? isla = null, string? region = null,
        int pagina = 1, int tamano = 50, DateTimeOffset? ahora = null)
    {
        var now = ahora ?? DateTimeOffset.UtcNow;
        Purgar(now);

        IEnumerable<SesionRegistro> consulta = _sesiones.Values
            .OrderBy(s => s.Conexiones >= s.MaxPeers && s.MaxPeers > 0)
            .ThenBy(s => s.Conexiones)
            .ThenBy(s => s.Creado);

        if (!string.IsNullOrWhiteSpace(isla) &&
            int.TryParse(isla, out var islaFiltro))
        {
            consulta = consulta.Where(s => s.Isla == islaFiltro);
        }

        if (!string.IsNullOrWhiteSpace(region))
        {
            var regionFiltro = region.Trim().ToUpperInvariant();
            consulta = consulta.Where(s => s.Region == regionFiltro);
        }

        var total = consulta.Count();
        var tam = Math.Clamp(tamano, 1, 200);
        var pag = Math.Max(pagina, 1);
        var items = consulta
            .Skip((pag - 1) * tam)
            .Take(tam)
            .Select(s => ToVista(s, now))
            .ToArray();

        return new ListaSesiones(total, pag, tam, items);
    }

    // -------------------------------------------------------------- latido/baja

    public bool Latido(string id, string? secreto = null, DateTimeOffset? ahora = null)
    {
        var now = ahora ?? DateTimeOffset.UtcNow;
        lock (_sync)
        {
            if (!_sesiones.TryGetValue(id, out var registro)) return false;
            if (registro.Secreto is null ||
                !string.Equals(registro.Secreto, secreto, StringComparison.Ordinal)) return false;
            if (registro.UltimoLatido < now.AddSeconds(-TtlSegundos)) return false;
            _sesiones[id] = registro with { UltimoLatido = now };
            return true;
        }
    }

    public bool Baja(string id, string? secreto = null)
    {
        lock (_sync)
        {
            if (!_sesiones.TryGetValue(id, out var registro)) return false;
            if (registro.Secreto is null ||
                !string.Equals(registro.Secreto, secreto, StringComparison.Ordinal)) return false;
            var eliminado = _sesiones.TryRemove(id, out _);
            if (eliminado) GuardarInterno();
            return eliminado;
        }
    }

    /// <summary>Devuelve la URL y la invitación de una sesión viva para unirse.</summary>
    public UnionSesion? ObtenerUnion(string id, DateTimeOffset? ahora = null)
    {
        var now = ahora ?? DateTimeOffset.UtcNow;
        lock (_sync)
        {
            PurgarInterno(now);
            if (!_sesiones.TryGetValue(id, out var sesion)) return null;
            if (sesion.UltimoLatido < now.AddSeconds(-TtlSegundos)) return null;
            return new UnionSesion(sesion.Url, sesion.Invitacion);
        }
    }

    // --------------------------------------------------------------- desafíos

    public string CrearDesafio(string peerId, DateTimeOffset? ahora = null)
    {
        if (!PeerValido(peerId)) throw new ArgumentException("peer_id inválido", nameof(peerId));
        var nonce = Convert.ToHexString(RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();
        _desafios[ClaveDesafio(peerId, nonce)] = new Desafio(peerId, nonce, ahora ?? DateTimeOffset.UtcNow);
        return nonce;
    }

    public bool ConsumirDesafio(string peerId, string nonce, DateTimeOffset? ahora = null)
    {
        if (!PeerValido(peerId) || string.IsNullOrWhiteSpace(nonce)) return false;
        var now = ahora ?? DateTimeOffset.UtcNow;
        var clave = ClaveDesafio(peerId, nonce);
        if (!_desafios.TryRemove(clave, out var desafio)) return false;
        return desafio.Creado >= now.AddSeconds(-TtlDesafioSegundos);
    }

    // ------------------------------------------------------------------- poda

    public void Purgar(DateTimeOffset? ahora = null)
    {
        lock (_sync) PurgarInterno(ahora ?? DateTimeOffset.UtcNow);
    }

    private void PurgarInterno(DateTimeOffset now)
    {
        var corte = now.AddSeconds(-TtlSegundos);
        var cambiado = false;
        foreach (var par in _sesiones)
        {
            if (par.Value.UltimoLatido < corte)
                cambiado |= _sesiones.TryRemove(par.Key, out _);
        }

        var corteDesafio = now.AddSeconds(-TtlDesafioSegundos);
        foreach (var par in _desafios)
        {
            if (par.Value.Creado < corteDesafio) _desafios.TryRemove(par.Key, out _);
        }

        if (cambiado) GuardarInterno();
    }

    // -------------------------------------------------------------- validación

    private static string? Validar(AltaSesion s)
    {
        if (!PeerValido(s.PeerId)) return "peer_id debe tener 4–64 caracteres [A-Za-z0-9_-]";
        if (s.Isla is < 0 or > 10_000) return "isla fuera de rango";
        if (s.Epoch < 1) return "epoch debe ser >= 1";
        if (s.MaxPeers is < 0 or > 100_000) return "max_peers fuera de rango";
        if (s.Conexiones < 0 || (s.MaxPeers > 0 && s.Conexiones > s.MaxPeers))
            return "conexiones fuera de rango";

        var alias = (s.Alias ?? "").Trim();
        if (alias.Length > 32 || alias.Any(char.IsControl)) return "alias inválido";

        var region = (s.Region ?? "").Trim();
        if (region.Length > 16 || !RegionValida().IsMatch(region)) return "region inválida";

        if (!UrlValida(s.Url)) return "url debe ser https de un proveedor permitido";

        var invitacion = s.Invitacion ?? "";
        if (invitacion.Length is < 1 or > 256 || invitacion.Any(char.IsControl))
            return "invitacion inválida";

        return null;
    }

    private static bool PeerValido(string? peerId) =>
        !string.IsNullOrWhiteSpace(peerId) && PeerRegex().IsMatch(peerId);

    private static bool UrlValida(string? url)
    {
        if (!Uri.TryCreate(url, UriKind.Absolute, out var uri)) return false;
        if (uri.Scheme != Uri.UriSchemeHttps) return false;
        if (IPAddress.TryParse(uri.Host, out _)) return false;
        if (uri.Host.Equals("localhost", StringComparison.OrdinalIgnoreCase)) return false;

        return DominiosPermitidos.Any(dominio =>
            uri.Host.Equals(dominio, StringComparison.OrdinalIgnoreCase) ||
            uri.Host.EndsWith("." + dominio, StringComparison.OrdinalIgnoreCase));
    }

    private static string ClaveDesafio(string peerId, string nonce) => peerId + ":" + nonce;

    private static string RutaPorDefecto() => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "WoldVirtualP2P3D", "sesiones.json");

    // ----------------------------------------------------------- persistencia

    private void Cargar()
    {
        if (_persistencia is null || !File.Exists(_persistencia)) return;
        try
        {
            var json = File.ReadAllText(_persistencia);
            var registros = JsonSerializer.Deserialize<SesionRegistro[]>(json, Json);
            if (registros is null) return;
            foreach (var registro in registros)
            {
                if (string.IsNullOrWhiteSpace(registro.Id)) continue;
                _sesiones[registro.Id] = registro;
                var numero = registro.Id.StartsWith("s-", StringComparison.Ordinal)
                    ? int.TryParse(registro.Id[2..], out var n) ? n : 0
                    : 0;
                if (numero > _secuencia) _secuencia = numero;
            }
            PurgarInterno(DateTimeOffset.UtcNow);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"[sesiones] No se pudo cargar {_persistencia}: {ex.Message}");
        }
    }

    private void GuardarInterno()
    {
        if (_persistencia is null) return;
        try
        {
            var directorio = Path.GetDirectoryName(_persistencia);
            if (!string.IsNullOrEmpty(directorio)) Directory.CreateDirectory(directorio);
            var json = JsonSerializer.Serialize(_sesiones.Values.ToArray(), Json);
            var temporal = _persistencia + ".tmp";
            File.WriteAllText(temporal, json);
            File.Move(temporal, _persistencia, overwrite: true);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"[sesiones] No se pudo guardar {_persistencia}: {ex.Message}");
        }
    }

    private static SesionVista ToVista(SesionRegistro s, DateTimeOffset now)
    {
        var restante = (int)Math.Max(0, (s.UltimoLatido.AddSeconds(TtlSegundos) - now).TotalSeconds);
        var estado = s.MaxPeers > 0 && s.Conexiones >= s.MaxPeers ? "llena" : "viva";
        return new SesionVista(s.Id, s.PeerId, s.Alias, s.Isla, s.Region, s.Url,
            estado, s.MaxPeers, s.Conexiones, s.Epoch, restante);
    }

    [GeneratedRegex("^[A-Za-z0-9_-]{4,64}$")]
    private static partial Regex PeerRegex();

    [GeneratedRegex("^[A-Za-z0-9_-]{0,16}$")]
    private static partial Regex RegionValida();
}

// -------------------------------------------------------------------- modelos

public sealed record SesionRegistro(
    string Id, string PeerId, string Alias, int Isla, string Region, string Url,
    string Invitacion, int Epoch, int MaxPeers, int Conexiones,
    DateTimeOffset Creado, DateTimeOffset UltimoLatido, string? Secreto = null);

public sealed record SesionVista(
    string Id, string PeerId, string Alias, int Isla, string Region, string Url,
    string Estado, int MaxPeers, int Conexiones, int Epoch, int ExpiraEn, string? Secreto = null);

public sealed record ListaSesiones(int Total, int Pagina, int Tamano, IReadOnlyList<SesionVista> Items);

public sealed record AltaSesion(
    string? PeerId, string? Alias, int Isla, string? Region, string? Url,
    string? Invitacion, int MaxPeers, int Conexiones, int Epoch, string? Nonce = null);

public sealed record Desafio(string PeerId, string Nonce, DateTimeOffset Creado);

public sealed record UnionSesion(string Url, string Invitacion);

public enum EstadoAlta { Ok, Invalida, Conflicto }

public sealed record ResultadoAlta(EstadoAlta Estado, string? Mensaje, SesionVista? Sesion, string? Secreto = null)
{
    public static ResultadoAlta Ok(SesionVista sesion, string? secreto = null) => new(EstadoAlta.Ok, null, sesion, secreto);
    public static ResultadoAlta Invalida(string mensaje) => new(EstadoAlta.Invalida, mensaje, null);
    public static ResultadoAlta Conflicto(string mensaje) => new(EstadoAlta.Conflicto, mensaje, null);
}

// ------------------------------------------------------------------ endpoints

public sealed record AltaSesionRequest(
    [property: JsonPropertyName("peer_id")] string? PeerId,
    [property: JsonPropertyName("alias")] string? Alias,
    [property: JsonPropertyName("isla")] int? Isla,
    [property: JsonPropertyName("region")] string? Region,
    [property: JsonPropertyName("url")] string? Url,
    [property: JsonPropertyName("invitacion")] string? Invitacion,
    [property: JsonPropertyName("max_peers")] int? MaxPeers,
    [property: JsonPropertyName("conexiones")] int? Conexiones,
    [property: JsonPropertyName("epoch")] int? Epoch,
    [property: JsonPropertyName("nonce")] string? Nonce);

public sealed record DesafioRequest([property: JsonPropertyName("peer_id")] string? PeerId);

public static class SesionEndpoints
{
    public static IEndpointRouteBuilder MapSesionEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapPost("/api/sesiones", (AltaSesionRequest request, SesionModule sesiones) =>
        {
            var alta = new AltaSesion(
                request.PeerId, request.Alias, request.Isla ?? 0, request.Region,
                request.Url, request.Invitacion, request.MaxPeers ?? 0,
                request.Conexiones ?? 0, request.Epoch ?? 1, request.Nonce);

            var resultado = sesiones.Alta(alta);
            return resultado.Estado switch
            {
                EstadoAlta.Ok => Results.Created($"/api/sesiones/{resultado.Sesion!.Id}", resultado.Sesion),
                EstadoAlta.Conflicto => Results.Conflict(new { error = resultado.Mensaje }),
                _ => Results.BadRequest(new { error = resultado.Mensaje })
            };
        });

        endpoints.MapGet("/api/sesiones", (string? isla, string? region, int? page, int? tamano,
            SesionModule sesiones) =>
            Results.Ok(sesiones.Listar(isla, region, page ?? 1, tamano ?? 50)));

        endpoints.MapPost("/api/sesiones/{id}/latido", (string id, HttpRequest req, SesionModule sesiones) =>
        {
            var secreto = req.Headers["X-Sesion-Secreto"].ToString();
            if (string.IsNullOrWhiteSpace(secreto)) return Results.StatusCode(403);
            return sesiones.Latido(id, secreto)
                ? Results.NoContent()
                : Results.NotFound(new { activo = false });
        });

        endpoints.MapDelete("/api/sesiones/{id}", (string id, HttpRequest req, SesionModule sesiones) =>
        {
            var secreto = req.Headers["X-Sesion-Secreto"].ToString();
            if (string.IsNullOrWhiteSpace(secreto)) return Results.StatusCode(403);
            return sesiones.Baja(id, secreto)
                ? Results.NoContent()
                : Results.NotFound(new { eliminado = false });
        });

        endpoints.MapGet("/api/sesiones/{id}/union", (string id, SesionModule sesiones) =>
            sesiones.ObtenerUnion(id) is { } union
                ? Results.Ok(union)
                : Results.NotFound(new { error = "sesión no viva" }));

        endpoints.MapPost("/api/sesiones/desafio", (DesafioRequest request, SesionModule sesiones) =>
        {
            var peerId = (request.PeerId ?? "").Trim();
            try
            {
                return Results.Ok(new { peer_id = peerId, nonce = sesiones.CrearDesafio(peerId) });
            }
            catch (ArgumentException ex)
            {
                return Results.BadRequest(new { error = ex.Message });
            }
        });

        endpoints.MapGet("/api/sesiones/stream", async (HttpContext context, SesionModule sesiones,
            CancellationToken ct) =>
        {
            context.Response.Headers.ContentType = "text/event-stream";
            context.Response.Headers.CacheControl = "no-cache";
            try
            {
                while (!ct.IsCancellationRequested)
                {
                    var lista = sesiones.Listar(pagina: 1, tamano: 100);
                    var json = JsonSerializer.Serialize(lista, new JsonSerializerOptions(JsonSerializerDefaults.Web));
                    await context.Response.WriteAsync($"event: sesiones\ndata: {json}\n\n", ct);
                    await context.Response.Body.FlushAsync(ct);
                    await Task.Delay(TimeSpan.FromSeconds(3), ct);
                }
            }
            catch (OperationCanceledException)
            {
                // El cliente cerró el stream.
            }
        });

        return endpoints;
    }
}
