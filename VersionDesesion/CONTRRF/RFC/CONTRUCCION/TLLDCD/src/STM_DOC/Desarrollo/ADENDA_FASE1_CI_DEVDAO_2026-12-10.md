# Adenda de ejecución — Fase 1 y entorno .dev (DevDAO)

**Fecha:** 2026-12-10
**HEAD base inspeccionado:** `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`
**Estado:** cambio acotado del sincronizador implementado y probado unitariamente; no se ejecutó el gestor sobre las rutas reales ni CI/build.

## Decisión de arquitectura documental

`VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev` es el área intencional de dependencias y herramientas del proyecto. Su punto de apoyo/orquestador es `.dev/gestor_entorno.py`, junto con sus módulos bajo `.dev/modulos/`. La carpeta no debe tratarse como una ubicación accidental ni moverse por la mera convención de GitHub Actions.

La inspección de nombres y fuentes identificó:

- `gestor_entorno.py`: configura `.dev` en `sys.path`, sitúa bytecode en `.dev/pycache` e importa el paquete modular `modulos`.
- `.dev/modulos/rutas.py`: jerarquía de rutas.
- `.dev/modulos/entorno.py`: operaciones del entorno, incluyendo sincronización de workflows.
- `.dev/modulos/dependencias.py`: gestión/informe de dependencias.
- `.dev/modulos/seguridad_entorno.py`: validación de fronteras/aislamiento.
- `.dev/.github/workflows/`: fuente centralizada de workflows.
- El subcomando `github desplegar-ci` exporta workflows a la raíz; las acciones de centralización pueden eliminar la carpeta raíz. Ese comportamiento debe manejarse con cuidado en CI para que una operación de limpieza no borre accidentalmente los workflows que GitHub debe descubrir.

## Alineación de versiones y dependencias

| Fuente | Declaración | Diferencia que requiere resolución |
|---|---|---|
| `.dev/README.md` y `.dev/requirements.txt` | Python 3.15.2; paquetes Python con versiones fijadas | CI fuente configura Python 3.12 |
| `.dev/global.json` | SDK .NET 8.0.400, `rollForward: latestFeature` | CI instala `8.0.x`; no fija el SDK declarado |
| `.dev/dependencias.json` | catálogo .dev versión 2.8.4 | No coincide con `TLLDCD/src/VERSION.json` 2.9.5 |
| `TLLDCD/src/VERSION.json` | producto 2.9.5; Godot 4.7.2; PCK declarado 509.257.972 bytes | No se verificó digest/artefacto ni consistencia con ejecutables |

El Python privado es Windows según `.dev/modulos/rutas.py` (`.python/python.exe`), mientras Actions usa `ubuntu-latest`; esa matriz necesita un contrato explícito (runtime CI soportado vs runtime de desarrollo). No instalar el Python embebido local en runner ni resolver la discrepancia silenciosamente. La fuente de paquetes de CI también debe derivarse del manifiesto aprobado; el workflow actual intenta instalar editable `.[dev]` desde `STM_HRTS/utils/add_utils` y, ante cualquier error, cae a paquetes mínimos, lo que puede ocultar un fallo del manifiesto.

## Publicación de workflows: secuencia de diseño

GitHub evalúa los workflows raíz del commit antes de iniciar jobs. Por eso se debe publicar la salida de `.dev` en raíz en un commit previo o usar un mecanismo de publicación externo; no se puede depender de una acción de un job para hacer visible el primer workflow que inicia ese mismo job. Si se elige mantener solo `.dev` versionado, se requiere una integración externa que exporte y envíe el resultado antes del evento de CI. Esta elección es parte de la decisión comunitaria de layout de CI.

## Auditoría estática del sincronizador

Lectura de `.dev/modulos/entorno.py::sincronizar_github_workflows(eliminar_de_raiz=True, exportar_a_raiz=False)`:

- **Estado anterior al cambio:** absorbía workflows raíz eligiendo por `mtime`; exportaba sobrescribiendo nombres iguales sin detectar workflows raíz obsoletos; el modo predeterminado podía ejecutar `shutil.rmtree(REPO_GITHUB_DIR)` tras revisar solo los `.yml` del subdirectorio `workflows/`.
- **Estado actual en el árbol de trabajo:** esos comportamientos se sustituyeron por comparación de bytes, detección de obsoletos/divergentes y retiro únicamente de `.yml` idénticos respaldados. No hay borrado recursivo.
- La función todavía no valida YAML, referencias `uses: ./...`, rutas de trabajo, permisos o triggers; esa validación queda como siguiente tarea.
- El comando `sincronizar` usa el modo por defecto. Por tanto no debe colocarse como paso de preparación de un runner que necesite conservar los workflows raíz.

