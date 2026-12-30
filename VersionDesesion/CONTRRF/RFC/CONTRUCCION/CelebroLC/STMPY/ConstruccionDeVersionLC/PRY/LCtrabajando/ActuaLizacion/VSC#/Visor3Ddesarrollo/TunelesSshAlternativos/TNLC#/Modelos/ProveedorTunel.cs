#nullable enable
using System;

namespace Visor3D.Tuneles.Rotacion
{
    /// <summary>Familia técnica del proveedor. Determina cómo se lanza y cómo se rotula en la UI.</summary>
    public enum TipoProveedor
    {
        /// <summary>Cloudflare Quick Tunnel (cloudflared, HTTPS sin página de advertencia).</summary>
        Cloudflare,

        /// <summary>Túnel sobre OpenSSH (srv.us, Pinggy, localhost.run, serveo).</summary>
        Ssh,

        /// <summary>Agente propio con binario y cuenta (zrok, Tailscale).</summary>
        Agente,

        /// <summary>Infraestructura propia (frp / Pangolin en VPS).</summary>
        Autoalojado
    }

    /// <summary>
    /// Definición inmutable de un proveedor de túnel y de su política de rotación.
    ///
    /// Es la única fuente de verdad del catálogo de este prototipo. En la integración con el
    /// visor se puede sustituir por <c>Visor3D.RedP2P.ProveedorTunel</c> más una tabla de
    /// políticas (<see cref="VidaMaxima"/>, <see cref="RenovarAntes"/>, cuarentena).
    /// </summary>
    public sealed record ProveedorTunel(
        string Clave,
        string Nombre,
        TipoProveedor Tipo,
        string? Ejecutable,
        string PlantillaArgs,
        string PatronUrl,
        int TimeoutMs = 25_000,
        TimeSpan? VidaMaxima = null,
        TimeSpan? RenovarAntes = null,
        int UmbralFallos = 3,
        TimeSpan? Cuarentena = null)
    {
        /// <summary>Duración de cuarentena efectiva (10 min por defecto).</summary>
        public TimeSpan CuarentenaEfectiva => Cuarentena ?? TimeSpan.FromMinutes(10);

        /// <summary>Margen de renovación efectivo (5 min por defecto).</summary>
        public TimeSpan RenovarAntesEfectivo => RenovarAntes ?? TimeSpan.FromMinutes(5);

        /// <summary>True si el proveedor no es Cloudflare: la UI debe mostrar «modo degradado».</summary>
        public bool EsDegradado => Tipo != TipoProveedor.Cloudflare;
    }
}
