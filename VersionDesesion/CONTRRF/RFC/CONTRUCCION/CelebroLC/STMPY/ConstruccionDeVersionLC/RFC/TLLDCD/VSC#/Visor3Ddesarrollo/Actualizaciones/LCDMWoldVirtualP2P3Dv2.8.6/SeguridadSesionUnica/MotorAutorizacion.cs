// =============================================================================
// MotorAutorizacion.cs
// Namespace : Visor3D.Seguridad.SesionUnica
// Proyecto  : Visor3D — Zero Trust Authorization Engine
// =============================================================================
// Dependencias permitidas: System.*, System.Security.Cryptography,
//                          System.Collections.Concurrent
// =============================================================================

using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Threading;

namespace Visor3D.Seguridad.SesionUnica
{
    // -------------------------------------------------------------------------
    // Enum: operaciones protegidas por el motor
    // -------------------------------------------------------------------------

    /// <summary>
    /// Catálogo de operaciones que requieren autorización explícita.
    /// Ninguna puede ejecutarse sin un token válido más prueba criptográfica.
    /// </summary>
    public enum OperacionSegura
    {
        VerificarIdentidad,
        ConsultarEstadoSello,
        FirmarOperacion,
        RotarSecretoSesion,
        RecuperarCuenta,
        EliminarSello,
        ActualizarHardware,
        ConsultarAuditoria,
        EmitirTokenSesion,
        RevocarTokenSesion
    }

    // -------------------------------------------------------------------------
    // Clase interna: token de sesión
    // -------------------------------------------------------------------------

    /// <summary>
    /// Token de sesión emitido tras verificación criptográfica del sello.
    /// Contiene el secreto compartido que el solicitante debe demostrar conocer.
    /// </summary>
    public sealed class TokenSesion : IDisposable
    {
        /// <summary>Identificador único del token (GUID formateado).</summary>
        public string Id { get; }

        /// <summary>
        /// Secreto de sesión de 32 bytes generado aleatoriamente.
        /// Se pone a cero en memoria al revocar/disponer.
        /// </summary>
        public byte[] SecretoSesion { get; private set; }

        /// <summary>Instante de expiración UTC.</summary>
        public DateTime Expira { get; }

        /// <summary>Conjunto de operaciones que este token puede autorizar.</summary>
        public OperacionSegura[] PermisosOtorgados { get; }

        /// <summary>Número acumulado de usos satisfactorios del token.</summary>
        public long ContadorUsos;

        /// <summary>Indica que el token fue revocado explícitamente o expiró.</summary>
        public bool Revocado { get; private set; }

        /// <summary>Identificador de la cuenta propietaria.</summary>
        public string CuentaId { get; }

        // Construye un token con secreto aleatorio.
        internal TokenSesion(string cuentaId, OperacionSegura[] permisos, TimeSpan ttl)
        {
            Id               = Guid.NewGuid().ToString("N");
            CuentaId         = cuentaId ?? throw new ArgumentNullException(nameof(cuentaId));
            SecretoSesion    = GenerarSecretoAleatorio(32);
            Expira           = DateTime.UtcNow.Add(ttl);
            PermisosOtorgados = permisos ?? Array.Empty<OperacionSegura>();
            ContadorUsos     = 0;
            Revocado         = false;
        }

        /// <summary>Genera <paramref name="longitud"/> bytes criptográficamente aleatorios.</summary>
        private static byte[] GenerarSecretoAleatorio(int longitud)
        {
            var buf = new byte[longitud];
            using var rng = RandomNumberGenerator.Create();
            rng.GetBytes(buf);
            return buf;
        }

        /// <summary>Pone a cero el secreto de sesión en memoria (ZeroMemory).</summary>
        internal void BorrarSecreto()
        {
            if (SecretoSesion != null)
            {
                CryptoMemory.ZeroFill(SecretoSesion);
                SecretoSesion = Array.Empty<byte>();
            }
            Revocado = true;
        }