Los hallazgos anteriores se corrigieron en código; no se invocó la función contra las rutas reales del repositorio.

## CI: lectura corregida

GitHub Actions descubre workflows en la raíz del repositorio. La ausencia de `.github/workflows/` en el HEAD observado es coherente con la centralización deliberada en `.dev`; no demuestra por sí sola que la estrategia sea errónea. El workflow fuente bajo `.dev/.github/workflows/ci.yml` usa `./.github/workflows/stm_def.yml`. El proceso de exportación debe asegurar que ambos archivos llegan a la raíz con esa relación relativa intacta antes de que GitHub ejecute el workflow. Runs reales y estado de checks continúan **[NO VERIFICADO]**.

## Hallazgo reproducible adicional

La suite Python completa lleva `continue-on-error: true`, por lo que fallos de esa suite no hacen fallar el workflow. Debe decidirse si pasa a ser gate tras triage de fallos. El workflow configura Python 3.12; Python 3.15.2 permanece como decisión comunitaria, no debe cambiarse por inferencia.

Proyectos C# localizados incluyen visor principal `VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj`, tests `Tests/Visor3DTests.csproj`, servidor y snapshots históricos bajo `Actualizaciones/` y `WoldVirtual3DP2P3D/Desarrollo/`. Seleccionar el proyecto canónico para CI y excluir snapshots.

`TLLDCD/src/VERSION.json` declara 2.9.5, motor Godot 4.7.2 y PCK de 509.257.972 bytes con fecha declarada 2026-11-19; no se verificó el hash frente a un artefacto ni las versiones de las DLL.

## Corrección aplicada en DevDAO

Se actualizó `.dev/modulos/entorno.py` para que el sincronizador:

- Compare por contenido cuando el mismo workflow existe en ambos lugares y falle cerrado ante divergencias, sin usar `mtime` para elegir.
- En exportación, use la lista canónica inicial de `.dev`, reporte workflows raíz sin equivalente y no los absorba como canónicos.
- No sobrescriba silenciosamente un workflow raíz diferente.
- En centralización, retire solo `.yml` idénticos y respaldados; use `rmdir` en directorios vacíos y nunca borre recursivamente `.github`.

También se actualizaron los mensajes del subcomando `github` en `.dev/gestor_entorno.py`: distingue sincronización, informa workflows obsoletos/divergentes preservados y ya no afirma que se eliminó toda la carpeta `.github`.

Se añadió `.dev/tests/test_github_sync.py` con cuatro casos aislados: divergencia raíz/.dev, workflow raíz obsoleto en exportación, preservación de `CODEOWNERS` y conservación de un workflow divergente al centralizar.

**Verificación:** 4 pruebas pasaron con el Python privado de `.dev` y `--basetemp` dentro de `.dev/tmp`. `git diff --check` pasó. Pytest emitió el warning `Unknown config option: cache_dir` porque esta ejecución desactivó el plugin de caché; el warning no afectó los resultados y queda pendiente revisar la configuración. No se ejecutó la suite general ni se invocó el sincronizador sobre rutas reales.

## Alcance de esta continuación y estado de rama

Las instrucciones operativas reiteran que este trabajo debe ser analítico/documental: no integrar cambios de debates, no crear commits y no alterar ninguna rama distinta de `DevDAO`. En esta continuación se mantuvo ese límite: no se modificó código, no se invocó el gestor, no se ejecutaron pruebas, no se exportaron workflows y no se accedió a GitHub.

El checkout permanece en `DevDAO`, HEAD `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`. Hay cambios locales sin commit provenientes de las iteraciones anteriores en `.dev/gestor_entorno.py`, `.dev/modulos/entorno.py` y `.dev/tests/test_github_sync.py`; los dos documentos de consolidación también siguen sin seguimiento. Esta anotación registra el estado observado y no afirma que esos cambios estén aprobados, integrados o publicados. Las demás ramas y los debates remotos no se modificaron.

## Próximos pasos

1. Añadir validación de YAML, referencias `uses: ./...`, permisos, triggers y rutas relativas sobre una copia exportada temporal.
2. Elegir publicación previa reproducible a raíz o publicador externo; `.dev` continúa como fuente canónica.
3. Decidir qué suites bloquean merge, versión Python de CI y proyectos C# canónicos.
4. Ejecutar CI remoto cuando exista mecanismo de publicación aprobado; guardar URL/logs. Hasta entonces CI permanece **[NO VERIFICADO]**.

