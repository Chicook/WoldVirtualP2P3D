# Respuesta al debate · Versionado del protocolo P2P y compatibilidad entre versiones (2026-12-04)

**Fecha / Date:** 2026-12-04
**Rama / Branch:** `DevQoderIA` (preparando integración con `DevOpenCodeIA`)
**Naturaleza / Nature:** respuesta al debate de la comunidad + hoja de ruta de lo
que queda pendiente de desarrollar. **No ejecuta cambios de código**; cada ítem
requiere decisión del dueño antes de implementarse. / Response to the community
debate + roadmap of pending development. **No code changes are performed**;
each item requires the owner's decision before implementation.

---

## 1. Resumen ejecutivo / Executive summary

### ES
La pregunta del debate es correcta: hoy **el protocolo de sesión del mundo no
está versionado**. La compatibilidad entre anfitrión e invitado descansa en dos
supuestos implícitos: (1) que ambos corren la misma release del visor (el
portal de descarga sirve el mismo `.exe` a todos) y (2) que el handshake interno
del motor (Godot `WebSocketMultiplayerPeer`) es compatible entre motor iguales.
Lo que sí existe: credencial de sesión por invitación (`?invitacion=`) exigida
por el proxy, versionado en tres protocolos periféricos (saludo interno de
LucIA, IPC de 3 pasos C#↔Godot, `/api/info` con `version_instalada`) y una
fuente única de versión de aplicación (`src/VERSION.json`). Lo que falta y se
propone: campo `proto` en la sesión, marco `hello` de compatibilidad tras
conectar, política fail-closed del anfitrión, capacidades aditivas,
revalidación tras re-alojamiento y una matriz de tests de compatibilidad.

### EN
The debate's premise is correct: today **the world session protocol is not
versioned**. Host/guest compatibility rests on two implicit assumptions:
(1) both sides run the same visor release (the download portal serves the same
`.exe` to everyone) and (2) the engine's internal handshake (Godot
`WebSocketMultiplayerPeer`) is compatible between equal engines. What does
exist: the per-invitation session credential (`?invitacion=`) enforced by the
proxy, versioning in three peripheral protocols (LucIA's internal hello, the
3-step C#↔Godot IPC, `/api/info` with `version_instalada`) and a single source
of application version (`src/VERSION.json`). What is missing and proposed here:
a `proto` field in the session, a compatibility `hello` frame after connect,
a fail-closed host policy, additive capabilities, revalidation after
re-housing, and a compatibility test matrix.

---

## 2. Contexto del debate / Debate context

### ES
La comunidad planteó seis preguntas: (1) ¿separar versión de protocolo y
versión de aplicación?, (2) ¿handshake de compatibilidad previo a entrar?,
(3) ¿política de aceptación por versión?, (4) ¿negociación de capacidades?,
(5) ¿compatibilidad tras migración de anfitrión?, (6) ¿tests automatizados de
compatibilidad? Este documento responde cada pregunta con el estado real del
código y enumera lo pendiente.

### EN
The community raised six questions: (1) separate protocol version from app
version?, (2) compatibility handshake before joining?, (3) version acceptance
policy?, (4) capability negotiation?, (5) compatibility after host migration?,
(6) automated compatibility tests? This document answers each question against
the real state of the code and enumerates the pending work.

---

## 3. Estado actual verificado / Verified current state

> Todo lo de esta sección **existe hoy** en el código (rama `DevQoderIA`).
> Nada de la §5 existe todavía. / Everything in this section **exists today**
> in the code (branch `DevQoderIA`). Nothing in §5 exists yet.

### ES — Qué hay
1. **Transporte:** WebSocket TCP 8911 (motor Godot) detrás del proxy del
   `WebNodoService` (3030-3040), publicado por túneles efímeros Cloudflare
   (isla 8545, DAO 8766). Sin ENet/UDP. Documentado en `README_TUNELES_P2P.md`.
2. **Única puerta de entrada:** el proxy solo reenvía handshakes que traen
   `?invitacion=` con el token de sesión (`TokenInvitacion`; un invitado adopta
   el token del anfitrión raíz para poder re-alojarse tras una migración).
   Conocer la URL del portal no basta para entrar al mundo.
   — `src/VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs:336-343`.
3. **Contrato de sesión en fichero** (`p2p_session.json`, `user://` de Godot):
   `peerUrl, invitacion, remoteIp, remotePort, esCliente, rolEfectivo,
   hostResuelto, myTunnelUrl, puertoLocal=7890, puertoGodot=8911,
   esPrimerUsuario, timestamp`. **No incluye ninguna versión.**
   — `src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs:462-504`,
   leído por `src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd:21-154` y
   `ChunkManager.gd:338`.
4. **Versionado que ya existe en protocolos periféricos:**
   - Saludo interno de LucIA: `"protocolo": 1` en el `hola`
     (`Services/ServidorLucIAOficial.cs:40-41`, verificado en
     `Services/StartupSelfTest.cs:191-193`).
   - IPC seguro C#↔Godot: handshake de 3 pasos (reto nonce+marca de tiempo,
     64 KB máx., 5 s) (`Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs:98-115`).
   - Portal: `GET /api/info` expone `version` (release) y `version_instalada`
     (ensamblado del anfitrión) (`Services/WebNodoService.cs:1027-1046`).
