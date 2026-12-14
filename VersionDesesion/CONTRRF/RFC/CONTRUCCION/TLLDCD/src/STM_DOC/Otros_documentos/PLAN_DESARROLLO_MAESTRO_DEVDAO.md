# PLAN DE DESARROLLO MAESTRO — Rama `DevDAO`

> **Versión:** 1.1 (ampliado con §6: revisión de md-abu-kayser, PR #210, fases F11–F14) · **Fecha:** 2026-12-14 · **Rama:** `DevDAO` · **Base auditada:** release `v2.9.12.1` (latest en GitHub, 2026-12-13) + HEAD local `5b406561`.
> **Fuentes contrastadas:** `PLAN_DESARROLLO_DEVDAO_2026-12-14.md` (§1–§12), issue **#233** (deuda técnica cadena P2P `1→2→3→N`, 5 ítems, OPEN, sin comentarios), issue #232 (referenciado), y el **directorio real** del repositorio.
> **Método:** lectura de código con evidencia archivo:línea sobre el árbol canónico; ejecución real de `tests/STM_test3/test_version_unica.py` (resultado: **4 fallos / 11 pasos**); `gh release list` e inventario `git ls-files`. **No se ejecutó** `dotnet build`/`dotnet test` ni prueba de dos nodos en esta auditoría: se marcan como pendientes de verificación en F0.
> **Convenciones de ruta:** `SRC` = `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src` · `VISOR` = `SRC/VSC#/Visor3Ddesarrollo` · `GODOT` = `SRC/MTBGT/WoldVirtualP2P3D`. Todas las líneas citadas fueron verificadas en el árbol canónico (no en copias de `Actualizaciones/` ni `.dev/`).

---

## 1. Resumen Ejecutivo y Contraste Real

### 1.1 Veredicto en una frase

La release `v2.9.12.1` **cerró la mayoría de las brechas estructurales** que describen §9–§11 del plan (doble túnel manual, invitado sin túnel propio, señal estática, firma HMAC con token público, mundo 8911 sin arrancar, dos instancias imposibles), pero **los 5 ítems del issue #233 siguen abiertos**, y la auditoría encontró **8 deudas adicionales no documentadas** — dos de ellas confirmadas por ejecución de tests — que se incorporan como fases extras.

### 1.2 Contraste plan `.md` vs. código real (lo que cambió desde que se escribió §9–§11)

| Afirmación del plan (base v2.9.11) | Estado REAL hoy (v2.9.12.1 + HEAD) | Evidencia |
|---|---|---|
| §9 C1 / §11 R1: `EstablecerTunelEfimeroAsync()` abre un cloudflared manual con plantilla fuera del catálogo | **RESUELTO por otra vía**: delega en `new P2PTunnelManager(webPort, TunelWebNodoSlot, "/api/p2p-status")`; la plantilla vive en el catálogo. Un solo túnel público por nodo (`IniciarSoloNodoAsync`, el nodo P2P ya no abre túnel) | `VISOR/HerraMientas/MainWindow.Red.cs:613-615, 948, 993, 1024` |
| §11 R1: `P2PTunnelSupervisor` nunca se instancia | **SIGUE CIERTO**: `IniciarSupervisorAsync()`/`ActivarSlotAsync()` sin llamadas en producción (solo tests). La decisión del §12.3 («conservar el supervisor como único motor») **no está implementada**; el código tomó el camino contrario (manager). Hoy el supervisor es código muerto | `VISOR/RedP2P/P2PTunnelSupervisor.cs:179-186, 204, 230`; grep en todo `SRC/VSC#` |
| §11 R2: plantilla Cloudflare sin `--http-host-header`; sonda `HEAD /` débil | **RESUELTO**: catálogo lleva `--http-host-header 127.0.0.1:{0}`; la sonda es `GET` con gracia inicial 12 s, espera DNS 45 s, backoff exponencial 2ⁿ (tope 30 s) + jitter | `VISOR/RedP2P/CatalogoProveedoresTunel.cs:62-63`; `P2PTunnelManager.cs:32-36, 283-325, 336` |
| §11 R3: el invitado no abre túnel propio | **RESUELTO**: túnel incondicional para anfitrión e invitado antes del bloque `_urlAmigoPendiente` | `MainWindow.Red.cs:640-642` |
| §11 R4: señal asignada una sola vez, vieja/vacía | **RESUELTO**: fábrica de señal por latido (`SenalPropia()` regenera con `Ts` actual); `urlMundo` = wss del túnel propio | `VISOR/RedP2P/MotorCadenaInvitacion.cs:72-80`; `SenalInvitacion.cs:44`; `MainWindow.Red.cs:620-624` |
| §11 R5 / B6: firma HMAC con el token como secreto y token dentro del payload público | **RESUELTO con desviación documentable**: v2 usa **ECDSA P-256 por nodo** (no Ed25519 como proponía §11.4 H1c) + etiqueta HMAC opcional de malla; `Invitacion=null` en señal pública; verificación fail-closed; pinning TOFU de clave pública | `VISOR/RedP2P/SenalInvitacion.cs:111-127, 114, 153-170, 173-195`; `RedP2PServicio.cs:148`; `RegistroNodos.cs:49-55` |
| §3.4 B3/B5: pares sin TTL/firma/dedup/persistencia/heartbeat | **RESUELTO**: TTL 90 s, dedup por `nodoId`, poda, persistencia en `%LOCALAPPDATA%\WoldVirtualP2P3D\cadena-<NodoId>.json`, latido 30 s + jitter | `MotorCadenaInvitacion.cs:30, 65, 92-102, 245-273`; `RegistroNodos.cs:45-72, 105-140, 278-281` |
| §9 C3 / §11 R6: el mundo 8911 no arranca al inicio | **RESUELTO**: `Boot.gd` llama `_iniciar_red_mundo_temprana()` (force_host o cliente temprano). `ChunkManager` sigue sin ser autoload, pero la red temprana ya no depende de la escena de la isla | `GODOT/gdscrip/Boot.gd:103-104, 162-180`; `project.godot:17-21` |
| §9 C4 / §11 R7: la DAO siempre cae en `solicitud_local` | **PARCIAL**: `solicitar()` intenta primero DAO remota HTTP y solo cae a local si `WVP_LAUNCH_SERVER=1` o existe `requests/`. **Pero** `_resolver_destino_dao_remoto()` devuelve `{}` si `invitacion` está vacío → sin token (auto-adopción LAN) la DAO sigue siendo local. Es la deuda #1 de #233 | `GODOT/gdscrip/ServicioConexionModular.gd:44-65` y `_resolver_destino_dao_remoto()` |
| §9 C5 / §11 R7: `WVP_LAUNCH_SERVER` y `WVP_SERVER_EXE` sin definir en C# | **PARCIAL**: `WVP_SERVER_EXE` ya se define (`GodotHwndHost.cs:455-458`); `WVP_LAUNCH_SERVER` **sigue sin definirse en ningún .cs** → el servidor modular no arranca | grep en `SRC/VSC#`; `ServicioConexionModular.gd:62, 205` |
| §9 C7 / §11 R9: imposible probar dos instancias en un PC | **RESUELTO en desarrollo**: `WVP_INSTANCE_ID` desplaza puertos ×20 (motor/API/portal/chat/DAO), IPC (mutex+pipe) y `user://` de Godot; `WVP_DEV_MULTI_INSTANCE=1` relaja `SesionUnicaGuarda` **solo en desarrollo**. El visor publicado mantiene instancia única | `VISOR/RedP2P/ConfigRed.cs:29-47`; `Services/InstanciaUnica.cs:170-189`; `GodotHwndHost.cs:430-451`; `Seguridad/SeguridadSesionUnica/SesionUnicaGuarda.cs:28-30` |
| §9 C8 / §11 R8: no se puede reexportar el `.pck` (`PhantomCameraHost`) | **MITIGADO**: existe `SRC/STM_HRTS/STM_QA/godot_reimport.ps1` (pasada headless previa). Pendiente verificar export limpio en F0 | `SRC/STM_HRTS/STM_QA/godot_reimport.ps1` |
| §9 C10: LucIA falla al importar/parsear | **ABIERTO**: `servidor_lucia.py:219` (`mensaje.get("tipo")`) y `LucIAprc.py:494` (`solicitud.get("comando")`) siguen sin guarda `isinstance(..., dict)` tras `json.loads` | `SRC/STM_HRTS/.../servidor_lucia.py:219`, `LucIAprc.py:494` |
| §12: integración TNLC# (rotación, srv.us/Pinggy/zrok, cuarentena, `WVP_TUNNEL_ROTATION`) | **NO IMPLEMENTADA**: TNLC# existe solo como prototipo consola independiente, **no enlazado** en `Visor3D.csproj` (que solo incluye `..\RedP2P\**\*.cs`). No existe `RedP2P/Tuneles/`, ni campos de política en el catálogo, ni la bandera `WVP_TUNNEL_ROTATION` | `VISOR/TunelesSshAlternativos/TNLC#/` (Catalogo, Rotacion, Modelos, Utilidades, Pruebas); `VISOR/HerraMientas/Visor3D.csproj:62` |
| §12.1: «`VERSION.json` hoy en 2.9.11» | **CIERTO y peor**: sigue en `2.9.11` con hash/bytes de un PCK antiguo; el PCK real en disco no coincide (verificado por test). Va **dos releases por detrás** de `v2.9.12.1` | `SRC/VERSION.json:1-7`; `SRC/VSC#/wvp3d.pck` (517.081.764 B, 11-dic) |
| §11.2: servidor modular DAO en puerto `8765` | **RUTA/DATO DIFERENTE**: el código usa `PuertoDaoModularBase = 8766` (desplazable por instancia). Además `8082` y `7892` están hardcoded en el supervisor, fuera de `ConfigRed` | `ConfigRed.cs:19`; `P2PTunnelSupervisor.cs:182-183` |

### 1.3 Estado de los 5 ítems del issue #233 contra el directorio real

| # | Deuda | Estado verificado | Evidencia clave |
|---|---|---|---|
| **1** | Handshake LAN sin token | **ABIERTA, confirmada**. `ActualizarEstadoRedAsync` auto-adopta `ip:puerto` sin invitación; el proxy WS y las rutas DAO exigen `?invitacion=` (o `X-WVP-Invitacion`, o `?token=` interno) con comparación ordinal exacta. Sin token, `_resolver_destino_dao_remoto()` → `{}` → DAO local. **No existe ningún intercambio de token LAN** en el árbol | `MainWindow.Red.cs:80, 111-125`; `Services/WebNodoService.cs:839-847, 875-896, 897-907`; `ServicioConexionModular.gd` (`invitacion.is_empty()` → `{}`) |
| **2** | `BannerP2P` oculto sin copia WAN | **ABIERTA, confirmada**. `Visibility.Collapsed` en ambos métodos; el botón `BtnCopiarUrlP2P` existe pero vive dentro del banner oculto → no hay forma visible de copiar el enlace para invitar por Internet | `MainWindow.Red.cs:337, 365` (y `326-342, 348-366`) |
| **3** | `429` Cloudflare / `502` SSH | **ABIERTA y agravada por un detalle no documentado**: el catálogo prioriza cloudflare→localhost.run→serveo (sin srv.us/Pinggy/zrok ni política de cuarentena), y **`P2PTunnelManager` trata `429` como salud OK** (`(int)resp.StatusCode < 500`) → el rate-limit es invisible y no dispara backoff específico. Sí hay backoff exponencial + jitter para 5xx y semáforo por proveedor | `CatalogoProveedoresTunel.cs:87, 100-114, 24-31, 79-80, 186-199, 206-217`; `P2PTunnelManager.cs:339, 27, 152-155` |
| **4** | `VERSION.json` desfasado | **ABIERTA, confirmada por ejecución**. `pytest test_version_unica.py` → **4 fallos / 11 pasos**: (a) `Visor3DTests.csproj` no consume `$(WoldVersion)`; (b) nombre del motor hardcodeado en `GodotConfig.cs:204` y `MainWindow.Mundo.cs:448,450,472`; (c) digest real del PCK `a749b3f8…` ≠ declarado `5d1ddef9…`; (d) bytes reales 517.081.764 ≠ 508.086.360 declarados. **MC1005 no está documentado en ningún sitio del repo** (0 coincidencias) y el test **rechaza versiones de 4 partes** (`2.9.12.1`) → el esquema usado para publicar choca con la puerta de calidad | `SRC/VERSION.json:1-7`; `SRC/VSC#/Directory.Build.props:10-14, 20-27`; `Visor3D.csproj:29-31`; `SRC/tests/STM_test3/test_version_unica.py:46, 51-59, 96-102, 135-139`; `SRC/STM_HRTS/utils/add_utils/version_unica.py:172-173` |
| **5** | 7 hallazgos MEDIA/BAJA en STM_DEF | **ABIERTA, con recuento corregido**. Vivos hoy: `STM_HRTS/opencode/init` (3: `js.textdecoder`, `js.whiletrue`, `js.nombre_camuflaje` — cola ofuscada de 32.065 caracteres en línea 37), `ADENDA_FASE1_CI_DEVDAO_2026-12-10.md:181` (1: `bytes.fromhex`), `ziva_input_harness.gd:3120` (1: `func eval`). **`test_stm_def.py` ya no existe** (borrado en `2b468252`, 2026-12-02) pero **sigue listado en `rutas_ignoradas.txt:17`** → dispara `config.allowlist_obsoleta` MEDIA adicional. Total vivo ≈ **6**, no 7: el issue cuenta un archivo ya borrado. La agregación es por puntos (ALTA=40/MEDIA=15/BAJA=5; ≥60→ALTA) | `SRC/STM_HRTS/STM_DEF/{deteccion.py:264,95-104, iocs.py:57,63,94-98, modelos.py:22,125-133, motor.py:26-28}`; `rutas_ignoradas.txt:17` |

### 1.4 Deudas EXTRA detectadas (no documentadas en #233 ni en el plan) → fases extras

| Extra | Hallazgo | Evidencia | Fase |
|---|---|---|---|
| **E1** | **El gossip de cadena por LAN está roto de origen**: la auto-adopción guarda `ip:8911` **sin esquema**; `PedirSenalAsync` concatena `{destino}/api/senal` → URI inválida → `InvalidOperationException` tragada en silencio. Además apunta al puerto WS del mundo, no al portal. La cadena LAN nunca se enlaza aunque haya baliza | `MainWindow.Red.cs:117`; `MotorCadenaInvitacion.cs:171-204` (189-201) | F2 |
| **E2** | **Baliza UDP sin autenticar + auto-adopción del primer nodo**: cualquiera en la LAN puede emitir `WOLDVIRTUAL_HOST_WS_<puerto>` y convertirse en anfitrión adoptado (spoofing). El servidor WS del mundo (8911) acepta conexiones LAN sin credencial (`_invitacion` solo se usa como cliente del proxy) | `Services/DescubrimientoP2P.cs:38-96`; `GODOT/gdscrip/ChunkManager.gd:1352-1356, 63, 340`; `Sonda.gd:19-24` | F7 |
| **E3** | **`429` cuenta como túnel sano** (`<500` = Ok): el rate-limit de Cloudflare no se detecta ni se backoff-ea; se publica una URL que puede estar estrangulada | `P2PTunnelManager.cs:339` | F3 |
| **E4** | **Código muerto en producción**: `P2PTunnelSupervisor` (4 slots) y `SshTunnelWatchdog` compilados pero nunca instanciados. Contradice la decisión §12.3 y duplica la lógica de túnel que TNLC# debería unificar | `P2PTunnelSupervisor.cs:204,230`; `SshTunnelWatchdog.cs` (sin usos) | F3 |
| **E5** | **`POST /api/senal` público sin rate-limit ni límite de tamaño** (solo `/descargar` tiene 3/min): vector de inundación de gossip; la firma fail-closed mitiga el poisoning pero no el volumen | `WebNodoService.cs:873-874, 1015-1036, 920-931` | F7 |
| **E6** | **Esquema de versiones en conflicto**: la release usó `2.9.12.1` (4 partes) vía `-p:` para esquivar MC1005, pero `test_version_unica.py` exige `x.y.z` y `--fijar 2.9.12.1` sería rechazado; `AssemblyVersion=$(WoldVersion).0` daría 5 partes con 4. MC1005 sin documentar; `Visor3DTests.csproj` sin ancla; nombre del motor Godot hardcodeado en 4 sitios | `Directory.Build.props:10-14`; `Visor3D.csproj:29-31`; `test_version_unica.py:46,135-139`; `GodotConfig.cs:204`; `MainWindow.Mundo.cs:448,450,472` | F1 |
| **E7** | **STM_DEF se contradice a sí mismo**: `__main__.py:37` importa `STM_HRTS.STM_DEF.utils.session` (submódulo retirado en `d32217f2`) → rompe la ejecución directa del fichero y viola el test guardián `test_session_loader_retirado.py`; comentario obsoleto en `:43`. Allowlist con entrada obsoleta (ver #5). Defang de `api.ethplorer[.]io` incompleto en 4 docs allowlisteados | `STM_DEF/__main__.py:37,43-44`; `tests/STM_test3/test_session_loader_retirado.py:45-69`; `README_DESARROLLO.md:901`, `informe_r01b_auditoria_20261106.md:53`, `procedimiento_R01b_propietario_20261106.md:126`, `SECURITY_AUDIT_2026-11-05*.md:190` | F5 |
| **E8** | **Higiene git real medida**: 9.738 archivos trackeados; **7.411 bajo `.dev/`** (`rebuild287`: 5.429, `CS`: 781, `codex`: 586, `CopiaDeReferencia`: 282, `tmp`: 185) + 256 en `Actualizaciones/`. 0 binarios `.pck/.exe/.dll/.zip` trackeados (bien). 21 ramas (10 locales + remotas), commits no convencionales («devv», «addev», «adev»). `REGLAS_DE_ACTUALIZACION.md` no está en la raíz sino en `SRC/STM_DOC/Otros_documentos/` (los `AGENTS.md` la citan en la raíz). Working tree con el plan `.md` modificado sin commitear | `git ls-files` (ejecutado); `git branch -a`; `git status` | F8/F9 |

---

## 2. Arquitectura Objetivo, Seguridad de Sesión/Túneles y Sincronización

### 2.1 Topología objetivo (un solo túnel público por nodo)

```
Visor (C#/.NET 8)
 ├─ WebNodo :8082+20·N  ── ÚNICO túnel público (catálogo único) ──> Internet
 │    ├─ /            portal + estáticos (público)
 │    ├─ /api/info    (token interno)      /api/p2p-status (público)
 │    ├─ /api/senal   GET público · POST gossip (firma ECDSA P-256, fail-closed)
 │    ├─ /api/session/connect · /api/dao/{register,heartbeat,members}  (?invitacion= | X-WVP-Invitacion)
 │    └─ proxy WS ?invitacion= ──> mundo :8911+20·N  (y /chat ──> chat local)
 ├─ Mundo Godot :8911+20·N (red temprana desde Boot.gd; baliza UDP 8912)
 ├─ Nodo P2P :7890+20·N (loopback/LAN, sin túnel propio)
 └─ Servidor modular DAO :8766+20·N (hoy NO arranca: WVP_LAUNCH_SERVER sin definir)
```

Decisiones que este plan fija (resuelven ambigüedades del plan original):

- **D-A (motor de túnel):** se ratifica la decisión §12.3 — `P2PTunnelSupervisor` pasa a ser el único dueño de procesos, con la rotación TNLC# portada a `RedP2P/Tuneles/`. `P2PTunnelManager` queda como fachada sin plantillas propias y el túnel de `MainWindow` desaparece. *Alternativa aceptable si el porte resulta desproporcionado:* retirar formalmente el supervisor y consolidar en `P2PTunnelManager` + política TNLC# — pero **hay que elegir una y borrar la otra**; el estado actual (dos motores, uno muerto) no es aceptable.
- **D-B (firma):** se mantiene **ECDSA P-256 por nodo** ya implementado (no se migra a Ed25519: no aporta valor frente al coste de romper compatibilidad). Se documenta la desviación respecto a §11.4 H1c. El token de invitación **nunca** viaja en `/api/senal`.
- **D-C (versiones):** una sola fuente `SRC/VERSION.json` con **semver estricto `x.y.z`**. Las hotfixes tipo `2.9.12.1` se publican como `2.9.13` (o se extiende el esquema de forma explícita y con MC1005 documentado — ver F1, decisión con el propietario). El override manual `-p:WoldVersion=…` queda prohibido salvo excepción documentada.
- **D-D (LAN):** la baliza anuncia presencia; la **adopción automática solo se completa tras verificar la señal firmada** del nodo y obtener el token por un canal de confianza local (F2/F7). El mundo LAN puede seguir aceptando WS directo, pero la DAO y el proxy exigen token.

### 2.2 Seguridad de sesión y túneles

1. **Handshake LAN (deuda #1):** el anfitrión publica en su señal pública su `nodoId` + clave pública (ya existe). El invitado LAN: (a) descubre por baliza, (b) lee `GET http://<ip>:<portal>/api/senal` y verifica firma, (c) solicita el token por `POST /api/session/connect` con una **prueba de posesión local** (nonce firmado con la clave de nodo del invitado + verificación de que ambos extremos están en la misma subred/loopback; el anfitrión decide política: LAN abierta con confirmación en UI, o token de un solo uso). El token resultante se guarda en `p2p_session.json` y habilita DAO remota y proxy WS. **Nunca** se relaja la validación del proxy ni se publica el token en la señal.
2. **Túneles:** política por proveedor en el catálogo (vida máxima, renovación, umbral de fallos, cuarentena 10 min), `429` = fallo con backoff exponencial consciente de rate-limit (respetar `Retry-After` si existe), `502/5xx/timeout` = fallo con rotación al siguiente proveedor; jamás relanzar en bucle contra el proveedor en cuarentena. Un proceso por slot; `TunnelProcessRegistry` mata el árbol al cerrar (ya implementado, `P2PTunnelManager.cs:398`).
3. **Gossip:** `POST /api/senal` con límite de tasa por IP, tamaño máximo de cuerpo y verificación de firma fail-closed (ya existe) antes de tocar el registro.
4. **SSH efímero:** `StrictHostKeyChecking=no` solo en túneles efímeros (decisión D4 heredada); fingerprints fijados antes de producción; claves de srv.us fuera de repo y logs.
5. **IDs opacos:** ni logs ni UI exponen IP privada, token ni secreto de sesión (regla §12.7 vigente).

### 2.3 Sincronización (tres planos)

- **Plano red:** baliza 8912 (presencia) → señal firmada (identidad/peers) → token (autorización) → proxy WS/DAO (datos). Cada capa valida la anterior; la UI no muestra estado que la capa inferior no haya confirmado.
- **Plano UI:** `BannerP2P`/indicador de cadena reflejan el estado real: proveedor de túnel activo, modo degradado, nodos vivos, y botón de copiar enlace **visible solo cuando no hay descubrimiento remoto automático** (deuda #2).
- **Plano repo/release:** `VERSION.json` ↔ `Directory.Build.props` ↔ csproj ↔ tag ↔ asset ↔ hash del `.pck` en un único flujo (`version_unica.py --fijar` + `--registrar-pck`), ramas unidireccionales `Dev<Agente>IA → DevDAO → WoldVirtualP2P3D(main)`, commits convencionales, releases con el checklist §7 de `REGLAS_DE_ACTUALIZACION.md`.

---

## 3. Política de Higiene del Directorio («Solo lo Estrictamente Necesario»)

**Principio:** se borra únicamente lo que (a) duplica código funcional ya presente en el árbol canónico, (b) es artefacto temporal regenerable, o (c) está muerto y sin referencias. **Prohibido** borrar módulos funcionales, activos necesarios, datos de prueba relevantes o histórico sin verificación previa.

Protocolo obligatorio por cada borrado propuesto:

1. **Inventario y referencias:** `git ls-files <ruta>` + grep de referencias desde el árbol canónico (csproj, scripts, docs, tests). Si algo vivo referencia la ruta → no se borra, se documenta la dependencia.
2. **Justificación escrita** en el PR (qué es, por qué sobra, qué lo sustituye).
3. **Respaldo/rollback:** al estar trackeado en git, el rollback es `git revert` del commit de borrado (o `git checkout <commit-anterior> -- <ruta>`). Para lo no trackeado, mover a `.dev/_cuarentena_<fecha>/` antes de eliminar; borrado definitivo solo tras una release verde.
4. **Verificación posterior:** `dotnet build` 0/0, `dotnet test`, suite pytest afectada, arranque del visor y export del `.pck`.
5. **Un commit de higiene por zona**, reversible de forma independiente. Nunca mezclar higiene con cambios funcionales.

Candidatos medidos (a ejecutar en F8, sujetos al protocolo):

| Zona | Archivos trackeados | Qué es | Acción propuesta |
|---|---|---|---|
| `.dev/rebuild287/` | 5.429 | Copia completa de un visor antiguo usada como referencia de reconstrucción | Congelar como tag/rama `backup/rebuild287-20261214` y retirar del árbol de trabajo; conservar solo el documento que explique qué se rescató |
| `.dev/CopiaDeReferencia/` | 282 | Referencia legacy (F5_20261202) | Igual: tag de respaldo + retirada si nada la referencia |
| `.dev/codex/`, `.dev/CS/`, `.dev/tmp/` | 586+781+185 | Mezcla de trabajo de agentes y temporales | Auditar caso a caso; temporales regenerables fuera; trabajo de agentes a su rama o a cuarentena |
| `VISOR/Actualizaciones/` (v2.8.5…v2.9.4) | 256 | Copias completas de versiones publicadas | Los binarios ya están en GitHub Releases; conservar solo deltas/docs históricos necesarios (ver `HOJA_DE_RUTA_REDUCCION_TAMANO.md`) |
| `VISOR/CopiaDeSeguridad/wvp3d.pck` | no trackeado | PCK viejo (18-nov) | Cuarentena local; no va a git |
| Ramas fusionadas | 21 ramas | PRs #235/#236 ya mergeados | Cerrar/borrar ramas ya integradas tras verificar `git branch --merged`; conservar las activas |

**No se toca:** `test_user_data`, fixtures de pytest (`.dev/.pytest_cache`, `STMIPFS/.ipfs`), `STM_DOC` histórico, addons de Godot, `TunelesSshAlternativos/TNLC#` (es el prototipo que F3 va a portar), assets del mundo.

---

## 4. Plan de Desarrollo por Fases

> Orden: **F0 → F1 → F2 → F3 → F4 → F5 → F6 → F7 → F8 → F9 → F10**, más las fases adicionales **F11 → F12 → F13 → F14** de la revisión de md-abu-kayser (§6), que bloquean el merge del PR #210 y su llegada a `DevDAO`. F1 y F5 pueden paralelizar; F2 depende de F0; F4 depende de F3; F10 depende de todas. Cada fase se commitea en `DevDAO` (o rama `Dev<Agente>IA` → PR a `DevDAO`) con Conventional Commits y verificación local verde antes de push.

### F0 — Línea base y desbloqueo de verificación (puerta de todo lo demás)

**Objetivo:** poder medir. Sin build/test/export verificables, ninguna fase posterior tiene DoD comprobable.

| Tarea | Archivos / comandos |
|---|---|
| Congelar baseline: tag local `baseline-v2.9.12.1-audit` en HEAD; anotar SHA del exe publicado y del `.pck` en disco | `git tag`; `gh release view v2.9.12.1` |
| Ejecutar y registrar `dotnet build` (0 errores/0 avisos exigidos) y `dotnet test` con el dotnet de `E:\Program Files\dotnet` | `VISOR/HerraMientas/Visor3D.csproj`, `VISOR/Tests/Visor3DTests.csproj` |
| Ejecutar suite pytest completa con `TMP`/`TEMP` en `.dev/tmp` (quirk del entorno verificado en esta auditoría) | `SRC/tests/STM_test3/` |
| Pasada headless de Godot + export de prueba del `.pck` | `SRC/STM_HRTS/STM_QA/godot_reimport.ps1` |
| Verificar dos instancias en un PC (`WVP_INSTANCE_ID=1/2` + `WVP_DEV_MULTI_INSTANCE=1`), puertos en escucha y `/api/senal` local | `ConfigRed.cs:29-47`, `SesionUnicaGuarda.cs:28-30` |
| Commitear el estado pendiente del plan `.md` (working tree sucio detectado) o descartarlo con decisión explícita | `git status` |

**DoD:** build 0/0; tests xUnit en verde (o fallos documentados con issue); export sin `PhantomCameraHost`; dos instancias arrancan; informe de baseline adjunto al issue #233.
**Dependencias:** ninguna. **Rollback:** tag de baseline; no se cambia código funcional en esta fase.

### F1 — Deuda #4: versión única, PCK y build (incluye extra E6)

**Objetivo:** `VERSION.json`, `.pck`, csproj y releases cuentan la misma historia; MC1005 queda documentado y el esquema de versiones decide su futuro.

| Tarea | Archivos |
|---|---|
| **Decisión de esquema (con el propietario):** opción A (recomendada): hotfixes como `2.9.13` en semver estricto; opción B: extender `version_unica.py`/props a 4 partes con manejo explícito de `AssemblyVersion` (WPF solo admite 4 partes → `AssemblyVersion=2.9.12.0`, `FileVersion/InformationalVersion=2.9.12.1`) | `SRC/STM_HRTS/utils/add_utils/version_unica.py`, `SRC/VSC#/Directory.Build.props`, `test_version_unica.py` |
| Documentar MC1005 (causa, workaround `-p:`, por qué se elige A o B) en `REGLAS_DE_ACTUALIZACION.md` y en el doc de release | `SRC/STM_DOC/Otros_documentos/REGLAS_DE_ACTUALIZACION.md` |
| Regenerar `.pck` desde el commit actual (tras reimport F0) y fijar versión + hash: `version_unica.py --fijar X.Y.Z --registrar-pck` | `SRC/VERSION.json`, `SRC/VSC#/wvp3d.pck` |
| Anclar `Visor3DTests.csproj` a `$(WoldVersion)` (fallo de test verificado) | `VISOR/Tests/Visor3DTests.csproj` |
| Eliminar hardcodes del nombre del motor: fuente única en `ConfigRed`/`GodotConfig` consumida por `MainWindow.Mundo.cs` (fallos verificados en `GodotConfig.cs:204`, `MainWindow.Mundo.cs:448,450,472`) | `VISOR/HerraMientas/GodotConfig.cs`, `MainWindow.Mundo.cs` |
| Prohibir overrides `-p:WoldVersion` salvo excepción documentada; añadirlo al checklist de release | `REGLAS_DE_ACTUALIZACION.md` §7 |

**DoD:** `test_version_unica.py` **15/15 en verde** (hoy 4 fallos/11 pasos, verificado); `dotnet build` 0/0 con la versión nueva; digest del `.pck` declarado == real; MC1005 documentado; ningún literal de versión/motor fuera de la fuente única.
**Dependencias:** F0 (export del PCK). **Rollback:** `git revert` del commit; `VERSION.json` anterior restaurable; el PCK viejo queda en cuarentena local, no en git.

### F2 — Deuda #1: handshake LAN/UDP con token (incluye extra E1)

**Objetivo:** U2 descubre a U1 por baliza y completa autenticación **sin copiar URLs y sin exponer secretos**; la DAO remota funciona por LAN.

| Tarea | Archivos |
|---|---|
| **E1 primero (bug bloqueante):** normalizar el destino LAN auto-adoptado: `http://<ip>:<portalInstancia>` para señal/DAO y `ws://<ip>:8911` para mundo. Hoy `ip:8911` sin esquema rompe `PedirSenalAsync` en silencio | `MainWindow.Red.cs:111-125`; `MotorCadenaInvitacion.cs:171-204` (añadir esquema si falta y separar puerto-portal de puerto-mundo) |
| Verificar señal firmada del nodo LAN antes de adoptarlo (ECDSA P-256 + TOFU ya existentes); registrar `nodoId`/clave | `MotorCadenaInvitacion.Ingerir`, `RegistroNodos.cs:49-55` |
| Canal de confianza local: `POST /api/session/connect` ampliado para emitir token de invitación de un solo uso a un cliente LAN que presente prueba de posesión (nonce firmado con su clave de nodo) y pase la política LAN (misma subred/loopback + confirmación opcional en UI del anfitrión) | `Services/WebNodoService.cs:875-896`; nuevo modelo de solicitud en `RedP2P/` |
| Persistir el token obtenido en `p2p_session.json` (`invitacion`) para que `_resolver_destino_dao_remoto()` deje de devolver `{}` | `MainWindow.Red.cs` (`GuardarP2PSessionConfig`); `GODOT/gdscrip/ServicioConexionModular.gd` |
| Tests: handshake LAN completo (xUnit `DosUsuariosCadenaTests` ampliado), rechazo de prueba de posesión inválida, token de un solo uso, no-regresión del flujo WAN con `?invitacion=` | `VISOR/Tests/` |

**DoD:** dos instancias en un PC: U2 auto-descubre a U1, obtiene token sin pegar nada, la lista de vecinos DAO muestra a ambos con avatar, y `/api/senal` de U2 lista a U1 en `peers[]`. El proxy WS sigue rechazando sin token válido. Ningún secreto en logs/UI/señal.
**Dependencias:** F0; E1 no depende de nada más y puede adelantarse. **Rollback:** bandera `WVP_LAN_HANDSHAKE=0` (o revert) devuelve el flujo manual actual; la validación del proxy **no se toca**, así que el rollback no abre agujeros.

### F3 — Deuda #3: túneles robustos, motor único y rotación TNLC# (incluye extras E3, E4)

**Objetivo:** un solo dueño de procesos de túnel; `429` y `502` provocan backoff/rotación observables, nunca bucles ni huérfanos.

| Tarea | Archivos |
|---|---|
| **E3:** clasificar `429` como fallo de rate-limit (no como OK): backoff exponencial con jitter específico, respeto de `Retry-After`, cuarentena del proveedor 10 min | `P2PTunnelManager.cs:339` (y/o `VerificadorSalud` portado) |
| Ampliar catálogo: campos de política (`VidaMaxima`, `RenovarAntes`, `UmbralFallos`, `Cuarentena`) y proveedores `srv.us`, `pinggy`, `zrok` tras los tres actuales; mantener `--http-host-header` | `VISOR/RedP2P/CatalogoProveedoresTunel.cs:24-31, 87-114`; referencia `TNLC#/Catalogo/CatalogoTuneles.cs:20-25` |
| Portar TNLC# a `VISOR/RedP2P/Tuneles/`: `RotadorTuneles` (reloj inyectable), `TurnoProveedor`, `VerificadorSalud` (clasificación 2xx/3xx/401/403/404=vivo; 429/5xx/timeout=fallo), `GestorProcesosTunel`, `SupervisorRotacion`; convertir las 17 autopruebas a xUnit | `VISOR/TunelesSshAlternativos/TNLC#/Rotacion/*` → `RedP2P/Tuneles/`; `VISOR/Tests/` |
| **E4 / D-A:** cablear `P2PTunnelSupervisor` como único motor (arranca tras `/api/info` local OK, después de «Empezar»); `P2PTunnelManager` reducido a fachada sin plantillas; retirar el túnel de `MainWindow.Red.cs:948-1060`; decidir y borrar `SshTunnelWatchdog` si queda redundante | `P2PTunnelSupervisor.cs`, `P2PTunnelManager.cs`, `MainWindow.Red.cs`, `RedP2PServicio.cs:49` |
| Bandera de reversión `WVP_TUNNEL_ROTATION=0` durante el canario | `ConfigRed.cs` / supervisor |
| Rotación sin romper identidad: al cambiar URL, re-firmar señal y actualizar registro con el **mismo** `sessionId`/secreto; revocar URL vieja tras primer OK de la nueva | `MotorCadenaInvitacion.cs`, `RegistroNodos.cs`, `RedP2PServicio.cs` |
| Puertos del supervisor a `ConfigRed` (8082/7892 hardcoded hoy) con desplazamiento por instancia | `P2PTunnelSupervisor.cs:182-183`, `ConfigRed.cs` |
| Mantener `QA-TUNEL-MOTOR-UNICO`: test que cuenta procesos `cloudflared`/`ssh` por nodo y grep que prohíbe plantillas fuera del catálogo | `VISOR/Tests/TunelTests.cs`, `SRC/STM_HRTS/STM_QA` |

**DoD:** 1 proceso de túnel por nodo; 10 min sin «Health-check sin respuesta» en `tunnel.log`; `429` inyectado → cuarentena + rotación sin bucle; `502` de serveo → siguiente proveedor sin anunciar URL caída; 0 huérfanos al cerrar; rotación conserva `sessionId` y actualiza `/api/senal`; xUnit de rotación en verde.
**Dependencias:** F0; F1 para publicar. **Rollback:** `WVP_TUNNEL_ROTATION=0` restaura el flujo del manager durante el canario; revert completo si el porte falla (el prototipo TNLC# permanece intacto como referencia).

### F4 — Deuda #2: UI sincronizada con la red real

**Objetivo:** el usuario siempre puede invitar por Internet cuando hace falta, y la UI no miente sobre el estado.

| Tarea | Archivos |
|---|---|
| Indicador de proveedor de túnel activo + modo degradado/sin túnel, suscrito a eventos `UrlPublicada`/`RotacionOcurrida`/`TunelCaido` | `MainWindow.Red.cs`, `MainWindow.xaml` |
| Botón «Copiar enlace» **fuera del banner oculto**, visible solo cuando no hay descubrimiento remoto automático (WAN sin peers); copia `_enlaceCompartible` (con `?invitacion=`), nunca la IP LAN como enlace principal | `MainWindow.Red.cs:326-366, 666-690` |
| `BannerP2P` sigue oculto en el flujo LAN normal; el indicador de cadena (`Cadena: N nodos`) refleja `RegistroNodos` real | `MainWindow.Red.cs:632-638` |
| No exponer IP/token/secreto en UI ni logs (IDs opacos, §12.7) | `TunelLog.cs`, UI |

**DoD:** con túnel activo y sin peers WAN, el usuario ve proveedor y puede copiar el enlace funcional en 1 clic; con LAN funcionando, la barra no estorba; al rotar el túnel, el enlace copiado se actualiza; al caer todos los proveedores, modo «sin túnel» informado sin bloquear visor ni DAO.
**Dependencias:** F3 (eventos del supervisor). **Rollback:** revert de UI; no toca la capa de red.

### F5 — Deuda #5: STM_DEF/STM_QA en verde trazable (incluye extra E7)

**Objetivo:** `STM_DEF escanear` deja de escalar a ALTA por deuda preexistente, **sin saltar controles de forma opaca**: cada hallazgo se corrige, se documenta o se aísla con justificación.

| Tarea | Archivos |
|---|---|
| Corregir `__main__.py:37` (import del submódulo retirado) y el comentario obsoleto `:43`; alinear con el test guardián | `SRC/STM_HRTS/STM_DEF/__main__.py`; `tests/STM_test3/test_session_loader_retirado.py` |
| Limpiar `rutas_ignoradas.txt:17` (entrada obsoleta de `test_stm_def.py`, ya borrado) — hoy dispara `config.allowlist_obsoleta` MEDIA | `SRC/STM_HRTS/STM_DEF/rutas_ignoradas.txt` |
| Triaje de los 5 hallazgos vivos: `opencode/init` (cola ofuscada 32 KB: **decidir si ese archivo debe existir en el repo**; si es herramienta legítima de agente, moverla fuera del alcance de escaneo con justificación escrita o reescribirla sin ofuscar), `ADENDA…md:181` (defang del `bytes.fromhex` de ejemplo), `ziva_input_harness.gd:3120` (renombrar `func eval` o waiver documentado de harness de pruebas) | `SRC/STM_HRTS/opencode/init`; `SRC/STM_DOC/Desarrollo/ADENDA_FASE1_CI_DEVDAO_2026-12-10.md:181`; `GODOT/addons/ziva_agent/scripts/ziva_input_harness.gd:3120` |
| Completar defang de `api.ethplorer[.]io` en los 4 docs con URL viva (aunque estén allowlisteados) | `README_DESARROLLO.md:901`, `informe_r01b_auditoria_20261106.md:53`, `procedimiento_R01b_propietario_20261106.md:126`, `SECURITY_AUDIT_2026-11-05*.md:190` |
| Registrar el triaje (hallazgo → decisión → fecha → referencia) en un informe fechado bajo `STM_DOC`; **prohibido** el waiver a nivel módulo | `SRC/STM_DOC/` |

**DoD:** `python -m STM_HRTS.STM_DEF escanear` sin escalado a ALTA por estos ítems; cada exención restante con justificación documental y fecha; test guardián en verde; informe de triaje commiteado.
**Dependencias:** ninguna (paralelizable con F1–F4). **Rollback:** revert por archivo; las exenciones se retiran individualmente.

### F6 — DAO compartida y servicios de apoyo (cierra C4/C5/C9/C10 del plan)

**Objetivo:** la DAO deja de ser local cuando hay sesión; blockchain y LucIA no bloquean ni ensucian el log.

| Tarea | Archivos |
|---|---|
| Arrancar el servidor modular desde C#: definir `WVP_LAUNCH_SERVER=1` al lanzar el motor (o lanzarlo directamente el visor) apuntando a `WVP_SERVER_EXE` (ya definido) | `VISOR/HerraMientas/GodotHwndHost.cs:455-458`; `MainWindow.*.cs`; `GODOT/gdscrip/ServicioConexionModular.gd:62,205` |
| Con token LAN (F2) verificar que `_resolver_destino_dao_remoto()` resuelve y la DAO remota responde; autoridad de escritura en el anfitrión | `ServicioConexionModular.gd`; `SRC/WoldVirtual3DP2P3D/Servidor/Modulos/DaoModule.cs` |
| Blockchain oficial (C9): verificar empaquetado/ruta del script (`BuscarScriptServidor`); si falta, ruta por defecto + degradación a aviso no bloqueante | `VISOR/Services/ServidorBlockchainOficial.cs:50-95` |
| LucIA (C10): guardas `isinstance(..., dict)` tras `json.loads` en ambos parseos | `servidor_lucia.py:219`, `LucIAprc.py:494` |
| Corregir en docs el puerto del servidor modular (8766, no 8765) | `PLAN_DESARROLLO_DEVDAO_2026-12-14.md` §11.2 (en su próxima revisión) |

**DoD:** U1 y U2 se ven en la lista de vecinos con avatar correcto (sin duplicado propio, no-regresión v2.9.11); servidor modular en escucha; sin errores `[Blockchain]`/`AttributeError` en el log de una sesión limpia.
**Dependencias:** F2 (token LAN) para la prueba completa; C9/C10 independientes. **Rollback:** `WVP_MODULAR_DAO=0` desactiva el servicio (ya existe); revert puntual de guardas.

### F7 — FASE EXTRA: hardening P2P no contemplado en #233 (E2, E5)

**Objetivo:** cerrar los vectores que la auditoría descubrió y nadie había documentado.

| Tarea | Archivos |
|---|---|
| Baliza UDP autenticada: incluir `nodoId` + huella de clave pública en el payload; el receptor **no auto-adopta** sin verificar la señal firmada del emisor (mitiga spoofing LAN). Mantener compatibilidad con balizas viejas tratándolas como «no verificado» | `GODOT/gdscrip/ChunkManager.gd:1352-1356`, `Sonda.gd:19-24`; `VISOR/Services/DescubrimientoP2P.cs:38-96`; `MainWindow.Red.cs:111-125` |
| Decisión explícita sobre el WS del mundo en LAN: aceptar solo clientes con token (alineado con proxy) o mantener LAN abierta documentando el riesgo residual | `ChunkManager.gd` (servidor 8911) |
| Rate-limit por IP + tamaño máximo de cuerpo en `POST /api/senal` (hoy público y sin límite; solo `/descargar` tiene 3/min) | `WebNodoService.cs:1015-1036, 920-931` |
| Tests: baliza spoofeada rechazada, gossip inundado limitado, señal manipulada rechazada (fail-closed ya existente, cubrir con test) | `VISOR/Tests/SenalInvitacionTests.cs`, `DosUsuariosCadenaTests.cs` |

**DoD:** una baliza falsa no provoca adopción; `POST /api/senal` masivo no degrada el portal; informe de seguridad fechado en `STM_DOC`.
**Dependencias:** F2 (canal de confianza). **Rollback:** revert; la verificación de firma ya era fail-closed, el rollback no abre la puerta a señales falsas.

### F8 — FASE EXTRA: higiene del directorio (E8, protocolo §3)

**Objetivo:** retirar solo lo estrictamente necesario, con justificación y rollback por zona.

| Tarea | Archivos |
|---|---|
| Aplicar protocolo §3 zona por zona: `.dev/rebuild287` (5.429), `.dev/CopiaDeReferencia` (282), `.dev/codex`/`CS`/`tmp` (1.552), `VISOR/Actualizaciones/` (256) — tag de respaldo previo, grep de referencias, un commit por zona | ver tabla §3 |
| Verificar tras cada borrado: build 0/0, tests, arranque, export PCK | F0 |
| Ramas: auditar `git branch --merged`, cerrar/borrar las ya integradas (PRs #235/#236), congelar creación de ramas nuevas sin convención | `git branch -a` (21 hoy) |
| Cuarentena local de `VISOR/CopiaDeSeguridad/wvp3d.pck` y temporales no trackeados | `.dev/_cuarentena_<fecha>/` |

**DoD:** reducción medible de archivos trackeados (objetivo orientativo: de 9.738 a <3.000) con **cero** regresiones; cada borrado justificado en su commit; rollback demostrado en al menos una zona.
**Dependencias:** F0; idealmente tras F1–F6 para no mover el suelo mientras se arregla. **Rollback:** `git revert` por commit de zona; cuarentena para lo no trackeado.

### F9 — FASE EXTRA: gobernanza y documentación open source (E8 parcial)

**Objetivo:** que el repo sea gobernable por humanos y por los 8 agentes IA.

| Tarea | Archivos |
|---|---|
| Contratos documentados y coherentes con el código: endpoints WebNodo (público vs token), formato de señal v2 (ECDSA P-256, TTL 90 s, latido 30 s), política de túneles, esquema de versiones decidido en F1 | `SRC/STM_DOC/` (nuevo `CONTRATOS_P2P.md` o sección equivalente) |
| `AGENTS.md` raíz con flujo unidireccional `Dev<Agente>IA → DevDAO → main`, Conventional Commits (`feat(visor)/fix(dao)/refactor(higiene)/…`), plantilla de PR, prohibición de merges cruzados entre IAs | raíz del repo (hoy las reglas viven en `AGENTS.md` de subcarpetas) |
| Corregir la referencia rota: `REGLAS_DE_ACTUALIZACION.md` está en `SRC/STM_DOC/Otros_documentos/`, no en la raíz — o moverla, o corregir los `AGENTS.md` que la citan | `AGENTS.md`, `REGLAS_DE_ACTUALIZACION.md` |
| Actualizar `PLAN_DESARROLLO_DEVDAO_2026-12-14.md`: marcar §9/§10/§11 como históricas (base v2.9.11), corregir puerto 8765→8766, registrar la desviación ECDSA vs Ed25519 y la decisión D-A | `SRC/STM_DOC/Otros_documentos/` |
| Documentación bilingüe ES/EN de cara a issues/PRs (convención vigente del proyecto) | docs nuevos |

**DoD:** un agente nuevo puede trabajar solo con la documentación raíz; ningún doc afirma algo que el código contradice (verificado por muestreo); convenciones de commit aplicadas en los PRs de este plan.
**Dependencias:** F1 (esquema de versiones), F3 (política de túneles). **Rollback:** revert de docs.

### F10 — Verificación final y salida a release (`v2.9.13`)

**Objetivo:** cerrar las 5 deudas + extras con evidencia y publicar según `REGLAS_DE_ACTUALIZACION.md` §7.

| Tarea | Detalle |
|---|---|
| Matriz de pruebas completa (§5) ejecutada y registrada | logs + capturas adjuntas al issue #233 |
| Prueba real de 2+ nodos (dos PCs o PC+VM sin LAN compartida): CA1–CA6 del plan original | U1→U2→U3 solo con el primer enlace; poda por TTL al matar U1; migración de anfitrión |
| Checklist §7 de `REGLAS_DE_ACTUALIZACION.md` completo (PCK fresco del commit, versión sincronizada, digest `gh api` == local, OTA, docs en el mismo commit) | `SRC/STM_DOC/Otros_documentos/REGLAS_DE_ACTUALIZACION.md:193-214` |
| Cerrar #233 con comentario bilingüe por ítem (evidencia + commit); publicar `v2.9.13` (no reutilizar `2.9.12.1`) | `gh issue comment 233`; `gh release create` |

**DoD:** §5 completo en verde; release publicada con un solo asset exe y SHA-256 verificado; #233 cerrado (o ítems restantes explícitamente re-emitidos como issues nuevos con fase asignada).
**Dependencias:** F1–F9. **Rollback:** la release anterior `v2.9.12.1` permanece intacta (tags inmutables, regla R4); revert del tag nuevo si el gate falla post-publicación.

---

## 5. Matriz de Pruebas, Verificación de Deuda y Criterios de Salida a Release

### 5.1 Matriz de pruebas

| Prueba | Tipo | Herramienta / archivos | Fases que la exigen | Estado hoy |
|---|---|---|---|---|
| Build sin errores ni avisos | compilación | `dotnet build` (dotnet de `E:\Program Files\dotnet`) | todas | **no ejecutado en esta auditoría** (F0) |
| xUnit: túneles, parseo, señal, cadena 2 usuarios, WebNodo parity, PoP, update | unitaria | `VISOR/Tests/` (17 ficheros, incl. `DosUsuariosCadenaTests`, `SenalInvitacionTests`, `TunelTests`) | F2–F4, F7 | existente; ampliar en F2/F3/F7 |
| Versión única + ancla PCK | integración | `SRC/tests/STM_test3/test_version_unica.py` | F1 | **4 fallos / 11 pasos (ejecutado 2026-12-14)** |
| Guardián del cargador `session` | unitaria | `test_session_loader_retirado.py` | F5 | violado por `__main__.py:37` (detectado) |
| STM_DEF escanear | seguridad | `python -m STM_HRTS.STM_DEF escanear` | F5 | escala a ALTA por ≈6 hallazgos vivos |
| Dos instancias en un PC | integración | `WVP_INSTANCE_ID=1/2` + `WVP_DEV_MULTI_INSTANCE=1`; `netstat` 8911/8912/7890/8082/8766 | F0, F2, F6 | habilitado en código; sin ejecutar |
| Handshake LAN sin URL | integración E2E | dos instancias: baliza → señal firmada → token → DAO remota | F2 | **roto hoy** (E1 + deuda #1) |
| `429` inyectado (stub o lanzamientos repetidos) | resiliencia | cuarentena + backoff, 1 proceso/nodo, sin bucle | F3 | **429 hoy cuenta como OK** |
| `502` serveo forzado | resiliencia | rotación al siguiente proveedor sin anunciar URL caída | F3 | backoff 5xx existente; sin prueba |
| Rotación con identidad conservada | integración | mismo `sessionId`, señal/registro actualizados, URL vieja revocada | F3 | no implementado |
| Huérfanos al cerrar | resiliencia | conteo `cloudflared`/`ssh` antes/después; `TunnelProcessRegistry` | F3 | kill-tree implementado; sin prueba sistemática |
| Baliza spoofeada / gossip inundado | seguridad | emisor UDP falso; POST masivo a `/api/senal` | F7 | sin protección hoy |
| Dos equipos reales (CA1–CA6) | E2E | U1→U2→U3 con un solo enlace; matar U1 → poda TTL <60 s y malla U2↔U3 | F10 | **nunca ejecutada** (declarado en §10.3 del plan) |
| No-regresión v2.9.7 / v2.9.11 / v2.9.12.1 | regresión | inicio+logo+voz+HUD; filtro `esPropio`+avatar por id; indicador de cadena; DAO IPC sin espera 15 s | F4, F6, F10 | manual + tests existentes |
| Export PCK + arranque desde runtime | empaquetado | `godot_reimport.ps1` + export; `runtime\<versión>\` limpio | F0, F1, F10 | script existe; sin verificar |

### 5.2 Verificación de deuda (trazabilidad #233 → fase → evidencia de cierre)

| Deuda | Fase(s) | Evidencia exigida para cerrar |
|---|---|---|
| #1 Handshake LAN/token | F2 (+F7) | vídeo/log de dos instancias: auto-descubrimiento → token → DAO con 2 vecinos; test de rechazo sin prueba de posesión |
| #2 BannerP2P/copia WAN | F4 | captura: botón visible en WAN sin peers, enlace copiado funcional; banner oculto en LAN |
| #3 429/502 | F3 | `tunnel.log` con cuarentena/rotación ante 429 y 502 inyectados; 0 bucles; 0 huérfanos |
| #4 VERSION.json/MC1005 | F1 | `test_version_unica.py` 15/15; digest PCK == declarado; MC1005 documentado; release con versión coherente |
| #5 STM_DEF MEDIA/BAJA | F5 | informe de triaje fechado + escaneo sin escalado ALTA; exenciones justificadas una a una |
| Extras E1–E8 | F1–F9 | E1: test gossip LAN; E2/E5: tests de spoofing/rate-limit; E3: test 429; E4: grep de código muerto + decisión D-A; E6: test csproj/motor; E7: guardián en verde; E8: inventario antes/después |

### 5.3 Criterios de salida a release (gate acumulativo)

1. `dotnet build` **0 errores / 0 avisos**; `dotnet test` en verde; suite pytest en verde (incl. `test_version_unica` 15/15).
2. `STM_DEF escanear` sin ALTA por deuda preexistente; exenciones documentadas, fechadas y referenciadas (nunca waiver a nivel módulo).
3. CA1–CA6 del plan original vigentes y **validados en prueba real de 2+ nodos** con logs y capturas adjuntos.
4. Un solo proceso de túnel por nodo; 10 min de health-check estable; 0 huérfanos; rotación observable sin romper sesión.
5. `VERSION.json` = tag = asset = release; digest del exe verificado vía `gh api` == SHA-256 local; checklist §7 de `REGLAS_DE_ACTUALIZACION.md` completo.
6. Ningún binario en git; docs actualizadas en el mismo commit; issue #233 cerrado con evidencia bilingüe por ítem.
7. Versión de salida: **`v2.9.13`** (semver estricto según D-C; no reutilizar `2.9.12.1`).

---

## 6. Revisión de md-abu-kayser (PR #210): contraste real y fases adicionales F11–F14

> **Añadido el 2026-12-14.** El colaborador **md-abu-kayser** emitió **4 revisiones CHANGES_REQUESTED** (2026-12-11 12:32, 12:46, 14:23 y 2026-12-12 09:19) sobre el **PR #210** (`DevDeepSeekHarnessIA` → `DevAntigravityIDEIA`, «Debate de merge — 10 de diciembre de 2026»). Verificado vía `gh api repos/.../pulls/210/reviews`. **0 checks de CI** confirmados (`statusCheckRollup` vacío). El snapshot revisado tenía 392 archivos; **hoy el PR declara 6.608 archivos cambiados** (`MERGEABLE`): la divergencia creció y el análisis de merge debe rehacerse sobre el árbol resultante actual.

### 6.1 Contraste de cada bloqueo contra el código real (ramas head/base verificadas)

| Bloqueo de la revisión | Estado REAL verificado | Evidencia (rama head = `origin/DevDeepSeekHarnessIA`, base = `origin/DevAntigravityIDEIA`) |
|---|---|---|
| **1. CRÍTICO: `b43a9f03` reintroduce el cargador remoto en la rama base** | **CONFIRMADO y sigue vigente.** `b43a9f03` (2026-12-01) es **posterior al merge-base** (`a48149a8`) y existe **solo en la base**: añade `STM_DEF/utils/session.py` (61 líneas), `import utils.session` en `__main__.py:23` (base) y modifica `opencode/init` appending una cola ofuscada. La head ya borró `session.py`, limpió el import y trae el test guardián `test_session_loader_retirado.py` (que **no existe en la base**). Un merge normal puede retener el loader (conflicto delete/modify) o fusionar el import: **hay que eliminarlo explícitamente en el árbol resultante y ejecutar el guardián contra ese árbol**, no contra la feature branch | `git merge-base --is-ancestor b43a9f03 a48149a8` → falso; `git show b43a9f03 --stat`; `git cat-file -e` en ambas ramas; diff head↔base de `opencode/init` (2 líneas, cola ofuscada) |
| **2. Registro local-only (`127.0.0.1:8765`)** | **PARCIALMENTE atendido en head, arquitectónicamente abierto.** El cliente ya acepta endpoint configurable: `WVP_REGISTRO_URL` (`MainWindow.Red.cs:736-738` head) y `servidor: UrlRegistroP2P()` (`:576`). **Pero el defecto sigue siendo `http://127.0.0.1:8765`** (`SesionP2PCliente.cs:19`) y no hay ningún rendezvous compartido desplegado ni prueba entre dos instalaciones independientes. Sin registry compartido, cada instalación se indexa a sí misma | `SesionP2PCliente.cs:19, 42-67` (head); `MainWindow.Red.cs:572-576, 736-738` (head) |
| **3. Autorización de los endpoints de sesiones** | **MEJORADO desde la 1ª revisión, pero los dos huecos de fondo siguen abiertos.** Ya implementado en head: nonce **obligatorio** en el alta (`SesionModule.cs:76-80`), el cliente pide desafío y lo envía (`SesionP2PCliente.cs:108-123`), latido y baja exigen `X-Sesion-Secreto` (`SesionModule.cs:155-180, 417-433`), IDs **opacos** (`"s-"+Guid[..12]`, `:93` — ya no secuenciales; queda `_secuencia` legacy en `Cargar:301-304`). **Sigue abierto:** (a) cualquiera puede pedir un desafío para un `peer_id` arbitrario (`POST /api/sesiones/desafio`, `:440-451`) → el nonce prueba anti-replay, **no posesión de la identidad**; la firma ECDSA P-256 está especificada pero **pendiente** (`DISENO_AUTORIZACION_P2P_2026-12-11_ES_EN.md:93-95`); (b) `GET /api/sesiones/{id}/union` es **público** y devuelve URL + invitación sin capability (`:435-438`, `ObtenerUnion:183-193`); los IDs opacos mitigan la enumeración, no el acceso no autorizado a sesiones privadas | `SesionModule.cs` y `SesionP2PCliente.cs` (head, líneas citadas); `DISENO_AUTORIZACION_P2P_2026-12-11_ES_EN.md:17-36, 93-95` |
| **4. Ciclo de vida y época** | **ATENDIDO en head, pendiente de verificar en el merge.** `Dispose()` ahora hace best-effort de `DetenerAsync()` (espera ≤3 s) antes de liberar el HTTP (`SesionP2PCliente.cs:382-394`); la época se **persiste** en `peer_state.json` junto al `peer_id` (`:137, 210-251`) y se recupera al construir (`:59-61`). Falta demostrar el arranque-reinicio sin conflicto de época y la baja limpia en el árbol resultante | `SesionP2PCliente.cs:59-61, 137, 210-251, 382-394` (head) |
| **5. Checksums de release contradictorios** | **CONFIRMADO y aún roto, con otra forma.** En el snapshot revisado: README `3ff21ec1…` vs `SHA256SUMS.txt` `9fe1987b…`. **Hoy** en head: `SHA256SUMS.txt` registra `6dc05809…` para **`v2.9.7.exe`**, mientras `LEEME_VISTA_PREVIA_ES_EN.md` documenta **`v2.9.6.exe`** (commit `d8b9c259`) — **versiones distintas entre sí**. Además el LEEME afirma PCK de 517.081.172 B con hash `5d1ddef9…`, incompatible con el PCK real medido en DevDAO (517.081.764 B, `a749b3f8…`, ver §1.3 #4) | `Actualizaciones/VISTA_PREVIA_2026-12-11_DevDeepSeekHarnessIA/{SHA256SUMS.txt, LEEME_VISTA_PREVIA_ES_EN.md:3,14,20}` (head) |
| **6. Merge gate sin ejecutar contra el árbol resultante + CI raíz inactiva** | **CONFIRMADO.** El gate existe (`CONTRUCCION/.dev/modulos/merge_gate.py` + `.dev/tests/test_merge_gate.py`) pero solo con tests unitarios; 0 checks en el PR. **Ojo con F8 (higiene):** el merge-gate vive en `.dev/`, que es zona de limpieza — **no debe borrarse** | `git ls-tree` head; `gh pr view 210 --json statusCheckRollup` |
| Mejoras reconocidas por el revisor (paneles HUD, validación PCK embebido, IPC DAO) | **PRESENTES en head**, commits verificados: `75c0ab9` (paneles+VERSION.json), `d4867a2` (AppExtractor valida PCK embebido), `19b5b21` (bucle IPC DAO al abrir, +52 líneas en `MainWindow.xaml.cs`) | `git show --stat` de los tres commits |

**Hallazgos propios adicionales de esta investigación (no citados por el revisor):**

- **E9:** el allowlist de dominios del registro (`trycloudflare.com`, `serveo.net`, `lhr.life`, `SesionModule.cs:24-27`) debe mantenerse sincronizado con el catálogo de túneles cuando F3 añada srv.us/Pinggy/zrok; si no, el registro rechazará URLs de proveedores nuevos.
- **E10:** la identidad ECDSA P-256 del registro puede **reutilizar la clave de nodo ya existente** en `SenalInvitacion`/`RegistroNodos` (DevDAO, §1.2): un solo par de claves por visor para señal y registro, `peer_id` derivado de la clave pública. Evita dos identidades criptográficas paralelas.
- **E11:** el import obsoleto de `__main__.py:37` en **DevDAO** (extra E7, §1.4) es la misma familia del bloqueo #1: al integrar PR #210 en la cadena hacia DevDAO, ambos extremos deben quedar sin `utils.session` en ningún árbol.
- **E12:** `_secuencia` en `SesionModule.Cargar` es código muerto tras los IDs opacos; retirar al portar.

### 6.2 Fases adicionales

> Se ejecutan **antes de aprobar/mergear el PR #210** y antes de que su contenido fluya hacia `DevDAO` (cadena de gobernanza F9). F11 es puerta de seguridad del merge; F12–F14 pueden solaparse con F2/F3/F7 pero comparten la decisión E10.

#### F11 — Seguridad del árbol de merge (bloqueo #1 de la revisión)

| Tarea | Archivos / comandos |
|---|---|
| Resolver el merge PR #210 **eliminando explícitamente** `STM_DEF/utils/session.py` y todo import `utils.session` del árbol resultante (no confiar en la resolución automática: `b43a9f03` es posterior al merge-base y solo está en la base) | `SRC/STM_HRTS/STM_DEF/utils/session.py`, `__main__.py` |
| Restaurar `opencode/init` desde un artefacto fuente revisado y verificable (hash documentado del bundle legítimo previo a `b43a9f03`, o reescritura sin ofuscar); prohibido conservar la cola ofuscada añadida | `SRC/STM_HRTS/opencode/init`; diff `8bde8604..961b41cb` |
| Traer el test guardián `test_session_loader_retirado.py` al árbol resultante y **ejecutarlo contra ese árbol** (también el pre-commit guard); verificar que `STM_DEF escanear` no escala por el bundle | `SRC/tests/STM_test3/test_session_loader_retirado.py`; F5 |
| Limpiar de paso el import obsoleto de DevDAO (`__main__.py:37`, E7/E11) para que ningún árbol de la cadena lo conserve | `SRC/STM_HRTS/STM_DEF/__main__.py` |

**DoD:** grep de `utils.session` y de la cola ofuscada = 0 coincidencias en el árbol de merge; guardián en verde **ejecutado sobre el merge resultante**; hash de `opencode/init` documentado y verificado.
**Dependencias:** ninguna; **bloquea el merge de #210**. **Rollback:** revert del commit de merge; el artefacto revisado de `init` queda archivado con su hash.

#### F12 — Registro compartido e identidad de peer autenticada (bloqueos #2 y #3)

| Tarea | Archivos |
|---|---|
| Desplegar/documentar el rendezvous compartido (p. ej. el servidor oficial gratuito ya existente) y hacer que el visor lo use por defecto en WAN; `127.0.0.1:8765` solo como fallback LAN explícito. `WVP_REGISTRO_URL` ya existe en head: falta política de defecto + despliegue | `SesionP2PCliente.cs:19`; `MainWindow.Red.cs:736-738`; `Services/ServidorLucIAOficial.cs` / `ServidorBlockchainOficial.cs` |
| **Identidad ECDSA P-256 (E10):** reutilizar la clave de nodo de `SenalInvitacion`; `peer_id` = hash de la clave pública; alta firmada `ECDSA_SHA256(priv, "peer_id\|nonce\|epoch")`; el servidor verifica firma y deriva/valida el `peer_id` — el desafío deja de ser emitible para identidades ajenas | `SesionModule.cs:66-114, 197-212, 440-451`; `SesionP2PCliente.cs:105-152`; `DISENO_AUTORIZACION_P2P_2026-12-11_ES_EN.md:17-36` |
| **Capability de unión:** `GET /{id}/union` exige capability de invitación o sesión marcada `abierta`; retirar `invitacion` de cualquier respuesta pública; sesiones privadas no listables con datos de unión | `SesionModule.cs:183-193, 435-438`; diseño `:36, 95` |
| Sincronizar el allowlist de dominios del registro con el catálogo de túneles (E9) y retirar `_secuencia` muerto (E12) | `SesionModule.cs:24-27, 301-304`; `CatalogoProveedoresTunel.cs` (F3) |
| Tests: firma válida/clave ajena rechazada, nonce de un solo uso, capability válida/inválida, sesión privada no filtrada por listado ni unión | `VISOR/Tests/` + `Servidor.Tests/integracion_sesiones.py` |

**DoD:** dos instalaciones independientes con el mismo registry compartido se descubren (ver F14); registrar con `peer_id` ajeno sin su clave privada → 400/403; `/union` sin capability → 403; ningún dato de invitación en respuestas públicas.
**Dependencias:** F11; coordinación con F2/F7 (clave de nodo única). **Rollback:** bandera de registry local + revert; la verificación de firma es aditiva (no relaja nada existente).

#### F13 — Integridad de release, CI raíz y merge-gate ejecutado (bloqueos #5 y #6)

| Tarea | Archivos |
|---|---|
| Reconciliar metadatos de la vista previa: **una versión, un binario, un hash** — `LEEME_VISTA_PREVIA_ES_EN.md` (hoy v2.9.6) vs `SHA256SUMS.txt` (hoy v2.9.7, `6dc05809…`); recalcular `Get-FileHash` del binario real y corregir también los datos del PCK (bytes/hash reales, no `5d1ddef9…`/517.081.172 B) | `Actualizaciones/VISTA_PREVIA_2026-12-11_DevDeepSeekHarnessIA/{LEEME…,SHA256SUMS.txt}`; F1 |
| Activar CI raíz (workflow mínimo: `dotnet build/test` + pytest + guardián de seguridad) para que el PR muestre checks reales; hoy 0 | `.github/workflows/` (raíz) |
| Ejecutar `merge_gate.py` **contra el árbol de merge resultante** y adjuntar salida al PR; el gate vive en `.dev/modulos/` → excluirlo explícitamente de la limpieza F8 | `CONTRUCCION/.dev/modulos/merge_gate.py`, `.dev/tests/test_merge_gate.py` |
| Evidencia reproducible adjunta al PR: suite Python, tests C#, checks Godot (reimport/export), validación de hash del PCK e inventario de assets retirados | F0, F1, F5 |

**DoD:** README y SHA256SUMS coinciden en versión y hash con el binario real; CI con checks en verde en el PR; salida del merge-gate sobre el árbol resultante archivada; inventario de borrados verificado.
**Dependencias:** F11 (árbol de merge estable), F1 (versión/PCK). **Rollback:** revert de docs/workflow; no toca código funcional.

#### F14 — Verificación E2E entre instalaciones y ciclo de vida (bloqueos #2, #4 y #5 de la revisión)

| Tarea | Detalle |
|---|---|
| Prueba cruzada real: dos instalaciones independientes (dos PCs o PC+VM) con el **mismo registry compartido**; U1 publica su túnel, U2 lo descubre por el registro (no por LAN ni URL pegada) y se une | criterio de aceptación del diseño `DISENO…:61` |
| Ciclo de vida: cierre normal → baja best-effort registrada en el servidor; reinicio con `peer_state.json` persistido → sin conflicto de época; caída sucia → poda TTL 45 s | `SesionP2PCliente.cs:86-102, 382-394`; `SesionModule.cs:19, 216-238` |
| Rotación de túnel (F3) con registro: la URL cambia, `sessionId`/secreto/época se conservan; el registro refleja la URL nueva sin sesión duplicada | coordinación F3 ↔ F12 |
| Adjuntar logs/capturas al PR #210 y responder a md-abu-kayser punto por punto (bilingüe, convención del proyecto) | `gh pr comment 210` |

**DoD:** descubrimiento cruzado demostrado con evidencia; ciclo de vida y época verificados en el árbol de merge; revisión re-solicitada con los 6 bloqueos cerrados o explícitamente re-emitidos.
**Dependencias:** F12, F13; F3 para el caso de rotación. **Rollback:** no aplica (fase de verificación).

### 6.3 Matriz de verificación adicional (PR #210)

| Bloqueo del revisor | Fase | Evidencia de cierre |
|---|---|---|
| #1 Loader/import/`init` en el merge tree | F11 | grep=0 + guardián ejecutado sobre el merge + hash de `init` documentado |
| #2 Registry compartido | F12+F14 | dos instalaciones independientes descubriéndose por el mismo rendezvous |
| #3 Autorización (posesión de identidad + capability) | F12 | tests de firma ECDSA, `peer_id` ajeno rechazado, `/union` 403 sin capability |
| #4 Dispose/época | F14 | baja en cierre + reinicio sin conflicto, sobre el árbol de merge |
| #5 Checksums | F13 | `Get-FileHash` real == README == SHA256SUMS, una sola versión |
| #6 CI + merge-gate | F13 | checks del PR en verde + salida del gate sobre el árbol resultante |

**Nota de gobernanza:** el PR #210 apunta a `DevAntigravityIDEIA`, no a `DevDAO`. Su contenido solo debe llegar a `DevDAO` por la cadena unidireccional de F9 **después** de cerrar F11–F14; de lo contrario, el loader de `b43a9f03` y el registry local-only se propagarían a la rama de integración.

---

## 7. Desarrollo pendiente — PR #203 (`DevCursorIA ← DevTraeIA`), review de md-abu-kayser

**Investigado el 2026-12-14** contra el código real de `DevDAO` y el estado del PR en GitHub.
Review: `CHANGES_REQUESTED` (2026-12-10). PR abierto, `MERGEABLE` pero `UNSTABLE`
(6 checks en rojo: C# Build+Selftests ×2, Python tests ×2, Puerta STM_DEF ×2).
El PR difiere >300 archivos (merge de 38 commits); GitHub hoy no reporta conflictos
(`mergeable: MERGEABLE`), pero la review los citaba: **re-verificar sobre el árbol de merge real** antes de fusionar (regla de §6).

### 7.1 Contraste de los 4 puntos de la review

| # | Punto de la review | Evidencia real verificada | Estado en DevDAO | Tarea |
|---|---|---|---|---|
| 1 | CI no exigente: `continue-on-error: true` en la suite completa y `version_unica` excluida; 6 checks fallando | `origin/DevTraeIA:.dev/.github/workflows/ci.yml:72-73` → `-k "not version_unica"` + `continue-on-error: true`. La copia canónica de DevDAO ya eliminó `continue-on-error` pero mantiene la exclusión (bloqueada por deuda #4/F1: `VERSION.json` no cuadra). Los 6 checks rojos coinciden con los bloqueantes de colección corregidos en F0 (suite STM_DEF apuntaba a `test_stm_def.py` borrado) | Parcial: gate estricto ya en DevDAO; exclusión se retira al cerrar F1 | P203-D |
| 2 | `PresenceLedger` verifica contra claves auto-declaradas en la prueba; sin vínculo a identidades confiables ni frescura | `PresenceLedger.cs:49-64` → `VerificarFirma(..., proof.IssuerPublicKey)` / `proof.WitnessPublicKey`: cualquiera genera un par de claves y afirma cualquier `peerId`. `EsFresca` existe (`ProofOfPresence.cs:203`) pero el ledger no la usa | **Confirmado vulnerable** | P203-A |
| 3 | Anti-replay IPC check-then-store: nonces concurrentes idénticos pueden pasar ambos | `IpcCanalSeguro.cs:280-292` → `ContainsKey` y luego `_noncesUsados[msg.Nonce] = ...` (no atómico). El patrón correcto ya existe en el repo: `MotorAutorizacion.RegistrarUsoNonce` (`MotorAutorizacion.cs:385-398`) usa `TryAdd` | **Confirmado vulnerable** | P203-B |
| 4 | `ProcesarOperacion` devuelve éxito solo por autorizar, sin despachar la operación | `IpcCanalSeguro.cs:532-541` → `Ok = true, Payload = msg.Payload` (eco) con comentario «El despacho por operación se integra desde NucleoSeguroLucia». Sin consumidores de producción (solo tests y copias congeladas de `Actualizaciones/`) | **Confirmado** | P203-C |

### 7.2 Tareas pendientes y DoD

| Tarea | Cambio | DoD |
|---|---|---|
| **P203-A** | `PresenceLedger` exige un resolvedor de claves confiables `peerId → clave pública` (fail-closed sin él), comprueba que las claves declaradas coinciden con las confiables, verifica firmas contra la clave confiable, exige frescura (`EsFresca`) y anti-replay de nonce (`NonceCache`) | Tests nuevos: clave no confiable rechazada, sustitución de clave rechazada, prueba antigua rechazada, replay de nonce rechazado; tests existentes adaptados al resolvedor; `dotnet test` en verde |
| **P203-B** | `VerificarMacMensaje` consume el nonce con `TryAdd` atómico tras validar el MAC (patrón de `MotorAutorizacion`) | Test de regresión concurrente: N hilos con el mismo nonce → exactamente 1 aceptación |
| **P203-C** | Operación autorizada sin despacho real → respuesta explícita `Ok=false, Error="OPERACION_NO_IMPLEMENTADA"` (opción honesta de la review hasta integrar el despacho de `NucleoSeguroLucia`); tests actualizados para no premiar el eco | Ningún `Ok=true` sin ejecución real; tests de autorización/replay/nonce siguen cubriendo sus vectores |
| **P203-D** | CI exigente: sin `continue-on-error` (ya en DevDAO); retirar `-k "not version_unica"` **solo cuando F1 cierre la deuda #4** (`VERSION.json`/PCK/ancla csproj); los fixes de F0 deben propagarse a la cadena del PR antes del merge-gate | Suite completa como gate obligatorio; checks del PR en verde sobre el árbol de merge |

**Centralización `.dev` (instrucción del dueño 2026-12-14):** toda verificación de estas tareas usa el entorno canónico — `.dev/venv` para pytest, `.dev/gestor_entorno.py` + `.dev/modulos` para preparación de entorno/dependencias, `.dev/.github/workflows` como única fuente de CI. Prohibido dejar herramientas, dependencias o artefactos de prueba desperdigados fuera de `.dev`.

### 7.3 Ejecución en DevDAO (2026-12-14)

- **P203-A ejecutada:** `PresenceLedger` exige resolvedor de claves confiables (constructor obligatorio, fail-closed), igualdad ordinal entre clave declarada y confiable, firmas contra clave confiable, `EsFresca` y `NonceCache` (TTL = 2× ventana). 4 tests de regresión nuevos + 2 existentes adaptados (`ProofOfPresenceTests.cs`).
- **P203-B ejecutada:** `VerificarMacMensaje` valida MAC primero y consume el nonce con `TryAdd` atómico; un MAC inválido ya no quema el nonce. 3 tests nuevos, incluido el concurrente (32 tareas con barrera → exactamente 1 aceptación).
- **P203-C ejecutada:** operación autorizada sin despacho → `Ok=false, Error="OPERACION_NO_IMPLEMENTADA"`; tests actualizados (el replay secuencial ahora distingue la razón del motor vs. no-implementado). Sin consumidores de producción afectados (verificado por grep).
- **Verificación:** `dotnet build Visor3D.csproj` → 0 errores / 0 avisos; suite xUnit completa → **158/160** (los 2 fallos son los preexistentes del baseline F0: `DosUsuariosCadenaTests` → F2, `AppExtractorTests` → F1); filtro PoP+IPC → **35/35** sin avisos.
- **P203-D parcial:** la copia canónica de CI en DevDAO ya es estricta (sin `continue-on-error`); la exclusión de `version_unica` sigue bloqueada por F1 (deuda #4). Pendiente: propagar fixes a la cadena del PR y re-ejecutar el merge-gate.

**Nota de gobernanza:** el PR #203 apunta a `DevCursorIA`, no a `DevDAO`. Las correcciones P203-A/B/C se ejecutan aquí (el código vulnerable existe en este árbol) y deben propagarse por la cadena unidireccional de F9 antes de dar el PR por listo; el merge-gate se evalúa sobre el árbol resultante, no sobre la punta de una rama aislada.

---

## 8. Desarrollo pendiente — PR #188 (`DevDevinIA ← DevOpenCodeIA`), review de md-abu-kayser

**Investigado el 2026-12-14.** PR abierto, `MERGEABLE/CLEAN`, **sin checks de CI** («no checks reported»).
Review `CHANGES_REQUESTED` sobre el commit `d9b14d78` (que es la punta actual del PR; la nota de `1c38c9c5` quedó desfasada).

### 8.1 Contraste de los 5 puntos contra el código real

| # | Punto de la review | Evidencia real verificada | Estado en DevDAO | Tarea |
|---|---|---|---|---|
| 1 | [P1] Ficheros fuente en la raíz del repo con nombres sin extensión: `Csharp C#`, `Future monitoring structure`, `Gdscript`, `Js`; referencian rutas inexistentes (`WoldVirtualP2P3D/Godot/Scripts/…`, `WoldVirtualP2P3D/Core/Security/…`) | Confirmado **solo en la punta del PR** (`git ls-tree origin/DevOpenCodeIA`): son borradores huérfanos con APIs ficticias (`P2PWebNode.RequestSignature`, `SecurityManager.GetOrCreateECDSA`, `ledger.HasMet/CreateAndPinProofAsync` no existen). La raíz de DevDAO está limpia (`LICENSE`, `README*.md`, `VersionDesesion`). La implementación canónica vive en `Seguridad/Presencia/` y **sí está incluida en el build**: `Visor3D.csproj:63` (`Compile Include="..\Seguridad\**\*.cs"`) | Raíz limpia; canónico en su sitio y compilando | P188-A |
| 2 | [P1] `PresenceArea.OnBodyEntered` es `async void` sin manejo de excepciones ni guarda de solapamiento; contraparte GDScript sin manejo de fallos async | Confirmado en el borrador `Csharp C#`/`Gdscript` del PR: `async void` sin try/catch, comprobación `HasMet` antes de los `await` (dos eventos rápidos pueden solaparse). **No existe `PresenceArea` en DevDAO** (ni `.cs` ni `.gd` fuera de `Actualizaciones/`): no hay handler async void que corregir aquí | No aplica al código de DevDAO; requisito de diseño para la integración futura | P188-B |
| 3 | [P1] Nonce `Guid[..8]` (32 bits); exigir frescura, replay, binding clave↔identidad y validación issuer/witness en el flujo real | El nonce de 32 bits existe **solo en el borrador huérfano** `Future monitoring structure:54`. El flujo canónico (presente también en la punta del PR) ya está endurecido: `ProofOfPresence.cs:166` CSPRNG 128 bits, `NonceCache:51-82`, `EsFresca:203`, `IntentarFirmarComoWitness:215-242` (destinatario, no auto-firma, frescura, distancia, replay). El binding clave↔identidad confiable se cerró además en **P203-A** (`PresenceLedger` con resolvedor obligatorio) | **Resuelto** en DevDAO | P188-C |
| 4 | [P2] Cobertura IPC: tokens expirados/revocados, permisos, operaciones inválidas (incl. numéricos de `Enum.TryParse`), replay | Ya cubierto en `IpcCanalSeguroTests.cs`: expirado (:98), revocado (:85), sin permiso (:113), desconocida + numérico `"999"` (:47-51), replay (:130) + concurrente (P203-B). Rechazo explícito con `Enum.IsDefined` en `IpcCanalSeguro.cs:503-509` | **Resuelto** en DevDAO (35/35) | P188-C |
| 5 | [P2] Evidencia reproducible de build/tests sobre el commit exacto; PR dice 76/76 sin checks automáticos | `gh pr checks 188` → sin checks. La review apunta a `d9b14d78` = punta real. En DevDAO el registro de verificación queda anclado a commit exacto en el Anexo A (baseline F0 + P203) | Pendiente en el PR; registro DevDAO anclado | P188-D |

### 8.2 Solución planteada para esta rama (y tareas)

| Tarea | Solución | DoD |
|---|---|---|
| **P188-A** | **No incorporar los borradores huérfanos** (`Csharp C#`, `Future monitoring structure`, `Gdscript`, `Js`) a DevDAO ni a la cadena F9: son esquemas con APIs inexistentes que duplicarían/confundirían la implementación canónica. La implementación real ya está en `Seguridad/Presencia/` con inclusión de build verificada. Si el merge del PR llegara a traerlos, eliminarlos en el merge-gate con justificación (este registro) y rollback vía git | Raíz de DevDAO solo con entradas esperadas; `git ls-tree` de la cadena sin ficheros sin extensión en raíz; build 0/0 |
| **P188-B** | La integración de presencia en el mundo (Area3D) **no existe aún en DevDAO**; cuando se implemente (ligada a F2/F12, que aportan identidad ECDSA y capability reales), debe hacerse contra la API real (`ProofOfPresence`, `PresenceLedger` con resolvedor confiable, canal P2P existente) y cumplir: try/catch completo en el handler, validación de dependencias antes de procesar, guarda de solapamiento (una prueba en vuelo por par), y manejo de fallos async equivalente en GDScript | Test de solapamiento (dos entradas rápidas → una sola prueba) y de fallo de red (excepción contenida, sin crash) |
| **P188-C** | Verificación de cierre de los puntos 3 y 4 con la suite existente (ya endurecida + P203-A/B/C) | `ProofOfPresenceTests` + `IpcCanalSeguroTests` en verde sobre el commit exacto (evidencia en Anexo A) |
| **P188-D** | Registro de verificación anclado a commit: DevDAO queda documentado en Anexo A; para el PR, el merge-gate de F13 debe ejecutarse sobre el árbol de merge con checks reales (hoy no hay ninguno) y la respuesta a la review debe citar el commit exacto probado | Checks del PR en verde sobre el árbol resultante; respuesta bilingüe ES+EN a md-abu-kayser con el commit y los resultados |

**Decisión de alcance (2026-12-14):** los puntos bloqueantes 3 y 4 ya están resueltos en el código de esta rama; el punto 1 se resuelve por descarte de los borradores (la raíz de DevDAO está limpia y el canónico compila); el punto 2 no tiene código afectado en DevDAO y queda como requisito de diseño de P188-B. No se introduce código nuevo de presencia en esta fase: la integración Area3D depende de la identidad/capability de F2/F12.

---

## 9. Desarrollo pendiente — PR #174 (`DevDAO ← DevChatGPTIA`), reviews de md-abu-kayser

**Investigado y abordado el 2026-12-14.** PR abierto, MERGEABLE, **sin checks de CI**. Dos reviews del mismo colaborador: `CHANGES_REQUESTED` (2026-11-30, commit `4b0e2cad`, 5 puntos) y `APPROVED` con follow-ups (2026-12-01, commit `a8bbea1`). La punta actual del PR es `5495fd4a` (2026-12-12), posterior a ambas reviews. El registro de decisiones **D1–D7 ya existe** en `STM_DOC/Desarrollo/ADR_D1_D7_DevAntigravityIDEIA.md` (todas «Adoptada»; la ratificación formal del mantenedor en el hilo del PR sigue pendiente).

### 9.1 Contraste de los puntos contra el código real de DevDAO

| # | Punto de la review | Evidencia real verificada en DevDAO | Estado | Tarea |
|---|---|---|---|---|
| 1 | Despliegue de workflows: `github desplegar` documentado pero no implementado; GitHub Actions solo descubre `/.github/workflows` | `desplegar_github_workflows()` y `sincronizar_github_workflows()` existían en `.dev/modulos/github_actions.py:87-167` (safe-by-default: nunca borra raíz sin respaldo), pero **el CLI `gestor_entorno.py` no tenía subcomando `github`** (solo `traer-github`). Además el CLI estaba roto tras el rename F0 (`ImportError: GITHUB_DIR`) | **Cerrado en este turno** (CLI cableado + import corregido) | P174-A |
| 2 | OTA: si todos los reintentos de copia fallan, el script limpiaba sin restaurar el ejecutable original | `UpdateApplier.cs` ya implementa rollback transaccional: `AplicarConRollback` (:111-155, restore-on-failure + cleanup-after-verify) y script con `:rollback`/`:cleanup_after_verify` (:256-272). Tests previos: verificación fallida, éxito con limpieza, contenido del script | Implementado; **cobertura ampliada en este turno** (excepción a mitad + nuevo exe ausente) | P174-B |
| 3 | Intérprete Python: `rutas.py` hardcodea `Scripts/python.exe` (Windows) pero el workflow Linux crea `bin/python` | Confirmado: `rutas.py:30-37` solo Windows, **tanto en DevDAO como en la punta del PR**. El ADR D3 declaraba resolución multiplataforma que el código no tenía | **Cerrado en este turno** (resolución por SO + parámetro inyectable + tests) | P174-C |
| 4 | NDJSON: al exceder `MAX_PAYLOAD` se dejaba de leer pero se parseaba/despachaba lo recibido | Ya corregido en `MDstm1.py:117-150`: doble rechazo estricto (stream sin `\n` que excede el límite, y línea que lo excede) **antes** de `json.loads` y del despachador. Test previo cubría válido/excesivo con `\n`/cliente posterior | Implementado; **cobertura ampliada en este turno** (stream sin newline + no-despacho con espía) | P174-D |
| 5 | Verificación: Windows+Linux, build C#, tests OTA reproducibles, auditoría de imports indirectos de `utils.session`, decisiones D1–D7 | Auditoría `git grep "utils\.session"` → **0 imports vivos** (solo docs y los patrones del guardián); `STM_DEF/utils/session.py` ausente; guardián `test_session_loader_retirado.py` 3/3. ADR D1–D7 existe. Build C# verde y tests OTA en verde sobre este árbol | Auditoría cerrada; **evidencia CI del PR pendiente** (sin checks; requiere push + despliegue explícito) | P174-E |

### 9.2 Tareas y DoD

| Tarea | Contenido | DoD | Estado |
|---|---|---|---|
| **P174-A** | Cablear `gestor_entorno.py github [estado\|centralizar\|sincronizar\|desplegar\|exportar\|desplegar-ci]` sobre las funciones canónicas de `github_actions.py`; corregir el import roto `GITHUB_DIR`→`DEV_GITHUB_DIR`; ayuda del informe actualizada. El despliegue a raíz sigue siendo **explícito y auditado** (D2: sin activación silenciosa de CI) | CLI `github estado` operativo; tests de round-trip desplegar→sincronizar con raíz falsa (sin activar CI real) y de guard «no borrar raíz si falla el respaldo» | **Ejecutada** |
| **P174-B** | Ampliar `UpdateApplierTests.cs`: restauración del original si el reemplazo lanza excepción a mitad (sin limpieza de residuos) y fallo limpio si el nuevo exe no existe | Filtro `UpdateApplier` 11/11 en verde, build 0 errores | **Ejecutada** |
| **P174-C** | `GestorRutas` resuelve el intérprete según el SO: Windows `Scripts/python.exe`/`pythonw.exe`, POSIX `bin/python`; parámetro `plataforma` inyectable para tests (parchear `os.name` global rompe pathlib); confinamiento `.dev` idéntico en ambas plataformas | Tests nt/posix/por-defecto en verde (4/4 en `test_rutas_posix.py`) | **Ejecutada** |
| **P174-D** | Tests NDJSON del vector sin salto de línea (corte de lectura + rechazo antes de parsear) y de no-despacho ante payload excesivo aunque el JSON sea válido | `test_ndjson_max_payload.py` 4/4 con despachador espía | **Ejecutada** |
| **P174-E** | Auditoría de imports indirectos tras la retirada de `utils.session` + registro D1–D7 + evidencia anclada a commit | grep sin imports vivos; guardián 3/3; ADR referenciado; evidencia en Anexo A | **Ejecutada** (ratificación formal D1–D7 en el hilo del PR: pendiente del mantenedor) |
| **P174-F** | Evidencia CI del PR: despliegue explícito de workflows a raíz + push + run verde de Windows/Linux sobre la revisión exacta; reconfirmar fast-forward contra la punta de DevDAO | Checks del PR en verde sobre el árbol resultante (merge-gate F13) | **Pendiente** (push retenido por política; despliegue requiere orden explícita del dueño) |

### 9.3 Registro de ejecución (2026-12-14) y hallazgos adyacentes

- Cambios: `.dev/modulos/rutas.py` (resolución por SO + `plataforma`), `.dev/gestor_entorno.py` (subcomando `github` + import `DEV_GITHUB_DIR` + ayuda), `.dev/tests/test_rutas_posix.py` (+3 tests), `.dev/tests/test_github_sync.py` (import canónico corregido + 2 tests de despliegue/guard), `.dev/tests/test_ndjson_max_payload.py` (+2 tests), `Tests/UpdateApplierTests.cs` (+2 tests). Todo el utillaje nuevo vive en `.dev` (política D1).
- Verificación: `.dev/tests` selectivo **11/11**; suite `.dev/tests` completa **73 passed / 13 failed**; `dotnet test --filter UpdateApplier` **11/11** con build verde; CLI `github estado` operativo; guardián STM_DEF 3/3.
- Los **13 fallos son preexistentes** y todos de `test_presence_entrypoint.py` (commit `b6830fbb`): esperan que `Comunidad.registrar_prueba_presencia` falle cerrado sin adaptadores de verificación, pero `MDstm1.py:500-540` **acepta claims de presencia sin verificación criptográfica de firmas** (solo frescura/nonce/duplicado). Es el equivalente Python del hueco de admisión PoP: se aborda en **F2/F12** (identidad ECDSA + capability), no en este turno.
- Nota de gobernanza: el PR #174 apunta a `DevDAO` (esta rama). Las correcciones ejecutadas aquí deben reflejarse en la revisión del PR antes de mergear; el merge-gate se evalúa sobre el árbol resultante. La respuesta a md-abu-kayser debe ser bilingüe ES+EN y citar el commit exacto probado.

### 9.4 Registro de ejecución F2+E1 y F12 (2026-12-14)

Commits en `DevDAO` (sin push, por política):

| Commit | Bloque | Contenido |
|---|---|---|
| `570df864` | F2-1 | Contrato camelCase de `SenalInvitacion.ToJson` + `Leer` case-insensitive; retirada del xfail de `test_h1_contencion` y escaneo de parciales en `test_h2_h3_red` |
| `55fe00ff` | F2-2 | Destino/esquema de la cadena LAN: baliza `WOLDVIRTUAL_HOST_WS_<ws>_API_<api>` (Sonda.gd, ChunkManager.gd, Red.gd, DescubrimientoP2P.cs con `PuertosApi`); `MotorCadenaInvitacion.NormalizarDestinoHttp` (wss→https, ws→http, bare→http) en `PedirSenalAsync`/`EnviarSenalAsync`; `MainWindow.Red.cs.UrlSenalDeDestino` construye `http://ip:api` para la señal mientras el mundo sigue `ws://ip:puerto`; chat LAN con `ConfigRed.PuertoChatDesdePuertoMundo` (desplazamiento por instancia, WPF+Avalonia). Tests: `CadenaDestinoTests.cs` (nuevo) + 4 pytest H2/H3 |
| `b8867b46` | F12 | `Comunidad.registrar_prueba_presencia` fail-closed (`MDstm1.py`): sin adaptadores → rechazo «fail-closed»; `configurar_verificacion_presencia(verificador, autorizador, audience)`; orden de validación ts/expires/audience/ids/nonce `[0-9a-f]{32,128}`/firmas/verificador/autorización de emisor **y** testigo/dedup cid; nonce solo se compromete tras pasar todo. Los 13 fallos preexistentes de `test_presence_entrypoint.py` quedan en verde (13/13). Auditorías de `world_store`/sintaxis excluyen `Actualizaciones/` (snapshots congelados gitignored, justificación fechada en el test; el BOM del snapshot sigue como deuda F8) |
| `2f97322f` | bloqueante | `RutasLinux.cs`: eliminados `Version`/`NombreMotor` duplicados (const + property, artefacto de merge) que rompían toda compilación de VisorLinux (CS0102) |
| `7b9baa1e` | F2-3 | Token fuera de los logs: `RedP2P/UrlSesion.RedactarInvitacion` (`?invitacion=`→`***`, compartido WPF+Avalonia) cableado en `MainWindow.Mundo.cs` (6 líneas), `GodotHwndHost.cs` (3), `LanzadorMundo.cs` (1); `Red.gd` redacta `invitacion=` en el print de args. Tests: Theory xUnit 5 casos + pytest de cableado |

Verificación por bloque: `dotnet build Visor3D.csproj` 0 errores/0 avisos; xUnit filtrado (CadenaDestino|DosUsuariosCadena|SenalInvitacion|WebNodo|ConexionParseo) **70/70**; pytest selectivo (h2_h3 9, config_red, regresion, presence 13) **39/39**; ruff del archivo tocado limpio (F401 `re` heredado eliminado). Suite xUnit completa previa: 175/176 (único fallo `AppExtractorTests.CacheConHashManipulado…`, deuda F1 preexistente). VisorLinux: el código compila tras `2f97322f`; el build completo local queda bloqueado por el recurso incrustado `godot_linux.zip` (asset local gitignored ausente; verificación Linux vía Actions, como establece la política).

Hallazgos de alcance F12: el registro compartido por defecto, la identidad ECDSA de `peer_id` y la capability de `/union` (`SesionModule.cs:183-193,435-438`, `SesionP2PCliente.cs:19 WVP_REGISTRO_URL`) **solo existen en `origin/DevDeepSeekHarnessIA` (PR #210)**, no en DevDAO; su ejecución requiere decisión explícita de alcance (gobernanza §6). La parte ejecutable en DevDAO (admisión PoP Python) queda cerrada fail-closed. `Ingerir` ya verificaba `Viva`+`VerificarAutenticidad` antes de registrar, y `FirmarConClaveNodo` anula `Invitacion` en la señal (el token nunca viaja en señal; test WebNodo lo confirma).

### 9.5 Registro de ejecución F3 (2026-12-14)

Commits en `DevDAO` (sin push, por política). El porte TNLC# y el catálogo ampliado entraron en los commits paralelos del dueño (`91fe7b9a`…`b87eef97`, «addev»); los bloques funcionales llevan mensaje convencional:

| Commit | Bloque | Contenido |
|---|---|---|
| (paralelos `91fe7b9a`…`b87eef97`) | F3-1 | Porte de TNLC# a `RedP2P/Tuneles/` (`ModelosRotacion`, `VerificadorSalud`, `RotadorTuneles`, `GestorProcesosTunel`, `SupervisorRotacion`) sobre el catálogo vivo (`ProveedorTunel` es `readonly record struct`: guardas `is not { } x` en vez de `is null`); catálogo ampliado con `srv.us`, `pinggy` (VidaMaxima 60 min/RenovarAntes 5 min) y `zrok` (solo si el agente existe), campos de política `VidaMaxima/RenovarAntes/UmbralFallos/Cuarentena`; `VisorLinux.csproj` enlaza `RedP2P/Tuneles/*.cs`; 29 pruebas xUnit nuevas (`RotacionTunelesTests`) |
| `08d57c9e` | F3-2 | **E3 cerrado**: `P2PTunnelManager` ya no trata `<500` como OK; usa `VerificadorSalud` (2xx/3xx/401/403/404=vivo; 429/5xx/timeout=fallo) y `RotadorTuneles` para elegir proveedor saltando cuarentenas; 429 → cuarentena inmediata ≥ max(10 min, Retry-After) + rotación; backoff exponencial con jitter conservado; `EsperaAntesDeReintentar` si todos en cuarentena. Pruebas con proceso real sin red: 429 → cuarentena+rotación; muerte de proceso → fallo registrado |
| `c53fa3a2` | F3-3a | **Motor único (E4 parcial)**: `P2PTunnelSupervisor` reescrito como fachada sobre `P2PTunnelManager` por slot (−923 líneas: sin `ProcessStartInfo`, sin plantillas, sin bucle propio); puertos 8082/7892 → `ConfigRed.PuertoWebNodo/PuertoDaoPuente` con desplazamiento por instancia; bandera `WVP_TUNNEL_ROTATION=0` (ciclado clásico; la clasificación 429 nunca-OK se mantiene siempre); `SshTunnelWatchdog.cs` eliminado (0 referencias, redundante con la vigilancia del manager, autorizado por F3/E4); guarda de fuente `QA_TUNEL_MOTOR_UNICO` (supervisor sin motor propio, plantillas solo en el catálogo); baliza LAN del test repetida hasta cerrar la ventana (UDP se perdía bajo carga); colección xUnit `Tuneles` serializa clases que mutan entorno/UDP |

Verificación: `dotnet build` WPF **0/0**, VisorLinux (`-p:SkipGodotAssets=true`) **0/0**, Servidor **0/0** (catálogo sigue siendo BCL-only); xUnit completa **214/215** (único fallo `AppExtractorTests.CacheConHashManipulado…`, deuda F1 preexistente); pytest `test_config_red` + `test_h2_h3_red` **15/15**; STM_test1+STM_test2 **153 passed/0 failed**. Los 8 fallos de la suite pytest ampliada son preexistentes y ajenos a F3 (4× `test_version_unica` → deuda #4/F1; 4× Godot headless → F1/F6).

Identidad en la rotación (verificado por lectura): `AplicarUrlTunelWebNodo` (`MainWindow.Red.cs:1073-1104`) reconstruye la señal con `SenalPropia()` en cada URL nueva; la fábrica de `RedP2PServicio.IniciarCadenaAsync` captura el **mismo secreto** y `NodoId` es fijo → la rotación re-firma y difunde (`DifundirAsync`) sin cambiar la identidad de la sesión; `GuardarP2PSessionConfig` persiste. `RedP2PServicio` arranca con `IniciarSoloNodoAsync` (su `Tunel` interno nunca se inicia en el flujo vivo): un solo dueño de procesos en ejecución.

**Pendiente F3 (siguiente sub-bloque F3-3b):** cableado completo E4/D-A (supervisor como único motor tras «Empezar», retirar el túnel directo de `MainWindow.Red.cs:965-1071`); motor dormido de `P2PWebNode`/`EphemeralTunnelRunner` (compilado, nunca instanciado); canario en vivo (10 min de `tunnel.log` sin «Health-check sin respuesta», 502 real de serveo, conteo de procesos por nodo). Decisión de diseño registrada: el mutex de turno sigue siendo único en `CatalogoProveedoresTunel.AdquirirTurnoAsync` (no se portó `TurnoProveedor` de TNLC# para no duplicar mutexes).

### 9.6 Release v2.9.12.2 (2026-12-14, orden explícita del dueño)

El dueño ordenó publicar todo lo desarrollado hoy como `WoldVirtualP2P3Dv2.9.12.2.exe`, con la arquitectura de v2.9.7/v2.9.12.1 (exe único autocontenido, motor y mundo embebidos) y preservación de avatares. Staging: `CONTRUCCION/.dev/build/release_2_9_12_2/` (gitignored, sin binarios en Git).

- **PCK fresco:** exportado del árbol Godot de este commit con `godot_reimport.ps1` (semilla PhantomCameraHost + `--import` + `--export-pack WindowsDesktop`): `wvp3d.pck` **517.081.540 B**. Avatares verificados **dentro del PCK**: `test_avatares_nuevo` con `--main-pack` → `RESULTADO: OK`, 8/8 (catálogo, escenas, idle, carrusel).
- **Build:** publish Release win-x64 self-contained single-file, receta MC1005 documentada (D-C): `-p:WoldVersion=2.9.12 -p:AssemblyVersion/FileVersion/InformationalVersion=2.9.12.2 -p:OmitirPaqueteVolatil=true -p:MundoPckPath=<staging>/wvp3d.pck`, **sin** `IncludeAllContentForSelfExtract` (Assets/STM_BKCH/STM_CH/webnodo sueltos, como v2.9.12.1). 0 errores. Asset renombrado a `WoldVirtualP2P3Dv2.9.12.2.exe`: **827.584.415 B**, SHA-256 `5d74f3d92720378c706433bdc7543fb271b0d73d13153bde6a224a3b333f9b50`.
- **Defecto de build detectado y corregido:** el primer publish añadió `IncludeAllContentForSelfExtract` y el bundle no cargaba CoreCLR (exit 137, `System.Private.CoreLib.dll 0x80070057`); la baseline v2.9.12.1 arrancaba bien en el mismo entorno → se republicó sin esa bandera. Recursos embebidos verificados en el manifiesto del bundle: `godot_exe.zip`, `constructor_godot.zip`, `wvp3d.pck`, `lucia_runtime.zip`; paquete volátil antiguo ausente (correcto).
- **Autoprueba:** `--startup-selftest` en el sandbox llega a WPF y muere con la misma excepción ambiental que la baseline publicada v2.9.12.1 (`DllNotFoundException` en `HwndSubclass`, exit 127); extracción del bundle idéntica a la baseline (5 DLL nativas). **No es prueba de producto**: la autoprueba completa y el OTA de punta a punta en equipo real quedan pendientes (§7 checklist, R13).
- **Publicación:** tag `v2.9.12.2` sobre el commit de este registro; release con el exe como asset y notas bilingües (`notas_v2.9.12.2.md`); digest verificado por API (R15). `VERSION.json` sigue en 2.9.11 (deuda F1, no se toca en esta release). README de main pendiente (R18, follow-up).
- **Linux (orden explícita del dueño, mismo día):** `WoldVirtualP2P3Dv2.9.12.2-linux.tar.gz` **517.972.905 B**, SHA-256 `4f616768d9c277b7379689aa4808d6b3298e3b243db3262cdf7860e4710c498f`, publicado como asset de la misma release. Visor completo `woldvirtual-linux` (ELF linux-x64 self-contained single-file, 683.303.080 B, publish 0 errores) con el motor **oficial** Godot 4.7.2 linux (`Godot_v4.7.2-stable_linux.x86_64`, zip de godotengine/godot, 77.860.424 B) y el mismo PCK fresco embebidos (verificados por nombre en el ELF); lanzadores STM_LBR actualizados a 2.9.12.2 (huella del PCK `f073380b…f3d4ba4`). Sin GDExtension en el proyecto → el motor oficial sirve. **Sin prueba de ejecución en Linux real** (el sandbox es Windows; verificación vía equipo real/Actions pendiente). Backup zip del día (`Respaldo_DevDAO_2026-12-14_v2.9.12.2.zip`, 1.362.881 B, sha `b1e7f0ef…`) también publicado como asset: 1.524 ficheros (65 del árbol + 1.459 borrados por el flujo restaurados de git).
- **Corrección del PCK y assets definitivos (mismo día, orden explícita del dueño tras ver el Project Manager en el visor):** el PCK de los bullets anteriores estaba defectuoso — la entrada `project.binary` quedaba a **0 B** porque el exportador de Godot no pudo escribir `tmpproject.binary` en el `%TEMP%` del sistema (restricción del sandbox; el error del log de export no era benigno). Godot respondía «Corrupted header in binary project.binary (not ECFG)» y `GodotHwndHost` caía al Project Manager. La prueba previa con `--path` + `--main-pack` **enmascaraba** el defecto; la prueba válida de publicabilidad es `--main-pack` puro. Fix: re-export con `TEMP`/`TMP` dentro del repositorio (`godot_reimport.ps1` solo redirige APPDATA/LOCALAPPDATA, no TEMP) → `project.binary` sano (5.208 B, magic ECFG, MD5 `4a2a715d…`); arranque del mundo verificado en modo puro (`Boot.gd` ejecuta) y avatares 8/8 `RESULTADO: OK` en modo puro. PCK sano: **517.086.756 B**, SHA-256 `72ff7a719870b03899f5055337a36944f0123dc7cebd4a137fe86782b9d6b02e`. Reconstruidos ambos binarios con el PCK sano y verificada la entrada ECFG dentro de los dos bundles (exe: pck en offset 157.363.372; ELF: 89.504.800). **Assets definitivos** (sustituidos con `gh release upload --clobber`, digests re-verificados por API, R15): exe **827.588.511 B**, SHA-256 `16e451b21ed8b9bcc48452f1f0c44dfd4bff0bde85776066b25e2ffc5fe7f0ae`; tar.gz Linux **517.976.488 B**, SHA-256 `5b8e2a8f28232e275aadb8bef7b84c6c2672225923aacda2b2552fbf8ac75ede` (ELF 683.308.200 B; lanzadores con la huella nueva del PCK). El zip de respaldo no cambia (solo fuente). Notas de la release actualizadas con sección de corrección ES+EN. Lección registrada: todo export debe verificar `project.binary` > 0 con magic ECFG (parse del directorio PCK con `file_base` del header) y el arranque debe probarse sin `--path`.

---

## Anexo A — Inventario de evidencia verificada (comandos ejecutados en esta auditoría)

- `gh issue view 233` → OPEN, 5 ítems, sin comentarios.
- `gh release list` → latest `v2.9.12.1` (2026-12-13); `v2.9.8…v2.9.11` el mismo día.
- `pytest tests/STM_test3/test_version_unica.py` (venv `.dev`, `TMP=.dev/tmp`) → **4 failed, 11 passed**: csproj de tests sin ancla, motor hardcodeado (`GodotConfig.cs:204`, `MainWindow.Mundo.cs:448,450,472`), digest PCK `a749b3f8…` ≠ `5d1ddef9…`, bytes 517.081.764 ≠ 508.086.360.
- `git ls-files` → 9.738 trackeados; `.dev/` 7.411 (rebuild287 5.429, CS 781, codex 586, CopiaDeReferencia 282, tmp 185); `Actualizaciones/` 256; **0** `.pck/.exe/.dll/.zip` trackeados.
- `git branch -a` → 21 ramas; HEAD `5b406561` («devv»); working tree con el plan `.md` modificado.
- Lectura directa verificada: `MainWindow.Red.cs` (80-150, 300-385, 560-690), `ServicioConexionModular.gd` (30-140), `MotorCadenaInvitacion.cs` (171-216), `ServidorBlockchainOficial.cs` (50-95), más los cuatro informes de auditoría por subsistema (túneles, WebNodo/cadena, versionado, STM_DEF) con las líneas citadas en §1.
- **Ampliación 2026-12-14 (revisión md-abu-kayser, §6):** `gh api pulls/210/reviews` → 4× CHANGES_REQUESTED (11–12 dic); `gh pr view 210` → 6.608 archivos, 0 checks, MERGEABLE; `git show --stat b43a9f03/75c0ab9/d4867a2/19b5b21`; `git merge-base --is-ancestor b43a9f03 a48149a8` → falso (solo en base); `git cat-file -e` de `session.py` y del guardián en head/base; lectura íntegra de `SesionP2PCliente.cs` (428 líneas) y `SesionModule.cs` (477 líneas) de `origin/DevDeepSeekHarnessIA`; `SHA256SUMS.txt` (`6dc05809…`, v2.9.7) vs `LEEME_VISTA_PREVIA_ES_EN.md` (v2.9.6, commit `d8b9c259`); `DISENO_AUTORIZACION_P2P_2026-12-11_ES_EN.md:93-95` (ECDSA y capability pendientes).

- **Ampliación 2026-12-14 (PR #203, §7):** `gh pr view 203` → OPEN, head `DevTraeIA`, base `DevCursorIA`, MERGEABLE/UNSTABLE; `gh pr checks 203` → 6 fallos (C# ×2, Python ×2, Puerta ×2); `gh api pulls/203/reviews` → CHANGES_REQUESTED de md-abu-kayser (2026-12-10); `git show origin/DevTraeIA:.dev/.github/workflows/ci.yml` → `continue-on-error: true` (:73) y `-k "not version_unica"` (:72); lectura íntegra de `PresenceLedger.cs` (67 líneas), `ProofOfPresence.cs` (245), `IpcCanalSeguro.cs` (658), `IpcCanalSeguroTests.cs` (159) y `ProofOfPresenceTests.cs:160-211`; `grep` de consumidores de `IpcCanalSeguro`/`PresenceLedger` fuera de tests → solo copias congeladas de `Actualizaciones/`.

- **Baseline F0 medido (2026-12-14, tras corregir bloqueantes de colección):** `dotnet build Visor3D.csproj` → 0 errores / 0 avisos. xUnit → **158/160** (fallos preexistentes: `DosUsuariosCadenaTests.WebNodo_comparte_senal…` → F2; `AppExtractorTests.CacheConHashManipulado…` → F1). pytest suite completa (venv `.dev`, `TMP=.dev/tmp`, 536 s) → **217 passed, 12 failed, 64 skipped, 12 xfailed, 6 xpassed**. Los 12 fallos: 4× `test_version_unica` (deuda #4 → F1), 4× Godot headless (`probar_cambio_avatar/registro_islas/selector/shapekeys` → F1/F6), `test_h1_contencion::fixtures_sinteticos` y `test_h2_h3_red::puerto_dinamico` (→ F2), `test_regresion::sintaxis_rota` (BOM U+FEFF en copia congelada `Actualizaciones/…/mainLCSTM.py` → F8), `test_hrts_rutas::pytest_cache` (caché residual en `src/`, eliminada por ser artefacto regenerable no trackeado → verde tras limpieza). Bloqueantes de colección corregidos en F0: muestras STM_DEF recuperadas a `tests/STM_test3/muestras_stm_def.py` (allowlist actualizada), `entorno.py`/`rutas.py`/`__init__.py` de `.dev` realineados (`DEV_GITHUB_DIR`, `TRAE_DIR/TRAE_RAIZ` restauradas, re-exports muertos eliminados), 3 workflows CI apuntando a la suite STM_DEF superviviente. STM_DEF: guardián 3/3, puerta+arranque 50/50; escaneo → 6 hallazgos preexistentes (F5), veredicto ALTA por acumulación de puntos. Export `.pck` verificado vía `STM_HRTS/STM_QA/godot_reimport.ps1` → `.dev/build/export_f0/WoldVirtualP2P3D.pck` (517.086.068 B, sha256 `da8eb5a9…`): el pipeline funciona; el digest sigue sin cuadrar con `VERSION.json` (deuda #4 → F1). Multi-instancia: mecanismo confirmado en `SesionUnicaGuarda.cs:24-30` (`WVP_INSTANCE_ID` + `WVP_DEV_MULTI_INSTANCE=1`, solo desarrollo); la verificación funcional de 2 usuarios está bloqueada por el fallo preexistente `DosUsuariosCadenaTests` → se cierra en F2.

- **Ampliación 2026-12-14 (PR #188, §8):** `gh pr view 188` → OPEN, head `DevOpenCodeIA`, base `DevDevinIA`, MERGEABLE/CLEAN, «no checks reported»; `gh api pulls/188/reviews` → CHANGES_REQUESTED de md-abu-kayser sobre `d9b14d78` (= punta real; últimos commits `d9b14d78` docs acta, `74503cc1` resolución de conflicto, `c2fbfd05` addev); `git ls-tree origin/DevOpenCodeIA` → 4 borradores en raíz (`Csharp C#`, `Future monitoring structure`, `Gdscript`, `Js`); `git show` de los cuatro → `async void OnBodyEntered` sin try/catch con `HasMet` antes de los awaits, nonce `Guid.NewGuid().ToString("N")[..8]` (`Future monitoring structure:54`), APIs inexistentes (`P2PWebNode.RequestSignature`, `SecurityManager.GetOrCreateECDSA`, `ledger.CreateAndPinProofAsync`); raíz de DevDAO limpia (`LICENSE`, `README.md`, `README_EN.md`, `VersionDesesion`); `Visor3D.csproj:63` incluye `..\Seguridad\**\*.cs`; `git diff --stat origin/DevOpenCodeIA HEAD -- …/Seguridad/Presencia/` → solo `PresenceLedger.cs` (+52/−7 = P203-A); `ProofOfPresence.cs:166` `RandomNumberGenerator.GetBytes(16)`; `IpcCanalSeguro.cs:503-509` `Enum.TryParse`+`Enum.IsDefined`; `IpcCanalSeguroTests.cs` 13 tests (expirado/revocado/sin permiso/`"999"`/replay/concurrente); presencia en el mundo = heartbeat `ServicioConexionModular.gd:15-27,180-199`; sin `PresenceArea*` en DevDAO.

- **Ampliación 2026-12-14 (PR #174, §9):** `gh pr view 174` → OPEN, head `DevChatGPTIA` `5495fd4a`, base `DevDAO`, MERGEABLE, sin checks; `gh api pulls/174/reviews` → CHANGES_REQUESTED md-abu-kayser (2026-11-30, `4b0e2cad`) + APPROVED con follow-ups (2026-12-01, `a8bbea1`); lectura de `UpdateApplier.cs` (rollback :111-155, script :256-272), `MDstm1.py:117-150` (doble rechazo estricto), `github_actions.py:87-167`, `ADR_D1_D7_DevAntigravityIDEIA.md`; `git grep "utils\.session"` → 0 imports vivos; `git diff HEAD origin/DevChatGPTIA -- .dev/modulos/rutas.py` → el PR también hardcodea `Scripts/python.exe`. Ejecución: `.dev/tests` selectivo 11/11 (rutas_posix 4, github_sync 3, ndjson 4); suite `.dev/tests` 73 passed/13 failed (preexistentes, `test_presence_entrypoint.py` de `b6830fbb`: `Comunidad.registrar_prueba_presencia` acepta claims sin verificar firmas → F2/F12); `dotnet test --filter UpdateApplier` 11/11 build verde; CLI `github estado` operativo tras corregir `ImportError: GITHUB_DIR`; guardián `test_session_loader_retirado.py` 3/3.

*Documento generado el 2026-12-14 como auditoría (ampliado el mismo día con §6/F11–F14, §7/PR #203, §8/PR #188 y §9/PR #174). Desde la aprobación del plan se ejecutan cambios en la rama `DevDAO` siguiendo sus fases; el inventario de cambios ejecutados vive en §7.3, §9.3, §9.4 y en el baseline F0 de este anexo.*