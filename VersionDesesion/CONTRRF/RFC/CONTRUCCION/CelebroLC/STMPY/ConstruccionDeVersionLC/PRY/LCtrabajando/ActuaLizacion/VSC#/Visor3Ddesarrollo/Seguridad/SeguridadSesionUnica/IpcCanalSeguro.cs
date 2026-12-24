// IpcCanalSeguro.cs — Canal IPC local basado en Named Pipe con seguridad Zero Trust.
// Namespace: Visor3D.Seguridad.SesionUnica
// Generado automáticamente — no editar manualmente sin autorización.

using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;

namespace Visor3D.Seguridad.SesionUnica
{
    // ─────────────────────────────────────────────────────────────────────────────
    // Modelos de mensaje
    // ─────────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Mensaje enviado desde el cliente (UI) hacia el servidor (Core) por el canal IPC.
    /// Todos los campos son Base64 cuando llevan datos binarios.
    /// </summary>
    public sealed class MensajeIpc
    {
        /// <summary>Nombre de la operación solicitada (p. ej. "FirmarDatos", "ObtenerUuid").</summary>
        [JsonPropertyName("type")]
        public string Type { get; set; } = string.Empty;

        /// <summary>Identificador del token de sesión activo.</summary>
        [JsonPropertyName("tokenId")]
        public string TokenId { get; set; } = string.Empty;

        /// <summary>Cuerpo de la operación (JSON serializado, opcionalmente cifrado).</summary>
        [JsonPropertyName("payload")]
        public string Payload { get; set; } = string.Empty;

        /// <summary>HMAC-SHA256(secretoSesion, nonce + type + payload) en Base64.</summary>
        [JsonPropertyName("mac")]
        public string Mac { get; set; } = string.Empty;

        /// <summary>Nonce único de este mensaje (Base64, 32 bytes aleatorios).</summary>
        [JsonPropertyName("nonce")]
        public string Nonce { get; set; } = string.Empty;

        /// <summary>Timestamp ISO-8601 del mensaje (protege contra replay tardío).</summary>
        [JsonPropertyName("timestamp")]
        public string Timestamp { get; set; } = string.Empty;
    }

    /// <summary>
    /// Respuesta del servidor (Core) al cliente (UI) por el canal IPC.
    /// </summary>
    public sealed class RespuestaIpc
    {
        /// <summary>true si la operación se completó sin error.</summary>
        [JsonPropertyName("ok")]
        public bool Ok { get; set; }

        /// <summary>Resultado de la operación (JSON serializado).</summary>
        [JsonPropertyName("payload")]
        public string Payload { get; set; } = string.Empty;

        /// <summary>HMAC-SHA256(secretoSesion, nonce + ok + payload) en Base64.</summary>
        [JsonPropertyName("mac")]
        public string Mac { get; set; } = string.Empty;

        /// <summary>Mensaje de error si Ok == false; null en caso de éxito.</summary>
        [JsonPropertyName("error")]
        public string? Error { get; set; }

        /// <summary>Nonce del mensaje original que genera esta respuesta.</summary>
        [JsonPropertyName("nonce")]
        public string Nonce { get; set; } = string.Empty;
    }

