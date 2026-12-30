using System;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Réplica firmada por origen del estado del mundo. Cada nodo conserva la
    /// versión más reciente de cada propietario; así las copias no se pisan
    /// entre usuarios y pueden circular por los pares aunque el creador se vaya.
    /// </summary>
    public sealed class ReplicaEstadoMundo
    {
        public string Origen { get; set; } = "";
        public long Version { get; set; }
        public string Huella { get; set; } = "";
        public string CapturadoUtc { get; set; } = "";
        public string Json { get; set; } = "";

        public ReplicaEstadoMundo Clonar() => new()
        {
            Origen = Origen,
            Version = Version,
            Huella = Huella,
            CapturadoUtc = CapturadoUtc,
            Json = Json
        };
    }
}
