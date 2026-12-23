using System;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using Visor3D.Seguridad.Blindaje;
using Visor3D.Services;

namespace Visor3D.RedP2P
{
    /// <summary>
    /// Datos del canal de confianza local que publica el anfitrión del WebNodo.
    /// El secreto solo vive en el perfil del usuario y nunca se sirve por HTTP:
    /// un visor de la misma máquina lo lee para autenticar el apretón de manos
    /// sin copiar la invitación a mano.
    /// </summary>
    public sealed class CanalLocalInfo
    {
        public string Servicio { get; set; } = "";
        public int Protocolo { get; set; }
        public string NodoId { get; set; } = "";
        public string TunelId { get; set; } = "";
        public string Secreto { get; set; } = "";
        public int Puerto { get; set; }
        public string UrlPublica { get; set; } = "";
        public string Actualizado { get; set; } = "";
    }

    public sealed class ResultadoCanalLocal
    {
        public string Invitacion { get; set; } = "";
        public string NodoId { get; set; } = "";
        public string TunelId { get; set; } = "";
    }

    /// <summary>
    /// Apretón de manos local firmado (WVP-HANDSHAKE-V1). Resuelve la deuda #1
    /// de #233: el visor que descubre un nodo en su misma máquina obtiene la
    /// invitación de sesión mediante prueba HMAC del secreto local + firma ECDSA
    /// del cliente, sin copiar URLs. El servidor responde con firma ECDSA de su
    /// identidad; un cliente remoto (túnel) no conoce el secreto local y falla.
    /// </summary>
    public static class CanalLocal
    {
        private const string Dominio = "WVP-HANDSHAKE-V1";
        private const int VentanaPasadaSeg = 5;
        private const int VentanaFuturaSeg = 120;

        private static readonly ConcurrentDictionary<string, long> _noncesUsados = new(StringComparer.Ordinal);
        private static readonly object _limpiezaLock = new();

        public static string RutaPorDefecto
        {
            get
            {
                string? overrideRuta = Environment.GetEnvironmentVariable("WVP_CANAL_LOCAL_RUTA");
                if (!string.IsNullOrWhiteSpace(overrideRuta)) return overrideRuta!;
                return Path.Combine(LucIAValidacionManager.GodotUserDir, "canal_local.json");
            }
        }

        public static void Publicar(CanalLocalInfo info, string? ruta = null)
        {
            if (info == null) return;
            if (info.Servicio != SenalTunel.Servicio ||
                info.Protocolo != SenalTunel.Protocolo ||
                !SenalTunel.EsNodoIdValido(info.NodoId) ||
                !SesionSegura.EsTokenSesionValido(info.TunelId) ||
                !CriptoSegura.EsTokenHex(info.Secreto, 32) ||
                info.Puerto <= 0 || info.Puerto > 65535)
                return;

            string path = string.IsNullOrWhiteSpace(ruta) ? RutaPorDefecto : ruta!;
            try
            {
                string? dir = Path.GetDirectoryName(path);
                if (!string.IsNullOrWhiteSpace(dir)) Directory.CreateDirectory(dir!);
                string json = JsonSerializer.Serialize(new
                {
                    servicio = info.Servicio,
                    protocolo = info.Protocolo,
                    nodo_id = info.NodoId,
                    tunel_id = info.TunelId,
                    secreto = info.Secreto,
                    puerto = info.Puerto,
                    url_publica = info.UrlPublica ?? "",
                    actualizado = info.Actualizado ?? ""
                });
                string temporal = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
                File.WriteAllText(temporal, json, Encoding.UTF8);
                File.Move(temporal, path, overwrite: true);
            }
            catch
            {
                // El archivo es un apoyo de confianza local; su fallo no tumba el visor.
            }
        }

