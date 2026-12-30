using System;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Señal encadenada firmada: la unidad de la cadena P2P. Cada nodo que abre su
    /// túnel emite una señal que apunta a la señal anterior (<see cref="PadreId"/>),
    /// de modo que los nodos quedan enlazados en un orden verificable sin servidor
    /// central (analogía: bloque enlazado de una cadena).
    ///
    /// Invariantes: <see cref="Id"/> es el SHA-256 de la forma canónica (sin firma) y
    /// <see cref="Firma"/> es la firma ECDSA-SHA256 (P-256) del emisor sobre esa misma
    /// forma canónica; cualquiera puede recomputar el Id y verificar la firma con la
    /// <see cref="ClavePublica"/> que viaja en la propia señal.
    /// </summary>
    /// <remarks>
    /// Spanish: Señal encadenada firmada. Id = SHA-256 de la forma canónica;
    /// Firma = ECDSA-SHA256 (P-256) del emisor sobre la misma forma canónica.
    /// 
    /// English: Signed chained signal. Id = SHA-256 of the canonical form;
    /// Firma = emitter's ECDSA-SHA256 (P-256) signature over the same canonical form.
    /// </remarks>
    public sealed class SenalP2P
    {
        /// <summary>Versión del formato de la señal (evoluciona sin romper la verificación).</summary>
        public int Formato { get; set; } = CadenaSenales.FormatoActual;

        /// <summary>SHA-256 hexadecimal de la forma canónica. Identifica la señal.</summary>
        public string Id { get; set; } = "";

        /// <summary>Id de la señal anterior (enlace de la cadena). Vacío = señal génesis.</summary>
        public string PadreId { get; set; } = "";

        /// <summary>Posición en la cadena (0 = génesis; padre.Secuencia + 1 en el resto).</summary>
        public long Secuencia { get; set; }

        /// <summary>URL pública del plano de control del emisor.</summary>
        public string Origen { get; set; } = "";

        /// <summary>Nombre del usuario emisor.</summary>
        public string Usuario { get; set; } = "";

        /// <summary>Instante de emisión en ISO-8601 UTC.</summary>
        public string EmitidaUtc { get; set; } = "";

        /// <summary>Instante de expiración (TTL) en ISO-8601 UTC.</summary>
        public string ExpiraUtc { get; set; } = "";

        /// <summary>Clave pública del emisor (SubjectPublicKeyInfo, Base64).</summary>
        public string ClavePublica { get; set; } = "";

        /// <summary>Firma ECDSA-SHA256 sobre la forma canónica (Base64).</summary>
        public string Firma { get; set; } = "";

        public SenalP2P Clonar() => new()
        {
            Formato = Formato,
            Id = Id,
            PadreId = PadreId,
            Secuencia = Secuencia,
            Origen = Origen,
            Usuario = Usuario,
            EmitidaUtc = EmitidaUtc,
            ExpiraUtc = ExpiraUtc,
            ClavePublica = ClavePublica,
            Firma = Firma
        };
    }
}
