using System;
using System.IO;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Seguridad.Blindaje
{
    /// <summary>Entrada rechazada por superar un límite de tamaño, formato o profundidad.</summary>
    public sealed class EntradaInvalidaException : Exception
    {
        public EntradaInvalidaException(string mensaje) : base(mensaje) { }
    }

    /// <summary>
    /// Unique limits for HTTP bodies, JSON, lists and network fields. Prevents
    /// a local or remote request from exhausting memory or amplifying work.
    /// </summary>
    /// <remarks>
    /// Spanish: Límites únicos para cuerpos HTTP, JSON, listas y campos de red. Evita que
    /// una petición local o remota agote memoria o amplifique trabajo.
    /// 
    /// English: Unique limits for HTTP bodies, JSON, lists and network fields. Prevents
    /// a local or remote request from exhausting memory or amplifying work.
    /// </remarks>
    public static class LimitesEntrada
    {
        public const int MaxCuerpoApi = 64 * 1024;
        public const int MaxCuerpoControlP2P = 32 * 1024;
        public const int MaxCuerpoPresencia = 16 * 1024;
        public const int MaxRespuestaProxy = 256 * 1024;
        public const int MaxProfundidadJson = 16;
        public const int MaxCabeceraHttp = 32 * 1024;
        public const int MaxUrl = 2048;
        public const int MaxRutaWeb = 1024;
        public const int MaxToken = 256;
        public const int MaxNombre = 128;
        public const int MaxTexto = 4096;
        public const int MaxPares = 256;
        public const int MaxPresencias = 256;
        public const int MaxReplicas = 256;
        public const int MaxReplicaJson = 64 * 1024;
        public const int MaxSenales = 256;
        public const int MaxDescargaActualizacion = 1536 * 1024 * 1024; // 1,5 GiB
        public const int MaxEntradasZip = 20000;
        public const long MaxBytesZip = 2L * 1024 * 1024 * 1024;

        public static JsonDocumentOptions OpcionesJson => new()
        {
            MaxDepth = MaxProfundidadJson,
            AllowTrailingCommas = false,
            CommentHandling = JsonCommentHandling.Disallow
        };

        public static string Recortar(string? valor, int maximo)
        {
            if (string.IsNullOrEmpty(valor)) return string.Empty;
            string limpio = valor.Trim();
            if (maximo <= 0) return string.Empty;
            return limpio.Length <= maximo ? limpio : limpio[..maximo];
        }

        public static bool SuperaLimite(int cantidad, int maximo) => cantidad > maximo;

        public static JsonDocument ParsearJson(string? json, int maxBytes = MaxCuerpoApi)
        {
            if (string.IsNullOrWhiteSpace(json))
                throw new EntradaInvalidaException("JSON vacío.");
            int bytes = Encoding.UTF8.GetByteCount(json);
            if (bytes > maxBytes)
                throw new EntradaInvalidaException($"JSON supera el límite de {maxBytes} bytes.");
            try
            {
                return JsonDocument.Parse(json, OpcionesJson);
            }
            catch (JsonException ex)
            {
                throw new EntradaInvalidaException("JSON mal formado: " + ex.Message);
            }
        }

        /// <summary>Lee un stream de red con cota estricta de bytes.</summary>
        public static async Task<byte[]> LeerBytesAsync(
            Stream origen, int maxBytes, CancellationToken ct = default)
        {
            ArgumentNullException.ThrowIfNull(origen);
            if (maxBytes <= 0) throw new ArgumentOutOfRangeException(nameof(maxBytes));

            using var ms = new MemoryStream(Math.Min(maxBytes, 8192));
            byte[] buffer = new byte[Math.Min(8192, maxBytes)];
            int total = 0;
            while (true)
            {
                int leidos = await origen.ReadAsync(buffer.AsMemory(0, buffer.Length), ct).ConfigureAwait(false);
                if (leidos <= 0) break;
                total += leidos;
                if (total > maxBytes)
                    throw new EntradaInvalidaException($"Cuerpo supera el límite de {maxBytes} bytes.");
                ms.Write(buffer, 0, leidos);
            }
            return ms.ToArray();
        }

        public static async Task<string> LeerTextoAsync(
            Stream origen, int maxBytes, CancellationToken ct = default)
        {
            byte[] bytes = await LeerBytesAsync(origen, maxBytes, ct).ConfigureAwait(false);
            return Encoding.UTF8.GetString(bytes);
        }

        /// <summary>Lee como máximo <paramref name="maxBytes"/> de una respuesta HTTP.</summary>
        public static async Task<string> LeerRespuestaAsync(
            HttpContent contenido, int maxBytes, CancellationToken ct = default)
        {
            if (contenido == null) return string.Empty;
            await using var stream = await contenido.ReadAsStreamAsync(ct).ConfigureAwait(false);
            return await LeerTextoAsync(stream, maxBytes, ct).ConfigureAwait(false);
        }

        public static async Task<byte[]> LeerRespuestaBytesAsync(
            HttpContent contenido, int maxBytes, CancellationToken ct = default)
        {
            if (contenido == null) return Array.Empty<byte>();
            await using var stream = await contenido.ReadAsStreamAsync(ct).ConfigureAwait(false);
            return await LeerBytesAsync(stream, maxBytes, ct).ConfigureAwait(false);
        }

        public static string LeerTextoAcotado(Stream origen, int maxBytes)
        {
            byte[] bytes = LeerBytesAcotados(origen, maxBytes);
            return Encoding.UTF8.GetString(bytes);
        }

        public static byte[] LeerBytesAcotados(Stream origen, int maxBytes)
        {
            ArgumentNullException.ThrowIfNull(origen);
            if (maxBytes <= 0) throw new ArgumentOutOfRangeException(nameof(maxBytes));
            using var ms = new MemoryStream(Math.Min(maxBytes, 4096));
            byte[] buffer = new byte[Math.Min(4096, maxBytes)];
            int total = 0;
            while (true)
            {
                int leidos = origen.Read(buffer, 0, buffer.Length);
                if (leidos <= 0) break;
                total += leidos;
                if (total > maxBytes)
                    throw new EntradaInvalidaException($"Stream supera el límite de {maxBytes} bytes.");
                ms.Write(buffer, 0, leidos);
            }
            return ms.ToArray();
        }

        public static bool EsObjetoJson(JsonElement elemento) =>
            elemento.ValueKind == JsonValueKind.Object;
    }
}
