using System.Text.Json;
using System.Text.Json.Nodes;
using WoldVirtual.Servidor.Modulos.Blockchain;
using WoldVirtual.Servidor.Modulos.Comun;

namespace WoldVirtual.Servidor.Modulos.Psnrl;

/// <summary>
/// Cablea la regla de pesos efímeros de PSNRL (STM_CH/STM_herramientas/pesos_efimeros.py)
/// a través del puente Python: estado, activación de sesión y cierre con volcado a
/// RAM/VRAM, informe .md y vaciado del directorio. Cada cierre exitoso se anota
/// además como bloque en la cadena local C# (BlockchainModule).
/// </summary>
public sealed class PsnrlModule : IAsyncDisposable
{
    private const int MaxExtraJson = 4096;
    private readonly BlockchainModule _blockchain;
    private readonly object _gate = new();
    private CancellationTokenSource? _stop;
    private Task? _bucle;
    private bool _ok;
    private bool _sesionActiva;
    private string _sesionId = "";
    private int _archivos;
    private string _psnrl = "";
    private string _informes = "";
    private string _error = "";
    private string _ultimoSondeo = "";

    public PsnrlModule(BlockchainModule blockchain)
    {
        _blockchain = blockchain;
    }

    public object Estado
    {
        get
        {
            lock (_gate)
            {
                return new
                {
                    ok = _ok,
                    sesion_activa = _sesionActiva,
                    sesion_id = _sesionId,
                    archivos = _archivos,
                    psnrl_dir = _psnrl,
                    informes_dir = _informes,
                    error = _error,
                    ultimo_sondeo = _ultimoSondeo
                };
            }
        }
    }

    public Task IniciarAsync(CancellationToken applicationStopping)
    {
        if (_bucle is not null) return Task.CompletedTask;
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _bucle = Task.Run(() => BucleAsync(_stop.Token));
        Console.WriteLine("[psnrl] Módulo efímero listo (volcado RAM/VRAM + informe .md + vaciado al cerrar).");
        return Task.CompletedTask;
    }

