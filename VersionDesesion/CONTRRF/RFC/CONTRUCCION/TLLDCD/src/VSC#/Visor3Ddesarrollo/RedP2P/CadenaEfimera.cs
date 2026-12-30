using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.Json.Serialization;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Eslabón de la cadena efímera de túneles. Cada usuario que se conecta al túnel
    /// del usuario anterior y publica su propia señal firmada añade un eslabón que
    /// apunta a la URL del túnel padre y encadena el hash del eslabón previo.
    /// </summary>
    public sealed class EslabonCadenaEfimera
    {
        [JsonPropertyName("indice")] public int Indice { get; set; }
        [JsonPropertyName("hash")] public string Hash { get; set; } = "";
        [JsonPropertyName("anterior")] public string Anterior { get; set; } = "";
        [JsonPropertyName("conectado_a")] public string ConectadoA { get; set; } = "";
        [JsonPropertyName("alias")] public string Alias { get; set; } = "";
        [JsonPropertyName("servicio")] public string Servicio { get; set; } = "";
        [JsonPropertyName("protocolo")] public int Protocolo { get; set; }
        [JsonPropertyName("tipo")] public string Tipo { get; set; } = "";
        [JsonPropertyName("nodo_id")] public string NodoId { get; set; } = "";
        [JsonPropertyName("tunel_id")] public string TunelId { get; set; } = "";
        [JsonPropertyName("url")] public string Url { get; set; } = "";
        [JsonPropertyName("ws")] public string Ws { get; set; } = "";
        [JsonPropertyName("emitida")] public string Emitida { get; set; } = "";
        [JsonPropertyName("clave_publica")] public string ClavePublica { get; set; } = "";
        [JsonPropertyName("firma")] public string Firma { get; set; } = "";
        [JsonPropertyName("recibido")] public string Recibido { get; set; } = "";

        public SenalTunelPublicada ASenal() => new()
        {
            Servicio = Servicio,
            Protocolo = Protocolo,
            Tipo = Tipo,
            NodoId = NodoId,
            TunelId = TunelId,
            Url = Url,
            Ws = Ws,
            Emitida = Emitida,
            ClavePublica = ClavePublica,
            Firma = Firma
        };

        public EslabonCadenaEfimera Clonar() => (EslabonCadenaEfimera)MemberwiseClone();
    }

    public sealed record ResultadoCadena(bool Ok, string Codigo, string? Error, EslabonCadenaEfimera? Eslabon)
    {
        public static ResultadoCadena Exito(EslabonCadenaEfimera eslabon) => new(true, "ok", null, eslabon);
        public static ResultadoCadena Fallo(string codigo, string error) => new(false, codigo, error, null);
    }

    /// <summary>
    /// Cadena efímera de túneles (WVP-CADENA-V1): usuario 1 crea su túnel y lanza su
    /// señal (génesis); usuario 2 se conecta al túnel del usuario 1, crea el suyo y
    /// lanza su señal; usuario 3 repite sobre el túnel del usuario 2, y así sucesivamente.
    /// Solo sobrevive en memoria: al apagar el servidor la cadena desaparece.
    /// </summary>
    public sealed class CadenaEfimera
    {
        public const string Marca = "WVP-CADENA-V1";
        public const int MaximoEslabones = 2048;
        public const int LongitudAlias = 32;
        public static readonly string HashGenesis = new('0', SenalTunel.LongitudNodoId);

        private readonly object _sync = new();
        private readonly List<EslabonCadenaEfimera> _eslabones = new();

        public int Total { get { lock (_sync) return _eslabones.Count; } }

        public static string NormalizarUrl(string? url)
        {
            string valor = (url ?? "").Trim();
            if (valor.Length == 0) return "";
            if (Uri.TryCreate(valor, UriKind.Absolute, out Uri? uri))
            {
                string autoridad = uri.IsDefaultPort ? uri.IdnHost : $"{uri.IdnHost}:{uri.Port}";
                valor = $"{uri.Scheme.ToLowerInvariant()}://{autoridad}{uri.AbsolutePath}";
            }
            return valor.TrimEnd('/');
        }

        public static string CalcularHash(int indice, string anterior, string conectadoA, SenalTunelPublicada senal)
        {
            string canonico = string.Join("|",
                Marca,
                indice.ToString(CultureInfo.InvariantCulture),
                anterior ?? "",
                NormalizarUrl(conectadoA),
                senal.NodoId ?? "",
                senal.TunelId ?? "",
                senal.Url ?? "",
                senal.Ws ?? "",
                senal.Emitida ?? "",
                senal.Firma ?? "");
            return CriptoSegura.Sha256Hex(canonico);
        }

        public ResultadoCadena Registrar(SenalTunelPublicada? senal, string? conectadoA, string? alias, DateTimeOffset? ahora = null)
        {
            if (senal == null) return ResultadoCadena.Fallo("senal_invalida", "Falta la señal firmada del eslabón.");
            if (!senal.EsValida(out string motivo)) return ResultadoCadena.Fallo("senal_invalida", $"Señal inválida ({motivo}).");

            string conectado = NormalizarUrl(conectadoA);
            string aliasLimpio = LimpiarAlias(alias);
            string recibido = (ahora ?? DateTimeOffset.UtcNow)
                .ToUniversalTime()
                .ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture);

            lock (_sync)
            {
                if (_eslabones.Count >= MaximoEslabones)
                    return ResultadoCadena.Fallo("cadena_llena", "La cadena efímera alcanzó su tamaño máximo.");
                if (_eslabones.Any(e => string.Equals(e.TunelId, senal.TunelId, StringComparison.Ordinal)))
                    return ResultadoCadena.Fallo("tunel_repetido", "Ese tunel_id ya está registrado en la cadena.");

                string anterior;
                if (_eslabones.Count == 0)
                {
                    if (conectado.Length > 0)
                        return ResultadoCadena.Fallo("padre_desconocido",
                            "La cadena está vacía: el primer eslabón debe ser génesis, sin conectado_a.");
                    anterior = HashGenesis;
                }
                else
                {
                    EslabonCadenaEfimera cabeza = _eslabones[^1];
                    if (conectado.Length == 0)
                        return ResultadoCadena.Fallo("padre_requerido",
                            $"Debes conectarte al túnel de la cabeza actual ({cabeza.Url}) antes de lanzar tu señal.");
                    if (!string.Equals(conectado, NormalizarUrl(cabeza.Url), StringComparison.OrdinalIgnoreCase))
                    {
                        bool esAnterior = _eslabones.Any(e =>
                            string.Equals(conectado, NormalizarUrl(e.Url), StringComparison.OrdinalIgnoreCase));
                        return esAnterior
                            ? ResultadoCadena.Fallo("padre_no_es_cabeza",
                                $"Ese túnel ya no es la cabeza de la cadena; conéctate a {cabeza.Url}.")
                            : ResultadoCadena.Fallo("padre_desconocido",
                                "El túnel indicado en conectado_a no está registrado en la cadena.");
                    }
                    anterior = cabeza.Hash;
                }

                int indice = _eslabones.Count;
                var eslabon = new EslabonCadenaEfimera
                {
                    Indice = indice,
                    Hash = CalcularHash(indice, anterior, conectado, senal),
                    Anterior = anterior,
                    ConectadoA = conectado,
                    Alias = aliasLimpio,
                    Servicio = senal.Servicio,
                    Protocolo = senal.Protocolo,
                    Tipo = senal.Tipo,
                    NodoId = senal.NodoId,
                    TunelId = senal.TunelId,
                    Url = senal.Url,
                    Ws = senal.Ws,
                    Emitida = senal.Emitida,
                    ClavePublica = senal.ClavePublica,
                    Firma = senal.Firma,
                    Recibido = recibido
                };
                _eslabones.Add(eslabon);
                return ResultadoCadena.Exito(eslabon.Clonar());
            }
        }

        public bool Verificar(out string motivo)
        {
            lock (_sync) return VerificarBloqueado(out motivo);
        }

        private bool VerificarBloqueado(out string motivo)
        {
            string anterior = HashGenesis;
            for (int i = 0; i < _eslabones.Count; i++)
            {
                EslabonCadenaEfimera e = _eslabones[i];
                if (e.Indice != i) { motivo = $"indice:{i}"; return false; }
                if (!string.Equals(e.Anterior, anterior, StringComparison.Ordinal)) { motivo = $"anterior:{i}"; return false; }
                bool conectadoOk = i == 0
                    ? e.ConectadoA.Length == 0
                    : string.Equals(e.ConectadoA, NormalizarUrl(_eslabones[i - 1].Url), StringComparison.OrdinalIgnoreCase);
                if (!conectadoOk) { motivo = $"conectado_a:{i}"; return false; }
                SenalTunelPublicada senal = e.ASenal();
                if (!senal.EsValida(out string motivoSenal)) { motivo = $"senal:{i}:{motivoSenal}"; return false; }
                string esperado = CalcularHash(i, anterior, e.ConectadoA, senal);
                if (!string.Equals(esperado, e.Hash, StringComparison.Ordinal)) { motivo = $"hash:{i}"; return false; }
                anterior = e.Hash;
            }
            motivo = "";
            return true;
        }

        public EslabonCadenaEfimera? Cabeza
        {
            get { lock (_sync) return _eslabones.Count > 0 ? _eslabones[^1].Clonar() : null; }
        }

        public EslabonCadenaEfimera? Obtener(int indice)
        {
            lock (_sync) return indice >= 0 && indice < _eslabones.Count ? _eslabones[indice].Clonar() : null;
        }

        public List<EslabonCadenaEfimera> Instantanea()
        {
            lock (_sync) return _eslabones.Select(e => e.Clonar()).ToList();
        }

        public bool Reiniciar()
        {
            lock (_sync) _eslabones.Clear();
            return true;
        }

        public object Estado()
        {
            lock (_sync)
            {
                EslabonCadenaEfimera? cabeza = _eslabones.Count > 0 ? _eslabones[^1] : null;
                bool valida = VerificarBloqueado(out string motivo);
                return new
                {
                    formato = 1,
                    marca = Marca,
                    total = _eslabones.Count,
                    genesis = HashGenesis,
                    cabeza = cabeza?.Hash,
                    cabeza_url = cabeza?.Url,
                    cabeza_indice = cabeza?.Indice ?? -1,
                    valida,
                    motivo,
                    actualizada = cabeza?.Recibido ?? "",
                    eslabones = _eslabones.Select(e => e.Clonar()).ToList()
                };
            }
        }

        public object Resumen()
        {
            lock (_sync)
            {
                EslabonCadenaEfimera? cabeza = _eslabones.Count > 0 ? _eslabones[^1] : null;
                bool valida = VerificarBloqueado(out string motivo);
                return new
                {
                    total = _eslabones.Count,
                    cabeza = cabeza?.Hash,
                    cabeza_url = cabeza?.Url,
                    valida,
                    motivo
                };
            }
        }

        private static string LimpiarAlias(string? alias)
        {
            string limpio = new string((alias ?? "").Where(c => !char.IsControl(c)).ToArray()).Trim();
            if (limpio.Length == 0) return "anonimo";
            return limpio.Length <= LongitudAlias ? limpio : limpio[..LongitudAlias];
        }
    }
}
