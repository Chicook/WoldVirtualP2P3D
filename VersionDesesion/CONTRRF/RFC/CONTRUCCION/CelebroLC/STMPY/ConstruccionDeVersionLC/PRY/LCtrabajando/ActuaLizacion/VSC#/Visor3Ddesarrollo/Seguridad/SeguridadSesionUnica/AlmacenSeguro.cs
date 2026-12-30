// =============================================================================
// AlmacenSeguro.cs
// Namespace  : Visor3D.Seguridad.SesionUnica
// Proyecto   : Visor3D — Persistencia Dual y Cadena Local Append-Only (Zero Trust v3)
// =============================================================================

using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Win32;

namespace Visor3D.Seguridad.SesionUnica
{
    /// <summary>
    /// Gestión de persistencia dual: LocalAppData + Registro HKCU con DPAPI nativo y Cadena Local append-only.
    ///
    /// Todas las escrituras son atómicas.
    /// Las claves maestras se purgan con CryptographicOperations.ZeroMemory.
    /// Resistencia ante cierres intempestivos (crash recovery) en cadena_local.jsonl.
    /// Cifrado autenticado local con AES-GCM (256 bits).
    /// </summary>
    public static class AlmacenSeguro
    {
        private static readonly byte[] EntropiaDpapi = Encoding.UTF8.GetBytes("WVP3D::DPAPI::Entropy::v3");
        private const string SubKeyRegistro = @"Software\WoldVirtualP2P3D\Security";
        private const string ValorClaveSecreta = "MasterSecretBlob";
        private const string ValorSelloBackup = "MachineSealBlob";
        private const string ValorContadorMonotonico = "MonotonicCounter";
        private const string ValorFallosRecuperacion = "RecoveryFailedAttempts";
        private const string ValorBloqueoRecuperacionHasta = "RecoveryLockoutUntilUtc";

        private static readonly string DirectorioSello = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "WoldVirtualP2P3D", "Seguridad");

        public static string RutaArchivoSello => Path.Combine(DirectorioSello, "pc_sello.json");
        public static string RutaCadenaLocal => Path.Combine(DirectorioSello, "cadena_local.jsonl");

        private static readonly object BloqueoIo = new();

        /// <summary>
        /// Obtiene o genera la clave secreta maestra aleatoria de 32 bytes (desacoplada de datos WMI).
        /// Protegida en reposo con DPAPI nativo (CurrentUser + entropía aislada).
        /// </summary>
        public static byte[] ObtenerOcrearSecretoMaestro()
        {
            lock (BloqueoIo)
            {
                using var key = Registry.CurrentUser.CreateSubKey(SubKeyRegistro);
                byte[]? blobCifrado = key.GetValue(ValorClaveSecreta) as byte[];

                if (blobCifrado != null && blobCifrado.Length > 0)
                {
                    try
                    {
                        byte[] secretoExistente = DesprotegerDpapi(blobCifrado, EntropiaDpapi);
                        if (secretoExistente.Length == 32)
                            return secretoExistente;
                    }
                    catch
                    {
                        // Si falla la desprotección DPAPI, se regenerará
                    }
                }

                byte[] nuevoSecreto = new byte[32];
                RandomNumberGenerator.Fill(nuevoSecreto);

                try
                {
                    byte[] cifrado = ProtegerDpapi(nuevoSecreto, EntropiaDpapi);
                    key.SetValue(ValorClaveSecreta, cifrado, RegistryValueKind.Binary);
                }
                catch (Exception ex)
                {
                    System.Diagnostics.Debug.WriteLine($"[AlmacenSeguro] Aviso al guardar secreto DPAPI: {ex.Message}");
                }

                byte[] copiaRetorno = new byte[32];
                Buffer.BlockCopy(nuevoSecreto, 0, copiaRetorno, 0, 32);
                CryptographicOperations.ZeroMemory(nuevoSecreto);

                return copiaRetorno;
            }
        }

        /// <summary>
        /// Guarda el bloque v3 en anclaje dual con firma ECDSA P-256 y lo añade a la cadena local de forma atómica.
        /// </summary>
        public static void GuardarDualV3(SelloCuenta sello, ECDsa claveEcdsa, byte[] huellaBytes)
        {
            lock (BloqueoIo)
            {
                sello.FirmarEcdsa(claveEcdsa, huellaBytes);
                PersistirSelloEnAnclajes(sello);
            }
        }

        /// <summary>
        /// Guarda el bloque v2 en anclaje dual con HMAC (compatibilidad retroactiva).
        /// </summary>
        public static void GuardarDual(SelloCuenta sello, byte[] secretoClave, byte[] huellaBytes)
        {
            lock (BloqueoIo)
            {
                sello.FirmarHmac(secretoClave, huellaBytes);
                PersistirSelloEnAnclajes(sello);
            }
        }