## Hallazgo estático adicional: endpoint y protocolo del túnel

Lectura de `.dev`/árbol DevDAO, sin iniciar servicios:

- `RedP2P/P2PTunnelManager.cs` usa por defecto el puerto 7890. Su candidato Cloudflare ejecuta `tunnel --no-autoupdate --url http://127.0.0.1:{port}` y espera una URL `*.trycloudflare.com`; por lo tanto ese camino es HTTP, no el relay TCP/SSH descrito en la arquitectura objetivo.
- `RedP2P/LucIAValidacionManager.cs` comenta que su túnel principal es WebNodo en 3030/dinámico, pero crea `P2PTunnelManager(puertoLocal: 8545)`. La misma clase crea otro túnel en 8766.
- `STM_BKCH/stm_bkch1/bksvcb_net.py` implementa un `ThreadingHTTPServer` y define 8545 como puerto de API blockchain. La UI consulta un WebSocket local en 8911. En las rutas examinadas no apareció un listener 8766.
- Es una contradicción estática seria entre comentario, endpoint que se expone y servicio esperado; no demuestra qué puertos estaban escuchando al ejecutar la aplicación.

**Recomendación:** antes de publicar URL, consultar el proceso dueño del socket, validar protocolo y handshake esperado, verificar salud específica del servicio y fallar cerrado ante discrepancia. Declarar una tabla canónica de servicios y puertos; dejar de reutilizar un número de puerto como sustituto de descubrimiento. Auditar luego el ciclo del PID registrado por `TunnelProcessRegistry` y confirmar por prueba si mata exactamente hijos creados por la sesión.

## Desarrollo aplicado después de autorización expresa

La instrucción posterior del usuario autorizó pasar a cambios de código en `DevDAO`, manteniendo intactas las demás ramas. En el árbol de trabajo:

- `RedP2P/P2PTunnelManager.cs`: añade una sonda asíncrona previa al lanzamiento/publicación; por defecto exige que `P2PNodo` responda `GET /ping` con `pong`. Permite una sonda específica por servicio y un slot PID por instancia validado contra caracteres de ruta. Los accesos al registro usan ese slot.
- `RedP2P/LucIAValidacionManager.cs`: el túnel de WebNodo usa `App.WebNodo.ActivePort` y comprueba la página HTTP antes de anunciarla; el túnel DAO tiene slot independiente y no publica a menos que el puerto responda a la sonda P2P predeterminada.
- Se corrigieron los comentarios/XML docs de `P2PTunnelManager` para describir Cloudflare Quick Tunnel con fallback SSH y no un único túnel SSH.

**Límite de verificación:** no se ejecutaron tests ni build en esta continuación. Hay que compilar el proyecto C# canónico y probar WebNodo (incluido puerto dinámico), P2PNodo `/ping`, ausencia de listener y coexistencia/cierre de dos procesos antes de considerar aceptada Fase 1. `8766` sigue sin listener localizado; con fail-closed no debe obtener URL hasta que el servicio DAO correspondiente esté activo.

## Desarrollo del flujo activo WebNodo

En la continuación autorizada de desarrollo, se modificó además el flujo ejecutado por `HerraMientas/MainWindow.xaml.cs`, que inicia el Quick Tunnel de WebNodo:

- `Services/WebNodoService.cs` incorpora `ComprobarSaludAsync`: consulta por loopback el `ActivePort`, exige HTTP exitoso y la marca del portal WebNodo; informa `false` ante fallo de red/estado y propaga cancelación explícita.
- `EstablecerTunelEfimeroCoreAsync` borra la URL pública anterior antes de reintentar y espera hasta dos segundos por una respuesta de salud válida. Si no llega, cancela la publicación y deja el error diagnosticable en el flujo ya existente.
- Así la comprobación protege el camino activo además del manager de validación heredado. La compilación local del proyecto principal se completó después (véase la continuación de desarrollo); la validación runtime/multi-PC y el release siguen pendientes.

## Continuación de desarrollo: registro concurrente de PID