    // ─────────────────────────────────────────────────────────────────────────────
    // IpcCanalSeguro — Named Pipe Zero Trust
    // ─────────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Canal IPC local basado en Named Pipe con seguridad Zero Trust.
    ///
    /// Nombre del pipe: \\.\pipe\LuciaSecureCore_{UserSid}
    /// (incluir UserSid en el nombre impide colisiones entre usuarios de sesión distintos)
    ///
    /// SDDL del pipe:
    ///   D:(A;;GRGW;;;{SID_USUARIO_ACTUAL})(A;;GRGW;;;SY)
    ///   O:{SID_USUARIO_ACTUAL}G:SY
    ///   Solo el usuario actual y SYSTEM pueden conectar. Localhost solo no es suficiente.
    ///
    /// Protocolo de handshake (3 pasos):
    ///   1. Servidor envía: NONCE (32 bytes aleatorios) + timestamp ISO-8601
    ///   2. Cliente responde: HMAC-SHA256(nonce + timestamp + nombre_operación, secreto_sesión)
    ///      + tokenId + operación solicitada (JSON completo MensajeIpc)
    ///   3. Servidor verifica HMAC, verifica nonce no usado, consulta MotorAutorizacion,
    ///      ejecuta la operación y responde con resultado firmado (RespuestaIpc).
    ///
    /// Formato de mensaje: JSON con campos type, tokenId, payload, mac, nonce, timestamp.
    /// Cada mensaje lleva su propio mac = HMAC(secretoSesion, nonce + type + payload).
    /// Máx. tamaño de mensaje: 64 KB. Timeout de handshake: 5 s.
    /// Impersonation level: Identification (mínimo necesario).
    /// </summary>
    public static class IpcCanalSeguro
    {
        // ── Constantes ──────────────────────────────────────────────────────────

        private const int MaxMensajeBytes   = 64 * 1024;       // 64 KB
        private const int HandshakeTimeoutMs = 5_000;           // 5 segundos
        private const int NonceSizeBytes    = 32;
        private const string PipePrefix     = "LuciaSecureCore_";

        // ── Estado interno ───────────────────────────────────────────────────────

        // Nonces ya usados (anti-replay). Conviene purgar entradas antiguas en producción;
        // para el alcance de la sesión es suficiente un ConcurrentDictionary.
        private static readonly ConcurrentDictionary<string, DateTime> _noncesUsados =
            new(StringComparer.Ordinal);

        // Secreto de sesión compartido; se inyecta en tiempo de ejecución.
        private static byte[]? _secretoSesion;

        // ── API pública ──────────────────────────────────────────────────────────

        /// <summary>
        /// Establece el secreto de sesión que se usa para firmar/verificar mensajes.
        /// Debe llamarse antes de <see cref="IniciarServidorAsync"/>.
        /// </summary>
        public static void EstablecerSecreto(byte[] secreto)
        {
            if (secreto is null || secreto.Length == 0)
                throw new ArgumentException("Secreto de sesión no puede estar vacío.", nameof(secreto));

            // Sobrescribir secreto anterior en memoria antes de reemplazar la referencia.
            if (_secretoSesion is not null)
                CryptoUtils.ZeroMemory(_secretoSesion);

            _secretoSesion = secreto;
        }

        /// <summary>
        /// Bucle principal del servidor IPC. Acepta conexiones entrantes en un pipe con
        /// nombre y ACL restringida, y lanza una tarea independiente por conexión.
        /// </summary>
        public static async Task IniciarServidorAsync(CancellationToken ct)
        {
            if (_secretoSesion is null)
                throw new InvalidOperationException("Secreto de sesión no establecido.");

            Debug.WriteLine($"[IpcCanalSeguro] Servidor iniciado. Pipe: {ObtenerNombrePipe()}");

            while (!ct.IsCancellationRequested)
            {
                NamedPipeServerStream? pipe = null;
                try
                {
                    var acl = CrearAcl();

                    pipe = NamedPipeServerStreamAcl.Create(
                        ObtenerNombrePipeLocal(),
                        PipeDirection.InOut,
                        NamedPipeServerStream.MaxAllowedServerInstances,
                        PipeTransmissionMode.Message,
                        PipeOptions.Asynchronous | PipeOptions.WriteThrough,
                        inBufferSize:  MaxMensajeBytes,
                        outBufferSize: MaxMensajeBytes,
                        pipeSecurity:  acl);

                    await pipe.WaitForConnectionAsync(ct).ConfigureAwait(false);

                    // Capturar para la lambda (evitar closure sobre variable que cambia).
                    var pipeCap = pipe;
                    _ = Task.Run(() => ManejarConexionAsync(pipeCap, ct), ct);
                }
                catch (OperationCanceledException)
                {
                    pipe?.Dispose();
                    break;
                }
                catch (Exception ex)
                {
                    Debug.WriteLine($"[IpcCanalSeguro] Error aceptando conexión: {ex.Message}");
                    pipe?.Dispose();
                    // Breve pausa para evitar spin en caso de error persistente.
                    await Task.Delay(200, ct).ConfigureAwait(false);
                }
            }

            Debug.WriteLine("[IpcCanalSeguro] Servidor detenido.");
        }

