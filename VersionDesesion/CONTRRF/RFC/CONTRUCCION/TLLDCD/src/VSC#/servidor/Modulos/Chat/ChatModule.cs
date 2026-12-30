using Visor3D.Chat;
using Visor3D.RedP2P;
using Visor3D.Seguridad.Blindaje;
using WoldVirtual.Servidor.Modulos.Comun;

namespace WoldVirtual.Servidor.Modulos.Chat;

/// <summary>
/// Anfitrión del relay de chat C# del visor (<see cref="ChatRelayServer"/>) dentro
/// del servidor unificado. Arranca solo si se pide por entorno
/// (<c>WVP_CHAT_RELAY=1</c> o <c>WVP_CHAT_PUERTO</c>) o por <c>POST /api/chat/iniciar</c>.
/// Sin token canónico escucha solo en loopback; con token exige la invitación.
/// </summary>
public sealed class ChatModule : IAsyncDisposable
{
    private readonly object _gate = new();
    private ChatRelayServer? _relay;
    private string _error = "";

    public object Estado
    {
        get
        {
            lock (_gate)
            {
                var relay = _relay;
                var activo = relay?.IsRunning == true;
                var conToken = activo && relay!.TokenSesion.Length > 0;
                return new
                {
                    activo,
                    puerto = activo ? relay!.Port : 0,
                    clientes = activo ? relay!.ClientCount : 0,
                    autorizado = conToken,
                    modo = !activo ? "detenido" : conToken ? "red-con-token" : "loopback",
                    auditoria_amenazas = AuditoriaBlindaje.TotalAmenazas,
                    error = _error
                };
            }
        }
    }

    public Task IniciarAsync(CancellationToken applicationStopping)
    {
        var activar = Entorno.Booleano("WVP_CHAT_RELAY") || Entorno.Texto("WVP_CHAT_PUERTO").Length > 0;
        if (activar)
        {
            var puerto = Entorno.Puerto("WVP_CHAT_PUERTO", ConfigRed.PuertoChatInstancia);
            var token = Entorno.Texto("WVP_CHAT_TOKEN");
            var resultado = Iniciar(puerto, token);
            Console.WriteLine($"[chat] Autostart solicitado: {System.Text.Json.JsonSerializer.Serialize(resultado)}");
        }
        else
        {
            Console.WriteLine("[chat] Relay en espera (define WVP_CHAT_RELAY=1 o WVP_CHAT_PUERTO, o usa POST /api/chat/iniciar).");
        }
        return Task.CompletedTask;
    }

    public object Iniciar(int puerto, string? token)
    {
        lock (_gate)
        {
            if (_relay?.IsRunning == true)
                return new { ok = true, ya_activo = true, estado = Estado };
            if (puerto is < 1024 or > 65535)
            {
                _error = "puerto fuera de rango (1024-65535).";
                return new { ok = false, error = _error, estado = Estado };
            }
            var limpio = (token ?? "").Trim();
            if (limpio.Length > 0 && SesionSegura.NormalizarTokenSesion(limpio) is null)
            {
                _error = "token no canónico: se exigen 32 hexadecimales minúsculas.";
                return new { ok = false, error = _error, estado = Estado };
            }

            _relay?.Dispose();
            _relay = null;
            _error = "";
            var relay = new ChatRelayServer();
            relay.Log += linea => Console.WriteLine($"[chat] {linea}");
            if (limpio.Length > 0) relay.TokenSesion = limpio;
            if (!relay.Start(puerto, 1))
            {
                relay.Dispose();
                _error = $"No se pudo abrir el puerto {puerto} del relay de chat.";
                return new { ok = false, error = _error, estado = Estado };
            }
            _relay = relay;
            return new { ok = true, estado = Estado };
        }
    }

    public object Detener()
    {
        lock (_gate)
        {
            _relay?.Stop();
            _relay?.Dispose();
            _relay = null;
            return new { ok = true, estado = Estado };
        }
    }

    public ValueTask DisposeAsync()
    {
        Detener();
        return ValueTask.CompletedTask;
    }
}

public sealed record ChatIniciarRequest(int? Puerto, string? Token);

public static class ChatEndpoints
{
    public static IEndpointRouteBuilder MapChatEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/chat/estado", (ChatModule chat) => Results.Ok(chat.Estado));
        endpoints.MapPost("/api/chat/iniciar", (ChatIniciarRequest? request, ChatModule chat) =>
        {
            var puerto = request?.Puerto is int pedido && pedido > 0
                ? pedido
                : Entorno.Puerto("WVP_CHAT_PUERTO", ConfigRed.PuertoChatInstancia);
            return Results.Ok(chat.Iniciar(puerto, request?.Token));
        });
        endpoints.MapPost("/api/chat/detener", (ChatModule chat) => Results.Ok(chat.Detener()));
        return endpoints;
    }
}