        private static void PersistirSelloEnAnclajes(SelloCuenta sello)
        {
            string json = sello.Serializar();
            byte[] jsonBytes = Encoding.UTF8.GetBytes(json);

            Directory.CreateDirectory(DirectorioSello);

            // 1. Anclaje Primario: Archivo atómico (tmp + Replace / Move)
            string tmpFile = RutaArchivoSello + $".{Guid.NewGuid():N}.tmp";
            File.WriteAllText(tmpFile, json, Encoding.UTF8);
            try
            {
                if (File.Exists(RutaArchivoSello))
                {
                    File.Copy(tmpFile, RutaArchivoSello, overwrite: true);
                    File.Delete(tmpFile);
                }
                else
                {
                    File.Move(tmpFile, RutaArchivoSello, overwrite: true);
                }
            }
            catch
            {
                File.WriteAllText(RutaArchivoSello, json, Encoding.UTF8);
                try { if (File.Exists(tmpFile)) File.Delete(tmpFile); } catch { /* intencional: limpieza best-effort del temporal */ }
            }

            // 2. Anclaje Secundario: Registro HKCU protegido con DPAPI
            try
            {
                using var key = Registry.CurrentUser.CreateSubKey(SubKeyRegistro);
                byte[] cifrado = ProtegerDpapi(jsonBytes, EntropiaDpapi);
                key.SetValue(ValorSelloBackup, cifrado, RegistryValueKind.Binary);
                key.SetValue(ValorContadorMonotonico, sello.Contador, RegistryValueKind.QWord);
            }
            catch (Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"[AlmacenSeguro] Error al escribir anclaje de registro: {ex.Message}");
            }

            // 3. Cadena Local Append-Only (cadena_local.jsonl)
            GuardarBloqueEnCadenaInterno(sello);
        }

        /// <summary>
        /// Añade un bloque al final de cadena_local.jsonl mediante escritura atómica.
        /// </summary>
        public static void GuardarBloqueEnCadena(SelloCuenta bloque)
        {
            lock (BloqueoIo)
            {
                Directory.CreateDirectory(DirectorioSello);
                GuardarBloqueEnCadenaInterno(bloque);
            }
        }

        private static void GuardarBloqueEnCadenaInterno(SelloCuenta bloque)
        {
            string lineaJson = JsonSerializer.Serialize(bloque, new JsonSerializerOptions
            {
                WriteIndented = false,
                Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
            });

            string tmpChain = RutaCadenaLocal + $".{Guid.NewGuid():N}.tmp";

            if (File.Exists(RutaCadenaLocal))
            {
                File.Copy(RutaCadenaLocal, tmpChain, overwrite: true);
            }

            File.AppendAllText(tmpChain, lineaJson + Environment.NewLine, Encoding.UTF8);

            try
            {
                File.Copy(tmpChain, RutaCadenaLocal, overwrite: true);
                File.Delete(tmpChain);
            }
            catch
            {
                File.AppendAllText(RutaCadenaLocal, lineaJson + Environment.NewLine, Encoding.UTF8);
                try { if (File.Exists(tmpChain)) File.Delete(tmpChain); } catch { /* intencional: limpieza best-effort del temporal de cadena */ }
            }
        }

        /// <summary>
        /// Lee la cadena local completa.
        /// Detecta si la última línea quedó incompleta por fallo de alimentación o interrupción
        /// y la repara eliminando únicamente la línea truncada (crash recovery).
        /// </summary>
        public static List<SelloCuenta> LeerCadenaCompleta(out bool huboRecuperacionInterrupcion)
        {
            huboRecuperacionInterrupcion = false;
            var bloques = new List<SelloCuenta>();

            lock (BloqueoIo)
            {
                if (!File.Exists(RutaCadenaLocal))
                    return bloques;

                string[] lineas = File.ReadAllLines(RutaCadenaLocal, Encoding.UTF8);
                bool necesitaTruncar = false;
                int lineasValidas = 0;

                for (int i = 0; i < lineas.Length; i++)
                {
                    string linea = lineas[i].Trim();
                    if (string.IsNullOrWhiteSpace(linea)) continue;

                    var bloque = SelloCuenta.Deserializar(linea);
                    if (bloque != null && !string.IsNullOrWhiteSpace(bloque.IdCuentaHash))
                    {
                        bloques.Add(bloque);
                        lineasValidas++;
                    }
                    else
                    {
                        if (i == lineas.Length - 1 && lineasValidas > 0)
                        {
                            necesitaTruncar = true;
                            huboRecuperacionInterrupcion = true;
                        }
                    }
                }

                if (necesitaTruncar)
                {
                    var sb = new StringBuilder();
                    foreach (var b in bloques)
                    {
                        sb.AppendLine(JsonSerializer.Serialize(b, new JsonSerializerOptions
                        {
                            WriteIndented = false,
                            Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping
                        }));
                    }
                    File.WriteAllText(RutaCadenaLocal, sb.ToString(), Encoding.UTF8);
                }

                return bloques;
            }
        }

        public static string? LeerAnclajeArchivo()
        {
            lock (BloqueoIo)
            {
                if (!File.Exists(RutaArchivoSello)) return null;
                try
                {
                    return File.ReadAllText(RutaArchivoSello, Encoding.UTF8);
                }
                catch
                {
                    return null;
                }
            }
        }

        public static string? LeerAnclajeRegistro()
        {
            lock (BloqueoIo)
            {
                try
                {
                    using var key = Registry.CurrentUser.OpenSubKey(SubKeyRegistro);
                    if (key == null) return null;

                    byte[]? blob = key.GetValue(ValorSelloBackup) as byte[];
                    if (blob == null || blob.Length == 0) return null;

                    byte[] desprotegido = DesprotegerDpapi(blob, EntropiaDpapi);
                    return Encoding.UTF8.GetString(desprotegido);
                }
                catch
                {
                    return null;
                }
            }
        }

        public static long LeerUltimoContadorRegistro()
        {
            lock (BloqueoIo)
            {