El usuario autorizó iniciar implementación en `DevDAO` y pidió inspeccionar primero el árbol. Se revisó el diff de `.dev`, los managers C# de túnel y el flujo activo de WebNodo. En `RedP2P/TunnelProcessRegistry.cs`, `Olvidar(slot, pidEsperado)` elimina el archivo de PID solo si el slot sigue apuntando a ese mismo proceso; `P2PTunnelManager` utiliza esa variante al terminar o detener un proceso. Esto evita que la finalización tardía de un bucle antiguo borre el registro de un túnel nuevo que reutiliza el slot. Si el manager no conoce el PID, conserva el registro para que el barrido siguiente pueda validar y limpiar el huérfano.

**Verificaciones locales de esta continuación:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/venv/Scripts/python.exe` identificó Python 3.15.2; `python -m pytest tests -q` en el `.dev` canónico dio **24 passed, 4 warnings** (DeprecationWarning por `datetime.utcnow()` en `LucIAprc.py:1580`); `dotnet build Visor3D.csproj --no-restore` compiló correctamente con **0 errores y 1 warning CS8602 preexistente** en `SeguridadSelfTest.cs:248`, usando el único SDK instalado, .NET 11 preview. `git diff --check` terminó limpio. Se inició `dotnet test Visor3DTests.csproj --no-restore` y un filtro a `PasswordHasherTests`; ambos compilaron pero el test host no produjo resultado y se interrumpieron, por lo que la suite xUnit queda **[NO VERIFICADA]**. La invocación inicial de pytest sin `--basetemp` falló porque el temporal predeterminado del sandbox no permite crear carpetas; el reintento con `--basetemp` en un directorio temporal dentro del workspace pasó. Los temporales de pytest y el `DOTNET_CLI_HOME` de diagnóstico se eliminaron al finalizar.

No se ejecutó CI remoto, STM_DEF de integración ni E2E en tres PCs; estado de túneles, DNS, sockets, proceso dueño, leases, persistencia offline y ausencia de huérfanos en cierre abrupto permanecen **[NO VERIFICADO]**. No se creó bundle/tag, no hubo commit/merge y no se cambió, borró ni cerró ninguna rama o debate externo.

## Límites de gobernanza y cambios

No se invocó `gestor_entorno.py` ni sus subcomandos porque pueden modificar la carpeta raíz `.github`; no se exportaron workflows. No se consultó/modificó GitHub ni se ejecutaron builds. Ningún debate se cerró, ninguna rama se borró o alteró y no se hizo merge.

## Desarrollo guiado: limpieza de avisos y primera capa de caché local

En el turno siguiente, con el checkout todavía en `DevDAO`/HEAD base `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`:

- `VSC#/Visor3Ddesarrollo/Seguridad/SeguridadSesionUnica/SeguridadSelfTest.cs`: el diagnóstico de `EndurecimientoProceso` ahora se comprueba con patrón `is null` antes de leer propiedades. No se suprimió el warning; el build posterior ya no produjo CS8602.
- `MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/CelebroInternoLucia/LucIAprc.py`: se sustituyeron las tres llamadas `datetime.utcnow()` por `datetime.now(timezone.utc).replace(tzinfo=None)`. Esto mantiene la forma ISO naïve histórica (UTC) consumida por logs/JSON y elimina la deprecación. El reemplazo no altera los timestamps Unix usados en otras rutas.
- Nueva capa propuesta para integración futura: `STM_HRTS/estado/world_store.py` y `estado/__init__.py`. `WorldStore` crea `world-cache/v1`, guarda blobs por SHA-256, acepta `max_payload_bytes` explícito, registra deltas NDJSON con escritura atómica, deduplicación, secuencia contigua por origen, verificación de blobs referenciados, JSON estricto (sin NaN/claves duplicadas) y rechazo de journal parcial/corrupto. `.dev/tests/test_world_store.py` añade seis pruebas de estas propiedades.
- Límite del bloque: el almacén es local y de escritor único; no verifica firmas/PoP, autorización/ACL, conflictos multi-origen, sincronización en red, snapshots/restore ni backup horario. El llamador debe autenticar y autorizar antes de persistir. No se fijó valor global de `MAX_PAYLOAD`; el constructor obliga al integrador a proveerlo.

**Verificaciones de este turno:** `.dev/venv/Scripts/python.exe --version` → Python 3.15.2; `python -m pytest tests -q` en el `.dev` canónico → **30 passed, 0 warnings**; `dotnet build Visor3D.csproj --no-restore -v:minimal /p:UseSharedCompilation=false` → **0 errores, 0 warnings**, aunque usando .NET 11 preview disponible, no un SDK .NET 8 fijado; `git diff --check` → limpio. No se reintentó xUnit por el bloqueo del test host documentado arriba: sigue **[NO VERIFICADO]**. No se ejecutaron CI remoto, STM_DEF de integración ni pruebas de red/E2E en tres PCs.