        /// <summary>¿Ha pasado la fecha de expiración?</summary>
        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        public bool EstaExpirado() => DateTime.UtcNow >= Expira;

        /// <summary>¿El token permite ejecutar <paramref name="op"/>?</summary>
        public bool PermiteOperacion(OperacionSegura op)
        {
            foreach (var p in PermisosOtorgados)
                if (p == op) return true;
            return false;
        }

        public void Dispose() => BorrarSecreto();
    }

    // -------------------------------------------------------------------------
    // Helper: borrado seguro en memoria
    // -------------------------------------------------------------------------

    internal static class CryptoMemory
    {
        /// <summary>Rellena el array con ceros (equivalente a RtlZeroMemory/ZeroMemory).</summary>
        [MethodImpl(MethodImplOptions.NoInlining | MethodImplOptions.NoOptimization)]
        internal static void ZeroFill(byte[] buffer)
        {
            if (buffer == null) return;
            Array.Clear(buffer, 0, buffer.Length);
        }
    }

    // -------------------------------------------------------------------------
    // Helper: registro de rate-limiting por tokenId
    // -------------------------------------------------------------------------

    internal sealed class RegistroFallos
    {
        private int _contador;
        private DateTime _ventanaInicio;
        private readonly object _lock = new object();

        internal const int MaxFallosPorVentana = 10;
        internal static readonly TimeSpan VentanaFallos = TimeSpan.FromSeconds(60);

        public RegistroFallos() { _ventanaInicio = DateTime.UtcNow; }

        /// <summary>
        /// Incrementa el contador de fallos.
        /// Devuelve true si se superó el límite y el token debe revocarse.
        /// </summary>
        public bool RegistrarFallo()
        {
            lock (_lock)
            {
                var ahora = DateTime.UtcNow;
                if ((ahora - _ventanaInicio) >= VentanaFallos)
                {
                    // Nueva ventana: reiniciar contador
                    _contador = 0;
                    _ventanaInicio = ahora;
                }
                _contador++;
                return _contador > MaxFallosPorVentana;
            }
        }

        public void Reiniciar()
        {
            lock (_lock) { _contador = 0; _ventanaInicio = DateTime.UtcNow; }
        }
    }

    // -------------------------------------------------------------------------
    // Motor Zero Trust principal
    // -------------------------------------------------------------------------

    /// <summary>
    /// Motor Zero Trust: ninguna operación se autoriza implícitamente.
    /// Cada solicitud debe presentar:
    ///   1. Un token de sesión válido (emitido por el core tras verificar sello).
    ///   2. Un nonce de un solo uso (anti-replay).
    ///   3. Una prueba criptográfica de que el solicitante conoce el secreto de sesión.
    ///
    /// Operaciones protegidas: cada una tiene una política (requiere sello válido,
    /// requiere hardware ok, etc.). El motor evalúa la política y registra la decisión.
    ///
    /// No confundas "viene de localhost" con "es el proceso autorizado".
    /// La autenticación es por desafío criptográfico, no por origen de socket.
    /// </summary>
    public static class MotorAutorizacion
    {
        // ── Almacenes ────────────────────────────────────────────────────────

        /// <summary>Tokens activos indexados por Id.</summary>
        private static readonly ConcurrentDictionary<string, TokenSesion> _tokens
            = new ConcurrentDictionary<string, TokenSesion>(StringComparer.Ordinal);

        /// <summary>
        /// Nonces ya usados: clave = hash hex del nonce, valor = UTC de registro.
        /// Los nonces se expiran después de <see cref="TtlNonce"/>.
        /// </summary>
        private static readonly ConcurrentDictionary<string, DateTime> _nonces
            = new ConcurrentDictionary<string, DateTime>(StringComparer.Ordinal);