        /// <summary>
        /// Devuelve el nombre completo del pipe (formato UNC para uso externo/documentación).
        /// </summary>
        public static string ObtenerNombrePipe()
            => $@"\\.\pipe\{PipePrefix}{ObtenerSidUsuario()}";

        /// <summary>
        /// Lee un <see cref="MensajeIpc"/> desde el pipe dentro del timeout indicado.
        /// </summary>
        /// <returns>Tupla (ok, msg): ok=false si hubo timeout o error de deserialización.</returns>
        public static (bool ok, MensajeIpc? msg) LeerMensaje(NamedPipeServerStream pipe, TimeSpan timeout)
        {
            if (pipe is null) return (false, null);

            try
            {
                pipe.ReadTimeout = (int)timeout.TotalMilliseconds;

                var buffer = new byte[MaxMensajeBytes];
                int leidos = pipe.Read(buffer, 0, buffer.Length);
                if (leidos == 0) return (false, null);

                var json = Encoding.UTF8.GetString(buffer, 0, leidos);
                var msg  = JsonSerializer.Deserialize<MensajeIpc>(json);
                return msg is not null ? (true, msg) : (false, null);
            }
            catch (TimeoutException)
            {
                Debug.WriteLine("[IpcCanalSeguro] LeerMensaje: timeout.");
                return (false, null);
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[IpcCanalSeguro] LeerMensaje error: {ex.Message}");
                return (false, null);
            }
        }

        /// <summary>
        /// Serializa y envía una <see cref="RespuestaIpc"/> al cliente.
        /// La respuesta lleva su propio MAC firmado con <paramref name="secretoSesion"/>.
        /// </summary>
        public static bool EnviarRespuesta(NamedPipeServerStream pipe, RespuestaIpc respuesta, byte[] secretoSesion)
        {
            if (pipe is null || respuesta is null || secretoSesion is null) return false;

            try
            {
                // Firmar la respuesta antes de enviarla.
                respuesta.Mac = FirmarRespuesta(respuesta, secretoSesion);

                var json  = JsonSerializer.Serialize(respuesta);
                var bytes = Encoding.UTF8.GetBytes(json);

                if (bytes.Length > MaxMensajeBytes)
                {
                    Debug.WriteLine("[IpcCanalSeguro] EnviarRespuesta: respuesta excede 64 KB.");
                    return false;
                }

                pipe.Write(bytes, 0, bytes.Length);
                pipe.Flush();
                return true;
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[IpcCanalSeguro] EnviarRespuesta error: {ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// Verifica que el MAC del mensaje es válido con el secreto de sesión dado.
        /// También comprueba que el nonce no haya sido usado previamente (anti-replay).
        /// </summary>
        public static bool VerificarMacMensaje(MensajeIpc msg, byte[] secretoSesion)
        {
            if (msg is null || secretoSesion is null) return false;

            try
            {
                // Anti-replay: rechazar nonce ya visto.
                if (_noncesUsados.ContainsKey(msg.Nonce))
                {
                    Debug.WriteLine("[IpcCanalSeguro] Nonce repetido detectado — posible replay.");
                    return false;
                }

                var macEsperado = ComputarMacMensaje(msg, secretoSesion);
                var macRecibido = Convert.FromBase64String(msg.Mac);

                bool valido = CryptographicOperations.FixedTimeEquals(macEsperado, macRecibido);

                if (valido)
                    _noncesUsados[msg.Nonce] = DateTime.UtcNow;

                return valido;
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[IpcCanalSeguro] VerificarMacMensaje error: {ex.Message}");
                return false;
            }
