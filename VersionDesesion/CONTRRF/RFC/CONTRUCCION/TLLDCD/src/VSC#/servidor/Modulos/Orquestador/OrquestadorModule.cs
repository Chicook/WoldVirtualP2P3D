using System.Text.Json;
using WoldVirtual.Servidor.Modulos.Comun;

namespace WoldVirtual.Servidor.Modulos.Orquestador;

/// <summary>
/// Conecta el orquestador Python (<c>STMGNRL/SistemaGeneral/mainLCSTM.py</c>):
/// diagnóstico estructural, capacidades de LucIAPuenteComandos y detección de
/// comandos RFPRMN. La ejecución de comandos que modifican ficheros queda
/// cerrada salvo <c>WVP_PERMITIR_COMANDOS_RFPRMN=1</c>.
/// </summary>
public sealed class OrquestadorModule : IAsyncDisposable
{
    private const string ComandoAtender = "orquestador-atender";
    private readonly object _gate = new();
    private CancellationTokenSource? _stop;
    private Task? _bucle;
    private bool _ok;
    private string _version = "";
    private bool _iafreeActivo;
    private int _modelosGratuitos;
    private string _modeloPredeterminado = "";
    private double _costoAcumulado;
    private string _error = "";
    private string _ultimoSondeo = "";

    public object Estado
    {
        get
        {
            lock (_gate)
            {
                return new
                {
                    ok = _ok,
                    orquestador_version = _version,
                    iafree_activo = _iafreeActivo,
                    modelos_gratuitos_total = _modelosGratuitos,
                    modelo_predeterminado = _modeloPredeterminado,
                    costo_acumulado = _costoAcumulado,
                    comando_rfprmn = Entorno.Booleano("WVP_PERMITIR_COMANDOS_RFPRMN"),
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
        Console.WriteLine("[orquestador] Módulo listo; sondeo de mainLCSTM en segundo plano.");
        return Task.CompletedTask;
    }

    private async Task BucleAsync(CancellationToken ct)
    {
        var cada = TimeSpan.FromSeconds(Entorno.Entero("WVP_ORQUESTADOR_SONDEO_SEG", 20, 5, 3600));
        while (!ct.IsCancellationRequested)
        {
            try { await EstadoVivoAsync(ct); }
            catch (OperationCanceledException) { break; }
            catch (Exception ex) { lock (_gate) { _ok = false; _error = ex.Message; } }
            try { await Task.Delay(cada, ct); }
            catch (OperationCanceledException) { break; }
        }
    }

    public async Task<JsonElement> EstadoVivoAsync(CancellationToken ct = default)
    {
        try
        {
            var datos = await PythonEntorno.EjecutarPuenteAsync(new[] { "orquestador-estado" }, TimeSpan.FromSeconds(25), ct);
            lock (_gate)
            {
                _ok = JsonUtil.Booleano(datos, "ok");
                if (datos.TryGetProperty("diagnostico", out var diagnostico) && diagnostico.ValueKind == JsonValueKind.Object)
                {
                    var version = JsonUtil.Texto(diagnostico, "orquestador_version");
                    if (version is not null) _version = version;
                    _iafreeActivo = JsonUtil.Booleano(diagnostico, "iafree_activo");
                    _modelosGratuitos = JsonUtil.Entero(diagnostico, "modelos_gratuitos_total", _modelosGratuitos);
                    var modelo = JsonUtil.Texto(diagnostico, "modelo_predeterminado");
                    if (modelo is not null) _modeloPredeterminado = modelo;
                    if (diagnostico.TryGetProperty("costo_acumulado", out var costo) && costo.TryGetDouble(out var numero))
                        _costoAcumulado = numero;
                    _error = _ok ? "" : JsonUtil.Texto(datos, "error") ?? _error;
                }
                else
                {
                    _error = JsonUtil.Texto(datos, "error") ?? _error;
                }
                _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            }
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

    private static async Task<JsonElement> EjecutarAsync(string comando, string? texto, CancellationToken ct)
    {
        var argumentos = new List<string> { comando };
        if (texto is not null)
        {
            argumentos.Add("--texto");
            argumentos.Add(texto);
        }
        var timeout = TimeSpan.FromSeconds(comando == ComandoAtender ? 300 : 30);
        try
        {
            return await PythonEntorno.EjecutarPuenteAsync(argumentos, timeout, ct);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            return JsonSerializer.SerializeToElement(new { ok = false, error = ex.Message });
        }
    }

    public Task<JsonElement> CapacidadesAsync(CancellationToken ct) => EjecutarAsync("orquestador-capacidades", null, ct);
    public Task<JsonElement> DetectarAsync(string texto, CancellationToken ct) => EjecutarAsync("orquestador-detectar", texto, ct);
    public Task<JsonElement> AtenderAsync(string texto, CancellationToken ct) => EjecutarAsync(ComandoAtender, texto, ct);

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

public sealed record TextoRequest(string? Texto);

public static class OrquestadorEndpoints
{
    public static IEndpointRouteBuilder MapOrquestadorEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/orquestador/estado", async (OrquestadorModule orquestador, CancellationToken ct) =>
            Results.Ok(await orquestador.EstadoVivoAsync(ct)));

        endpoints.MapGet("/api/orquestador/capacidades", async (OrquestadorModule orquestador, CancellationToken ct) =>
            Results.Ok(await orquestador.CapacidadesAsync(ct)));

        endpoints.MapPost("/api/orquestador/detectar", async (TextoRequest? request, OrquestadorModule orquestador, CancellationToken ct) =>
        {
            var texto = (request?.Texto ?? "").Trim();
            if (texto.Length is < 1 or > 2000)
                return Results.BadRequest(new { error = "texto debe tener entre 1 y 2000 caracteres" });
            return Results.Ok(await orquestador.DetectarAsync(texto, ct));
        });

        endpoints.MapPost("/api/orquestador/comando", async (TextoRequest? request, OrquestadorModule orquestador, CancellationToken ct) =>
        {
            if (!Entorno.Booleano("WVP_PERMITIR_COMANDOS_RFPRMN"))
                return Results.Json(new
                {
                    ok = false,
                    error = "Comandos RFPRMN desactivados. Exporta WVP_PERMITIR_COMANDOS_RFPRMN=1 para habilitarlos."
                }, statusCode: 403);
            var texto = (request?.Texto ?? "").Trim();
            if (texto.Length is < 1 or > 2000)
                return Results.BadRequest(new { error = "texto debe tener entre 1 y 2000 caracteres" });
            return Results.Ok(await orquestador.AtenderAsync(texto, ct));
        });
        return endpoints;
    }
}
