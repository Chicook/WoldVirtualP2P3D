// AntiRollbackGuardia.cs
// Protección avanzada contra rollback con dos líneas de defensa:
//   Línea 1 — Contador monotónico de hardware (TPM NV Index, si disponible)
//   Línea 2 — Hash chain local firmada (append-only en DPAPI + fichero)
// Namespace: Visor3D.Seguridad.SesionUnica
// Compatible: .NET 8 Windows — sin dependencias NuGet externas.

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;

namespace Visor3D.Seguridad.SesionUnica
{
    // ─────────────────────────────────────────────────────────────────────────
    // Tipos públicos
    // ─────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Resultado de las operaciones de anti-rollback.
    /// </summary>
    public enum ResultadoAntiRollback
    {
        Ok,
        ContadorRetrocedido,
        CadenaManipulada,
        TpmNoDisponible,
        ErrorIo
    }

    /// <summary>
    /// Una entrada de la hash chain local.
    /// </summary>
    public struct EntradaCadena
    {
        /// <summary>Valor monotónico del contador en este punto.</summary>
        public long Contador;

        /// <summary>Timestamp UTC en ticks de DateTime (DateTime.UtcNow.Ticks).</summary>
        public long TimestampUtc;

        /// <summary>Hash SHA-256 hex de la entrada anterior ("0000...0" para la primera).</summary>
        public string HashPrevio;

        /// <summary>HMACSHA256(secretoMaestro, payload) en base-64.</summary>
        public string Mac;
    }

    // ─────────────────────────────────────────────────────────────────────────
    // Clase principal
    // ─────────────────────────────────────────────────────────────────────────

    /// <summary>
    /// Protección avanzada contra rollback con dos líneas de defensa:
    ///
    /// Línea 1 — Contador monotónico de hardware (TPM NV Index, si disponible)
    ///   El TPM NV counter es verdaderamente monotónico: ni el admin puede reducirlo
    ///   sin acceso físico. Usa NV Index en el rango NV_ORDINARY (0x01000000).
    ///   P/Invoke a tbs.dll (Tbsi_Context_Create, Tbsi_Submit_Command) para comandos TPM2.
    ///   NOTA: en PCs domésticos, el acceso a NV índices puede requerir autorización de Owner.
    ///   Si falla, se degrada graciosamente a la Línea 2.
    ///
    /// Línea 2 — Hash chain local firmada (append-only en DPAPI + fichero)
    ///   Cadena de bloques local: cada incremento de contador añade una entrada firmada.
    ///   Hash(entrada_N) = SHA256(contador_N | timestamp_N | Hash(entrada_N-1) | mac_N)
    ///   mac_N = HMACSHA256(secreto_maestro, payload_completo)
    ///   Almacenada en %LOCALAPPDATA%\WoldVirtualP2P3D\Seguridad\rollback_chain.jsonl
    ///   Detecta rollback al comparar el último contador de la cadena con el contador
    ///   solicitado. No PREVIENE el rollback por un admin, pero lo DETECTA y bloquea.
    /// </summary>
    public static class AntiRollbackGuardia
    {
        // ─── Rutas ───────────────────────────────────────────────────────────

        private static readonly string _directorioSeguridad = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D", "Seguridad");

        private static readonly string _rutaCadena = Path.Combine(
            _directorioSeguridad, "rollback_chain.jsonl");

        // ─── Sincronización ──────────────────────────────────────────────────

        private static readonly ReaderWriterLockSlim _rw = new ReaderWriterLockSlim();

        // ─── Constantes TPM NV ───────────────────────────────────────────────

        // NV Index ordinario en espacio de usuario (handle 0x01xxxxxx)
        private const uint TPM_NV_INDEX = 0x01500001u;   // índice elegido para esta app

        // Tamaño del contador NV (8 bytes = uint64)
        private const ushort TPM_NV_SIZE = 8;

        // ─────────────────────────────────────────────────────────────────────
        // API pública
        // ─────────────────────────────────────────────────────────────────────

        /// <summary>
        /// Lee el contador monotónico actual.
        /// Intenta leer del TPM NV Index primero; si falla, usa la cadena local.
        /// Devuelve -1 si no hay ningún contador disponible.
        /// Never throws.
        /// </summary>
        public static long ObtenerContadorActual()
        {
            try
            {
                // Línea 1: TPM NV counter
                if (TpmNvDisponible())
                {
                    long tpmVal = TpmNvLeer();
                    if (tpmVal >= 0) return tpmVal;
                }

                // Línea 2: último valor de la cadena local
                _rw.EnterReadLock();
                try
                {
                    EntradaCadena? ultima = LeerUltimaEntradaInterno();
                    return ultima.HasValue ? ultima.Value.Contador : 0L;
                }
                finally { _rw.ExitReadLock(); }
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[AntiRollback] ObtenerContadorActual error: {ex.Message}");
                return -1L;
            }
        }

        /// <summary>
        /// Devuelve el modo activo de protección contra rollback:
        /// "TPM2_Hardware_NV" si el índice NV por hardware está operativo,
        /// o "CadenaLocal_Firmada_DPAPI (Fallback)" si opera en modo degradado local.
        /// </summary>
        public static string ObtenerModoActivo()
        {
            if (TpmNvDisponible())
                return "TPM2_Hardware_NV";
            return "CadenaLocal_Firmada_DPAPI (Fallback)";
        }