**Siguientes pasos:** añadir contrato de almacenamiento y pruebas de restauración/snapshot; fijar por consenso `MAX_PAYLOAD` y política de secuencia/reconciliación; conectar el store desde servicio `lucIA` solo después de validar PoP/ACL; luego implementar lease/heartbeats y backup horario/final; en paralelo, resolver transporte TCP/WebSocket y Access antes de relay PC1→PC2→PC3. xUnit debe diagnosticarse en un entorno donde testhost pueda devolver salida; CI de GitHub requiere publicación aprobada de workflows.

## Desarrollo guiado: firma de artefactos y puerta PoP/ACL (10-12-2026)

### Inspección y evidencia de identidad

- `VSC#/Visor3Ddesarrollo/Seguridad/SeguridadSesionUnica/MotorAutorizacion.cs` implementa `TokenSesion` con expiración UTC, permisos `OperacionSegura`, nonce anti-replay de 30 s y autorización token/nonce/operación. `FronteraSeguraZeroTrust.cs`/`AlmacenSeguro.cs` anclan sellos localmente (archivo y registro protegido con DPAPI). No se encontró una API de PoP/ACL interoperable con el proceso Python ni con `WorldStore`.
- `STMGNRL/SistemaGeneral/mainLCSTM.py` contenía `Comunidad.registrar_prueba_presencia()` con timestamp/nonce local pero sin verificar `sig_issuer`/`sig_witness` y aceptando su ausencia. Este turno lo endurece: exige firmas, IDs de clave, audiencia exacta, caducidad ≤30 s, timestamp fresco, nonce hexadecimal de ≥128 bits, validador criptográfico y ACL para emisor/testigo. Sin adaptadores reales devuelve deny y no muta ledger/miembros. El comentario `_canonical()` no acredita interop.
- `MotorAutorizacion.cs` expone `TokenSesion` (cuenta, TTL y permisos) y validación de nonce/operación; el tipo no contiene audiencia ni `key_id`. La inspección no encontró una clase C# `ProofOfPresence` que emita el contrato común propuesto. `LucIAprc.py` ofrece HMAC-SHA256/HKDF y algunas señales `firma_valida`; tampoco constituye por sí sola el PoP/ACL interoperable requerido.
- El documento observado como eliminado en raíz `ARTICULO_DEBATE_MERGE_DevAntigravityIDEIA_v2.9.6.md` existe sin seguimiento en `VersionDesesion/SistemaPrincipal/PRY/Archivo/DocPrincipal/ARTICULO_DEBATE_MERGE_DevAntigravityIDEIA_v2.9.6.md`. El hash presente es `D72CD1E8BD82B40CAFA16AE863A3A44C0529A8786D8E205B66C1B2F470EDFD92`, igual al blob de HEAD `b5296275b6a96ef0b1ae4872ccf118e6ac7e38fd`. Se registró su ruta/hash; no se movió, reescribió ni borró en esta iteración. El estado observado no permite atribuir quién hizo el desplazamiento ni cuándo.

### Propuesta ADR (pendiente de consenso comunitario)

- Recomendar `MAX_PAYLOAD` wire de 1 MiB medido en bytes UTF-8 del frame serializado completo, incluidos metadatos autenticados; rechazar antes del parseo y anunciar tamaño/schema en negociación. El 1 MiB actual de `WorldStore` sigue siendo guard local provisional y no ratifica este ADR.
- Mantener secuencia monotónica por `(island_id, origin_node_id)` y agregar contexto causal/vector compacto a cada delta. Huecos se retienen acotadamente y solicitan al origen; aplicar solo cuando dependencias causales estén satisfechas. Deltas concurrentes se pasan a política determinista por tipo de operación o a resolución explícita; no aplicar LWW global ni descartar cambios silenciosamente. Cuotas de buffer, timeout, epoch y compactación quedan por discutir.
- Estado: **propuesta técnica, sin voto ni consenso**. No usar tamaño ni algoritmo causal para interoperabilidad hasta aprobación y versión de protocolo.

### Propuesta de contrato PoP/ACL C#–Python y claves (pendiente de consenso)

