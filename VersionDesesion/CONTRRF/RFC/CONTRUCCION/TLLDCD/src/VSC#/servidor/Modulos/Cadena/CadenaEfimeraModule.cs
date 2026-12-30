using System.Text.Json;
using System.Text.Json.Serialization;
using Visor3D.RedP2P;

namespace WoldVirtual.Servidor.Modulos.Cadena;

/// <summary>
/// Cadena efímera de túneles (WVP-CADENA-V1): usuario 1 crea su túnel y lanza su
/// señal firmada (génesis); usuario 2 se conecta al túnel del usuario 1, crea el
/// suyo y lanza su señal; usuario 3 se conecta al túnel del usuario 2, y así
/// sucesivamente. Cada eslabón verifica la firma ECDSA P-256 de la señal, exige
/// que <c>conectado_a</c> sea la URL de la cabeza actual y encadena el hash
/// anterior. Solo vive en memoria mientras el servidor esté encendido.
/// </summary>
public sealed class CadenaEfimeraModule
{
    private readonly CadenaEfimera _cadena = new();

    public CadenaEfimera Cadena => _cadena;

    public object Estado => _cadena.Estado();

    public object Resumen => _cadena.Resumen();

    public object Eslabones => new { total = _cadena.Total, eslabones = _cadena.Instantanea() };

    public object Verificar()
    {
        bool valida = _cadena.Verificar(out string motivo);
        EslabonCadenaEfimera? cabeza = _cadena.Cabeza;
        return new { valida, motivo, total = _cadena.Total, cabeza = cabeza?.Hash, cabeza_url = cabeza?.Url };
    }

    public (int Status, object Body) Registrar(AltaEslabonRequest? solicitud)
    {
        if (solicitud?.Senal is not JsonElement senalEl || senalEl.ValueKind != JsonValueKind.Object)
            return (400, new { ok = false, codigo = "senal_invalida", error = "Falta la señal firmada (senal)." });
        if (!SenalTunelPublicada.TryParse(senalEl, out SenalTunelPublicada? senal) || senal is null)
            return (400, new { ok = false, codigo = "senal_invalida", error = "Señal firmada inválida." });

        ResultadoCadena resultado = _cadena.Registrar(senal, solicitud.ConectadoA, solicitud.Alias);
        if (!resultado.Ok)
        {
            int status = resultado.Codigo is "padre_no_es_cabeza" or "padre_desconocido"
                or "padre_requerido" or "tunel_repetido" or "cadena_llena" ? 409 : 400;
            return (status, new
            {
                ok = false,
                codigo = resultado.Codigo,
                error = resultado.Error,
                cabeza_url = _cadena.Cabeza?.Url
            });
        }
        return (201, new
        {
            ok = true,
            eslabon = resultado.Eslabon,
            total = _cadena.Total,
            cabeza = _cadena.Cabeza?.Hash
        });
    }

    public bool Reiniciar() => _cadena.Reiniciar();
}

public sealed class AltaEslabonRequest
{
    [JsonPropertyName("senal")] public JsonElement? Senal { get; set; }
    [JsonPropertyName("conectado_a")] public string? ConectadoA { get; set; }
    [JsonPropertyName("alias")] public string? Alias { get; set; }
}

public static class CadenaEndpoints
{
    public static IEndpointRouteBuilder MapCadenaEndpoints(this IEndpointRouteBuilder endpoints)
    {
        endpoints.MapGet("/api/cadena/estado", (CadenaEfimeraModule cadena) => Results.Ok(cadena.Estado));
        endpoints.MapGet("/api/cadena/eslabones", (CadenaEfimeraModule cadena) => Results.Ok(cadena.Eslabones));
        endpoints.MapGet("/api/cadena/cabeza", (CadenaEfimeraModule cadena) =>
        {
            EslabonCadenaEfimera? cabeza = cadena.Cadena.Cabeza;
            return cabeza is null
                ? Results.NotFound(new { error = "La cadena efímera está vacía." })
                : Results.Ok(cabeza);
        });
        endpoints.MapGet("/api/cadena/eslabon/{indice:int}", (CadenaEfimeraModule cadena, int indice) =>
        {
            EslabonCadenaEfimera? eslabon = cadena.Cadena.Obtener(indice);
            return eslabon is null
                ? Results.NotFound(new { error = "Eslabón no encontrado." })
                : Results.Ok(eslabon);
        });
        endpoints.MapGet("/api/cadena/verificar", (CadenaEfimeraModule cadena) => Results.Ok(cadena.Verificar()));
        endpoints.MapPost("/api/cadena/eslabon", (CadenaEfimeraModule cadena, AltaEslabonRequest? solicitud) =>
        {
            var (status, body) = cadena.Registrar(solicitud);
            return Results.Json(body, statusCode: status);
        });
        endpoints.MapPost("/api/cadena/reiniciar", (CadenaEfimeraModule cadena) =>
        {
            cadena.Reiniciar();
            return Results.Ok(new { ok = true, total = cadena.Cadena.Total });
        });
        return endpoints;
    }
}
