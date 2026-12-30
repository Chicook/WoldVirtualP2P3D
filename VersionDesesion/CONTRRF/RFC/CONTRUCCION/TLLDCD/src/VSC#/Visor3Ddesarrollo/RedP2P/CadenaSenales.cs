using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Seguridad.Presencia;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Cadena de señales P2P: cuando este nodo abre su túnel emite una señal firmada
    /// que enlaza con la cabeza actual de la cadena; al conectar con un par importa
    /// su cadena y emite la propia encima, de modo que la cadena crece nodo a nodo
    /// («usuario 1 abre túnel y lanza señal; usuario 2 se conecta al 1, abre túnel y
    /// lanza señal; y así sucesivamente») sin depender de un servidor central.
    ///
    /// Postura de seguridad (mismo blindaje que el resto del plano de control):
    ///   · Cada señal se firma con una clave ECDSA P-256 propia y efímera de sesión;
    ///     la clave pública viaja dentro de la señal, así que cualquier par verifica
    ///     sin compartir secretos.
    ///   · <see cref="Importar"/> es fail-closed: rechaza señales con formato, Id,
    ///     firma, frescura o cotas inválidas y las audita como amenaza.
    ///   · La cadena tiene un tope estricto (<see cref="LimitesEntrada.MaxSenales"/>),
    ///     de modo que un par hostil no puede agotar la memoria.
    /// </summary>
    /// <remarks>
    /// Spanish: Cadena de señales P2P firmadas. Emisión local encadenada a la cabeza,
    /// importación fail-closed con verificación de Id y firma ECDSA, y tope de tamaño.
    /// 
    /// English: Chain of signed P2P signals. Local emission chained to the current head,
    /// fail-closed import with Id and ECDSA signature verification, and a size cap.
    /// </remarks>
    public sealed class CadenaSenales : IDisposable
    {
        /// <summary>Versión del formato de señal que emite este nodo.</summary>
        public const int FormatoActual = 1;

        /// <summary>TTL por defecto de una señal (frescura de la cadena).</summary>
        public static readonly TimeSpan TtlPorDefecto = TimeSpan.FromMinutes(10);

        private const int LongitudIdHex = 64;   // SHA-256 en hexadecimal
        private const int MaxClaveB64 = 2048;   // SubjectPublicKeyInfo P-256 en Base64
        private const int MaxFirmaB64 = 512;    // firma ECDSA en Base64

        private readonly object _sync = new();
        private readonly Dictionary<string, SenalP2P> _senales = new(StringComparer.OrdinalIgnoreCase);
        private readonly ECDsa _clave;
        private readonly string _clavePublica;
        private readonly string _usuario;
        private bool _disposed;

        /// <summary>Clave pública de este nodo (Base64), incluida en cada señal emitida.</summary>
        public string ClavePublicaB64 => _clavePublica;

        /// <summary>Disparado cuando se registra una señal nueva (local o importada).</summary>
        public event Action<SenalP2P>? SenalNueva;

        public CadenaSenales(string usuario)
        {
            _usuario = LimitesEntrada.Recortar(usuario, LimitesEntrada.MaxNombre);
            _clave = ClavesPresencia.CrearClave();
            _clavePublica = ClavesPresencia.ExportarPublicaB64(_clave);
        }

        /// <summary>Número de señales conocidas en la cadena.</summary>
        public int Longitud
        {
            get { lock (_sync) return _senales.Count; }
        }

        /// <summary>Señal cabeza: la de mayor secuencia (y, a igualdad, la más reciente).</summary>
        public SenalP2P? Cabeza
        {
            get
            {
                lock (_sync)
                {
                    return _senales.Values
                        .OrderByDescending(s => s.Secuencia)
                        .ThenByDescending(s => s.EmitidaUtc, StringComparer.Ordinal)
                        .FirstOrDefault()?.Clonar();
                }
            }
        }

        /// <summary>Copia de todas las señales conocidas (para gossip con los pares).</summary>
        public List<SenalP2P> ObtenerSenales()
        {
            lock (_sync) return _senales.Values.Select(s => s.Clonar()).ToList();
        }

        /// <summary>Forma canónica determinista de una señal (base del Id y de la firma).</summary>
        public static string Canonical(SenalP2P senal)
        {
            ArgumentNullException.ThrowIfNull(senal);
            return string.Join("|",
                "WVP-SENAL",
                senal.Formato.ToString(CultureInfo.InvariantCulture),
                senal.PadreId ?? "",
                senal.Secuencia.ToString(CultureInfo.InvariantCulture),
                senal.Origen ?? "",
                senal.Usuario ?? "",
                senal.EmitidaUtc ?? "",
                senal.ExpiraUtc ?? "",
                senal.ClavePublica ?? "");
        }

        /// <summary>Id determinista: SHA-256 hexadecimal de la forma canónica.</summary>
        public static string CalcularId(SenalP2P senal) => CriptoSegura.Sha256Hex(Canonical(senal));

        /// <summary>
        /// Emite (crea, firma y registra) la señal local encadenada a la cabeza actual.
        /// Si la cadena está vacía, la señal es génesis (PadreId vacío, secuencia 0).
        /// </summary>
        public SenalP2P EmitirLocal(string urlPropia, TimeSpan? ttl = null)
        {
            DateTime ahora = DateTime.UtcNow;
            var senal = new SenalP2P
            {
                Formato = FormatoActual,
                Origen = LimitesEntrada.Recortar(P2PNodo.NormalizarUrl(urlPropia), LimitesEntrada.MaxUrl),
                Usuario = _usuario,
                EmitidaUtc = ahora.ToString("o", CultureInfo.InvariantCulture),
                ExpiraUtc = ahora.Add(ttl ?? TtlPorDefecto).ToString("o", CultureInfo.InvariantCulture),
                ClavePublica = _clavePublica
            };

            SenalP2P? cabeza = Cabeza;
            senal.PadreId = cabeza?.Id ?? "";
            senal.Secuencia = (cabeza?.Secuencia ?? -1) + 1;
            senal.Id = CalcularId(senal);
            senal.Firma = Firmar(senal);

            Registrar(senal, auditar: false);
            return senal.Clonar();
        }

        /// <summary>Valida y registra una señal recibida de un par (fail-closed).</summary>
        public bool Importar(SenalP2P? senal)
        {
            if (!Valida(senal, out string motivo))
            {
                AuditoriaBlindaje.Amenaza("CadenaSenales", "senal_rechazada", motivo);
                return false;
            }
            return Registrar(senal!, auditar: true);
        }

        private bool Registrar(SenalP2P senal, bool auditar)
        {
            lock (_sync)
            {
                if (_senales.ContainsKey(senal.Id)) return false;
                if (_senales.Count >= LimitesEntrada.MaxSenales)
                {
                    if (auditar)
                        AuditoriaBlindaje.Amenaza("CadenaSenales", "limite_senales", $"max={LimitesEntrada.MaxSenales}");
                    return false;
                }
                _senales[senal.Id] = senal.Clonar();
            }
            SenalNueva?.Invoke(senal.Clonar());
            return true;
        }

        /// <summary>
        /// Verifica una señal sin registrarla: formato y cotas, Id recomputado, firma
        /// ECDSA contra la clave pública declarada y frescura (TTL no expirado).
        /// </summary>
        public static bool Valida(SenalP2P? senal, out string motivo)
        {
            motivo = "";
            if (senal == null) { motivo = "nula"; return false; }
            if (senal.Formato != FormatoActual) { motivo = "formato"; return false; }
            if (senal.Secuencia < 0) { motivo = "secuencia"; return false; }
            if (string.IsNullOrWhiteSpace(senal.Origen) || senal.Origen.Length > LimitesEntrada.MaxUrl)
            { motivo = "origen"; return false; }
            if ((senal.Usuario?.Length ?? 0) > LimitesEntrada.MaxNombre) { motivo = "usuario"; return false; }
            if (string.IsNullOrWhiteSpace(senal.ClavePublica) || senal.ClavePublica.Length > MaxClaveB64)
            { motivo = "clave"; return false; }
            if (string.IsNullOrWhiteSpace(senal.Firma) || senal.Firma.Length > MaxFirmaB64)
            { motivo = "firma"; return false; }
            if ((senal.Id?.Length ?? 0) != LongitudIdHex) { motivo = "id"; return false; }
            if (!string.IsNullOrEmpty(senal.PadreId) && senal.PadreId.Length != LongitudIdHex)
            { motivo = "padre"; return false; }

            if (!CriptoSegura.HashHexIgual(senal.Id, CalcularId(senal)))
            { motivo = "id_no_coincide"; return false; }
            if (!VerificarFirma(senal)) { motivo = "firma_invalida"; return false; }
            if (Expirada(senal)) { motivo = "expirada"; return false; }
            return true;
        }

        /// <summary>¿Ha expirado la señal (fuera de su TTL)? Sin ExpiraUtc válido se rechaza.</summary>
        public static bool Expirada(SenalP2P senal)
        {
            if (senal == null || string.IsNullOrWhiteSpace(senal.ExpiraUtc)) return true;
            if (!DateTime.TryParse(senal.ExpiraUtc, CultureInfo.InvariantCulture,
                    DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out DateTime expira))
                return true;
            return expira <= DateTime.UtcNow;
        }

        private string Firmar(SenalP2P senal) =>
            Convert.ToBase64String(_clave.SignData(
                Encoding.UTF8.GetBytes(Canonical(senal)), HashAlgorithmName.SHA256));

        private static bool VerificarFirma(SenalP2P senal)
        {
            try
            {
                using var publica = ClavesPresencia.ImportarPublicaB64(senal.ClavePublica);
                return publica.VerifyData(
                    Encoding.UTF8.GetBytes(Canonical(senal)),
                    Convert.FromBase64String(senal.Firma),
                    HashAlgorithmName.SHA256);
            }
            catch
            {
                // Clave o firma malformadas → no verificable.
                return false;
            }
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            try { _clave.Dispose(); } catch { /* intencional: liberación best-effort */ }
        }
    }
}
