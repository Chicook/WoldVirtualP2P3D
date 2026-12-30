using System.Text;
using System.Text.Json;
using WoldVirtual.Servidor.Modulos.Comun;

namespace WoldVirtual.Servidor.Modulos.BlockchainOficial;

public sealed record RespuestaProxy(int Estado, byte[] Cuerpo, string ContentType);

/// <summary>
/// Conecta el servidor oficial Python de cuentas y blockchain
/// (<c>STM_BKCH/stm_bkch1/servidor_oficial.py</c>, HTTP en 8545): sondeo de
/// <c>/status</c>, arranque/parada del proceso gestionado y proxy con lista
/// blanca de rutas hacia la API oficial.
/// </summary>
public sealed class BlockchainOficialModule : IAsyncDisposable
{
    public const int PuertoPorDefecto = 8545;
    public const string ScriptRelativo = "STM_BKCH/stm_bkch1/servidor_oficial.py";

    private static readonly HashSet<string> RutasGet = new(StringComparer.Ordinal)
    {
        "status", "blocks", "transform", "mine", "descargar-cuenta-zip"
    };

    private static readonly HashSet<string> RutasPost = new(StringComparer.Ordinal)
    {
        "transaction", "learn", "alta-cuenta", "migrar-cuenta", "avatar-original"
    };

    private const int MaxCuerpoProxy = 64 * 1024;
    private static readonly JsonSerializerOptions JsonWeb = new(JsonSerializerDefaults.Web);

    private readonly object _gate = new();
    private readonly ProcesoGestionado _proceso = new();
    private readonly HttpClient _http;
    private readonly int _puerto;
    private CancellationTokenSource? _stop;
    private Task? _bucle;
    private bool _enLinea;
    private int _totalBloques;
    private bool _cadenaValida;
    private string _ultimoBloque = "";
    private string _error = "";
    private string _ultimoSondeo = "";

    public int Puerto => _puerto;
    public string Url => $"http://127.0.0.1:{_puerto}";

    public BlockchainOficialModule()
    {
        _puerto = Entorno.Puerto("WVP_OFICIAL_PUERTO", PuertoPorDefecto);
        _http = new HttpClient
        {
            BaseAddress = new Uri($"{Url}/"),
            Timeout = TimeSpan.FromSeconds(8)
        };
    }

    public object Estado
    {
        get
        {
            lock (_gate)
            {
                return new
                {
                    en_linea = _enLinea,
                    puerto = _puerto,
                    url = Url,
                    total_bloques = _totalBloques,
                    cadena_valida = _cadenaValida,
                    ultimo_bloque = _ultimoBloque,
                    gestionado = _proceso.Activo,
                    pid = _proceso.Pid,
                    script = ScriptRelativo,
                    error = _error,
                    ultimo_sondeo = _ultimoSondeo
                };
            }
        }
    }

    public async Task IniciarAsync(CancellationToken applicationStopping)
    {
        if (_bucle is not null) return;
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _bucle = Task.Run(() => BucleAsync(_stop.Token));
        Console.WriteLine($"[oficial] Módulo listo; servidor Python de blockchain en {Url} (autostart={(Entorno.Booleano("WVP_OFICIAL_AUTOSTART") ? "sí" : "no")}).");
        if (Entorno.Booleano("WVP_OFICIAL_AUTOSTART"))
            await IniciarProcesoAsync(applicationStopping);
    }

