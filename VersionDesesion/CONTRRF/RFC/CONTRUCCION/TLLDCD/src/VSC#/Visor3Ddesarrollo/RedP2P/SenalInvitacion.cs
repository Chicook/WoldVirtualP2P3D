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
        public string? ClavePublica { get; set; }
        public string? FirmaNodo { get; set; }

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

        /// <summary>Texto canónico v2 para firma asimétrica por nodo (sin exponer el token secreto).</summary>
        public string CadenaCanonicaNodo()
        {
            string pares = string.Join(",", (Peers ?? new List<string>())
                .Where(p => !string.IsNullOrWhiteSpace(p))
                .Select(p => p.Trim().TrimEnd('/'))
                .Distinct(StringComparer.OrdinalIgnoreCase)
                .OrderBy(p => p, StringComparer.OrdinalIgnoreCase));

            return string.Join("|", new[]
            {
                "wvp3d-senal-v2",
                NodoId, MundoId, UrlMundo, UrlPortal, AnfitrionRaiz,
                ClavePublica ?? string.Empty,
                Ttl.ToString(CultureInfo.InvariantCulture),
                Version, Ts, pares
            });
        }

        /// <summary>
        /// Firma la señal con la clave privada ECDSA P-256 del nodo emisor (CA4) y, si se
        /// aporta el secreto de malla, añade una etiqueta HMAC sin publicar el token en claro.
        /// </summary>
        public void FirmarConClaveNodo(ECDsa claveNodo, string? secretoMalla = null)
        {
            if (claveNodo is null) throw new ArgumentNullException(nameof(claveNodo));
            Invitacion = null;
            ClavePublica = Convert.ToBase64String(claveNodo.ExportSubjectPublicKeyInfo());
            byte[] firmaBytes = claveNodo.SignData(
                Encoding.UTF8.GetBytes(CadenaCanonicaNodo()),
                HashAlgorithmName.SHA256);
            FirmaNodo = Convert.ToBase64String(firmaBytes);

            if (!string.IsNullOrWhiteSpace(secretoMalla))
            {
                using var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(secretoMalla));
                byte[] hash = hmac.ComputeHash(Encoding.UTF8.GetBytes(CadenaCanonicaNodo()));
                Firma = Convert.ToHexString(hash).ToLowerInvariant();
            }
        }

        /// <summary>Verifica la firma asimétrica ECDSA P-256 contra <see cref="ClavePublica"/>.</summary>
        public bool FirmaNodoValida()
        {
            if (string.IsNullOrWhiteSpace(ClavePublica) || string.IsNullOrWhiteSpace(FirmaNodo))
                return false;
            try
            {
                using var pub = ECDsa.Create();
                pub.ImportSubjectPublicKeyInfo(Convert.FromBase64String(ClavePublica), out _);
                return pub.VerifyData(
                    Encoding.UTF8.GetBytes(CadenaCanonicaNodo()),
                    Convert.FromBase64String(FirmaNodo),
                    HashAlgorithmName.SHA256);
            }
            catch
            {
                return false; /* intencional: clave o firma malformada se rechaza fail-closed */
            }
        }

        /// <summary>
        /// Verifica autenticidad de la señal: firma asimétrica por nodo (si está presente)
        /// y, si se conoce el secreto de malla, validación HMAC compatible con v1/v2.
        /// </summary>
        public bool VerificarAutenticidad(string? secretoMalla = null)
        {
            if (!string.IsNullOrWhiteSpace(FirmaNodo) && !string.IsNullOrWhiteSpace(ClavePublica))
            {
                if (!FirmaNodoValida()) return false;
                if (!string.IsNullOrWhiteSpace(secretoMalla) && !string.IsNullOrWhiteSpace(Firma))
                {
                    using var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(secretoMalla));
                    string esperada = Convert.ToHexString(
                        hmac.ComputeHash(Encoding.UTF8.GetBytes(CadenaCanonicaNodo()))).ToLowerInvariant();
                    return CryptographicOperations.FixedTimeEquals(
                        Encoding.ASCII.GetBytes(esperada),
                        Encoding.ASCII.GetBytes(Firma.ToLowerInvariant()));
                }
                return true;
            }
            return FirmaValida(secretoMalla);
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
                PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
                Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
            });

        /// <summary>
        /// Lee una señal emitida por otro nodo. Devuelve <c>null</c> si el JSON no
        /// es una señal (no lanza: llega de la red). Acepta camelCase (contrato
        /// actual) y PascalCase (nodos antiguos) sin distinción de mayúsculas.
        /// </summary>
        public static SenalInvitacion? Leer(string? json)
        {
            if (string.IsNullOrWhiteSpace(json)) return null;
            try
            {
                var senal = JsonSerializer.Deserialize<SenalInvitacion>(json, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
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