        public static CanalLocalInfo? Leer(string? ruta = null)
        {
            string path = string.IsNullOrWhiteSpace(ruta) ? RutaPorDefecto : ruta!;
            try
            {
                if (!File.Exists(path)) return null;
                string texto = File.ReadAllText(path, Encoding.UTF8);
                if (texto.Length > 16 * 1024) return null;
                using var doc = JsonDocument.Parse(texto, LimitesEntrada.OpcionesJson);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return null;

                string LeerTexto(string nombre) =>
                    root.TryGetProperty(nombre, out var p) && p.ValueKind == JsonValueKind.String
                        ? (p.GetString() ?? "") : "";
                int puerto = 0;
                if (root.TryGetProperty("puerto", out var pp) && pp.ValueKind == JsonValueKind.Number)
                    pp.TryGetInt32(out puerto);
                int protocolo = 0;
                if (root.TryGetProperty("protocolo", out var pr) && pr.ValueKind == JsonValueKind.Number)
                    pr.TryGetInt32(out protocolo);

                var info = new CanalLocalInfo
                {
                    Servicio = LeerTexto("servicio"),
                    Protocolo = protocolo,
                    NodoId = LeerTexto("nodo_id"),
                    TunelId = LeerTexto("tunel_id"),
                    Secreto = LeerTexto("secreto"),
                    Puerto = puerto,
                    UrlPublica = LeerTexto("url_publica"),
                    Actualizado = LeerTexto("actualizado")
                };
                if (info.Servicio != SenalTunel.Servicio ||
                    info.Protocolo != SenalTunel.Protocolo ||
                    !SenalTunel.EsNodoIdValido(info.NodoId) ||
                    !SesionSegura.EsTokenSesionValido(info.TunelId) ||
                    !CriptoSegura.EsTokenHex(info.Secreto, 32) ||
                    info.Puerto <= 0 || info.Puerto > 65535)
                    return null;
                return info;
            }
            catch
            {
                return null;
            }
        }

        private static string DatosCliente(
            string nodoCliente, string nonce, long exp, string nodoServidor, string tunelServidor)
            => $"{Dominio}|cliente|{nodoCliente}|{nonce}|{exp}|{nodoServidor}|{tunelServidor}";

        private static string DatosFirma(string datos) => $"{Dominio}|firma|{datos}";
        private static string DatosMac(string datos) => $"{Dominio}|mac|{datos}";
        private static string DatosAck(string datos, string nonceServidor)
            => $"{Dominio}|ack|{datos}|{nonceServidor}";

        /// <summary>
        /// Construye la solicitud JSON del cliente. Se expone para pruebas y para
        /// <see cref="AutenticarAsync"/>; el cliente firma con su identidad efímera.
        /// </summary>
        public static string ConstruirSolicitud(
            IdentidadNodo cliente, string secreto, string nodoServidor, string tunelServidor,
            string? nonce = null, long? exp = null, DateTimeOffset? ahora = null)
        {
            long expira = exp ?? (ahora ?? DateTimeOffset.UtcNow).ToUnixTimeSeconds() + 60;
            string n = nonce ?? CriptoSegura.NuevoTokenHex();
            string datos = DatosCliente(cliente.NodoId, n, expira, nodoServidor, tunelServidor);
            string firma = cliente.Firmar(DatosFirma(datos));
            string mac = CriptoSegura.HmacBase64(Encoding.UTF8.GetBytes(secreto), DatosMac(datos));
            return JsonSerializer.Serialize(new
            {
                nodo_cliente = cliente.NodoId,
                clave_cliente = cliente.ClavePublicaBase64,
                nonce = n,
                exp = expira,
                firma,
                mac
            });
        }