    private async Task BucleAsync(CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try { await SondeoAsync(ct); }
            catch (OperationCanceledException) { break; }
            catch (Exception ex) { MarcarCaida($"Sondeo falló: {ex.Message}"); }
            try { await Task.Delay(TimeSpan.FromSeconds(4), ct); }
            catch (OperationCanceledException) { break; }
        }
    }

    private async Task<bool> SondeoAsync(CancellationToken ct)
    {
        try
        {
            using var respuesta = await _http.GetAsync("status", ct);
            var cuerpo = await respuesta.Content.ReadAsStringAsync(ct);
            if (!respuesta.IsSuccessStatusCode)
            {
                MarcarCaida($"HTTP {(int)respuesta.StatusCode} en /status.");
                return false;
            }
            using var documento = JsonDocument.Parse(cuerpo);
            var raiz = documento.RootElement;
            lock (_gate)
            {
                _enLinea = true;
                _error = "";
                _totalBloques = JsonUtil.Entero(raiz, "total_bloques", _totalBloques);
                _cadenaValida = JsonUtil.Booleano(raiz, "cadena_valida", true);
                var ultimo = JsonUtil.Texto(raiz, "ultimo_bloque");
                if (ultimo is not null) _ultimoBloque = ultimo;
                _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            }
            return true;
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            MarcarCaida("Tiempo agotado consultando /status.");
            return false;
        }
        catch (OperationCanceledException)
        {
            throw;
        }
        catch (Exception ex) when (ex is HttpRequestException or JsonException)
        {
            MarcarCaida($"Servidor oficial no disponible en {Url}: {ex.Message}");
            return false;
        }
    }

    private void MarcarCaida(string mensaje)
    {
        lock (_gate)
        {
            _enLinea = false;
            _error = mensaje;
            _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
        }
    }

    public async Task<object> IniciarProcesoAsync(CancellationToken ct = default)
    {
        if (await SondeoAsync(ct)) return new { ok = true, adoptado = true, estado = Estado };
        if (_proceso.Activo) return await EsperarSaludAsync(ct, yaIniciado: true);

        var python = PythonEntorno.ResolverPython();
        if (python is null) return Fallo("No se localizó el intérprete de Python (define WVP_PYTHON).");
        var script = PythonEntorno.RutaScript(ScriptRelativo);
        if (script is null) return Fallo($"No se encontró el script {ScriptRelativo}.");

        var argumentos = new List<string>
        {
            "-I", "-u", "-B", "-X", "utf8", script,
            "--puerto", _puerto.ToString(),
            "--sin-cuota-ubicacion"
        };
        if (Entorno.Booleano("WVP_OFICIAL_PERMITIR_REPETIR")) argumentos.Add("--permitir-repetir");

        if (!_proceso.Iniciar(python, script, argumentos, Path.GetDirectoryName(script)))
            return Fallo(_proceso.UltimoError);
        Console.WriteLine($"[oficial] Servidor Python lanzado (pid {_proceso.Pid}).");
        return await EsperarSaludAsync(ct, yaIniciado: false);
    }

    private async Task<object> EsperarSaludAsync(CancellationToken ct, bool yaIniciado)
    {
        var espera = TimeSpan.FromSeconds(Entorno.Entero("WVP_OFICIAL_ESPERA_SEG", 35, 1, 300));
        var limite = DateTime.UtcNow + espera;
        while (DateTime.UtcNow < limite && !ct.IsCancellationRequested)
        {
            if (await SondeoAsync(ct))
                return new { ok = true, iniciado = !yaIniciado, ya_iniciado = yaIniciado, estado = Estado };
            if (!_proceso.Activo)
                return Fallo($"El servidor oficial terminó antes de responder. {string.Join(" | ", _proceso.Log.TakeLast(3))}");
            try { await Task.Delay(500, ct); }
            catch (OperationCanceledException) { break; }
        }
        return Fallo($"El servidor oficial no respondió en {espera.TotalSeconds:0} s.");
    }

    private object Fallo(string mensaje)
    {
        _proceso.RegistrarError(mensaje);
        MarcarCaida(mensaje);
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

    public async Task<RespuestaProxy> ReProxyAsync(string metodo, string ruta, string consulta, string cuerpo, CancellationToken ct)
    {
        var relativa = (ruta ?? "").Trim('/');
        var metodoNormal = (metodo ?? "").ToUpperInvariant();
        var permitida = metodoNormal == "GET"
            ? RutasGet.Contains(relativa)
            : metodoNormal == "POST" && RutasPost.Contains(relativa);
        if (!permitida)
            return Json(404, new { error = "Ruta no permitida en el proxy del servidor oficial.", metodo = metodoNormal, ruta = relativa });
        if (metodoNormal == "POST" && Encoding.UTF8.GetByteCount(cuerpo) > MaxCuerpoProxy)
            return Json(413, new { error = "Cuerpo demasiado grande para el proxy (máximo 64 KiB)." });

        try
        {
            using var mensaje = new HttpRequestMessage(new HttpMethod(metodoNormal), relativa + consulta);
            if (metodoNormal == "POST")
                mensaje.Content = new StringContent(cuerpo.Length == 0 ? "{}" : cuerpo, Encoding.UTF8, "application/json");
            using var respuesta = await _http.SendAsync(mensaje, ct);
            var bytes = await respuesta.Content.ReadAsByteArrayAsync(ct);
            var tipo = respuesta.Content.Headers.ContentType?.ToString() ?? "application/json";
            lock (_gate)
            {
                _enLinea = true;
                _error = "";
                _ultimoSondeo = DateTimeOffset.UtcNow.ToString("O");
            }
            return new RespuestaProxy((int)respuesta.StatusCode, bytes, tipo);
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            MarcarCaida("Tiempo agotado en el proxy del servidor oficial.");
            return Json(504, new { error = "El servidor oficial no respondió a tiempo." });
        }
        catch (OperationCanceledException)
        {
            throw;
        }
        catch (Exception ex) when (ex is HttpRequestException or IOException)
        {
            MarcarCaida($"Servidor oficial no disponible en {Url}: {ex.Message}");
            return Json(502, new { error = "Servidor oficial (Python) no disponible.", detalle = ex.Message });
        }
    }

    private static RespuestaProxy Json(int estado, object cuerpo) =>
        new(estado, JsonSerializer.SerializeToUtf8Bytes(cuerpo, JsonWeb), "application/json; charset=utf-8");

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
        _http.Dispose();
    }
}

