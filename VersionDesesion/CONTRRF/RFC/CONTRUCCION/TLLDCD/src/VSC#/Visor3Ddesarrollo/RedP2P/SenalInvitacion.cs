#nullable enable

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Señal de invitación de una sesión (plan DevDAO, fase F0.1).
    ///
    /// Es un registro ligero y firmado que cada nodo publica en su portal y
    /// re-emite a sus pares. Lleva la URL del mundo (túnel del motor 8911), la del
    /// portal, el anfitrión raíz, la invitación de la sesión y la lista de pares
    /// conocidos. La firma HMAC-SHA256 se calcula sobre los campos canónicos con
    /// el token de la sesión como secreto: un invitado que recibe el enlace puede
    /// verificar cualquier señal de la cadena sin servidor central.
    /// </summary>
    public sealed class SenalInvitacion
    {
        /// <summary>Versión del contrato de la señal.</summary>
        public const string VersionActual = "0.1.0";

        /// <summary>Vida por defecto. El latido la renueva antes de que expire.</summary>
        public const int TtlPorDefectoSegundos = 90;

        /// <summary>Margen de reloj aceptado al emitir (una señal del futuro no vale).</summary>
        private static readonly TimeSpan ToleranciaFuturo = TimeSpan.FromMinutes(5);

        public string NodoId { get; set; } = string.Empty;
        public string MundoId { get; set; } = string.Empty;
        public string UrlMundo { get; set; } = string.Empty;
        public string UrlPortal { get; set; } = string.Empty;
        public string AnfitrionRaiz { get; set; } = string.Empty;
        public string? Invitacion { get; set; }
        public List<string> Peers { get; set; } = new();
        public long Ttl { get; set; } = TtlPorDefectoSegundos;
        public string Version { get; set; } = VersionActual;
        public string Ts { get; set; } = DateTimeOffset.UtcNow.ToString("O", CultureInfo.InvariantCulture);
        public string Firma { get; set; } = string.Empty;

        /// <summary>Momento de emisión, o <see cref="DateTimeOffset.MinValue"/> si el sello no se entiende.</summary>
        [JsonIgnore]
        public DateTimeOffset Emitida =>
            DateTimeOffset.TryParse(Ts, CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out var d)
                ? d
                : DateTimeOffset.MinValue;

        /// <summary>Momento en que la señal deja de valer.</summary>
        [JsonIgnore]
        public DateTimeOffset Expira => Emitida + TimeSpan.FromSeconds(Math.Max(1, Ttl));

        /// <summary>
        /// True si la señal está dentro de su vida y no viene del futuro. Sin
        /// esto la cadena nunca poda los nodos que se han caído.
        /// </summary>
        public bool Viva(DateTimeOffset ahora) =>
            Emitida != DateTimeOffset.MinValue &&
            ahora < Expira &&
            Emitida <= ahora + ToleranciaFuturo;

        /// <summary>Texto estable que se firma. Los pares van ordenados para que el orden no altere la firma.</summary>
        public string CadenaCanonica()
        {
            string pares = string.Join(",", (Peers ?? new List<string>())
                .Where(p => !string.IsNullOrWhiteSpace(p))
                .Select(p => p.Trim().TrimEnd('/'))
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .OrderBy(p => p, StringComparer.OrdinalIgnoreCase));

            return string.Join("|", new[]
            {
                "wvp3d-senal-v1",
                NodoId, MundoId, UrlMundo, UrlPortal, AnfitrionRaiz,
                Invitacion ?? string.Empty,
                Ttl.ToString(CultureInfo.InvariantCulture),
                Version, Ts, pares
            });
        }

        /// <summary>Calcula la firma con el secreto de la sesión (el token de invitación).</summary>
        public static string CalcularFirma(SenalInvitacion senal, string secreto)
        {
            if (senal is null) throw new ArgumentNullException(nameof(senal));
            using var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(secreto ?? string.Empty));
            byte[] hash = hmac.ComputeHash(Encoding.UTF8.GetBytes(senal.CadenaCanonica()));
            return Convert.ToHexString(hash).ToLowerInvariant();
        }

        /// <summary>Firma la señal en el sitio.</summary>
        public void Firmar(string secreto) => Firma = CalcularFirma(this, secreto);

        /// <summary>
        /// Verifica la firma. Sin secreto no se puede verificar: en ese caso se
        /// rechaza (fail-closed), nunca se acepta una señal sin comprobar.
        /// </summary>
        public bool FirmaValida(string? secreto)
        {
            if (string.IsNullOrWhiteSpace(secreto) || string.IsNullOrWhiteSpace(Firma)) return false;
            string esperada = CalcularFirma(this, secreto);
            return CryptographicOperations.FixedTimeEquals(
                Encoding.ASCII.GetBytes(esperada),
                Encoding.ASCII.GetBytes(Firma.ToLowerInvariant()));
        }

        /// <summary>Serializa la señal. Las propiedades salen en camelCase (nodoId, mundoId...).</summary>
        public string ToJson(bool indentado = false) =>
            JsonSerializer.Serialize(this, new JsonSerializerOptions
            {
                WriteIndented = indentado,
                Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
            });

        /// <summary>
        /// Lee una señal emitida por otro nodo. Devuelve <c>null</c> si el JSON no
        /// es una señal (no lanza: llega de la red).
        /// </summary>
        public static SenalInvitacion? Leer(string? json)
        {
            if (string.IsNullOrWhiteSpace(json)) return null;
            try
            {
                var senal = JsonSerializer.Deserialize<SenalInvitacion>(json);
                if (senal is null || string.IsNullOrWhiteSpace(senal.NodoId)) return null;
                senal.Peers ??= new List<string>();
                return senal;
            }
            catch (JsonException)
            {
                return null;
            }
        }
    }
}