- Sobre `wvp-pop/1`: `version`, `issuer`, `subject`, `key_id`, `audience`, `issued_at` y `expires_at` UTC en epoch-ms, `nonce` aleatorio de al menos 128 bits, `action`, `resource`, `acl_epoch` y `signature`. La firma cubre todos los campos salvo `signature` con serialización canónica UTF-8 versionada y domain-separation `WVP-POP-1`; propuesta de ECDSA P-256/SHA-256 con firma DER ASN.1 (`Rfc3279DerSequence` en .NET). Sin números flotantes en los campos firmados.
- ACL se evalúa separadamente para el tuple exacto `(subject, action, resource, acl_epoch)`; los permisos del claim no autoautorizan. TTL máximo propuesto 30 s, rechazo de emisión futura fuera de tolerancia acordada, nonce de un solo uso y rechazo de replay. Cache de replay debe ser compartida/consistente entre réplicas antes de desplegar multiwriter.
- `key_id` propuesto como SHA-256 de la clave pública SPKI DER. Nunca confiar en clave pública incluida por quien envía el claim. Rotación: publicar clave nueva y revocación en registro confiable; admitir clave anterior solo durante ventana ≤ TTL máximo; revocación inmediata invalida claims incluso no expirados. Retirar al sujeto/identidad y revocar claves se administran como decisiones independientes.
- Gestión de claves: no guardar claves privadas en el repo ni aceptar claves aleatorias efímeras en producción. La propuesta es custodiar la clave C# en CNG/DPAPI según el proveedor existente y exportar solo SPKI pública; el firmante de artefactos Python debe obtener una clave de servicio custodiada/inyectada por despliegue. Trust store, ACL, epoch, rotación y revocación deben tener fuente autoritativa/versionada.
- No está implementado el emisor C# ni el verificador productivo Python para este formato. El contrato completo requiere revisión y voto comunitario; hasta entonces no se acepta para tráfico interop.

### Implementación acotada

- Nuevo `STM_HRTS/estado/world_security.py`: firmas ECDSA P-256/SHA-256 de JSON canónico de manifiesto y bytes exactos del snapshot. Los sobres incluyen propósito, key id derivado de SPKI, hash del payload y firma. La verificación requiere mapa explícito de claves públicas confiables; no se confía en claves incluidas por el emisor. Trust store, rotación y revocación quedan por configurar.
- `STM_HRTS/estado/lucia_world_facade.py` añade `LucIAWorldFacade`: conserva sobres atómicos `manifest.json.sig.json` y `<snapshot>.sig.json`, verifica manifiesto antes de nuevas escrituras, exige firma en restore y vuelve a sellar el manifiesto restaurado. Requiere verificador PoP, ACL, firmante y trust store explícitos.
- `WorldStoreGuard` y `WorldLifecycleManager` consumen `InMemoryReplayCache` (máximo 100.000 entradas por instancia) para evitar replay local. Producción multi-proceso debe inyectar una implementación compartida; el cache local no es consenso distribuido.
- `STMGNRL/SistemaGeneral/mainLCSTM.py` añade configuración explícita de verificadores de presencia, fachada, manager de ciclo de vida, heartbeat/leave y entradas de almacenamiento. La configuración de presencia/fachada se hace antes de arrancar el socket; sin ella, no registra presencia ni persiste/renueva leases. Cierre del orquestador detiene el scheduler inyectado. No hay adaptadores productivos C#-Python; los tests usan dobles solo para verificar el fail-closed y el contrato.
- `STM_HRTS/estado/lifecycle.py` implementa leases autenticados y autorizados, conteo deduplicado por `subject_id`, TTL limitado a 120 s, expiry/release, scheduler opcional con tick de 1 s, backup horario exactamente cada 3600 s mientras hay usuarios y snapshot final único por transición a cero. Persiste la última hora de backup para no crear uno al arrancar; exige callback que confirme artefacto y estado externo. Leases son locales al proceso y no hay fencing/distribución todavía.
- Prueba arquitectónica AST en `.dev/tests/test_presence_entrypoint.py` prohíbe imports directos de `WorldStore` desde módulos de aplicación; solo permite capas internas del paquete (`world_security`, `lucia_world_facade`, `estado/__init__.py`). No impide imports dinámicos/reflexión, pero falla CI/pruebas ante imports normales no autorizados.
- Se añadió `cryptography>=41.0.0` a `STM_HRTS/utils/add_utils/pyproject.toml`. No se añadieron claves privadas ni defaults de credenciales. Sí se añadieron entradas explícitas desde `mainLCSTM.py`; no se conectaron al socket de presencia porque faltan adaptadores productivos y consenso de protocolo.
- `.dev/tests/test_world_security.py` y `test_lucia_world_facade.py` cubren firmas válidas y alteradas/no confiables, manifiesto/snapshot sin firma o alterado, expiración/audiencia, PoP/ACL ausentes o denegados, no escritura antes de autorización, restore sin publicar destino y hash estable del documento de debate.