        /// <summary>Contadores de intentos fallidos por tokenId.</summary>
        private static readonly ConcurrentDictionary<string, RegistroFallos> _fallos
            = new ConcurrentDictionary<string, RegistroFallos>(StringComparer.Ordinal);

        // ── Constantes de política ────────────────────────────────────────────

        private static readonly TimeSpan TtlNonce = TimeSpan.FromSeconds(30);
        private const int TamanoMinimoNonce = 16; // bytes

        // ── Políticas: estado de sello requerido por operación ───────────────
        //
        // Operaciones que solo se permiten si el sello estaba Valido o Autoreparado
        // en el momento de emitir el token (reflejado en sus permisos).
        // La granularidad se impone al emitir el token; aquí validamos permisos.

        // ── API pública ───────────────────────────────────────────────────────

        /// <summary>
        /// Número de tokens no revocados y no expirados actualmente en memoria.
        /// </summary>
        public static int TokenesActivosCount
        {
            get
            {
                int count = 0;
                foreach (var kv in _tokens)
                    if (!kv.Value.Revocado && !kv.Value.EstaExpirado())
                        count++;
                return count;
            }
        }

        // ── EmitirToken ───────────────────────────────────────────────────────

        /// <summary>
        /// Emite un token de sesión si y solo si <paramref name="estadoSello"/>
        /// es <see cref="ResultadoRevision.Valido"/> o
        /// <see cref="ResultadoRevision.Autoreparado"/>.
        /// </summary>
        /// <param name="cuentaId">Identificador de la cuenta.</param>
        /// <param name="estadoSello">Resultado de la revisión del sello hardware.</param>
        /// <param name="ttl">Tiempo de vida del token.</param>
        /// <returns>El token emitido, o <c>null</c> si el sello no es aceptable.</returns>
        public static TokenSesion? EmitirToken(
            string cuentaId,
            ResultadoRevision estadoSello,
            TimeSpan ttl)
        {
            if (string.IsNullOrWhiteSpace(cuentaId))
                throw new ArgumentException("cuentaId no puede ser nulo o vacío.", nameof(cuentaId));

            if (estadoSello == null ||
                (estadoSello.Estado != EstadoVerificacionSello.Valido &&
                 estadoSello.Estado != EstadoVerificacionSello.AutorreparadoDesdeArchivo &&
                 estadoSello.Estado != EstadoVerificacionSello.AutorreparadoDesdeRegistro &&
                 estadoSello.Estado != EstadoVerificacionSello.CadenaIntegraRequiereConfirmacionRiesgo))
            {
                RegistrarAuditoria("EMIT_DENIED",
                    $"cuenta={cuentaId} sello={estadoSello?.Estado} — estado inaceptable.");
                return null;
            }

            // Permisos otorgados según estado del sello
            var permisos = ObtenerPermisosParaSello(estadoSello);
            var token    = new TokenSesion(cuentaId, permisos, ttl);

            _tokens[token.Id] = token;

            RegistrarAuditoria("EMIT_OK",
                $"tokenId={token.Id} cuenta={cuentaId} sello={estadoSello.Estado} " +
                $"expira={token.Expira:O} permisos={string.Join(",", permisos)}");

            return token;
        }

        // ── RevocarToken ──────────────────────────────────────────────────────

        /// <summary>
        /// Revoca el token identificado por <paramref name="tokenId"/>.
        /// El secreto de sesión se pone a cero inmediatamente (ZeroMemory).
        /// </summary>
        /// <returns><c>true</c> si existía y fue revocado; <c>false</c> si no se encontró.</returns>
        public static bool RevocarToken(string tokenId)
        {
            if (string.IsNullOrEmpty(tokenId)) return false;

            if (_tokens.TryRemove(tokenId, out var token))
            {
                token.BorrarSecreto();
                _fallos.TryRemove(tokenId, out _);
                RegistrarAuditoria("REVOKE_OK", $"tokenId={tokenId}");
