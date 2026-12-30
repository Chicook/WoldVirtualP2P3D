// =============================================================================
// SeguridadSelfTest.cs
// Namespace  : Visor3D.Seguridad.SesionUnica
// Proyecto   : Visor3D — Suite Integral de Pruebas de Seguridad y Resiliencia (v3)
// =============================================================================

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using Visor3D.Services;
using Visor3D.Seguridad.Blindaje;

namespace Visor3D.Seguridad.SesionUnica
{
    /// <summary>
    /// Suite de autodiagnóstico integral para el subsistema Zero Trust y la cadena local.
    /// Ejecutable mediante Visor3D --seguridad-selftest.
    /// </summary>
    public static class SeguridadSelfTest
    {
        public static int Run()
        {
            var salida = new StringBuilder();
            int fallos = 0;
            int total = 0;

            void Check(string nombre, bool ok, string detalle = "")
            {
                total++;
                if (!ok) fallos++;
                string linea = $"[{(ok ? "OK" : "FALLO")}] {nombre}" +
                               (string.IsNullOrWhiteSpace(detalle) ? "" : $" — {detalle}");
                salida.AppendLine(linea);
                VisorLog.Info($"[seguridad-selftest] {linea}");
            }

            VisorLog.Info("[seguridad-selftest] Iniciando suite exhaustiva de seguridad y cadena local v3...");

            // ── Test 1: Manipulación de firma HMAC (Tampering) ─────────────────
            try
            {
                byte[] secreto = new byte[32];
                RandomNumberGenerator.Fill(secreto);
                byte[] huella = Encoding.UTF8.GetBytes("test-machine-fingerprint-123");

                var bloque = new SelloCuenta
                {
                    VersionFormato = 2,
                    IdCuentaHash = "acc-test-1",
                    Indice = 0,
                    Contador = 1
                };

                bloque.FirmarHmac(secreto, huella);
                bool firmaValida = bloque.VerificarMac(secreto, huella);

                // Modificar MAC
                bloque.Mac = "ff" + bloque.Mac.Substring(2);
                bool firmaInvalida = !bloque.VerificarMac(secreto, huella);

                Check("HMAC_Tampering_Deteccion", firmaValida && firmaInvalida, "Detección exacta de MAC alterado");
                CryptographicOperations.ZeroMemory(secreto);
            }
            catch (Exception ex)
            {
                Check("HMAC_Tampering_Deteccion", false, ex.Message);
            }

            // ── Test 2: Codificador Base32 con Checksum Crockford ─────────────
            try
            {
                byte[] datos = new byte[32];
                RandomNumberGenerator.Fill(datos);

                string codificado = CodificadorBase32.CodificarConChecksum(datos);
                byte[]? decodificado = CodificadorBase32.DecodificarConChecksum(codificado);

                bool match = decodificado != null && CryptographicOperations.FixedTimeEquals(datos, decodificado);

                // Probar rechazo con alteración garantizada de bits de datos
                char first = codificado[0];
                char replacement = (first == 'A') ? 'B' : 'A';
                string alterado = replacement + codificado.Substring(1);
                byte[]? decAlterado = CodificadorBase32.DecodificarConChecksum(alterado);

                string diag = $"match={match}, decNull={decodificado == null}, altNull={decAlterado == null}";
                Check("Base32_Checksum_Validacion", match && decAlterado == null, $"Codificación y verificación de checksum en Base32 ({diag})");
                CryptographicOperations.ZeroMemory(datos);
                if (decodificado != null) CryptographicOperations.ZeroMemory(decodificado);
            }
            catch (Exception ex)
            {
                Check("Base32_Checksum_Validacion", false, ex.Message);
            }

            // ── Test 3: Coincidencia difusa de Hardware (3 de 5 y 2 de 5) ──────
            try
            {
                var original = new List<string> { "mb_1", "cpu_1", "bios_1", "disk_1", "guid_1" };
                var con3 = new List<string> { "mb_1", "cpu_1", "nuevo_bios", "nuevo_disk", "guid_1" };
                var con2 = new List<string> { "mb_1", "nuevo_cpu", "nuevo_bios", "nuevo_disk", "guid_1" };

                bool acepta3 = MaquinaHuellaDigital.CoincideFuzzy(original, con3, umbral: 3);
                bool rechaza2 = !MaquinaHuellaDigital.CoincideFuzzy(original, con2, umbral: 3);

                Check("Hardware_CoincidenciaDifusa", acepta3 && rechaza2, "3/5 aceptado como señal de riesgo, 2/5 rechazado");
            }
            catch (Exception ex)
            {
                Check("Hardware_CoincidenciaDifusa", false, ex.Message);
            }

            // ── Test 4: Recuperación Nivel 3 con código correcto e incorrecto ───
            try
            {
                SelloCuenta.GenerarNuevoParRecuperacion(
                    out byte[] rawCode,
                    out string saltHex,
                    out string compromisoHex,
                    out string base32Legible);

                bool validaBien = SelloCuenta.VerificarCodigoRecuperacion(base32Legible, saltHex, compromisoHex);
                bool rechazaMal = !SelloCuenta.VerificarCodigoRecuperacion("ABCDEF-GHIJKL-MNOPQR", saltHex, compromisoHex);

                Check("Recuperacion_Nivel3_Codigo", validaBien && rechazaMal, "Validación de compromiso de código Base32");
                CryptographicOperations.ZeroMemory(rawCode);
            }
            catch (Exception ex)
            {
                Check("Recuperacion_Nivel3_Codigo", false, ex.Message);
            }

            // ── Test 5: Persistencia de Bloqueo por Backoff ───────────────────
            try
            {
                AlmacenSeguro.ReiniciarBloqueoRecuperacion();
                bool noBloqueadoInicial = !AlmacenSeguro.EstaBloqueadoPorBackoff(out _);

                AlmacenSeguro.RegistrarFalloRecuperacionPersistente();
                AlmacenSeguro.RegistrarFalloRecuperacionPersistente();
                AlmacenSeguro.RegistrarFalloRecuperacionPersistente();
                AlmacenSeguro.RegistrarFalloRecuperacionPersistente();

                bool bloqueado = AlmacenSeguro.EstaBloqueadoPorBackoff(out long segsRestantes);
                AlmacenSeguro.ReiniciarBloqueoRecuperacion();

                Check("Recuperacion_BackoffPersistente", noBloqueadoInicial && bloqueado && segsRestantes > 0,
                    $"Backoff persistente activo ({segsRestantes}s)");
            }
            catch (Exception ex)
            {
                Check("Recuperacion_BackoffPersistente", false, ex.Message);
            }

            // ── Test 6: Detección de Rollback (Contador retrocedido) ───────────
            try
            {
                byte[] secreto = new byte[32];
                RandomNumberGenerator.Fill(secreto);

                AntiRollbackGuardia.IncrementarContador(20, secreto);
                var retroceso = AntiRollbackGuardia.VerificarNoRetroceso(15, secreto);

                Check("AntiRollback_RetrocesoContador", retroceso == ResultadoAntiRollback.ContadorRetrocedido,
                    "Contador inferior bloqueado como rollback");
                CryptographicOperations.ZeroMemory(secreto);
            }
            catch (Exception ex)
            {
                Check("AntiRollback_RetrocesoContador", false, ex.Message);
            }

            // ── Test 7: Firma ECDSA P-256 v3 y Verificación con Clave Pública ──
            try
            {
                using var ecdsa = ECDsa.Create(ECCurve.NamedCurves.nistP256);
                byte[] huella = Encoding.UTF8.GetBytes("hw-fingerprint-v3");

                var bloqueV3 = new SelloCuenta
                {
                    VersionFormato = 3,
                    IdCuentaHash = "acc-v3-test",
                    Indice = 0,
                    Contador = 1
                };

                bloqueV3.FirmarEcdsa(ecdsa, huella);
                bool ecdsaValida = bloqueV3.VerificarEcdsa(huella);

                // Modificar firma
                bloqueV3.FirmaEcdsa = Convert.ToBase64String(Encoding.UTF8.GetBytes("firma_falsa_manipulada"));
                bool ecdsaInvalida = !bloqueV3.VerificarEcdsa(huella);

                Check("ECDSA_P256_FirmaYVerificacion", ecdsaValida && ecdsaInvalida, "Firma ECDSA P-256 válida y rechazo de alteración");
            }
            catch (Exception ex)
            {
                Check("ECDSA_P256_FirmaYVerificacion", false, ex.Message);
            }

            // ── Test 8: Migración Transparente v1 -> v2 -> v3 ──────────────────
            try
            {
                string jsonV1 = "{\"maquina_id\":\"wmi_hash_v1\",\"uuid\":\"user-uuid-legacy-1234\",\"creado\":\"2026-01-01\",\"firma\":\"112233\"}";
                using var ecdsa = ECDsa.Create(ECCurve.NamedCurves.nistP256);
                byte[] huella = Encoding.UTF8.GetBytes("test-hw-migracion");

                var bloqueV3 = SelloCuenta.MigrarDesdeV1(jsonV1, ecdsa, huella, out string code32);
                bool migradoV3Ok = bloqueV3.VersionFormato == 3 &&
                                   bloqueV3.VerificarEcdsa(huella) &&
                                   !string.IsNullOrWhiteSpace(code32);

                Check("Migracion_Sello_V1_a_V3", migradoV3Ok, "Migración directa de formato legado v1 a bloque v3 con ECDSA");
            }
            catch (Exception ex)
            {
                Check("Migracion_Sello_V1_a_V3", false, ex.Message);
            }

            // ── Test 9: Proveedor de Claves por Capacidades y Fallback ─────────
            try
            {
                var prov = ProveedorClaves.Instancia;
                var nivel = prov.NivelActivo;
                string spki = prov.ObtenerClavePublicaSpkiBase64();

                byte[] payload = Encoding.UTF8.GetBytes("test-payload-cng-dpapi");
                byte[] firma = prov.FirmarPayload(payload);
                bool verifOk = ProveedorClaves.VerificarFirma(payload, firma, spki);

                Check("ProveedorClaves_Capacidades", verifOk && !string.IsNullOrWhiteSpace(spki),
                    $"Nivel activo: {nivel} ({prov.MotivoDegradacion})");
            }
            catch (Exception ex)
            {
                Check("ProveedorClaves_Capacidades", false, ex.Message);
            }

            // ── Test 10: Endurecimiento de Proceso y Diagnóstico de Depurador ──
            try
            {
                EndurecimientoProceso.AplicarMitigaciones();
                var estadoProc = EndurecimientoProceso.Diagnosticar();
                bool procOk = estadoProc != null && !string.IsNullOrWhiteSpace(estadoProc.Diagnostico);

                string detalleProc = estadoProc == null
                    ? "Diagnóstico no disponible"
                    : $"DEP={estadoProc.DepHabilitado}|DllSearch={estadoProc.DllSearchRestringido}|Depurador={estadoProc.DepuradorPresente}";
                Check("EndurecimientoProceso_Mitigaciones", procOk, detalleProc);
            }
            catch (Exception ex)
            {
                Check("EndurecimientoProceso_Mitigaciones", false, ex.Message);
            }

            // ── Test 11: Árbitro de Testigos Anti-Rollback ─────────────────────
            try
            {
                // Caso A: Rollback evidente
                var arbRollback = ArbitroTestigosContador.Arbitrar(
                    contadorPropuesto: 5,
                    contadorCabezaCadena: 10,
                    contadorRegistroHkcu: 10,
                    contadorArchivoDisco: 10);

                // Caso B: Normal
                var arbNormal = ArbitroTestigosContador.Arbitrar(
                    contadorPropuesto: 11,
                    contadorCabezaCadena: 10,
                    contadorRegistroHkcu: 10,
                    contadorArchivoDisco: 10);

                bool arbitrajeOk = arbRollback.RollbackDetectado && arbNormal.EsValido && !arbNormal.RollbackDetectado;
                Check("ArbitroTestigos_Rollback", arbitrajeOk, "Arbitraje de discrepancias en testigos y rechazo de retroceso");
            }
            catch (Exception ex)
            {
                Check("ArbitroTestigos_Rollback", false, ex.Message);
            }

            // ── Test 12: Checkpoint Canónico y Simulador de Testigo P2P ────────
            try
            {
                var cp = new CheckpointCanonico
                {
                    IdCuentaHash = "acc-checkpoint-01",
                    TamanioCadena = 5,
                    HashCabeza = new string('a', 64),
                    ContadorMonotonico = 5
                };

                using var claveNodo = ECDsa.Create(ECCurve.NamedCurves.nistP256);
                string spkiNodo = Convert.ToBase64String(claveNodo.ExportSubjectPublicKeyInfo());
                cp.FirmarNodo(claveNodo);
                bool nodoValido = cp.VerificarFirmaNodo(spkiNodo);

                using var testigo = new SimuladorTestigoLocal("testigo_p2p_simulado");
                var resAtestacion = testigo.AtestarCheckpointAsync(cp).GetAwaiter().GetResult();
                bool atestacionOk = resAtestacion.Exitoso && resAtestacion.Firma != null;

                Check("CheckpointCanonico_Y_TestigoP2P", nodoValido && atestacionOk, "Firma de checkpoint y co-firma de testigo simulado");
            }
            catch (Exception ex)
            {
                Check("CheckpointCanonico_Y_TestigoP2P", false, ex.Message);
            }

            // ── Test 13: Cifrado y Descifrado Autenticado AES-GCM (256 bits) ───
            try
            {
                byte[] claveAes = new byte[32];
                RandomNumberGenerator.Fill(claveAes);
                byte[] secretoClaro = Encoding.UTF8.GetBytes("estado_sensible_usuario_p2p_lucia");

                byte[] cipher = AlmacenSeguro.CifrarDatosSensibles(secretoClaro, claveAes, out byte[] nonce, out byte[] tag);
                byte[] recovered = AlmacenSeguro.DescifrarDatosSensibles(cipher, claveAes, nonce, tag);

                bool aesOk = CryptographicOperations.FixedTimeEquals(secretoClaro, recovered);
                Check("Cifrado_AesGcm_DatosSensibles", aesOk, "Cifrado y descifrado autenticado AES-GCM con verificación de tag");
                CryptographicOperations.ZeroMemory(claveAes);
                CryptographicOperations.ZeroMemory(secretoClaro);
                CryptographicOperations.ZeroMemory(recovered);
            }
            catch (Exception ex)
            {
                Check("Cifrado_AesGcm_DatosSensibles", false, ex.Message);
            }

            // ── Test 14: Rendimiento de Huella: SMBIOS Nativo y Caché ──────────
            try
            {
                var sw = Stopwatch.StartNew();
                string huella1 = MaquinaHuellaDigital.Obtener();
                sw.Stop();
                double tFrioMs = sw.Elapsed.TotalMilliseconds;

                sw.Restart();
                string huella2 = MaquinaHuellaDigital.Obtener();
                sw.Stop();
                double tCalienteMs = sw.Elapsed.TotalMilliseconds;

                bool cacheOk = string.Equals(huella1, huella2, StringComparison.Ordinal) && tCalienteMs < 0.1;
                Check("Rendimiento_Huella_Cache", cacheOk,
                    $"Huella caliente: {tCalienteMs:F4}ms (Frío inicial: {tFrioMs:F2}ms)");
            }
            catch (Exception ex)
            {
                Check("Rendimiento_Huella_Cache", false, ex.Message);
            }

            // ── Test 15: Zero-Trust Path Traversal y Prevención de Escape ──────
            try
            {
                bool rechazoRelativo = false;
                try
                {
                    FronteraSeguraZeroTrust.ExigirFrontera(@"../../Windows/System32/cmd.exe", "TestRelativo");
                }
                catch (SecurityBoundaryException)
                {
                    rechazoRelativo = true;
                }

                bool rechazoAbsoluto = false;
                try
                {
                    FronteraSeguraZeroTrust.ExigirFrontera(@"C:\Windows\System32\drivers\etc\hosts", "TestAbsoluto");
                }
                catch (SecurityBoundaryException)
                {
                    rechazoAbsoluto = true;
                }

                bool rechazoStream = !FronteraSeguraZeroTrust.EsRutaPermitida(@"archivo.txt:stream_oculto", out _);
                bool rechazoDispositivo = !FronteraSeguraZeroTrust.EsRutaPermitida(@"CON", out _);

                bool todoRechazado = rechazoRelativo && rechazoAbsoluto && rechazoStream && rechazoDispositivo;
                Check("ZeroTrust_PathTraversal_Rechazo", todoRechazado,
                    "Rechazo estricto de traversal relativo, escape absoluto, streams y dispositivos reservados");
            }
            catch (Exception ex)
            {
                Check("ZeroTrust_PathTraversal_Rechazo", false, ex.Message);
            }

            // ── Test 16: Zero-Trust Validación de Rutas Canónicas Permitidas ────
            try
            {
                string rutaRepo = Path.Combine(FronteraSeguraZeroTrust.RaizRepositorio, "VersionDesesion");
                string rutaAppData = Path.Combine(FronteraSeguraZeroTrust.AppDataSeguro, "Seguridad");

                bool repoPermitido = FronteraSeguraZeroTrust.EsRutaPermitida(rutaRepo, out string canRepo) &&
                                     !string.IsNullOrEmpty(canRepo);
                bool appDataPermitido = FronteraSeguraZeroTrust.EsRutaPermitida(rutaAppData, out string canAppData) &&
                                        !string.IsNullOrEmpty(canAppData);

                Check("ZeroTrust_Frontera_Permitida", repoPermitido && appDataPermitido,
                    "Aceptación verificada de rutas legítimas en REPO_ROOT y AppData");
            }
            catch (Exception ex)
            {
                Check("ZeroTrust_Frontera_Permitida", false, ex.Message);
            }

            // ── Test 17: Zero-Trust Validación de Argumentos Nombrados y Posicionales 
            try
            {
                bool excepcionPropagada = false;
                try
                {
                    FronteraSeguraZeroTrust.ValidarArgumentos(
                        ("posicional_0", "VersionDesesion"),
                        ("posicional_1", 12345),
                        ("kwarg_peligroso", @"..\..\..\..\..\..\Windows\System32")
                    );
                }
                catch (SecurityBoundaryException)
                {
                    excepcionPropagada = true; // Comprobación clave: la excepción NO fue suprimida
                }

                Check("ZeroTrust_Argumentos_SinSupresion", excepcionPropagada,
                    "Validación integral de argumentos y garantía de no-supresión de excepciones de frontera");
            }
            catch (Exception ex)
            {
                Check("ZeroTrust_Argumentos_SinSupresion", false, ex.Message);
            }

            // ── Test 18: Zero-Trust Gestión Segura de Procesos y Verificación PID 
            try
            {
                const string servicioPrueba = "test_servicio_seguridad";
                int pidActual = Process.GetCurrentProcess().Id;

                FronteraSeguraZeroTrust.RegistrarPidServicio(servicioPrueba, pidActual);
                int? leido = FronteraSeguraZeroTrust.ObtenerPidRegistrado(servicioPrueba);
                bool pidCoincide = leido.HasValue && leido.Value == pidActual;

                // Verificar proceso con script inexistente (debe rechazar sin wildcard ni matar nada)
                bool rechazaScriptAjeno = !FronteraSeguraZeroTrust.EsProcesoValidoYSeguro(pidActual, "script_inexistente_malicioso.py", out _);

                // Probar rechazo con PID inválido
                bool rechazaPidInvalido = !FronteraSeguraZeroTrust.EsProcesoValidoYSeguro(99999999, "servidor.py", out _);

                FronteraSeguraZeroTrust.LimpiarPidRegistrado(servicioPrueba);
                bool limpiado = FronteraSeguraZeroTrust.ObtenerPidRegistrado(servicioPrueba) == null;

                bool gestionOk = pidCoincide && rechazaScriptAjeno && rechazaPidInvalido && limpiado;
                Check("ZeroTrust_GestionProcesos_PID", gestionOk,
                    "Ciclo de vida de PID atómico, validación estricta y eliminación de comodines PowerShell");
            }
            catch (Exception ex)
            {
                Check("ZeroTrust_GestionProcesos_PID", false, ex.Message);
            }

            // ── Test 19: Salvaguardas Críticas en Operaciones de Archivos ────────
            try
            {
                bool borradoRaizImpedido = false;
                try
                {
                    FronteraSeguraZeroTrust.LimpiarDirectorioSeguro(FronteraSeguraZeroTrust.RaizRepositorio, permitirRecursivo: true);
                }
                catch (SecurityBoundaryException)
                {
                    borradoRaizImpedido = true;
                }

                string tmpFile = Path.Combine(FronteraSeguraZeroTrust.AppDataSeguro, "test_seguro_zero_trust.tmp");
                File.WriteAllText(tmpFile, "zero_trust_verification_token");
                bool archivoEliminado = FronteraSeguraZeroTrust.EliminarArchivoSeguro(tmpFile);
                bool yaNoExiste = !File.Exists(tmpFile);

                bool salvaguardasOk = borradoRaizImpedido && archivoEliminado && yaNoExiste;
                Check("ZeroTrust_OperacionesArchivos_Safeguards", salvaguardasOk,
                    "Protección de raíz contra borrado recursivo y eliminación contenida con salvaguardas");
            }
            catch (Exception ex)
            {
                Check("ZeroTrust_OperacionesArchivos_Safeguards", false, ex.Message);
            }

            // ── Test 20: Blindaje criptográfico y comparación constante ──────────
            try
            {
                string token = CriptoSegura.NuevoTokenHex();
                bool tokenOk = CriptoSegura.EsTokenHex(token) && !CriptoSegura.EsTokenHex(token.ToUpperInvariant());
                bool igualOk = CriptoSegura.IgualesTiempoConstante("abc", "abc") &&
                               !CriptoSegura.IgualesTiempoConstante("abc", "abd") &&
                               !CriptoSegura.IgualesTiempoConstante((string?)null, (string?)null);
                byte[] secreto = CriptoSegura.NuevoSecreto(32);
                string mac = CriptoSegura.HmacBase64(secreto, "datos");
                bool macOk = CriptoSegura.VerificarHmacBase64(secreto, "datos", mac) &&
                             !CriptoSegura.VerificarHmacBase64(secreto, "datos-otros", mac);
                CriptoSegura.ZeroMemory(secreto);
                Check("Blindaje_Criptografia_Constante", tokenOk && igualOk && macOk,
                    "Token hex, comparación en tiempo constante y HMAC verificados");
            }
            catch(Exception ex){
                Check("Blindaje_Criptografia_Constante", false, ex.Message);
            }

            // ── Test 21: Límites de entrada JSON y streams ──────────────────────
            try
            {
                bool jsonOk = false;
                using (var doc = LimitesEntrada.ParsearJson("{\"ok\":true}"))
                    jsonOk = doc.RootElement.GetProperty("ok").GetBoolean();

                bool jsonProfundoRechazado = false;
                try { using var _ = LimitesEntrada.ParsearJson(new string('[', 40) + new string(']', 40)); }
                catch (EntradaInvalidaException) { jsonProfundoRechazado = true; }

                bool streamRechazado = false;
                try
                {
                    using var ms = new MemoryStream(new byte[64]);
                    LimitesEntrada.LeerBytesAcotados(ms, 16);
                }
                catch (EntradaInvalidaException) { streamRechazado = true; }

                Check("Blindaje_Limites_Entrada", jsonOk && jsonProfundoRechazado && streamRechazado,
                    "Parseo JSON acotado y rechazo de streams que exceden el límite");
            }
            catch(Exception ex){
                Check("Blindaje_Limites_Entrada", false, ex.Message);
            }

            // ── Test 22: URLs seguras y frontera SSRF ───────────────────────────
            try
            {
                bool httpsOk = UrlSegura.EsUrlHttpsPublica("https://example.com/a", out _);
                bool credencialesRechazadas = !UrlSegura.EsUrlHttpValida("https://user:pass@example.com", out _);
                bool parLocalRechazado = !UrlSegura.EsUrlParPermitida("http://127.0.0.1:8080", out _) &&
                                         !UrlSegura.EsUrlParPermitida("http://169.254.169.254/latest", out _);
                bool parLanPermitido = UrlSegura.EsUrlParPermitida("http://192.168.1.10:8911", out _);
                bool traversalRechazado = !UrlSegura.EsRutaWebPermitida("/ipfs/../secret") &&
                                          !UrlSegura.EsRutaWebPermitida("/ipfs/%2e%2e/secret");
                Check("Blindaje_UrlSegura_SSRF", httpsOk && credencialesRechazadas && parLocalRechazado &&
                    parLanPermitido && traversalRechazado,
                    "Esquema HTTPS, credenciales, destinos locales y travesía de rutas");
            }
            catch(Exception ex){
                Check("Blindaje_UrlSegura_SSRF", false, ex.Message);
            }

            // ── Test 23: Confinamiento de rutas y ZIP seguro ────────────────────
            try
            {
                string raizTemp = Path.Combine(Path.GetTempPath(), "wvp_blindaje_" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(raizTemp);
                try
                {
                    string contenida = RutasSeguras.CombinarBajoRaiz(raizTemp, "sub/archivo.txt");
                    bool contenidaOk = RutasSeguras.EsRutaContenida(raizTemp, contenida, out _);

                    bool traversalRechazado = false;
                    try { RutasSeguras.CombinarBajoRaiz(raizTemp, "../fuera.txt"); }
                    catch (InvalidDataException) { traversalRechazado = true; }

                    bool zipSlipRechazado = false;
                    using (var bad = new MemoryStream())
                    {
                        using (var za = new System.IO.Compression.ZipArchive(bad, System.IO.Compression.ZipArchiveMode.Create, true))
                            za.CreateEntry("../evil.txt");
                        bad.Position = 0;
                        try
                        {
                            RutasSeguras.ExtraerZipSeguro(bad, raizTemp,
                                maxTotalBytes: 1024, maxEntryBytes: 1024, maxEntries: 10);
                        }
                        catch (InvalidDataException) { zipSlipRechazado = true; }
                    }

                    bool zipBuenoOk = false;
                    using (var bueno = new MemoryStream())
                    {
                        using (var za = new System.IO.Compression.ZipArchive(bueno, System.IO.Compression.ZipArchiveMode.Create, true))
                        {
                            var e = za.CreateEntry("ok.txt");
                            using var w = new StreamWriter(e.Open());
                            w.Write("hola");
                        }
                        bueno.Position = 0;
                        long totalBytes = RutasSeguras.ExtraerZipSeguro(bueno, raizTemp,
                            maxTotalBytes: 1024, maxEntryBytes: 1024, maxEntries: 10);
                        zipBuenoOk = totalBytes == 4 && File.Exists(Path.Combine(raizTemp, "ok.txt"));
                    }

                    bool borradoRechazaRaiz = !RutasSeguras.EsDirectorioSeguroParaBorrado(
                        Path.GetPathRoot(raizTemp), out _);
                    RutasSeguras.EliminarDirectorioSeguro(raizTemp);
                    bool borradoOk = !Directory.Exists(raizTemp);

                    Check("Blindaje_Rutas_ZipSeguro", contenidaOk && traversalRechazado && zipSlipRechazado &&
                        zipBuenoOk && borradoRechazaRaiz && borradoOk,
                        "Rutas confinadas, zip-slip rechazado, extracción medida y borrado seguro");
                }
                finally
                {
                    try { if (Directory.Exists(raizTemp)) Directory.Delete(raizTemp, true); }
                    catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
                }
            }
            catch(Exception ex){
                Check("Blindaje_Rutas_ZipSeguro", false, ex.Message);
            }

            // ── Test 24: Lanzamiento de procesos sin shell ──────────────────────
            try
            {
                bool relativoRechazado = false;
                try { ProcesoSeguro.Crear("cmd.exe"); }
                catch (ArgumentException) { relativoRechazado = true; }

                var psi = ProcesoSeguro.Crear(
                    Path.Combine(Environment.SystemDirectory, "cmd.exe"),
                    new[] { "/c", "exit", "0" });
                bool psiOk = !psi.UseShellExecute && psi.FileName.EndsWith("cmd.exe", StringComparison.OrdinalIgnoreCase) &&
                             psi.ArgumentList.Count == 3;
                bool batchPeligroso = !ProcesoSeguro.EsRutaBatchSegura(@"C:\tmp\a&b.bat") &&
                                      !ProcesoSeguro.EsRutaBatchSegura(@"C:\tmp\%PATH%.bat");
                Check("Blindaje_ProcesoSeguro", relativoRechazado && psiOk && batchPeligroso,
                    "Procesos sin shell con rutas absolutas y rechazo de metacaracteres batch");
            }
            catch(Exception ex){
                Check("Blindaje_ProcesoSeguro", false, ex.Message);
            }

            // ── Test 25: Política de credenciales de sesión (fail-closed) ──────
            try
            {
                string tokenOk = CriptoSegura.NuevoTokenHex();
                bool formatoOk = SesionSegura.EsTokenSesionValido(tokenOk) &&
                                 !SesionSegura.EsTokenSesionValido(tokenOk.ToUpperInvariant()) &&
                                 !SesionSegura.EsTokenSesionValido(tokenOk[..31]);

                // Vector T-01: una credencial esperada vacía NUNCA autoriza.
                bool failClosed = !SesionSegura.CredencialCoincide("", "") &&
                                  !SesionSegura.CredencialCoincide("", tokenOk) &&
                                  !SesionSegura.CredencialCoincide(null, tokenOk);

                // Vector T-02: la credencial pública del portal no revela la invitación.
                string tokenApi = "aaaabbbbccccdddd1111222233334444";
                var soloApi = Services.WebNodoService.ConstruirEstadoP2P(
                    "https://nodo.invalid", null, null, tokenApi, tokenOk, tokenApi);
                bool secretosSeparados = string.IsNullOrEmpty(soloApi.InvitacionUrl);

                bool coincide = SesionSegura.CredencialCoincide(tokenOk, tokenOk) &&
                                !SesionSegura.CredencialCoincide(tokenOk, CriptoSegura.NuevoTokenHex());

                Check("Blindaje_Credenciales_Sesion", formatoOk && failClosed && secretosSeparados && coincide,
                    "Formato canónico, fail-closed y separación entre credencial pública y secreto de sesión");
            }
            catch(Exception ex){
                Check("Blindaje_Credenciales_Sesion", false, ex.Message);
            }

            string resumen = fallos == 0 ? $"RESULTADO SEGURIDAD: OK ({total}/{total} superadas)" : $"RESULTADO SEGURIDAD: {fallos} FALLO(S)";
            salida.AppendLine(resumen);
            Console.WriteLine(salida.ToString());
            VisorLog.Info($"[seguridad-selftest] {resumen}");

            try
            {
                string localLog = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "seguridad-selftest.log");
                File.WriteAllText(localLog, salida.ToString(), Encoding.UTF8);
            }
            catch { /* intencional: escritura de log local best-effort */ }

            try
            {
                Directory.CreateDirectory(VisorLog.Carpeta);
                File.WriteAllText(Path.Combine(VisorLog.Carpeta, "seguridad-selftest.log"), salida.ToString(), Encoding.UTF8);
            }
            catch { /* intencional: escritura de log best-effort; no critico */ }

            return fallos == 0 ? 0 : 1;
        }
    }
}