**Evidencia de esta iteración:** suite Python completa **79/79 passed**; `py_compile` de `mainLCSTM.py`, `world_security.py`, `lucia_world_facade.py` y `lifecycle.py` terminó correctamente. `Visor3D.csproj --no-restore` compiló con SDK observado **10.0.405**, **0 errores y 0 advertencias**. Pruebas añadidas cubren presencia fail-closed/claims/ACL/replay, arquitectura de imports, usuarios deduplicados, expiración, backup horario sin repetición por arranque, snapshot final al quedar cero y detención de hilo. `git diff --check`, hash preservado y procesos se anotan tras la comprobación final.

**Higiene de procesos:** tras completar el build se consultó `cloudflared`, `dotnet` y `testhost`; ninguno quedó activo. El documento de debate desplazado se volvió a leer sin modificarlo y conserva su hash SHA-256 indicado arriba.

**Límites de seguridad:** la fachada conserva y exige sobres, pero `WorldStore` directo sigue siendo importable si se ignora la regla arquitectónica. No hay emisor/verificador PoP productivo C#–Python, ACL autoritativa, trust store operativo ni clave privada de servicio provisionada. Las entradas de presencia ahora deniegan por defecto hasta recibir adaptadores; todavía no se ha conectado producción.

**Contrato de nonce aplicado en esta iteración:** presencia, `WorldStoreGuard` y leases aceptan únicamente nonce hexadecimal ASCII par de 128–512 bits. Se rechazan espacios que `bytes.fromhex()` habría tolerado y valores excesivamente largos. La anti-repetición sigue siendo local al proceso salvo que el despliegue inyecte un `ReplayCache` compartido.

## Desarrollo guiado: presencia estricta, guardia arquitectónica y ciclo de vida

- `Comunidad.registrar_prueba_presencia()` ahora deniega por defecto si falta verificador/ACL/audiencia; valida estructura, ambas firmas, key IDs, nonce hex 128-bit, audience, freshness y expiry ≤30 s; el verificador inyectado debe comprobar ambas firmas sobre el claim y el ACL autoriza al issuer y witness por `chunk`. Solo después consume nonce y registra el encuentro. Los adaptadores C# productivos aún no existen, por lo que las presencias del socket quedan denegadas hasta su despliegue.
- `WorldStoreGuard` y `WorldLifecycleManager` incluyen replay cache local acotado y permiten inyectar un cache compartido. El segundo es requisito antes de ejecutar varias instancias. La prueba AST deja autorizadas solo las capas de bajo nivel/fachada para imports estáticos directos de `WorldStore`.
- Nuevo `STM_HRTS/estado/lifecycle.py`: `UserLease`, `WorldLifecycleManager.heartbeat()`, `leave()`, `tick()`, `start_scheduler()` y `stop_scheduler()`. Cuenta sujetos únicos aunque tengan múltiples leases; la expiración y el leave del último lease generan un ID final estable por ciclo. Backups horarios se habilitan solo con usuarios activos, no al arrancar, usan intervalo exacto de 3600 s y conservan la última hora en archivo atómico. Callback snapshotter y prueba PoP/ACL son obligatorios; el manager no inicia networking.
- `OrquestadorSistemaLucIA` ofrece puntos de configuración y heartbeat/leave; no autoarranca el scheduler. `cerrar_sistema()` lo detiene para no dejar hilo activo.
- **Límites:** el lease registry es de memoria local, sin quorum, epoch ni fencing; el snapshotter necesita cablearse a `LucIAWorldFacade` con prueba de servicio renovable. El archivo de horario no sustituye almacenamiento transaccional, y el scheduler local no acredita backup exitoso fuera del callback. No hay laboratorio, túneles ni relay ejecutados.

**Evidencia final:** suite completa `.dev/tests`: **75 passed**; focalizadas de store/seguridad/fachada/presencia/lifecycle: **51 passed**; `py_compile` de `mainLCSTM.py`, `world_security.py`, `lucia_world_facade.py` y `lifecycle.py`: correcto; build C# indicado en §3; `git diff --check`: limpio; consulta final no encontró procesos `cloudflared`, `dotnet` ni `testhost`. El archivo de debate conserva su SHA-256 esperado. xUnit, CI remoto, túneles/puertos runtime y laboratorio de tres PCs siguen **[NO VERIFICADO]**.