        /// <summary>
        /// Valida la solicitud del cliente y devuelve el JSON de respuesta, o null
        /// si el MAC local, la firma, la vigencia o el nonce no son válidos.
        /// </summary>
        public static string? ProcesarSolicitud(
            string cuerpoJson, string secreto, string nodoServidor, string tunelServidor,
            string invitacion, IdentidadNodo identidadServidor, DateTimeOffset? ahora = null)
        {
            if (string.IsNullOrWhiteSpace(cuerpoJson)) return null;
            if (!CriptoSegura.EsTokenHex(secreto, 32)) return null;
            if (!SenalTunel.EsNodoIdValido(nodoServidor)) return null;
            if (!SesionSegura.EsTokenSesionValido(tunelServidor)) return null;
            if (!SesionSegura.EsTokenSesionValido(invitacion)) return null;
            if (identidadServidor == null || identidadServidor.NodoId != nodoServidor) return null;

            try
            {
                using var doc = JsonDocument.Parse(cuerpoJson, LimitesEntrada.OpcionesJson);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return null;

                string LeerTexto(string nombre) =>
                    root.TryGetProperty(nombre, out var p) && p.ValueKind == JsonValueKind.String
                        ? (p.GetString() ?? "") : "";

                string nodoCliente = LeerTexto("nodo_cliente");
                string claveCliente = LeerTexto("clave_cliente");
                string nonce = LeerTexto("nonce");
                string firma = LeerTexto("firma");
                string mac = LeerTexto("mac");
                long exp = 0;
                if (!root.TryGetProperty("exp", out var pe) || pe.ValueKind != JsonValueKind.Number ||
                    !pe.TryGetInt64(out exp))
                    return null;

                if (!SenalTunel.EsNodoIdValido(nodoCliente)) return null;
                if (!CriptoSegura.EsTokenHex(nonce)) return null;
                if (!IdentidadNodo.ClaveCorrespondeANodoId(claveCliente, nodoCliente)) return null;

                long ahoraSeg = (ahora ?? DateTimeOffset.UtcNow).ToUnixTimeSeconds();
                if (exp < ahoraSeg - VentanaPasadaSeg || exp > ahoraSeg + VentanaFuturaSeg) return null;

                string datos = DatosCliente(nodoCliente, nonce, exp, nodoServidor, tunelServidor);
                if (!IdentidadNodo.VerificarFirma(claveCliente, DatosFirma(datos), firma)) return null;
                if (!CriptoSegura.VerificarHmacBase64(
                        Encoding.UTF8.GetBytes(secreto), DatosMac(datos), mac))
                    return null;

                if (!RegistrarNonce(nonce, exp, ahoraSeg)) return null;

                string nonceServidor = CriptoSegura.NuevoTokenHex();
                string firmaServidor = identidadServidor.Firmar(DatosAck(datos, nonceServidor));
                return JsonSerializer.Serialize(new
                {
                    ok = true,
                    servicio = SenalTunel.Servicio,
                    protocolo = SenalTunel.Protocolo,
                    nodo_id = identidadServidor.NodoId,
                    tunel_id = tunelServidor,
                    invitacion,
                    nonce_servidor = nonceServidor,
                    clave_publica = identidadServidor.ClavePublicaBase64,
                    firma = firmaServidor
                });
            }
            catch
            {
                return null;
            }
        }

        private static bool RegistrarNonce(string nonce, long exp, long ahoraSeg)
        {
            if (_noncesUsados.Count > 1024) PurgarNonces(ahoraSeg);
            if (!_noncesUsados.TryAdd(nonce, exp)) return false;
            if (_noncesUsados.Count > 4096) PurgarNonces(ahoraSeg);
            return true;
        }

        private static void PurgarNonces(long ahoraSeg)
        {
            lock (_limpiezaLock)
            {
                foreach (var kv in _noncesUsados)
                {
                    if (kv.Value < ahoraSeg - VentanaPasadaSeg)
                        _noncesUsados.TryRemove(kv.Key, out _);
                }
            }
        }

