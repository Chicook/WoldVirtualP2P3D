using System;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Señal pública de túnel del metaverso (WVP-TUNEL-V1). Un visor que entra
    /// como anfitrión firma con su identidad de nodo (ECDSA P-256) la URL pública
    /// y el identificador de túnel; otro visor puede verificar la firma antes de
    /// tratar el portal como un nodo WoldVirtual legítimo. La firma no revela
    /// secretos de sesión: la invitación sigue gobernada por <see cref="WebNodoService"/>.
    /// </summary>
    public static class SenalTunel
    {
        public const string Servicio = "WoldVirtualP2P3D";
        public const string Marca = "WVP-TUNEL-V1";
        public const int Protocolo = 1;
        public const string Tipo = "tunel-metaverso";
        public const int LongitudNodoId = 64;
        public const int LongitudNodoIdBaliza = 16;

        public static string Canonico(
            string servicio, int protocolo, string tipo, string nodoId,
            string tunelId, string url, string ws, string emitida)
            => $"{Marca}|{servicio}|{protocolo}|{tipo}|{nodoId}|{tunelId}|{url}|{ws}|{emitida}";

        public static bool EsNodoIdValido(string? nodoId)
        {
            if (nodoId == null || nodoId.Length != LongitudNodoId) return false;
            foreach (char c in nodoId)
            {
                bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
                if (!hex) return false;
            }
            return true;
        }

        public static bool EsUrlTunelValida(string? url, out Uri? uri)
        {
            uri = null;
            string limpia = (url ?? "").Trim();
            if (limpia.Length == 0 || limpia.Length > LimitesEntrada.MaxUrl) return false;
            if (!Uri.TryCreate(limpia, UriKind.Absolute, out Uri? creada)) return false;
            if (creada.Scheme != Uri.UriSchemeHttp && creada.Scheme != Uri.UriSchemeHttps) return false;
            if (string.IsNullOrWhiteSpace(creada.Host)) return false;
            if (!string.IsNullOrEmpty(creada.UserInfo)) return false;
            uri = creada;
            return true;
        }

        /// <summary>El WebSocket del mundo se deriva de la URL pública (https→wss, http→ws).</summary>
        public static string DerivarWs(string url)
        {
            if (!EsUrlTunelValida(url, out Uri? uri) || uri == null) return "";
            string esquema = uri.Scheme == Uri.UriSchemeHttps ? "wss" : "ws";
            string autoridad = uri.IsDefaultPort ? uri.Host : $"{uri.Host}:{uri.Port}";
            return $"{esquema}://{autoridad}";
        }
    }

    /// <summary>
    /// Identidad de nodo persistente: par ECDSA P-256 local. <c>nodo_id</c> es el
    /// SHA-256 de la clave pública (SPKI), así el visor se identifica sin depender
    /// de un registro externo y sin exponer la clave privada.
    /// </summary>
    public sealed class IdentidadNodo : IDisposable
    {
        private sealed class ArchivoIdentidad
        {
            public string servicio { get; set; } = "";
            public int protocolo { get; set; }
            public string nodo_id { get; set; } = "";
            public string clave_publica { get; set; } = "";
            public string clave_privada { get; set; } = "";
        }

        private readonly ECDsa _clave;
        private bool _disposed;

        public string NodoId { get; }
        public string ClavePublicaBase64 { get; }

        public string NodoIdCorto =>
            NodoId.Length >= SenalTunel.LongitudNodoIdBaliza
                ? NodoId[..SenalTunel.LongitudNodoIdBaliza]
                : NodoId;

        private IdentidadNodo(ECDsa clave)
        {
            _clave = clave;
            byte[] spki = clave.ExportSubjectPublicKeyInfo();
            ClavePublicaBase64 = Convert.ToBase64String(spki);
            NodoId = CriptoSegura.Sha256Hex(spki);
        }

        /// <summary>Identidad efímera en memoria (p. ej. cliente de un apretón de manos).</summary>
        public static IdentidadNodo Generar() =>
            new(ECDsa.Create(ECCurve.NamedCurves.nistP256));

        public static string RutaPorDefecto
        {
            get
            {
                string? overrideRuta = Environment.GetEnvironmentVariable("WVP_IDENTIDAD_RUTA");
                if (!string.IsNullOrWhiteSpace(overrideRuta)) return overrideRuta!;
                return Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
                    "Godot", "app_userdata", "WoldVirtualP2P3D", "identidad_nodo.json");
            }
        }

        private static readonly object _syncCompartida = new();
        private static IdentidadNodo? _compartida;

        public static IdentidadNodo Compartida
        {
            get
            {
                lock (_syncCompartida)
                {
                    return _compartida ??= CargarOCrear(null);
                }
            }
        }

        /// <summary>
        /// Olvida la identidad compartida en memoria y borra la persistida para que la próxima
        /// sesión genere una identidad nueva (sin historial de la anterior). Devuelve la ruta
        /// borrada si existía, o <c>null</c>.
        /// </summary>
        public static string? OlvidarCompartida()
        {
            lock (_syncCompartida)
            {
                _compartida = null;
            }
            string ruta = RutaPorDefecto;
            try
            {
                if (File.Exists(ruta))
                {
                    File.Delete(ruta);
                    return ruta;
                }
            }
            catch (Exception ex) { VisorLog.FalloMudo(ex); }
            return null;
        }

        public static IdentidadNodo CargarOCrear(string? ruta = null)
        {
            string path = string.IsNullOrWhiteSpace(ruta) ? RutaPorDefecto : ruta!;
            try
            {
                if (File.Exists(path))
                {
                    string texto = File.ReadAllText(path, Encoding.UTF8);
                    if (texto.Length <= 16 * 1024)
                    {
                        var archivo = JsonSerializer.Deserialize<ArchivoIdentidad>(texto);
                        if (archivo != null &&
                            archivo.servicio == SenalTunel.Servicio &&
                            archivo.protocolo == SenalTunel.Protocolo &&
                            SenalTunel.EsNodoIdValido(archivo.nodo_id) &&
                            !string.IsNullOrWhiteSpace(archivo.clave_publica) &&
                            !string.IsNullOrWhiteSpace(archivo.clave_privada))
                        {
                            byte[] spki = Convert.FromBase64String(archivo.clave_publica);
                            byte[] pkcs8 = Convert.FromBase64String(archivo.clave_privada);
                            if (spki.Length > 0 && spki.Length <= 4096 && pkcs8.Length > 0 && pkcs8.Length <= 8192)
                            {
                                var clave = ECDsa.Create();
                                try
                                {
                                    clave.ImportPkcs8PrivateKey(pkcs8, out _);
                                    byte[] spkiDerivada = clave.ExportSubjectPublicKeyInfo();
                                    if (CriptoSegura.IgualesTiempoConstante(spki, spkiDerivada))
                                    {
                                        var identidad = new IdentidadNodo(clave);
                                        if (identidad.NodoId == archivo.nodo_id)
                                            return identidad;
                                        identidad.Dispose();
                                    }
                                    else
                                    {
                                        clave.Dispose();
                                    }
                                }
                                catch
                                {
                                    try { clave.Dispose(); } catch { }
                                }
                            }
                        }
                    }
                }
            }
            catch
            {
                // Archivo ausente, corrupto o ilegible: se regenera una identidad nueva.
            }

            var nueva = Generar();
            Guardar(nueva, path);
            return nueva;
        }

        private static void Guardar(IdentidadNodo identidad, string path)
        {
            try
            {
                string? dir = Path.GetDirectoryName(path);
                if (!string.IsNullOrWhiteSpace(dir)) Directory.CreateDirectory(dir!);
                var archivo = new ArchivoIdentidad
                {
                    servicio = SenalTunel.Servicio,
                    protocolo = SenalTunel.Protocolo,
                    nodo_id = identidad.NodoId,
                    clave_publica = identidad.ClavePublicaBase64,
                    clave_privada = Convert.ToBase64String(identidad._clave.ExportPkcs8PrivateKey())
                };
                string temporal = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
                File.WriteAllText(temporal, JsonSerializer.Serialize(archivo), Encoding.UTF8);
                File.Move(temporal, path, overwrite: true);
            }
            catch
            {
                // Sin permiso de escritura la identidad sigue viva en memoria.
            }
        }

        public string Firmar(string datos)
        {
            byte[] bytes = Encoding.UTF8.GetBytes(datos ?? "");
            lock (_clave)
            {
                return Convert.ToBase64String(_clave.SignData(
                    bytes, HashAlgorithmName.SHA256, DSASignatureFormat.IeeeP1363FixedFieldConcatenation));
            }
        }

        public static bool ClaveCorrespondeANodoId(string? clavePublicaBase64, string? nodoId)
        {
            if (!SenalTunel.EsNodoIdValido(nodoId)) return false;
            if (string.IsNullOrWhiteSpace(clavePublicaBase64)) return false;
            try
            {
                byte[] spki = Convert.FromBase64String(clavePublicaBase64);
                if (spki.Length == 0 || spki.Length > 4096) return false;
                return CriptoSegura.IgualesTiempoConstante(CriptoSegura.Sha256Hex(spki), nodoId!);
            }
            catch
            {
                return false;
            }
        }

        public static bool VerificarFirma(string? clavePublicaBase64, string datos, string? firmaBase64)
        {
            if (string.IsNullOrWhiteSpace(clavePublicaBase64) || string.IsNullOrWhiteSpace(firmaBase64)) return false;
            try
            {
                byte[] spki = Convert.FromBase64String(clavePublicaBase64);
                byte[] firma = Convert.FromBase64String(firmaBase64);
                if (spki.Length == 0 || spki.Length > 4096 || firma.Length == 0 || firma.Length > 512) return false;
                using var clave = ECDsa.Create();
                clave.ImportSubjectPublicKeyInfo(spki, out _);
                return clave.VerifyData(
                    Encoding.UTF8.GetBytes(datos ?? ""), firma,
                    HashAlgorithmName.SHA256, DSASignatureFormat.IeeeP1363FixedFieldConcatenation);
            }
            catch
            {
                return false;
            }
        }

        public void Dispose()
        {
            if (_disposed) return;
            _disposed = true;
            try { _clave.Dispose(); } catch { }
        }
    }

    /// <summary>Señal de túnel firmada que publica el portal en <c>/api/p2p-status</c>.</summary>
    public sealed class SenalTunelPublicada
    {
        public string Servicio { get; init; } = SenalTunel.Servicio;
        public int Protocolo { get; init; } = SenalTunel.Protocolo;
        public string Tipo { get; init; } = SenalTunel.Tipo;
        public string NodoId { get; init; } = "";
        public string TunelId { get; init; } = "";
        public string Url { get; init; } = "";
        public string Ws { get; init; } = "";
        public string Emitida { get; init; } = "";
        public string ClavePublica { get; init; } = "";
        public string Firma { get; init; } = "";

        public static SenalTunelPublicada? Crear(
            string url, string tunelId, IdentidadNodo identidad, DateTimeOffset? emitida = null)
        {
            if (identidad == null) return null;
            if (!SesionSegura.EsTokenSesionValido(tunelId)) return null;
            string limpia = (url ?? "").Trim();
            if (!SenalTunel.EsUrlTunelValida(limpia, out _)) return null;
            string ws = SenalTunel.DerivarWs(limpia);
            if (string.IsNullOrWhiteSpace(ws)) return null;
            string emitidaIso = (emitida ?? DateTimeOffset.UtcNow)
                .ToUniversalTime()
                .ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture);
            string canonico = SenalTunel.Canonico(
                SenalTunel.Servicio, SenalTunel.Protocolo, SenalTunel.Tipo,
                identidad.NodoId, tunelId, limpia, ws, emitidaIso);
            return new SenalTunelPublicada
            {
                Servicio = SenalTunel.Servicio,
                Protocolo = SenalTunel.Protocolo,
                Tipo = SenalTunel.Tipo,
                NodoId = identidad.NodoId,
                TunelId = tunelId,
                Url = limpia,
                Ws = ws,
                Emitida = emitidaIso,
                ClavePublica = identidad.ClavePublicaBase64,
                Firma = identidad.Firmar(canonico)
            };
        }

        public bool EsValida(out string motivo)
        {
            motivo = "";
            if (Servicio != SenalTunel.Servicio) { motivo = "servicio"; return false; }
            if (Protocolo != SenalTunel.Protocolo) { motivo = "protocolo"; return false; }
            if (Tipo != SenalTunel.Tipo) { motivo = "tipo"; return false; }
            if (!SenalTunel.EsNodoIdValido(NodoId)) { motivo = "nodo_id"; return false; }
            if (!SesionSegura.EsTokenSesionValido(TunelId)) { motivo = "tunel_id"; return false; }
            if (!SenalTunel.EsUrlTunelValida(Url, out _)) { motivo = "url"; return false; }
            if (string.IsNullOrWhiteSpace(Ws) || Ws != SenalTunel.DerivarWs(Url)) { motivo = "ws"; return false; }
            if (string.IsNullOrWhiteSpace(Emitida) ||
                !DateTimeOffset.TryParse(Emitida, CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out _))
            { motivo = "emitida"; return false; }
            if (!IdentidadNodo.ClaveCorrespondeANodoId(ClavePublica, NodoId)) { motivo = "clave_publica"; return false; }
            string canonico = SenalTunel.Canonico(Servicio, Protocolo, Tipo, NodoId, TunelId, Url, Ws, Emitida);
            if (!IdentidadNodo.VerificarFirma(ClavePublica, canonico, Firma)) { motivo = "firma"; return false; }
            return true;
        }

        public static bool TryParse(JsonElement elemento, out SenalTunelPublicada? senal)
        {
            senal = null;
            if (elemento.ValueKind != JsonValueKind.Object) return false;
            try
            {
                string Leer(string nombre) =>
                    elemento.TryGetProperty(nombre, out var p) && p.ValueKind == JsonValueKind.String
                        ? (p.GetString() ?? "") : "";

                int protocolo = 0;
                if (elemento.TryGetProperty("protocolo", out var pp) && pp.ValueKind == JsonValueKind.Number)
                    pp.TryGetInt32(out protocolo);

                var candidata = new SenalTunelPublicada
                {
                    Servicio = Leer("servicio"),
                    Protocolo = protocolo,
                    Tipo = Leer("tipo"),
                    NodoId = Leer("nodo_id"),
                    TunelId = Leer("tunel_id"),
                    Url = Leer("url"),
                    Ws = Leer("ws"),
                    Emitida = Leer("emitida"),
                    ClavePublica = Leer("clave_publica"),
                    Firma = Leer("firma")
                };
                if (!candidata.EsValida(out _)) return false;
                senal = candidata;
                return true;
            }
            catch
            {
                return false;
            }
        }

        public object AObjetoPublico() => new
        {
            servicio = Servicio,
            protocolo = Protocolo,
            tipo = Tipo,
            nodo_id = NodoId,
            tunel_id = TunelId,
            url = Url,
            ws = Ws,
            emitida = Emitida,
            clave_publica = ClavePublica,
            firma = Firma
        };
    }
}
