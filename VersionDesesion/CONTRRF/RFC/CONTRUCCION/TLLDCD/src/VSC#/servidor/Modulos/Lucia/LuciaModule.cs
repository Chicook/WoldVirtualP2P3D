using System.Text.Json;
using WoldVirtual.Servidor.Modulos.Comun;

namespace WoldVirtual.Servidor.Modulos.Lucia;

/// <summary>
/// Conecta el cerebro Python de LucIA (<c>celebro_3D/puente_3D/servidor_lucia.py</c>,
/// TCP NDJSON en 8765): estado, arranque/parada del proceso gestionado, ping y
/// consultas (incluido streaming SSE evento a evento).
/// </summary>
public sealed class LuciaModule : IAsyncDisposable
{
    public const int PuertoPorDefecto = 8765;
    public const string ScriptRelativo = "MTBGT/WoldVirtualP2P3D/lucia3D/GLTF_lucIA/celebro_3D/puente_3D/servidor_lucia.py";

    private readonly object _gate = new();
    private readonly ProcesoGestionado _proceso = new();
    private readonly int _puerto;
    private CancellationTokenSource? _stop;
    private Task? _bucle;
    private bool _escuchando;
    private string _modelo = "";
    private int _protocolo;
    private double _latenciaMs = -1;
    private string _error = "";
    private string _ultimoSondeo = "";

    public int Puerto => _puerto;

    public LuciaModule()
    {
        _puerto = Entorno.Puerto("WVP_LUCIA_PUERTO", PuertoPorDefecto);
    }

    public object Estado
    {
        get
        {
            lock (_gate)
            {
                return new
                {
                    puerto = _puerto,
                    escuchando = _escuchando,
                    modelo = _modelo,
                    protocolo = _protocolo,
                    latencia_ms = _latenciaMs,
                    gestionado = _proceso.Activo,
                    pid = _proceso.Pid,
                    script = ScriptRelativo,
                    error = _error,
                    ultimo_sondeo = _ultimoSondeo
                };
            }
        }
    }

    private string ErrorActual { get { lock (_gate) return _error; } }

    public async Task IniciarAsync(CancellationToken applicationStopping)
    {
        if (_bucle is not null) return;
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _bucle = Task.Run(() => BucleAsync(_stop.Token));
        Console.WriteLine($"[lucia] Módulo listo; puente TCP en 127.0.0.1:{_puerto} (autostart={(Entorno.Booleano("WVP_LUCIA_AUTOSTART") ? "sí" : "no")}).");
        if (Entorno.Booleano("WVP_LUCIA_AUTOSTART"))
            await IniciarProcesoAsync(applicationStopping);
    }