        /// <summary>
        /// Apretón de manos contra el portal local. Solo se intenta cuando el
        /// destino es el propio equipo (loopback, IP local o la URL pública que
        /// publicó el canal local); si el destino es de otro equipo devuelve null.
        /// </summary>
        public static async Task<ResultadoCanalLocal?> AutenticarAsync(
            string destino, CanalLocalInfo? info = null, CancellationToken ct = default)
        {
            info ??= Leer();
            if (info == null) return null;
            if (!DestinoEsLocal(destino, info)) return null;

            try
            {
                using var cliente = IdentidadNodo.Generar();
                string nonce = CriptoSegura.NuevoTokenHex();
                long exp = DateTimeOffset.UtcNow.ToUnixTimeSeconds() + 60;
                string solicitud = ConstruirSolicitud(
                    cliente, info.Secreto, info.NodoId, info.TunelId, nonce, exp);
                string datos = DatosCliente(cliente.NodoId, nonce, exp, info.NodoId, info.TunelId);

                using var http = HttpClientesVisor.ObtenerSinRedireccion(TimeSpan.FromSeconds(4));
                using var contenido = new StringContent(solicitud, Encoding.UTF8, "application/json");
                string endpoint = $"http://127.0.0.1:{info.Puerto}/api/p2p-handshake";
                using var resp = await http.PostAsync(endpoint, contenido, ct).ConfigureAwait(false);
                if (!resp.IsSuccessStatusCode) return null;

                await using var flujo = await resp.Content.ReadAsStreamAsync(ct).ConfigureAwait(false);
                string body = await LimitesEntrada.LeerTextoAsync(flujo, 16 * 1024, ct).ConfigureAwait(false);
                using var doc = JsonDocument.Parse(body, LimitesEntrada.OpcionesJson);
                var root = doc.RootElement;
                if (root.ValueKind != JsonValueKind.Object) return null;

                string LeerTexto(string nombre) =>
                    root.TryGetProperty(nombre, out var p) && p.ValueKind == JsonValueKind.String
                        ? (p.GetString() ?? "") : "";

                if (!root.TryGetProperty("ok", out var ok) || ok.ValueKind != JsonValueKind.True) return null;
                if (LeerTexto("servicio") != SenalTunel.Servicio) return null;
                if (LeerTexto("nodo_id") != info.NodoId) return null;
                if (LeerTexto("tunel_id") != info.TunelId) return null;

                string invitacion = LeerTexto("invitacion");
                if (!SesionSegura.EsTokenSesionValido(invitacion)) return null;
                string nonceServidor = LeerTexto("nonce_servidor");
                if (!CriptoSegura.EsTokenHex(nonceServidor)) return null;
                string claveServidor = LeerTexto("clave_publica");
                if (!IdentidadNodo.ClaveCorrespondeANodoId(claveServidor, info.NodoId)) return null;
                if (!IdentidadNodo.VerificarFirma(
                        claveServidor, DatosAck(datos, nonceServidor), LeerTexto("firma")))
                    return null;

                return new ResultadoCanalLocal
                {
                    Invitacion = invitacion,
                    NodoId = info.NodoId,
                    TunelId = info.TunelId
                };
            }
            catch
            {
                return null;
            }
        }

        /// <summary>True si el destino pertenece a este mismo equipo.</summary>
        public static bool DestinoEsLocal(string destino, CanalLocalInfo info)
        {
            if (info == null) return false;
            string host = ExtraerHost(destino);
            if (string.IsNullOrWhiteSpace(host)) return false;
            string bajo = host.Trim('[', ']').ToLowerInvariant();
            if (bajo == "localhost" || bajo == "127.0.0.1" || bajo == "::1") return true;

            if (SenalTunel.EsUrlTunelValida(info.UrlPublica, out Uri? uriPublica) &&
                uriPublica != null &&
                string.Equals(uriPublica.Host.Trim('[', ']'), bajo, StringComparison.OrdinalIgnoreCase))
                return true;

            if (IPAddress.TryParse(bajo, out IPAddress? ip))
            {
                if (IPAddress.IsLoopback(ip)) return true;
                try
                {
                    foreach (var local in Dns.GetHostAddresses(Dns.GetHostName()))
                    {
                        if (local.Equals(ip)) return true;
                    }
                }
                catch
                {
                    // Sin resolución local: se conserva el resultado por host.
                }
            }
            return false;
        }

        private static string ExtraerHost(string? destino)
        {
            string s = (destino ?? "").Trim().Trim('"', '\'');
            if (s.Length == 0) return "";
            if (s.Contains("://", StringComparison.Ordinal))
            {
                return Uri.TryCreate(s, UriKind.Absolute, out Uri? uri) ? uri.Host : "";
            }
            int query = s.IndexOfAny(new[] { '?', '#' });
            if (query >= 0) s = s[..query];
            int barra = s.IndexOf('/');
            if (barra >= 0) s = s[..barra];
            int dosPuntos = s.LastIndexOf(':');
            if (dosPuntos > 0 && !s.StartsWith("[", StringComparison.Ordinal) &&
                int.TryParse(s[(dosPuntos + 1)..], out _))
                s = s[..dosPuntos];
            return s.Trim();
        }
    }
}
