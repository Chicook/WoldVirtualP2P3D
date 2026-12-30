using System.Text.Json;
using System.Text.Json.Serialization;
using Visor3D.RedP2P;
using WoldVirtual.Servidor.Modulos.Blockchain;
using WoldVirtual.Servidor.Modulos.BlockchainOficial;
using WoldVirtual.Servidor.Modulos.Cadena;
using WoldVirtual.Servidor.Modulos.Chat;
using WoldVirtual.Servidor.Modulos.Comun;
using WoldVirtual.Servidor.Modulos.Dao;
using WoldVirtual.Servidor.Modulos.Lucia;
using WoldVirtual.Servidor.Modulos.Orquestador;
using WoldVirtual.Servidor.Modulos.Psnrl;
using WoldVirtual.Servidor.Modulos.Red;
using WoldVirtual.Servidor.Modulos.Sesiones;
using WoldVirtual.Servidor.Modulos.Tuneles;

namespace WoldVirtual.Servidor.Modulos.Ipc;

/// <summary>
/// Canal local por archivos (<c>requests/*.req</c> → <c>responses/*.res</c>) para que
/// Godot hable con el servidor unificado sin abrir un socket de loopback. Cubre las
/// rutas del servidor C# (salud, cadena local, DAO, sesiones P2P, túnel) y las del
/// cableado Python (LucIA, blockchain oficial, PSNRL, orquestador) más red y chat.
/// </summary>
public sealed class PuenteArchivosModule(
    BlockchainModule blockchain, DaoModule dao, TunnelModule tunnel, SesionModule sesiones,
    LuciaModule lucia, BlockchainOficialModule oficial, PsnrlModule psnrl,
    OrquestadorModule orquestador, RedModule red, ChatModule chat, CadenaEfimeraModule cadena)
{
    private static readonly JsonSerializerOptions JsonOptions = new(JsonSerializerDefaults.Web)
    {
        PropertyNameCaseInsensitive = true
    };

    private readonly object _gate = new();
    private readonly string _root = Environment.GetEnvironmentVariable("WVP_IPC_DIR") is { Length: > 0 } configured
        ? Path.GetFullPath(configured)
        : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "WoldVirtualP2P3D", WoldVirtual.Servidor.VersionInfo.DataDirVersion, "ipc");
    private CancellationTokenSource? _stop;
    private Task? _worker;

    public string Root => _root;
    public bool Activo { get { lock (_gate) return _stop is not null; } }

    public Task StartAsync(CancellationToken applicationStopping)
    {
        Directory.CreateDirectory(Path.Combine(_root, "requests"));
        Directory.CreateDirectory(Path.Combine(_root, "responses"));
        _stop = CancellationTokenSource.CreateLinkedTokenSource(applicationStopping);
        _worker = Task.Run(() => ProcessLoopAsync(_stop.Token));
        Console.WriteLine($"[ipc] Puente local por archivos activo: {_root}");
        return Task.CompletedTask;
    }

    public async Task StopAsync()
    {
        CancellationTokenSource? stop;
        Task? worker;
        lock (_gate)
        {
            stop = _stop;
            worker = _worker;
            _stop = null;
            _worker = null;
        }
        if (stop is null) return;
        stop.Cancel();
        if (worker is not null)
        {
            try { await worker.WaitAsync(TimeSpan.FromSeconds(2)); }
            catch (Exception ex) { Console.WriteLine($"[ipc] catch StopAsync: {ex.GetType().Name}: {ex.Message}"); }
        }
        stop.Dispose();
    }

    private async Task ProcessLoopAsync(CancellationToken ct)
    {
        var inbox = Path.Combine(_root, "requests");
        while (!ct.IsCancellationRequested)
        {
            var didWork = false;
            foreach (var file in Directory.EnumerateFiles(inbox, "*.req"))
            {
                if (ct.IsCancellationRequested) break;
                didWork = true;
                await ProcessFileAsync(file, ct);
            }
            if (!didWork)
            {
                try { await Task.Delay(35, ct); }
                catch (OperationCanceledException) when (ct.IsCancellationRequested) { break; }
            }
        }
    }

    private async Task ProcessFileAsync(string path, CancellationToken ct)
    {
        BridgeRequest? request = null;
        try
        {
            var json = await File.ReadAllTextAsync(path, ct);
            request = JsonSerializer.Deserialize<BridgeRequest>(json, JsonOptions);
            if (request is null || !IsSafeId(request.Id)) throw new InvalidDataException("Solicitud IPC inválida.");
            var (status, body) = await DispatchAsync(request, ct);
            var responsePath = Path.Combine(_root, "responses", request.Id + ".res");
            var tempPath = responsePath + ".tmp";
            var responseBytes = JsonSerializer.SerializeToUtf8Bytes(new BridgeResponse(request.Id, status, body), JsonOptions);
            await File.WriteAllBytesAsync(tempPath, responseBytes, ct);
            try
            {
                File.Move(tempPath, responsePath, overwrite: true);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[ipc] catch mover respuesta: {ex.GetType().Name}: {ex.Message}");
                File.Copy(tempPath, responsePath, overwrite: true);
                try { File.Delete(tempPath); } catch (Exception borrado) { Console.WriteLine($"[ipc] catch respuesta: {borrado.GetType().Name}: {borrado.Message}"); }
            }
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            if (request is not null && !string.IsNullOrWhiteSpace(request.Id) && IsSafeId(request.Id))
            {
                var responsePath = Path.Combine(_root, "responses", request.Id + ".res");
                await File.WriteAllTextAsync(responsePath, JsonSerializer.Serialize(new BridgeResponse(request.Id, 500, new { error = ex.Message }), JsonOptions), ct);
            }
            Console.Error.WriteLine($"[ipc] Solicitud fallida: {ex.Message}");
        }
        finally { try { File.Delete(path); } catch (Exception ex) { Console.WriteLine($"[ipc] catch peticion: {ex.GetType().Name}: {ex.Message}"); } }
    }

    private async Task<(int Status, object Body)> DispatchAsync(BridgeRequest request, CancellationToken ct)
    {
        var path = request.Path.Split('?', 2)[0];
        var method = request.Method.ToUpperInvariant();
        var payload = request.Body.ValueKind == JsonValueKind.Object ? request.Body : default;
        string? Get(string key) => payload.ValueKind == JsonValueKind.Object && payload.TryGetProperty(key, out var value)
            ? value.ValueKind == JsonValueKind.String ? value.GetString() : value.ValueKind is JsonValueKind.Null or JsonValueKind.Undefined ? null : value.ToString()
            : null;
        int GetInt(string key) => payload.ValueKind == JsonValueKind.Object && payload.TryGetProperty(key, out var value) && value.TryGetInt32(out var numero) ? numero : 0;

        // ---------------------------------------------------------------- salud
        if (method == "GET" && path == "/api/health")
            return (200, ResumenServidor.Construir(blockchain, dao, tunnel, sesiones, lucia, oficial, psnrl, orquestador, red, chat, this, cadena));

        // -------------------------------------------------- cadena local C#
        if (method == "GET" && path == "/api/blockchain/status") return (200, blockchain.Estado);
        if (method == "GET" && path == "/api/blockchain/blocks") return (200, await blockchain.ObtenerAsync(ct));
        if (method == "POST" && path == "/api/blockchain/mine")
        {
            var data = (Get("data") ?? "").Trim();
            if (data.Length is < 1 or > 512) return (400, new { error = "data debe tener entre 1 y 512 caracteres" });
            return (200, await blockchain.MinarAsync(data, ct));
        }

        // ------------------------------------------- túnel y sesiones P2P C#
        if (method == "GET" && path == "/api/tunnel/status") return (200, tunnel.Estado);
        if (method == "GET" && path == "/api/sesiones") return (200, sesiones.Listar());
        if (method == "POST" && path == "/api/sesiones")
        {
            var epoch = GetInt("epoch");
            var alta = new AltaSesion(
                Get("peer_id"), Get("alias"), GetInt("isla"), Get("region"),
                Get("url"), Get("invitacion"), GetInt("max_peers"), GetInt("conexiones"),
                epoch > 0 ? epoch : 1, Get("nonce"));
            var resultado = sesiones.Alta(alta);
            return resultado.Estado switch
            {
                EstadoAlta.Ok => (201, (object)resultado.Sesion!),
                EstadoAlta.Conflicto => (409, (object)new { error = resultado.Mensaje }),
                _ => (400, (object)new { error = resultado.Mensaje })
            };
        }
        const string sesionPrefix = "/api/sesiones/";
        if (method == "POST" && path.StartsWith(sesionPrefix, StringComparison.Ordinal) &&
            path.EndsWith("/latido", StringComparison.Ordinal))
        {
            var id = Uri.UnescapeDataString(path[sesionPrefix.Length..^"/latido".Length]);
            return sesiones.Latido(id, Get("secreto")) ? (200, new { activo = true }) : (404, new { activo = false });
        }
        if (method == "DELETE" && path.StartsWith(sesionPrefix, StringComparison.Ordinal))
        {
            var id = Uri.UnescapeDataString(path[sesionPrefix.Length..]);
            return sesiones.Baja(id, Get("secreto")) ? (200, new { eliminado = true }) : (403, new { eliminado = false });
        }

        // ------------------------------------------------------ presencia DAO
        if (method == "POST" && path == "/api/session/connect")
        {
            var nick = (Get("nick") ?? "").Trim();
            if (nick.Length is < 2 or > 24 || nick.Any(char.IsControl)) return (400, new { error = "El nick debe tener entre 2 y 24 caracteres." });
            return (200, new { conectado = true, token = dao.Conectar(nick), anfitrion = "LucIA", siguiente = "elegir_avatar" });
        }
        if (method == "POST" && path == "/api/dao/register")
        {
            var nick = (Get("nick") ?? "").Trim();
            var avatar = (Get("avatar") ?? "").Trim();
            var token = (Get("token") ?? "").Trim();
            if (string.IsNullOrWhiteSpace(token) || nick.Length is < 2 or > 24 || avatar.Length is < 1 or > 48)
                return (400, new { error = "Falta conexión, nick o avatar." });
            try { return (200, new { registrado = true, miembro = await dao.RegistrarAsync(token, nick, avatar, ct) }); }
            catch (InvalidOperationException ex) { return (409, new { error = ex.Message }); }
        }
        if (method == "GET" && path == "/api/dao/members") return (200, dao.OnlineMembers());
        if (method == "POST" && path == "/api/dao/heartbeat")
            return dao.Heartbeat(Get("id") ?? "") ? (200, new { activo = true }) : (404, new { activo = false });
        const string memberPrefix = "/api/dao/members/";
        if (method == "DELETE" && path.StartsWith(memberPrefix, StringComparison.Ordinal))
        {
            var id = Uri.UnescapeDataString(path[memberPrefix.Length..]);
            return dao.Desconectar(id) ? (200, new { eliminado = true }) : (404, new { eliminado = false });
        }

        // ------------------------------------------------- cerebro LucIA Python
        if (method == "GET" && path == "/api/lucia/estado") return (200, lucia.Estado);
        if (method == "POST" && path == "/api/lucia/ping") return (200, await lucia.ProvocarPingAsync(ct));
        if (method == "POST" && path == "/api/lucia/iniciar") return (200, await lucia.IniciarProcesoAsync(ct));
        if (method == "POST" && path == "/api/lucia/detener") return (200, await lucia.DetenerProcesoAsync(ct));
        if (method == "POST" && path == "/api/lucia/consultar")
        {
            var texto = (Get("texto") ?? "").Trim();
            if (texto.Length is < 1 or > 4000) return (400, new { error = "texto debe tener entre 1 y 4000 caracteres" });
            var pedido = GetInt("timeout_seg");
            var segundos = Math.Clamp(pedido > 0 ? pedido : Entorno.Entero("WVP_LUCIA_TIMEOUT_SEG", 120, 5, 600), 5, 600);
            var resultado = await lucia.ConsultarAsync(texto, TimeSpan.FromSeconds(segundos), null, ct);
            return (resultado.Ok ? 200 : 503, resultado.AJson());
        }

        // -------------------------------------- blockchain oficial Python
        if (path.StartsWith("/api/oficial/", StringComparison.Ordinal))
        {
            var resto = path["/api/oficial/".Length..];
            if (method == "GET" && resto == "estado") return (200, oficial.Estado);
            if (method == "POST" && resto == "iniciar") return (200, await oficial.IniciarProcesoAsync(ct));
            if (method == "POST" && resto == "detener") return (200, await oficial.DetenerProcesoAsync(ct));
            if (method is not ("GET" or "POST")) return (405, new { error = "Método no permitido." });
            var cuerpo = request.Body.ValueKind is JsonValueKind.Object or JsonValueKind.Array ? request.Body.GetRawText() : "";
            var respuesta = await oficial.ReProxyAsync(method, resto, "", cuerpo, ct);
            return (respuesta.Estado, CuerpoDeRespuesta(respuesta));
        }

        // ------------------------------------------------ PSNRL efímero Python
        if (method == "GET" && path == "/api/psnrl/estado") return (200, await psnrl.EstadoVivoAsync(ct));
        if (method == "POST" && path == "/api/psnrl/activar") return (200, await psnrl.ActivarAsync(Get("sesion_id"), Get("modelo"), ct));
        if (method == "POST" && path == "/api/psnrl/cerrar")
        {
            var extra = payload.ValueKind == JsonValueKind.Object && payload.TryGetProperty("extra", out var extraEl) && extraEl.ValueKind == JsonValueKind.Object
                ? extraEl.GetRawText() : null;
            return (200, await psnrl.CerrarAsync(Get("motivo"), Get("sesion_id"), extra, ct));
        }

        // -------------------------------------------- orquestador mainLCSTM
        if (method == "GET" && path == "/api/orquestador/estado") return (200, await orquestador.EstadoVivoAsync(ct));
        if (method == "GET" && path == "/api/orquestador/capacidades") return (200, await orquestador.CapacidadesAsync(ct));
        if (method == "POST" && path == "/api/orquestador/detectar")
        {
            var texto = (Get("texto") ?? "").Trim();
            if (texto.Length is < 1 or > 2000) return (400, new { error = "texto debe tener entre 1 y 2000 caracteres" });
            return (200, await orquestador.DetectarAsync(texto, ct));
        }
        if (method == "POST" && path == "/api/orquestador/comando")
        {
            if (!Entorno.Booleano("WVP_PERMITIR_COMANDOS_RFPRMN"))
                return (403, new { ok = false, error = "Comandos RFPRMN desactivados. Exporta WVP_PERMITIR_COMANDOS_RFPRMN=1 para habilitarlos." });
            var texto = (Get("texto") ?? "").Trim();
            if (texto.Length is < 1 or > 2000) return (400, new { error = "texto debe tener entre 1 y 2000 caracteres" });
            return (200, await orquestador.AtenderAsync(texto, ct));
        }

        // ------------------------------------------------- tabla de puertos C#
        if (method == "GET" && path == "/api/red/puertos") return (200, red.Puertos);

        // ------------------------------------------------------- relay de chat
        if (method == "GET" && path == "/api/chat/estado") return (200, chat.Estado);
        if (method == "POST" && path == "/api/chat/iniciar")
        {
            var puerto = GetInt("puerto");
            if (puerto <= 0) puerto = Entorno.Puerto("WVP_CHAT_PUERTO", ConfigRed.PuertoChatInstancia);
            return (200, chat.Iniciar(puerto, Get("token")));
        }
        if (method == "POST" && path == "/api/chat/detener") return (200, chat.Detener());

        // ------------------------------------------- cadena efímera de túneles
        if (method == "GET" && path == "/api/cadena/estado") return (200, cadena.Estado);
        if (method == "GET" && path == "/api/cadena/eslabones") return (200, cadena.Eslabones);
        if (method == "GET" && path == "/api/cadena/verificar") return (200, cadena.Verificar());
        if (method == "GET" && path == "/api/cadena/cabeza")
        {
            var cabeza = cadena.Cadena.Cabeza;
            return cabeza is null
                ? (404, (object)new { error = "La cadena efímera está vacía." })
                : (200, (object)cabeza);
        }
        const string eslabonPrefix = "/api/cadena/eslabon/";
        if (method == "GET" && path.StartsWith(eslabonPrefix, StringComparison.Ordinal) &&
            int.TryParse(path[eslabonPrefix.Length..], out var indiceEslabon))
        {
            var eslabon = cadena.Cadena.Obtener(indiceEslabon);
            return eslabon is null
                ? (404, (object)new { error = "Eslabón no encontrado." })
                : (200, (object)eslabon);
        }
        if (method == "POST" && path == "/api/cadena/eslabon")
        {
            var solicitud = new AltaEslabonRequest
            {
                Senal = payload.ValueKind == JsonValueKind.Object && payload.TryGetProperty("senal", out var senalEl)
                    ? senalEl.Clone() : null,
                ConectadoA = Get("conectado_a"),
                Alias = Get("alias")
            };
            var (status, body) = cadena.Registrar(solicitud);
            return (status, body);
        }
        if (method == "POST" && path == "/api/cadena/reiniciar")
        {
            cadena.Reiniciar();
            return (200, new { ok = true, total = cadena.Cadena.Total });
        }

        return (404, new { error = "Ruta local no disponible en el puente." });
    }

    private static object CuerpoDeRespuesta(RespuestaProxy respuesta)
    {
        if (respuesta.ContentType.Contains("json", StringComparison.OrdinalIgnoreCase))
        {
            try
            {
                using var documento = JsonDocument.Parse(respuesta.Cuerpo);
                return documento.RootElement.Clone();
            }
            catch (JsonException) { }
        }
        return new { binario = true, bytes = respuesta.Cuerpo.Length, content_type = respuesta.ContentType };
    }

    private sealed record BridgeRequest(string Id, string Method, string Path, JsonElement Body);
    private sealed record BridgeResponse(string Id, int Status, object Body);

    private static bool IsSafeId(string? value) => value is { Length: > 0 and <= 64 } &&
        value.All(character => char.IsAsciiLetterOrDigit(character) || character is '-' or '_');
}