public static class BlockchainOficialEndpoints
{
    public static IEndpointRouteBuilder MapBlockchainOficialEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/oficial/estado", (BlockchainOficialModule oficial) => Results.Ok(oficial.Estado));
        endpoints.MapPost("/api/oficial/iniciar", async (BlockchainOficialModule oficial, CancellationToken ct) =>
            Results.Ok(await oficial.IniciarProcesoAsync(ct)));
        endpoints.MapPost("/api/oficial/detener", async (BlockchainOficialModule oficial, CancellationToken ct) =>
            Results.Ok(await oficial.DetenerProcesoAsync(ct)));

        endpoints.MapMethods("/api/oficial/{**ruta}", new[] { "GET", "POST" }, async (string? ruta, HttpRequest req,
            BlockchainOficialModule oficial, CancellationToken ct) =>
        {
            var cuerpo = "";
            if (HttpMethods.IsPost(req.Method))
            {
                using var lector = new StreamReader(req.Body, Encoding.UTF8);
                cuerpo = await lector.ReadToEndAsync(ct);
            }
            var respuesta = await oficial.ReProxyAsync(req.Method, ruta ?? "", req.QueryString.Value ?? "", cuerpo, ct);
            return new RespuestaProxyResultado(respuesta);
        });
        return endpoints;
    }
}

/// <summary>Devuelve al cliente el estado, tipo y bytes tal cual los dio el proxy Python.</summary>
public sealed class RespuestaProxyResultado(RespuestaProxy respuesta) : IResult
{
    public async Task ExecuteAsync(HttpContext httpContext)
    {
        httpContext.Response.StatusCode = respuesta.Estado;
        httpContext.Response.ContentType = respuesta.ContentType;
        await httpContext.Response.Body.WriteAsync(respuesta.Cuerpo, httpContext.RequestAborted);
    }
}