    private async Task BucleAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try { await SondeoAsync(ct); }
            catch (OperationCanceledException) { break; }
            catch (Exception ex) { lock (_gate) { _escuchando = false; _error = $"Sondeo falló: {ex.Message}"; } }
            try { await Task.Delay(TimeSpan.FromSeconds(4), ct); }
            catch (OperationCanceledException) { break; }
        }
    }

    private async Task SondeoAsync(CancellationToken ct)
    {
        var ping = await PuenteLuciaCliente.PingAsync(_puerto, ct);
        lock (_gate)
        {
            _escuchando = ping.Ok;
            _latenciaMs = ping.LatenciaMs;
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            if (ping.Ok)
            {
                if (ping.Modelo.Length > 0) _modelo = ping.Modelo;
                _protocolo = ping.Protocolo;
                _error = "";
            }
            else
            {
                _error = ping.Error;
            }
        }
    }

    public async Task<object> ProvocarPingAsync(CancellationToken ct = default)
    {
        var ping = await PuenteLuciaCliente.PingAsync(_puerto, ct);
        lock (_gate)
        {
            _escuchando = ping.Ok;
            _latenciaMs = ping.LatenciaMs;
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            if (ping.Ok)
            {
                if (ping.Modelo.Length > 0) _modelo = ping.Modelo;
                _protocolo = ping.Protocolo;
                _error = "";
            }
            else
            {
                _error = ping.Error;
            }
        }
        return new { ok = ping.Ok, latencia_ms = ping.LatenciaMs, modelo = ping.Modelo, protocolo = ping.Protocolo, hola = ping.Hola, error = ping.Error };
    }

    public async Task<object> IniciarProcesoAsync(CancellationToken ct = default)
    {
        var ping = await PuenteLuciaCliente.PingAsync(_puerto, ct);
        if (ping.Ok)
        {
            await SondeoAsync(ct);
            return new { ok = true, adoptado = true, estado = Estado };
        }
        if (_proceso.Activo) return await EsperarArranqueAsync(ct);

        var python = PythonEntorno.ResolverPython();
        if (python is null) return Fallo("No se localizó el intérprete de Python (define WVP_PYTHON).");
        var script = PythonEntorno.RutaScript(ScriptRelativo);
        if (script is null) return Fallo($"No se encontró el script {ScriptRelativo}.");

        var argumentos = new List<string>
        {
            "-I", "-u", "-B", "-X", "utf8", script,
            "--puerto", _puerto.ToString(),
            "--sin-precalentar", "--sin-precarga-voz"
        };
        var modelo = Entorno.Texto("WVP_LUCIA_MODELO");
        if (modelo.Length > 0)
        {
            argumentos.Add("--modelo");
            argumentos.Add(modelo);
        }
        if (Entorno.Booleano("WVP_LUCIA_SIN_VOZ")) argumentos.Add("--sin-voz");

        if (!_proceso.Iniciar(python, script, argumentos, Path.GetDirectoryName(script)))
            return Fallo(_proceso.UltimoError);
        Console.WriteLine($"[lucia] Puente Python lanzado (pid {_proceso.Pid}).");
        return await EsperarArranqueAsync(ct);
    }

    private async Task<object> EsperarArranqueAsync(CancellationToken ct)
    {
        var espera = TimeSpan.FromSeconds(Entorno.Entero("WVP_LUCIA_ESPERA_SEG", 25, 1, 300));
        var limite = DateTime.UtcNow + espera;
        while (DateTime.UtcNow < limite && !ct.IsCancellationRequested)
        {
            var sonda = await PuenteLuciaCliente.PingAsync(_puerto, ct);
            if (sonda.Ok)
            {
                await SondeoAsync(ct);
                return new { ok = true, iniciado = true, estado = Estado };
            }
            if (!_proceso.Activo)
                return Fallo($"El puente LucIA terminó antes de responder. {string.Join(" | ", _proceso.Log.TakeLast(3))}");
            try { await Task.Delay(500, ct); }
            catch (OperationCanceledException) { break; }
        }
        return Fallo($"El puente LucIA no respondió en {espera.TotalSeconds:0} s.");
    }

    private object Fallo(string mensaje)
    {
        _proceso.RegistrarError(mensaje);
        lock (_gate)
        {
            _escuchando = false;
            _error = mensaje;
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
        }
        return new { ok = false, error = mensaje, log = _proceso.Log, estado = Estado };
    }

    public async Task<object> DetenerProcesoAsync(CancellationToken ct = default)
    {
        _proceso.Detener();
        await SondeoAsync(ct);
        return new { ok = true, detenido = true, estado = Estado };
    }

    /// <summary>Parada síncrona para el apagado del servidor (no sondea la red).</summary>
    public void DetenerProceso() => _proceso.Detener();

    public async Task<ResultadoLucia> ConsultarAsync(string texto, TimeSpan timeout,
        Func<JsonElement, Task>? alEvento, CancellationToken ct)
    {
        var resultado = await PuenteLuciaCliente.ConsultarAsync(_puerto, texto, timeout, alEvento, ct);
        lock (_gate)
        {
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            if (resultado.Ok)
            {
                _escuchando = true;
                if (resultado.Modelo.Length > 0) _modelo = resultado.Modelo;
                _error = "";
            }
            else if (resultado.Error.Length > 0)
            {
                _error = resultado.Error;
            }
        }
        return resultado;
    }

    public async ValueTask DisposeAsync()
    {
        DetenerProceso();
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

public sealed record ConsultaRequest(string? Texto, int? TimeoutSeg);

public static class LuciaEndpoints
{
    public static IEndpointRouteBuilder MapLuciaEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/lucia/estado", (LuciaModule lucia) => Results.Ok(lucia.Estado));
        endpoints.MapPost("/api/lucia/iniciar", async (LuciaModule lucia, CancellationToken ct) =>
            Results.Ok(await lucia.IniciarProcesoAsync(ct)));
        endpoints.MapPost("/api/lucia/detener", async (LuciaModule lucia, CancellationToken ct) =>
            Results.Ok(await lucia.DetenerProcesoAsync(ct)));
        endpoints.MapPost("/api/lucia/ping", async (LuciaModule lucia, CancellationToken ct) =>
            Results.Ok(await lucia.ProvocarPingAsync(ct)));

        endpoints.MapPost("/api/lucia/consultar", async (ConsultaRequest? request, LuciaModule lucia, CancellationToken ct) =>
        {
            var texto = (request?.Texto ?? "").Trim();
            if (texto.Length is < 1 or > 4000)
                return Results.BadRequest(new { error = "texto debe tener entre 1 y 4000 caracteres" });
            var timeout = TimeSpan.FromSeconds(Math.Clamp(
                request?.TimeoutSeg ?? Entorno.Entero("WVP_LUCIA_TIMEOUT_SEG", 120, 5, 600), 5, 600));
            var resultado = await lucia.ConsultarAsync(texto, timeout, null, ct);
            return Results.Json(resultado.AJson(), statusCode: resultado.Ok ? 200 : 503);
        });

        endpoints.MapGet("/api/lucia/stream", async (HttpContext context, string? texto, int? timeoutSeg, LuciaModule lucia) =>
        {
            var consulta = (texto ?? "").Trim();
            if (consulta.Length is < 1 or > 4000)
            {
                context.Response.StatusCode = 400;
                await context.Response.WriteAsJsonAsync(new { error = "texto debe tener entre 1 y 4000 caracteres" });
                return;
            }
            var timeout = TimeSpan.FromSeconds(Math.Clamp(
                timeoutSeg ?? Entorno.Entero("WVP_LUCIA_TIMEOUT_SEG", 120, 5, 600), 5, 600));
            context.Response.Headers.ContentType = "text/event-stream; charset=utf-8";
            context.Response.Headers.CacheControl = "no-cache";
            try
            {
                var resultado = await lucia.ConsultarAsync(consulta, timeout, async evento =>
                {
                    var tipo = JsonUtil.Texto(evento, "tipo") ?? "evento";
                    await context.Response.WriteAsync($"event: {tipo}\ndata: {evento.GetRawText()}\n\n", context.RequestAborted);
                    await context.Response.Body.FlushAsync(context.RequestAborted);
                }, context.RequestAborted);
                var cierre = JsonSerializer.Serialize(new
                {
                    ok = resultado.Ok,
                    texto = resultado.Texto,
                    modelo = resultado.Modelo,
                    error = resultado.Error,
                    eventos = resultado.Eventos
                });
                await context.Response.WriteAsync($"event: cierre\ndata: {cierre}\n\n", context.RequestAborted);
                await context.Response.Body.FlushAsync(context.RequestAborted);
            }
            catch (OperationCanceledException)
            {
                // El cliente cerró el stream.
            }
            catch (Exception ex)
            {
                try
                {
                    var aviso = JsonSerializer.Serialize(new { error = ex.Message });
                    await context.Response.WriteAsync($"event: error\ndata: {aviso}\n\n", context.RequestAborted);
                    await context.Response.Body.FlushAsync(context.RequestAborted);
                }
                catch (Exception) { }
            }
        });
        return endpoints;
    }
}