## Desarrollo guiado: manifiesto, snapshots y contrato local de deltas

Se amplió `TLLDCD/src/STM_HRTS/estado/world_store.py` y las exportaciones de `estado/__init__.py`:

- `MAX_PAYLOAD = 1_048_576` (1 MiB) es un límite **provisional y local** por línea NDJSON/delta, inyectable en `WorldStore`. Solo acota persistencia/parseo del almacén; no se declara contrato de transporte. El tamaño wire y WebSocket requieren ADR/voto antes de interop.
- Las secuencias son contiguas por `island_id` + `origin_node_id`, comenzando en 1. Duplicado exacto de `delta_id` y contenido devuelve idempotentemente `False`; mismo ID con contenido distinto, secuencia repetida con otro ID o retroceso fallan sin sobrescribir. Un hueco produce `SequenceGapError`, con `secuencia_esperada()` para pedir/reconciliar lo faltante. No se aplica “última escritura gana”; conflictos semánticos entre orígenes quedan para capa superior.
- `manifest.json` registra esquema/generación, assets y tamaños, hashes de journals, cabezas por origen, referencias de assets y hash de integridad canónico. Mutaciones validan estado anterior y actualizan el manifiesto atómicamente. `verificar_manifest()` detecta discrepancias. `reconstruir_manifest(confirmar=True)` es operación explícita y vuelve a escanear/verificar assets, líneas, secuencias y referencias; no se reconstruye automáticamente ante daño.
- `crear_snapshot()` genera ZIP versionado fuera de `world-cache/v1`, con manifiesto y descriptor de tamaño/SHA-256 de cada miembro, valida nombres/contenido y publica sin reemplazar un archivo existente. `restaurar_snapshot()` limita bytes expandidos (valor local configurable de seguridad), rechaza rutas/symlinks/entradas duplicadas/corruptas, extrae a staging hermano, verifica manifiesto y journals, y renombra a un destino nuevo. Si el destino existe, lo deja intacto y falla; no realiza reemplazo destructivo.
- **Límite Zero Trust:** los hashes del manifiesto/snapshot detectan corrupción, pero no autentican al autor; todavía no hay firma, PoP, ACL, cifrado, multiproceso/multiwriter, backup horario ni integración runtime con `lucIA`. La integración debe validar firma/identidad/ACL antes de `aplicar_delta()`.
- `test_world_store.py` creció a 18 pruebas para idempotencia/conflictos, huecos, orígenes independientes, payload, traversal, NaN, hashes, manifiesto ausente/corrupto, reconstrucción con confirmación, roundtrip de snapshot, corrupción/incompletitud, límite de expansión y preservación de destinos existentes.

**Evidencia local de esta iteración:** suite completa `.dev/tests` en Python 3.15.2: **42 passed, 0 warnings**. `dotnet build Visor3D.csproj --no-restore -v:minimal /p:UseSharedCompilation=false`: **0 errores, 0 warnings**, con SDK .NET 11 preview (el build target sigue siendo .NET 8). `git diff --check`: limpio. La primera ejecución de pruebas de snapshot reveló que el sandbox bloquea `os.link` en Windows; se cambió la publicación a `os.rename` atómico sin sobrescritura para Windows, y se conservaron hard links no-clobber para POSIX. El reintento terminó con 18/18 pruebas del store.

**Diagnóstico acotado xUnit:** se ejecutó `dotnet test Visor3DTests.csproj --no-build --no-restore --filter FullyQualifiedName~PasswordHasherTests` en proceso oculto con límite de 15 segundos. El runner solo informó que encontró el ensamblado; no devolvió resultados antes del límite. Se terminó el árbol de procesos lanzado y la suite sigue **[NO VERIFICADA]**. No hubo cambios de test host en este turno. CI remoto y E2E tres PCs siguen **[NO VERIFICADO]**.

**Continuación ordenada:** revisar si el formato de manifiesto/snapshot necesita firma y cifrado para el modelo de amenaza; ratificar `MAX_PAYLOAD` wire y reconciliación causal; añadir pruebas de fallo/cierre y restauración en otra versión de esquema; integrar el store tras PoP/ACL; implementar leases, backup horario/final y regla del último usuario; después transporte/Access, discovery y relay PC1→PC2→PC3. Mantener el destino de restore como ruta aislada hasta diseñar un swap activo transaccional.