    private async Task BucleAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try { await EstadoVivoAsync(ct); }
            catch (OperationCanceledException) { break; }
            catch (Exception ex) { lock (_gate) { _ok = false; _error = ex.Message; } }
            try { await Task.Delay(TimeSpan.FromSeconds(15), ct); }
            catch (OperationCanceledException) { break; }
        }
    }

    private static List<string> ArgumentosBase(string comando)
    {
        var argumentos = new List<string> { comando };
        var psnrl = Entorno.Texto("WVP_PSNRL_DIR");
        if (psnrl.Length > 0)
        {
            argumentos.Add("--psnrl-dir");
            argumentos.Add(psnrl);
        }
        var informes = Entorno.Texto("WVP_PSNRL_INFORMES_DIR");
        if (informes.Length > 0)
        {
            argumentos.Add("--informes-dir");
            argumentos.Add(informes);
        }
        return argumentos;
    }

    public async Task<JsonElement> EstadoVivoAsync(CancellationToken ct = default)
    {
        try
        {
            var datos = await PythonEntorno.EjecutarPuenteAsync(ArgumentosBase("estado"), TimeSpan.FromSeconds(15), ct);
            ActualizarCache(datos);
            return datos;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            lock (_gate)
            {
                _ok = false;
                _error = ex.Message;
                _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            }
            return JsonSerializer.SerializeToElement(new { ok = false, error = ex.Message });
        }
    }

    private void ActualizarCache(JsonElement datos)
    {
        lock (_gate)
        {
            _ok = JsonUtil.Booleano(datos, "ok");
            _sesionActiva = JsonUtil.Booleano(datos, "sesion_activa");
            _sesionId = JsonUtil.Texto(datos, "sesion_id") ?? "";
            if (_sesionId.Length == 0 && datos.TryGetProperty("sesion", out var sesion) && sesion.ValueKind == JsonValueKind.Object)
                _sesionId = JsonUtil.Texto(sesion, "sesion_id") ?? "";
            if (_sesionId.Length == 0 && datos.TryGetProperty("marca", out var marca) && marca.ValueKind == JsonValueKind.String)
                _sesionId = "";
            _archivos = datos.TryGetProperty("archivos", out var archivos) && archivos.ValueKind == JsonValueKind.Array
                ? archivos.GetArrayLength()
                : 0;
            _psnrl = JsonUtil.Texto(datos, "psnrl") ?? _psnrl;
            _informes = JsonUtil.Texto(datos, "informes") ?? _informes;
            _error = _ok ? "" : JsonUtil.Texto(datos, "error") ?? _error;
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
        }
    }

    public async Task<JsonElement> ActivarAsync(string? sesionId, string? modelo, CancellationToken ct = default)
    {
        var sid = (sesionId ?? "").Trim();
        if (sid.Length > 0 && (sid.Length > 64 || sid.Any(c => !(char.IsAsciiLetterOrDigit(c) || c is '-' or '_'))))
            return JsonSerializer.SerializeToElement(new { ok = false, error = "sesion_id solo admite [A-Za-z0-9_-] (máx. 64)." });
        var argumentos = ArgumentosBase("activar");
        if (sid.Length > 0)
        {
            argumentos.Add("--sesion-id");
            argumentos.Add(sid);
        }
        var mod = (modelo ?? "").Trim();
        if (mod.Length > 0 && mod.Length <= 64)
        {
            argumentos.Add("--modelo");
            argumentos.Add(mod);
        }
        try
        {
            var datos = await PythonEntorno.EjecutarPuenteAsync(argumentos, TimeSpan.FromSeconds(15), ct);
            if (JsonUtil.Booleano(datos, "ok"))
            {
                await EstadoVivoAsync(ct);
                lock (_gate) _sesionId = JsonUtil.Texto(datos, "sesion_id") ?? _sesionId;
            }
            return datos;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            return JsonSerializer.SerializeToElement(new { ok = false, error = ex.Message });
        }
    }

    public async Task<JsonElement> CerrarAsync(string? motivo, string? sesionId, string? extraJson, CancellationToken ct = default)
    {
        var porMotivo = (motivo ?? "").Trim();
        if (porMotivo.Length == 0) porMotivo = "cierre_sesion";
        if (porMotivo.Length > 64 || porMotivo.Any(char.IsControl))
            return JsonSerializer.SerializeToElement(new { ok = false, error = "motivo inválido (1-64 caracteres sin control)." });
        var sid = (sesionId ?? "").Trim();
        if (sid.Length > 64 || sid.Any(char.IsControl))
            return JsonSerializer.SerializeToElement(new { ok = false, error = "sesion_id inválido." });
        if (extraJson is not null && extraJson.Length > MaxExtraJson)
            return JsonSerializer.SerializeToElement(new { ok = false, error = $"extra demasiado grande (máximo {MaxExtraJson} caracteres)." });

        var argumentos = ArgumentosBase("cerrar");
        argumentos.Add("--motivo");
        argumentos.Add(porMotivo);
        if (sid.Length > 0)
        {
            argumentos.Add("--sesion-id");
            argumentos.Add(sid);
        }
        if (!string.IsNullOrWhiteSpace(extraJson))
        {
            argumentos.Add("--extra-json");
            argumentos.Add(extraJson);
        }

        try
        {
            var datos = await PythonEntorno.EjecutarPuenteAsync(argumentos, TimeSpan.FromSeconds(60), ct);
            var respuesta = datos;
            if (JsonUtil.Booleano(datos, "ok"))
            {
                var archivos = JsonUtil.Entero(datos, "archivos");
                var bytes = JsonUtil.Largo(datos, "bytes");
                var informe = JsonUtil.Texto(datos, "informe") ?? "";
                var sidFinal = JsonUtil.Texto(datos, "sesion_id") ?? sid;
                var bloque = await _blockchain.MinarAsync(JsonSerializer.Serialize(new
                {
                    tipo = "psnrl_cierre",
                    sesion_id = sidFinal,
                    motivo = porMotivo,
                    archivos,
                    bytes,
                    informe
                }), ct);
                if (JsonNode.Parse(datos.GetRawText()) is JsonObject nodo)
                {
                    nodo["respaldo_local"] = new JsonObject
                    {
                        ["hash"] = bloque.Hash,
                        ["indice"] = bloque.Index,
                        ["cadena"] = "blockchain-local"
                    };
                    respuesta = JsonSerializer.SerializeToElement(nodo);
                }
                await EstadoVivoAsync(ct);
            }
            else
            {
                lock (_gate) { _error = JsonUtil.Texto(datos, "error") ?? "El cierre PSNRL falló."; _ok = false; }
            }
            return respuesta;
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            return JsonSerializer.SerializeToElement(new { ok = false, error = ex.Message });
        }
    }

    public async ValueTask DisposeAsync()
    {
        if (_stop is not null)
        {
            try { _stop.Cancel(); } catch (Exception) { }
            if (_bucle is not null)
            {
                try { await _bucle.WaitAsync(TimeSpan.FromSeconds(2)); }
                catch (Exception) { }
            }
            _stop.Dispose();
            _stop = null;
            _bucle = null;
        }
    }
}

public sealed record ActivarPsnrlRequest(string? SesionId, string? Modelo);

public sealed record CerrarPsnrlRequest(string? Motivo, string? SesionId, JsonElement? Extra);

public static class PsnrlEndpoints
{
    public static IEndpointRouteBuilder MapPsnrlEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/psnrl/estado", async (PsnrlModule psnrl, CancellationToken ct) =>
            Results.Ok(await psnrl.EstadoVivoAsync(ct)));
        endpoints.MapPost("/api/psnrl/activar", async (ActivarPsnrlRequest? request, PsnrlModule psnrl, CancellationToken ct) =>
            Results.Ok(await psnrl.ActivarAsync(request?.SesionId, request?.Modelo, ct)));
        endpoints.MapPost("/api/psnrl/cerrar", async (CerrarPsnrlRequest? request, PsnrlModule psnrl, CancellationToken ct) =>
        {
            string? extra = request?.Extra is { ValueKind: JsonValueKind.Object } extraJson ? extraJson.GetRawText() : null;
            return Results.Ok(await psnrl.CerrarAsync(request?.Motivo, request?.SesionId, extra, ct));
        });
        return endpoints;
    }
}
