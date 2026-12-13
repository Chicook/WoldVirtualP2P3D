#nullable enable
using System;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>Estado de un proveedor dentro del rotador.</summary>
    public enum EstadoProveedor
    {
        /// <summary>Disponible para el siguiente intento.</summary>
        Disponible,

        /// <summary>Es el proveedor que tiene la URL publicada ahora mismo.</summary>
        Activo,

        /// <summary>Excluido temporalmente tras superar el umbral de fallos.</summary>
        Cuarentena
    }

    /// <summary>Resultado de una comprobación de salud contra la URL pública del túnel.</summary>
    /// <param name="Ok">True si el túnel responde y puede anunciarse.</param>
    /// <param name="Motivo">Causa legible: <c>ok</c>, <c>limite-429</c>, <c>timeout</c>…</param>
    /// <param name="CodigoHttp">Código HTTP observado, si lo hubo.</param>
    public sealed record ResultadoSalud(bool Ok, string Motivo, int? CodigoHttp);

    /// <summary>Evento auditable de cambio de proveedor o de renovación por tiempo.</summary>
    /// <param name="Hora">Instante UTC del evento.</param>
    /// <param name="ClaveAnterior">Proveedor que dejó de servir.</param>
    /// <param name="ClaveNueva">Proveedor que se intenta a continuación (o el mismo si se renueva).</param>
    /// <param name="Causa">Motivo observable del cambio.</param>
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
