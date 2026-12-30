using System.Diagnostics;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;

namespace WoldVirtual.Servidor.Modulos.Lucia;

public sealed record PingLucia(bool Ok, double LatenciaMs, string Modelo, int Protocolo, string Hola, string Error);

public sealed record ResultadoLucia(bool Ok, string Texto, string Modelo, string Error, int Eventos, IReadOnlyList<string> Tipos)
{
    public object AJson() => new
    {
        ok = Ok,
        texto = Texto,
        modelo = Modelo,
        error = Error,
        eventos = Eventos,
        tipos = Tipos
    };
}

/// <summary>Cliente TCP NDJSON del puente LucIA (<c>servidor_lucia.py</c>).</summary>
public static class PuenteLuciaCliente
{
    private static readonly UTF8Encoding Utf8SinBom = new(false);

    public static async Task<PingLucia> PingAsync(int puerto, CancellationToken ct)
    {
        var reloj = Stopwatch.StartNew();
        try
        {
            using var limite = CancellationTokenSource.CreateLinkedTokenSource(ct);
            limite.CancelAfter(TimeSpan.FromSeconds(2));
            using var tcp = new TcpClient();
            await tcp.ConnectAsync(IPAddress.Loopback, puerto, limite.Token);
            using var red = tcp.GetStream();
            using var lector = new StreamReader(red, Utf8SinBom, false, 4096, leaveOpen: true);

            var saludo = await lector.ReadLineAsync(limite.Token);
            if (string.IsNullOrWhiteSpace(saludo))
                return new PingLucia(false, reloj.Elapsed.TotalMilliseconds, "", 0, "", "El puente cerró sin saludo.");
            using var documentoSaludo = JsonDocument.Parse(saludo);
            var hola = documentoSaludo.RootElement;
            if (Comun.JsonUtil.Texto(hola, "tipo") != "hola")
                return new PingLucia(false, reloj.Elapsed.TotalMilliseconds, "", 0, Recortar(saludo), "Saludo inesperado del puente LucIA.");

            var modelo = Comun.JsonUtil.Texto(hola, "modelo") ?? "";
            var protocolo = Comun.JsonUtil.Entero(hola, "protocolo");
            await EnviarAsync(red, new { tipo = "ping" }, limite.Token);
            var linea = await lector.ReadLineAsync(limite.Token);
            if (string.IsNullOrWhiteSpace(linea))
                return new PingLucia(false, reloj.Elapsed.TotalMilliseconds, modelo, protocolo, Recortar(saludo), "Sin respuesta al ping.");
            using var documento = JsonDocument.Parse(linea);
            return Comun.JsonUtil.Texto(documento.RootElement, "tipo") == "pong"
                ? new PingLucia(true, reloj.Elapsed.TotalMilliseconds, modelo, protocolo, Recortar(saludo), "")
                : new PingLucia(false, reloj.Elapsed.TotalMilliseconds, modelo, protocolo, Recortar(saludo), $"Respuesta inesperada: {Recortar(linea)}");
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            return new PingLucia(false, reloj.Elapsed.TotalMilliseconds, "", 0, "", $"Tiempo agotado conectando a 127.0.0.1:{puerto}.");
        }
        catch (OperationCanceledException)
        {
            throw;
        }
        catch (Exception ex) when (ex is SocketException or IOException or JsonException)
        {
            return new PingLucia(false, reloj.Elapsed.TotalMilliseconds, "", 0, "", $"Puente LucIA no disponible en 127.0.0.1:{puerto}: {ex.Message}");
        }
    }

    public static async Task<ResultadoLucia> ConsultarAsync(int puerto, string texto, TimeSpan timeout,
        Func<JsonElement, Task>? alEvento, CancellationToken ct)
    {
        var tipos = new List<string>();
        try
        {
            using var limite = CancellationTokenSource.CreateLinkedTokenSource(ct);
            limite.CancelAfter(timeout);
            using var tcp = new TcpClient();
            await tcp.ConnectAsync(IPAddress.Loopback, puerto, limite.Token);
            using var red = tcp.GetStream();
            using var lector = new StreamReader(red, Utf8SinBom, false, 4096, leaveOpen: true);

            var saludo = await lector.ReadLineAsync(limite.Token);
            if (string.IsNullOrWhiteSpace(saludo))
                return new ResultadoLucia(false, "", "", "El puente cerró sin saludo.", 0, tipos);
            using (var documentoSaludo = JsonDocument.Parse(saludo))
            {
                if (Comun.JsonUtil.Texto(documentoSaludo.RootElement, "tipo") != "hola")
                    return new ResultadoLucia(false, "", "", "Saludo inesperado del puente LucIA.", 0, tipos);
            }

            await EnviarAsync(red, new { tipo = "consulta", texto }, limite.Token);
            while (true)
            {
                var linea = await lector.ReadLineAsync(limite.Token);
                if (linea is null)
                    return new ResultadoLucia(false, "", "", "El puente cerró la conexión antes de 'fin'.", tipos.Count, tipos);
                if (string.IsNullOrWhiteSpace(linea)) continue;

                JsonElement evento;
                using (var documento = JsonDocument.Parse(linea))
                    evento = documento.RootElement.Clone();
                var tipo = Comun.JsonUtil.Texto(evento, "tipo") ?? "evento";
                tipos.Add(tipo);
                if (alEvento is not null) await alEvento(evento);

                if (tipo == "fin")
                {
                    return new ResultadoLucia(true,
                        Comun.JsonUtil.Texto(evento, "texto") ?? "",
                        Comun.JsonUtil.Texto(evento, "modelo") ?? "",
                        "", tipos.Count, tipos);
                }
                if (tipo == "error")
                {
                    var mensaje = Comun.JsonUtil.Texto(evento, "mensaje") ?? Comun.JsonUtil.Texto(evento, "error")
                        ?? "Error del puente LucIA.";
                    return new ResultadoLucia(false, "", "", mensaje, tipos.Count, tipos);
                }
            }
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            return new ResultadoLucia(false, "", "", $"Tiempo agotado ({timeout.TotalSeconds:0} s) esperando la respuesta de LucIA.", tipos.Count, tipos);
        }
        catch (OperationCanceledException)
        {
            throw;
        }
        catch (Exception ex) when (ex is SocketException or IOException or JsonException)
        {
            return new ResultadoLucia(false, "", "", $"Fallo hablando con el puente LucIA: {ex.Message}", tipos.Count, tipos);
        }
    }

    private static async Task EnviarAsync(NetworkStream red, object mensaje, CancellationToken ct)
    {
        var bytes = JsonSerializer.SerializeToUtf8Bytes(mensaje);
        await red.WriteAsync(bytes, ct);
        await red.WriteAsync(new byte[] { (byte)'\n' }, ct);
        await red.FlushAsync(ct);
    }

    private static string Recortar(string texto) => texto.Length <= 200 ? texto : texto[..200] + "…";
}