5. **Fuente única de versión de aplicación** (U5.1): `src/VERSION.json` →
   `VSC#/Directory.Build.targets` → `WoldInfoVersion` → ensamblado; el
   `release.json` del pipeline (`{tag_name, name, version, assets[]}`) alimenta
   el portal y el OTA (`STM_actualizar/UpdateChecker.cs`).
6. **Motor:** el handshake real del mundo lo hace el propio Godot
   (`WebSocketMultiplayerPeer`, `ChunkManager.gd:353-418`); su formato está
   acotado por la versión del motor embebido, no por la aplicación.

### EN — What exists
1. **Transport:** WebSocket TCP 8911 (Godot engine) behind the `WebNodoService`
   proxy (3030-3040), published through ephemeral Cloudflare tunnels (island
   8545, DAO 8766). No ENet/UDP. Documented in `README_TUNELES_P2P.md`.
2. **Single entry gate:** the proxy only forwards handshakes carrying
   `?invitacion=` with the session token (`TokenInvitacion`; a guest adopts the
   root host's token to be able to re-house after a migration). Knowing the
   portal URL is not enough to enter the world —
   `src/VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs:336-343`.
3. **Session contract on file** (`p2p_session.json`, Godot `user://`):
   `peerUrl, invitacion, remoteIp, remotePort, esCliente, rolEfectivo,
   hostResuelto, myTunnelUrl, puertoLocal=7890, puertoGodot=8911,
   esPrimerUsuario, timestamp`. **It contains no version fields.** —
   `src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs:462-504`, read by
   `src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd:21-154` and `ChunkManager.gd:338`.
4. **Versioning that already exists in peripheral protocols:**
   - LucIA internal hello: `"protocolo": 1` in the `hola` message
     (`Services/ServidorLucIAOficial.cs:40-41`, verified in
     `Services/StartupSelfTest.cs:191-193`).
   - Secure C#↔Godot IPC: 3-step handshake (nonce+timestamp challenge, 64 KB
     max, 5 s) (`Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs:98-115`).
   - Portal: `GET /api/info` exposes `version` (release) and
     `version_instalada` (host's assembly) (`Services/WebNodoService.cs:1027-1046`).
5. **Single source of application version** (U5.1): `src/VERSION.json` →
   `VSC#/Directory.Build.targets` → `WoldInfoVersion` → assembly; the pipeline's
   `release.json` (`{tag_name, name, version, assets[]}`) feeds the portal and
   OTA (`STM_actualizar/UpdateChecker.cs`).
6. **Engine:** the world's real handshake is done by Godot itself
   (`WebSocketMultiplayerPeer`, `ChunkManager.gd:353-418`); its wire format is
   bounded by the embedded engine version, not the application version.

### ES — Qué NO hay (vacíos que motiva el debate)
- La sesión del mundo no intercambia ninguna versión: un cliente con versión
  distinta entra si conoce la invitación; los errores aparecen después, como
  RPC desconocidos o mundo a medio renderizar.
- Mensajes de aplicación (RPC de `ChunkManager`, chat vía relay, construcción)
  son JSON/binario sin versión ni política de campos desconocidos documentada.
- No hay elección ni revalidación de anfitrión: la "migración" actual es
  re-alojamiento por reinvitación (todos convergen al anfitrión raíz).

### EN — What does NOT exist (gaps the debate exposes)
- The world session exchanges no version: a client with a different version
  enters as long as it knows the invitation; errors appear later as unknown
  RPCs or a half-rendered world.
- Application messages (`ChunkManager` RPCs, relayed chat, building) are
  JSON/binary with no version and no documented unknown-field policy.
- There is no host election or revalidation: today's "migration" is
  re-housing by re-invitation (everyone converges on the root host).

---

## 4. Respuestas a las preguntas / Answers to the questions

### 4.1 ¿Versionado separado de protocolo? / Separate protocol version?
**ES — Sí.** La versión de aplicación (U5.1, `VERSION.json`) cambia por release
con frecuencia cosmética; la del protocolo de sesión solo debe cambiar cuando
cambia el contrato del mundo (nuevo RPC, semántica de chunk, rol). Recomendación:
`proto` entero monotónico (`proto = 1` inicial) junto a `app_version`
informativa. Se anuncia en dos sitios: `p2p_session.json` (semilla offline) y
el marco `hello` (§4.2). Precedente interno: LucIA ya lo hace con
`"protocolo": 1`.
**EN — Yes.** The application version (U5.1, `VERSION.json`) changes every
release, often cosmetically; the session-protocol version must change only
when the world contract changes (new RPC, chunk semantics, roles). Recommendation:
monotonic integer `proto` (initial `proto = 1`) plus an informative
`app_version`. Announced in two places: `p2p_session.json` (offline seed) and
the `hello` frame (§4.2). Internal precedent: LucIA already does it with
`"protocolo": 1`.

### 4.2 ¿Handshake de compatibilidad? / Compatibility handshake?
**ES — Sí, mínimo.** Tras el `?invitacion=` (que ya autentica), el primer
mensaje de aplicación del WebSocket debería ser un `hello` JSON:
`{ "hello": 1, "proto": 1, "app_version": "2.9.5", "caps": [...], "rol":
"cliente_remoto|servidor_local" }`. El anfitrión responde `hello_ok` o
`hello_reject {motivo}`. Mantener la ruta canónica intacta (invariante de
rutas): se añade un mensaje dentro del canal existente, no una ruta nueva.
**EN — Yes, minimal.** After `?invitacion=` (which already authenticates), the
first application message on the WebSocket should be a JSON `hello`:
`{ "hello": 1, "proto": 1, "app_version": "2.9.5", "caps": [...], "rol":
"cliente_remoto|servidor_local" }`. The host replies `hello_ok` or
`hello_reject {reason}`. Keep canonical routes intact (route invariant): add a
message inside the existing channel, not a new route.

### 4.3 ¿Política de aceptación? / Acceptance policy?
**ES — Fail-closed, igual que el resto del proyecto** (convención de la rama:
puertas fail-closed, commit `73b7dc60`). Regla propuesta: aceptar si
`cliente.proto == anfitrión.proto`; rechazar si `cliente.proto >`
(anfitrión no entiende) o `<` (cliente no entiende). Rechazo explícito con
motivo para que el cliente muestre "actualiza / descarga desde el portal".
**EN — Fail-closed, like the rest of the project** (branch convention:
fail-closed gates, commit `73b7dc60`). Proposed rule: accept if
`client.proto == host.proto`; reject if `client.proto >` (host cannot
understand) or `<` (client cannot understand). Explicit rejection with a
reason so the client can show "update / download from the portal".

### 4.4 ¿Negociación de capacidades? / Capability negotiation?
**ES — Sí, aditiva y diferida.** `caps` como lista de strings nombradas
(p. ej. `"dao_lobby"`, `"chat_voz"`, `"construccion_v2"`). Regla: una
capacidad solo puede añadirse; el anfitrión activa las intersecciones y
degrada con aviso. No bloquear la sesión por capacidades salvo que afecten a
la corrección del mundo.
**EN — Yes, additive and deferred.** `caps` as a list of named strings
(e.g. `"dao_lobby"`, `"chat_voz"`, `"construccion_v2"`). Rule: a capability may
only be added; the host enables the intersection and degrades with a warning.
Never block the session over capabilities unless world correctness depends on
them.

### 4.5 ¿Migración / re-alojamiento? / Migration / re-housing?
**ES — Revalidar al converger.** Hoy todos los invitados convergen al
anfitrión raíz (`?host=`) y adoptan su token (`WebNodoService.cs:336-343`);
no hay elección de anfitrión. Cuando un participante pasa a ser anfitrión,
debe exigir `hello` fresco a cada reconexión antes de compartir estado. No
proponer elección completa de anfitrión hasta que exista un requisito real.
**EN — Revalidate on convergence.** Today all guests converge on the root host
(`?host=`) and adopt its token (`WebNodoService.cs:336-343`); there is no host
election. When a participant becomes host, it must demand a fresh `hello` from
every reconnecting peer before sharing state. Do not propose full host election
until a real requirement exists.

### 4.6 ¿Tests de compatibilidad? / Compatibility tests?
**ES — Sí, matriz pequeña antes que framework.** Extender la suite existente
(xUnit en `src/VSC#/Visor3Ddesarrollo/Tests/` — `ConexionParseoTests`,
`IpcCanalSeguroTests`, `WebNodoParityTests` — y los tests de Godot de la
verificación local) con los cinco casos del debate (§6).
**EN — Yes, a small matrix before any framework.** Extend the existing suite
(xUnit in `src/VSC#/Visor3Ddesarrollo/Tests/` — `ConexionParseoTests`,
`IpcCanalSeguroTests`, `WebNodoParityTests` — plus the Godot tests of the local
verification) with the debate's five cases (§6).

---

## 5. PENDIENTES DE DESARROLLAR / PENDING DEVELOPMENT

> Estado de todos los ítems: **propuesto, no implementado**. Orden sugerido y
> alcance; cada uno requiere decisión del dueño (señalado con ⚑) antes de
> tocar código. / Status of every item: **proposed, not implemented**. Suggested
> order and scope; each requires the owner's decision (⚑) before code changes.

| # | Pendiente / Pending item | Alcance / Scope | Dependencia / Depends on | Prioridad / Priority |
|---|---|---|---|---|
| P-01 | Campo `proto` en `p2p_session.json` y en `Red.gd` (resolutor) / `proto` field in `p2p_session.json` and `Red.gd` (resolver) | `MainWindow.Red.cs` (GuardarP2PSessionConfig), `Red.gd` | — | Alta / High |
| P-02 | Marco `hello` de sesión tras conectar el WS 8911 / session `hello` frame after the 8911 WS connects | `ChunkManager.gd` (primera trama), `WebNodoService` (proxy transparente, no toca) | P-01 | Alta / High |
| P-03 | Política fail-closed del anfitrión + `hello_reject {motivo}` y mensaje de actualización en el cliente / host fail-closed policy + `hello_reject {reason}` and client update message | `ChunkManager.gd`, UI de recepción del visor | P-02 | Alta / High |
| P-04 | Capacidades aditivas (`caps`) con degradación avisada / additive capabilities (`caps`) with warned degradation | `hello` de P-02, `ChunkManager.gd` | P-02 | Media / Medium |
| P-05 | Revalidación de `hello` tras re-alojamiento (convergencia al anfitrión raíz) / `hello` revalidation after re-housing (root-host convergence) | flujo de invitación (`UrlTunelConInvitacion`), `ChunkManager.gd` | P-02, P-03 | Media / Medium |
| P-06 | Matriz de tests de compatibilidad (5 casos del debate) / compatibility test matrix (debate's 5 cases) | `Tests/` xUnit + tests Godot de `.dev/verificar.ps1` | P-01…P-03 | Media / Medium |
| P-07 | Documentar el contrato de protocolo (nueva sección de `README_TUNELES_P2P.md`) y decisión formal del dueño / document the protocol contract (new `README_TUNELES_P2P.md` section) + owner's formal decision | docs `STM_DOC` | P-01 (para escribir el contrato real) | Alta / High |
| P-08 | Framework de generaciones de protocolo (migraciones, caps obligatorias, versiones mayores) / protocol-generation framework (migrations, mandatory caps, major versions) | — | ⚑ solo cuando existan ≥ 2 generaciones reales / only when ≥ 2 real generations exist | Diferida / Deferred |

### ES — Detalle de lo pendiente
- **P-01 (semilla):** añadir `"proto": 1` a `GuardarP2PSessionConfig`
  (`MainWindow.Red.cs:476-490`) y exponerlo en el diccionario de `Red.gd`
  (`resolver_url_ws` / `parsear_destino`). Barato, sin riesgo, habilita todo lo
  demás. Los ficheros viejos sin el campo se leen como `proto = 1` (compat).
- **P-02 (contrato mínimo):** primera trama de aplicación tras conectar:
  `{"hello":1,"proto":1,"app_version":"…","caps":[],"rol":"…"}`. El proxy del
  WebNodo es transparente (no parsea tramas de motor), así que no cambia. El
  `hello` debe ir antes de cualquier RPC de mundo; si no llega `hello_ok` en
  X segundos, el cliente aborta con mensaje claro (fail-closed).
- **P-03 (corrección antes que cortesía):** el anfitrión rechaza `proto`
  distinta con `hello_reject` y el cliente muestra la descarga del portal
  (`/descargar` ya existe). Sin modo "mejor esfuerzo" silencioso: un mundo a
  medio sincronizar es peor que un rechazo explícito.
- **P-04 (opcional y diferible):** capacidades solo aditivas; nunca bloquear
  sesión por caps salvo corrección. Inicialmente puede omitirse por completo
  hasta que exista la primera capacidad real.
- **P-05 (alcance acotado):** hoy "migración" = re-alojamiento por
  reinvitación; el pendiente es solo revalidar `hello` (no inventar elección de
  anfitrión).
- **P-06 (casos):** (a) misma `proto` ambos lados; (b) `app_version` distinta
  con misma `proto` → acepta; (c) `proto` no soportada → rechazo con motivo;
  (d) campos desconocidos/ausentes en `hello` → política definida (ignorar
  desconocidos, exigir obligatorios); (e) reconexión tras re-alojamiento →
  `hello` fresco.
- **P-07 (contrato escrito):** sin documento, cada PR improvisa; el contrato
  fija qué rompe `proto` y qué no.
- **P-08 (rechazo inicial):** de acuerdo con quien abrió el debate: no
  construir un marco de compatibilidad complejo sin requisito real.

### EN — Pending detail
- **P-01 (seed):** add `"proto": 1` to `GuardarP2PSessionConfig`
  (`MainWindow.Red.cs:476-490`) and expose it in `Red.gd`'s dictionary
  (`resolver_url_ws` / `parsear_destino`). Cheap, no risk, unblocks the rest.
  Old files without the field read as `proto = 1` (compat).
- **P-02 (minimal contract):** first application frame after connect:
  `{"hello":1,"proto":1,"app_version":"…","caps":[],"rol":"…"}`. The WebNodo
  proxy is transparent (it does not parse engine frames), so it does not
  change. The `hello` must precede any world RPC; if `hello_ok` does not
  arrive within X seconds, the client aborts with a clear message
  (fail-closed).
- **P-03 (correctness before courtesy):** the host rejects a different `proto`
  with `hello_reject` and the client surfaces the portal download
  (`/descargar` already exists). No silent best-effort mode: a half-synced
  world is worse than an explicit rejection.
- **P-04 (optional, deferrable):** capabilities additive only; never block a
  session over caps unless correctness requires it. Initially it can be
  omitted entirely until the first real capability exists.
- **P-05 (bounded scope):** today "migration" = re-housing by re-invitation;
  the pending work is only to revalidate `hello` (do not invent host election).
- **P-06 (cases):** (a) same `proto` both sides; (b) different `app_version`
  with same `proto` → accept; (c) unsupported `proto` → reject with reason;
  (d) unknown/missing `hello` fields → defined policy (ignore unknown, require
  mandatory); (e) reconnect after re-housing → fresh `hello`.
- **P-07 (written contract):** without a document every PR improvises; the
  contract fixes what changes `proto` and what does not.
- **P-08 (initially rejected):** agreeing with the debate's author: do not
  build a complex compatibility framework without a real requirement.

### ES — Decisiones que pide el dueño (⚑)
1. ¿Aprobar la política fail-closed de P-03 (rechazo duro por `proto`
   distinta) frente a un aviso no bloqueante?
2. ¿Número inicial de `proto` y ubicación del contrato (P-07)?
3. ¿Capacidades `caps` desde el primer `hello` (P-04) o diferirlas hasta la
   primera capacidad real?

### EN — Decisions requested from the owner (⚑)
1. Approve P-03's fail-closed policy (hard rejection on `proto` mismatch) over
   a non-blocking warning?
2. Initial `proto` number and contract location (P-07)?
3. Ship `caps` in the first `hello` (P-04) or defer until the first real
   capability exists?

---

## 6. Estrategia de pruebas propuesta / Proposed test strategy

### ES
Matriz mínima sobre la infraestructura existente (xUnit + tests Godot de la
verificación local `.dev/verificar.ps1 -Completo`):

| Caso | Resultado esperado |
|---|---|
| Misma `proto` en ambos lados | `hello_ok`, sesión normal |
| `app_version` distinta, misma `proto` | `hello_ok`, sesión normal |
| `proto` > anfitrión | `hello_reject(motivo)` + cliente ofrece descarga |
| `proto` < anfitrión | `hello_reject(motivo)` + aviso de actualizar |
| Campos desconocidos en `hello` | ignorados; obligatorios ausentes → rechazo |
| Reconexión tras re-alojamiento | `hello` fresco exigido antes de compartir estado |

Se añaden a la suite cuando P-01…P-03 existan; hasta entonces, los tests
actuales (`ConexionParseoTests`, `IpcCanalSeguroTests`, `WebNodoParityTests`)
siguen cubriendo parseo de conexión, IPC y paridad del WebNodo.

### EN
Minimal matrix on the existing infrastructure (xUnit + the Godot tests of the
local verification `.dev/verificar.ps1 -Completo`):

| Case | Expected result |
|---|---|
| Same `proto` both sides | `hello_ok`, normal session |
| Different `app_version`, same `proto` | `hello_ok`, normal session |
| `proto` > host | `hello_reject(reason)` + client offers download |
| `proto` < host | `hello_reject(reason)` + update notice |
| Unknown fields in `hello` | ignored; missing mandatory → reject |
| Reconnect after re-housing | fresh `hello` required before sharing state |

Added to the suite once P-01…P-03 exist; until then the current tests
(`ConexionParseoTests`, `IpcCanalSeguroTests`, `WebNodoParityTests`) keep
covering connection parsing, IPC and WebNodo parity.

---

## 7. Cómo verificar el estado actual / How to verify the current state

```powershell
# La puerta de entrada y el contrato de sesión / entry gate and session contract
grep -n "invitacion" src/VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs
grep -n "GuardarP2PSessionConfig" src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs

# La sesión del motor no versiona / the engine session does not version
grep -n "version" src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd   # sin hits de contrato / no contract hits
grep -n "protocolo" src/VSC#/Visor3Ddesarrollo/Services/ServidorLucIAOficial.cs   # precedente LucIA

# Versión de aplicación única / single application version
cat src/VERSION.json
```

---

## 8. Petición / Request

### ES
Se invita a quien abrió el debate y al dueño a validar la §3 (estado real),
las respuestas de la §4 y el alcance de la §5. Los ítems P-01/P-02/P-03 son el
primer incremento útil; P-08 queda deliberadamente fuera hasta que existan dos
generaciones de protocolo reales.

### EN
The debate's author and the owner are invited to validate §3 (real state), the
answers in §4 and the scope in §5. Items P-01/P-02/P-03 are the first useful
increment; P-08 is deliberately out until two real protocol generations exist.
