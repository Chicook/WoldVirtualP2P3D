using System;

namespace Visor3D.RedP2P.Tuneles
{
    /// <summary>Estado de un proveedor dentro del rotador.</summary>
    public enum EstadoProveedor
    {
        Disponible,
        Activo,
        Cuarentena
    }

    /// <summary>Resultado de una comprobación de salud contra la URL pública del túnel.</summary>
    /// <param name="Ok">True si el túnel responde y puede anunciarse.</param>
    /// <param name="Motivo">Causa legible: <c>ok</c>, <c>limite-429</c>, <c>timeout</c>…</param>
    /// <param name="CodigoHttp">Código HTTP observado, si lo hubo.</param>
    /// <param name="RetryAfter">Cabecera <c>Retry-After</c> del 429/503, si vino y fue interpretable.</param>
    public sealed record ResultadoSalud(bool Ok, string Motivo, int? CodigoHttp, TimeSpan? RetryAfter = null);

    /// <summary>Evento auditable de cambio de proveedor o de renovación por tiempo.</summary>
    public sealed record EventoRotacion(
        DateTimeOffset Hora,
        string ClaveAnterior,
        string ClaveNueva,
        string Causa);

    /// <summary>Foto inmutable del estado de un proveedor para UI, logs y pruebas.</summary>
    public sealed record InstantaneaProveedor(
        string Clave,
        EstadoProveedor Estado,
        int FallosSeguidos,
        DateTimeOffset? CuarentenaHasta,
        int Rotaciones,
        DateTimeOffset? UltimoExito,
        string? UltimaCausa);
}