        /// <summary>
        /// Incrementa (o establece) el contador al valor <paramref name="nuevoValor"/>.
        /// Verifica que no hay retroceso antes de guardar.
        /// ZeroMemory sobre <paramref name="secretoMaestro"/> al terminar.
        /// Never throws.
        /// </summary>
        public static ResultadoAntiRollback IncrementarContador(long nuevoValor, byte[] secretoMaestro)
        {
            if (secretoMaestro == null) return ResultadoAntiRollback.CadenaManipulada;
            try
            {
                // Primero verificar que no retrocede
                ResultadoAntiRollback chk = VerificarNoRetroceso(nuevoValor, secretoMaestro);
                if (chk != ResultadoAntiRollback.Ok) return chk;

                // Intentar actualizar TPM NV (best-effort; no es fatal si falla)
                bool tpmOk = false;
                if (TpmNvDisponible())
                    tpmOk = TpmNvIncrementar(nuevoValor);

                // Siempre actualizar la cadena local
                ResultadoAntiRollback res = AgregarEntradaCadena(nuevoValor, secretoMaestro);

                _ = tpmOk; // suprimir warning; TPM es best-effort
                return res;
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[AntiRollback] IncrementarContador error: {ex.Message}");
                return ResultadoAntiRollback.ErrorIo;
            }
            finally
            {
                ZeroMemory(secretoMaestro);
            }
        }

        /// <summary>
        /// Verifica que <paramref name="contadorSolicitado"/> no es un retroceso
        /// respecto al último contador conocido.
        /// ZeroMemory sobre <paramref name="secretoMaestro"/> al terminar.
        /// Never throws.
        /// </summary>
        public static ResultadoAntiRollback VerificarNoRetroceso(long contadorSolicitado, byte[] secretoMaestro)
        {
            if (secretoMaestro == null) return ResultadoAntiRollback.CadenaManipulada;
            try
            {
                _rw.EnterReadLock();
                EntradaCadena? ultima;
                try { ultima = LeerUltimaEntradaInterno(); }
                finally { _rw.ExitReadLock(); }

                if (!ultima.HasValue)
                    return ResultadoAntiRollback.Ok; // primera entrada, sin histórico

                // Verificar retroceso
                if (contadorSolicitado < ultima.Value.Contador)
                    return ResultadoAntiRollback.ContadorRetrocedido;

                // Verificar MAC de la última entrada para detectar manipulación
                if (!ValidarMac(ultima.Value, secretoMaestro))
                    return ResultadoAntiRollback.CadenaManipulada;

                return ResultadoAntiRollback.Ok;
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[AntiRollback] VerificarNoRetroceso error: {ex.Message}");
                return ResultadoAntiRollback.ErrorIo;
            }
            finally
            {
                ZeroMemory(secretoMaestro);
            }
        }

        /// <summary>
        /// Comprueba si el TPM NV Index está disponible y operativo.
        /// Never throws; devuelve false en cualquier error.
        /// </summary>
        public static bool TpmNvDisponible()
        {
            try
            {
                return TpmNvComprobar();
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[AntiRollback] TpmNvDisponible error: {ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// Verifica la integridad completa de la cadena local:
        /// comprueba que cada entrada enlaza correctamente con la anterior
        /// y que todos los MACs son válidos.
        /// ZeroMemory sobre <paramref name="secretoMaestro"/> al terminar.
        /// Never throws.
        /// </summary>
        public static (bool ok, string detalle) VerificarIntegridadCadenaLocal(byte[] secretoMaestro)
        {
            if (secretoMaestro == null)
                return (false, "secretoMaestro nulo.");
            try
            {
                _rw.EnterReadLock();
                List<EntradaCadena> entradas;
                try { entradas = LeerTodasLasEntradas(); }
                finally { _rw.ExitReadLock(); }

                if (entradas.Count == 0)
                    return (true, "Cadena vacía (sin entradas).");

                string hashAnterior = new string('0', 64); // hash ficticio para la primera
                for (int i = 0; i < entradas.Count; i++)
                {
                    EntradaCadena e = entradas[i];

                    // Verificar enlace de hash
                    if (i > 0)
                    {
                        string hashEsperado = ComputarHashEntrada(entradas[i - 1]);
                        if (!string.Equals(e.HashPrevio, hashEsperado, StringComparison.Ordinal))
                            return (false, $"Entrada #{i}: HashPrevio no coincide (cadena rota).");
                    }

                    // Verificar MAC
                    if (!ValidarMac(e, secretoMaestro))
                        return (false, $"Entrada #{i}: MAC inválido (manipulación detectada).");

                    // Verificar monotonía
                    if (i > 0 && e.Contador < entradas[i - 1].Contador)
                        return (false, $"Entrada #{i}: contador retrocedió de {entradas[i - 1].Contador} a {e.Contador}.");

                    hashAnterior = ComputarHashEntrada(e);
                }

                _ = hashAnterior;
                return (true, $"Cadena íntegra. {entradas.Count} entradas verificadas.");
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"[AntiRollback] VerificarIntegridadCadenaLocal error: {ex.Message}");
                return (false, $"Error interno: {ex.Message}");
            }
            finally
            {
                ZeroMemory(secretoMaestro);
            }
        }
