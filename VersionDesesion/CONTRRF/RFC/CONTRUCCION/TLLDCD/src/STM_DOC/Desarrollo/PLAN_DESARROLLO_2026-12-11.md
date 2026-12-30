# Plan de desarrollo — 2026-12-11 (v3)

**Rama de trabajo:** `DevDeepSeekHarnessIA` · **HEAD de partida:** `9e72b1ca`
**Ramas en debate:** `DevAntigravityIDEIA` (`b43a9f03`) ↔ `DevDeepSeekHarnessIA`
**Prioridad inicial del día:** túneles efímeros y registro de sesiones P2P (M7).

> **English summary.** v3 makes **ephemeral tunnels and the P2P session registry
> the first priority of the day**: register each viewer's tunnel URL on LucIA's
> server, list live sessions, signal between viewers (SSE with polling
> fallback), join with the existing `?invitacion=` token, leave cleanly and come
> back to another live session. **The registry is an index, not a bottleneck:**
> every viewer publishes its own tunnel and the world is the union of islands, so
> there is no hard cap per URL and N users mean N tunnels. Quality work (root CI,
> security guard, coverage, pre-commit, PCK) moves to the afternoon. No merge is
> performed; the `DevAntigravityIDEIA` merge stays blocked until `b43a9f03` is
> cleaned.

---

## 1. Estado de partida

| Dato | Valor |
|---|---|
| Rama | `DevDeepSeekHarnessIA` = `origin/DevDeepSeekHarnessIA` |
| HEAD | `9e72b1ca` — plan v2 con M7 |
| Pruebas | 29 ficheros `test_*.py`, 291 `def test_` |
| CI | 2 workflows en `.dev/.github/workflows`; **0 en la raíz** |
| Cobertura | umbral global 28 % (`--cov-fail-under=28`) |
| Versión | `VERSION.json` = 2.9.6 · motor 4.7.2 · `pck_bytes` 509 257 972 |
| SDK | `global.json` = 8.0.100, `rollForward: latestMajor` |
| PCK | **ausente** del árbol: el ancla de `VERSION.json` no es verificable |
| Merge en debate | *Able to merge*, **bloqueado** por `b43a9f03` |
| Divergencia | 1 commit en Antigravity / 50 en Harness |
| Deuda registrada | #183, #211, #208 |

**Base de referencia de los túneles.** La release `v2.5.4` publica
`DMWoldVirtualp2pCNXv2.5.3__actualizacion_f7bfd9ba.exe` (536 MB). Es una prueba
de concepto **inestable pero válida**: el enlace de invitación se pasaba a mano y
los usuarios se veían en el metaverso, con islas y avatares. Esa es la base a
refactorizar, no a reinventar.

---

## 2. Objetivo del día

**Prioridad 1 — túneles efímeros y sesiones P2P.** Que dos visores se vean sin
copiar un enlace a mano: U1 conecta y publica su túnel; U2 lo ve en la lista y se
conecta; U2 publica el suyo; U3 ve ambos; al salir, cada uno retira su enlace; al
volver, se conecta a la sesión que siga viva.

**Prioridad 2 — calidad y deuda.** Root CI, guard ampliado, cobertura por
paquete, pre-commit, PCK y cierre documental, solo si la prioridad 1 está estable.

**No entra mañana:** fusionar `DevAntigravityIDEIA`, publicar release, reexportar
el PCK, relay UDP ni tocar `DevDAO`.

---

## 3. Prioridad 1 — Túneles efímeros y registro de sesiones P2P (M7)

### 3.1 Qué hay hoy

| Pieza | Ubicación | Qué hace hoy |
|---|---|---|
| `P2PTunnelManager` | `RedP2P/P2PTunnelManager.cs` | Túnel HTTP/SSH con reconexión y backoff; `slot` y `sondaServicio` |
| `TunnelProcessRegistry` | `RedP2P/TunnelProcessRegistry.cs` | PID persistido y barrido de huérfanos; olvido por PID esperado |
| `EphemeralTunnelRunner` | `p2pipfsCS/EphemeralTunnelRunner.cs` | Arranca el proceso y extrae la URL por Regex |
| `WebNodoService` | `Services/WebNodoService.cs` | Portal y proxy WebSocket `wss://túnel → ws://localhost:8911` |
| `RedP2PServicio` | `RedP2P/RedP2PServicio.cs` | Coordina nodo + túnel; eventos `UrlTunnelLista`, `TunelCaido` |
| `LucIAValidacionManager` | `RedP2P/LucIAValidacionManager.cs` | Publica la URL al JSON que Godot lee |
| Servidor de LucIA | `WoldVirtual3DP2P3D/Servidor/` | `/api/session/connect`, `/api/dao/members`, `/api/tunnel/status` |
| Invitación | `gdscrip/Red.gd` | Acepta `?invitacion=` en el handshake WebSocket |

**El hueco.** No existe un registro de **sesiones de visor**. El servidor tiene
miembros de la DAO y estado del túnel, pero nadie publica "esta es mi URL de
túnel, estoy vivo, esta es mi isla". Por eso hoy el enlace se copia a mano y
nada retira una URL muerta.

### 3.2 Flujo objetivo

```text
U1: conectar → túnel t1 → POST /api/sesiones ──────────────┐
                                                           ▼
                                        servidor LucIA: registro de sesiones
U2: CONECTAR → GET /api/sesiones (2–5 s) → ve t1 ─────────┘
    → pulsa conectar → entra con ?invitacion=
    → genera t2 → POST /api/sesiones
U3: ve t1 y t2 → elige → entra
U1: se va → DELETE /api/sesiones/s1 (o TTL 45 s) → t1 desaparece
U1 vuelve → ve t2 viva → se conecta a t2
```

1. **U1** conecta y se genera su túnel; la URL y el token quedan **registrados en
   el servidor de LucIA**.
2. **U2** pulsa *CONECTAR* y en 2–5 s ve la URL de U1 como *conectada*; pulsa
   conectar y entra, igual que en v2.5.4 pero sin copiar el enlace.
3. Al entrar U2 se genera **su** túnel y su URL, que también se registra.
4. **U3** verá ambas, y así sucesivamente.
5. Si **U1 se va**, su registro se retira y su enlace desaparece.
6. Si **U1 vuelve**, se conecta a la sesión que siga viva (la de U2), porque la
   suya se retiró al desconectarse.

**Observación de la PoC (probada el 2026-12-10).** Con **un solo usuario
conectado**, el resto ya se ve entre sí y ve sus islas: la base funciona y no hay
que reinventarla. Lo que falta es que esa malla no dependa de **una única URL**
ni de un anfitrión fijo: el registro debe ser un índice, no un embudo. Cuantos
más usuarios, más grande debe ser el metaverso, no más frágil.

### 3.3 Modelo de sesión

| Campo | Tipo | Nota |
|---|---|---|
| `id` | string | Asignado por el servidor (`s-01`) |
| `peer_id` | string | Estable por instalación, persistido en `peer_id.txt` |
| `alias` | string | Nombre visible; opcional |
| `isla` | int | Índice de isla que sirve el visor |
| `url` | string | URL pública del túnel (`https://…trycloudflare.com`) |
| `invitacion` | string | Token que exige el proxy del anfitrión |
| `epoch` | int | Incrementa en cada re-registro del mismo `peer_id` |
| `creado` / `ultimo_latido` | ISO-8601 | Para TTL y orden |
| `expira_en` | int | Segundos restantes (45 por defecto) |
| `max_peers` | int | Capacidad declarada del visor; `0` = sin tope |
| `conexiones` | int | Pares conectados en este momento |
| `region` | string | Etiqueta libre (LAN, EU, …) para ordenar y filtrar |

Una sesión por `peer_id`: el alta es *upsert*. Si el mismo `peer_id` cambia de
URL, sube `epoch` y se descarta la anterior.

### 3.4 Servidor de LucIA — `SesionModule`

Módulo nuevo en `Servidor/Modulos/Sesiones/SesionModule.cs`, con registro en
memoria, poda cada 5 s y persistencia `sesiones.json` para sobrevivir a un
reinicio. Se registra junto a `TunnelModule` en `Program.cs` y en el puente
`FileBridgeModule.cs`.

```csharp
// Contrato mínimo del módulo
POST   /api/sesiones                 → 201 { id, epoch, expira_en }
GET    /api/sesiones                 → 200 [ { id, alias, isla, url, estado } ]
POST   /api/sesiones/{id}/latido     → 204
DELETE /api/sesiones/{id}            → 204
GET    /api/sesiones/stream          → text/event-stream (SSE)
POST   /api/sesiones/desafio         → 200 { nonce }   // anti-suplantación
```

`GET /api/sesiones` admite `?isla=`, `?region=` y `?page=`; devuelve `max_peers`
y `conexiones` para que el visor elija sin saturar. La lista está paginada: el
registro **no impone un tope global de sesiones**.

```json
POST /api/sesiones
{ "peer_id": "wvp-7f3a", "alias": "Juan", "isla": 3,
  "url": "https://x.trycloudflare.com", "invitacion": "…", "nonce": "…" }

201 { "id": "s-01", "epoch": 12, "expira_en": 45 }

GET /api/sesiones
200 [ { "id": "s-01", "alias": "Juan", "isla": 3, "estado": "viva",
        "url": "https://x.trycloudflare.com" } ]
```

Reglas del servidor:

- `TTL = 45 s`, latido cada `15 s`, poda cada `5 s`.
- Rechaza `url` que no sea `https` o que no pase la *allowlist* de proveedores
  (`trycloudflare.com`, `serveo.net`, `lhr.life`).
- Rechaza `host` privado, bucle local y puertos fuera del túnel.
- *Upsert* por `peer_id`; `epoch` monotónico; `409` si el `epoch` es menor.
- `DELETE` idempotente; si el proceso muere sin `DELETE`, la poda lo retira en
  ≤ 45 s.
- Límite de altas por `peer_id` y por IP (por ejemplo 1 alta / 10 s).

### 3.5 Cliente del visor — `SesionP2PCliente`

Clase nueva en `RedP2P/SesionP2PCliente.cs`, con una máquina de estados pequeña:

```text
Inactivo → ObteniendoTunel → Registrando → Vivo
                ▲                              │
                └──── Reintento ◄── TunelCaido ┘
Vivo → Saliendo → Inactivo   (DELETE + Dispose)
```

- Al obtener la URL: `POST /api/sesiones` con `peer_id`, `url`, `invitacion`.
- Bucle de latido cada 15 s; si falla 3 veces, vuelve a `Reintento`.
- Al cerrar: `DELETE` y `Dispose` del `CancellationTokenSource`.
- Si el túnel cae: espera la URL nueva y re-registra con el mismo `peer_id` y
  `epoch + 1`.
- `peer_id` persistido en `%LOCALAPPDATA%\WoldVirtualP2P3D\peer_id.txt`.
- **Multi-enlace:** el visor mantiene conexiones a varias sesiones a la vez; si
  una se llena o cae, usa otra. La URL propia no limita el número de pares: el
  límite lo pone cada anfitrión y su túnel, y se reparte entre anfitriones.

### 3.6 UI y experiencia

- Panel **Sesiones disponibles** junto al botón *CONECTAR*: alias, isla, estado
  (viva / reconectando) y antigüedad.
- Sin sesiones: “Aún no hay nadie. Comparte tu enlace o espera.”
- Con sesiones: lista seleccionable; al elegir, el botón arma la URL con
  `?invitacion=` y muestra *Conectando…*.
- Al entrar: *Conectado* y la propia sesión aparece en la lista con su isla.
- Al salir: la fila desaparece en ≤ 45 s también para los demás.

### 3.7 Seguridad y abuso

- **Credencial:** el `invitacion` existente sigue siendo el token de sesión; no
  se inventa otro.
- **Anti-suplantación:** el visor pide un `nonce`, lo firma con su clave de
  sesión y lo envía en el alta; el servidor lo valida y lo quema (anti-replay).
- **Allowlist** de dominios de túnel y rechazo de URLs privadas.
- **Límite** de altas y latidos por `peer_id`/IP.
- **No** se publica IP local, ni ruta del sistema, ni el token en la lista.

### 3.8 Fallos y recuperación

| Fallo | Qué debe pasar |
|---|---|
| Cae el túnel | El visor re-registra con URL nueva y `epoch + 1`; la lista se actualiza |
| Cambia el proveedor (Cloudflare → SSH) | Igual: la URL cambia, el `peer_id` no |
| El visor cierra sin `DELETE` | La poda lo retira en ≤ 45 s |
| LucIA reinicia | `sesiones.json` se recarga; las sesiones caducadas se podan al arrancar |
| Dos visores con el mismo `peer_id` | *Upsert*; gana el `epoch` mayor |
| URL muerta pero latido vivo | La sonda del visor falla y fuerza re-registro |
| NAT o redes distintas | Se prueba en LAN y en redes distintas; se documenta el proveedor |
| Reloj desfasado | TTL por `ultimo_latido` del servidor, no por hora del cliente |

### 3.9 Sin límite por URL — topología y escalado

**Principio.** El registro es un **índice**; el mundo es la **unión de islas** que
cada visor publica. Con N usuarios hay N túneles y N URLs: si uno cae, los demás
siguen viéndose. **Ningún flujo puede depender de una sola URL.**

- **Reparto por isla.** Cada isla puede tener varios anfitriones; el visor elige
  por `conexiones/max_peers` y `region`, no por orden de llegada.
- **Sin tope global.** El registro no limita sesiones; la lista se pagina y se
  filtra. El coste de poda es O(N) por ciclo.
- **Límite real por URL.** Un túnel tiene ancho de banda y conexiones finitas
  (Cloudflare Quick Tunnel, SSH). No se promete infinito: se **distribuye** y se
  **mide**, con varios anfitriones por isla y multi-enlace en el visor.
- **Degradación.** Si un anfitrión se satura, deja de aceptar y el visor usa
  otro; la sesión saturada se marca `llena` pero sigue en la lista.
- **Métricas del día.** Sesiones vivas, latencia de `GET`, altas por segundo,
  conexiones por anfitrión y errores por proveedor.

**Criterio de escalado.** Pasar de 2 a 5 y a 10 sesiones simuladas sin que el
registro deje de responder (< 200 ms) y sin que retirar la primera rompa a las
demás.

### 3.10 Pruebas y evidencia

- **Unitarias** (`Tests/SesionRegistroTests.cs`): alta, *upsert* por `peer_id`,
  `epoch` menor → `409`, poda por TTL, *allowlist*, `DELETE` idempotente.
- **Integración en un equipo:** dos visores en bucle local con túneles simulados
  y el servidor real; la lista debe mostrar ambos.
- **Dos equipos en LAN:** U1 publica, U2 ve y entra; U2 publica, U1 ve.
- **Tres visores:** cadena completa, con islas distintas.
- **Salida/regreso:** U1 sale, su fila desaparece en ≤ 45 s; U1 vuelve y se
  conecta a la sesión de U2.
- **Caos:** matar el túnel de U1; debe re-registrar y seguir visible con URL
  nueva; matar LucIA; debe recargar sin sesiones fantasma.
- **Carga:** 5 y 10 sesiones simuladas; medir latencia de `GET`, altas por
  segundo y que retirar la primera no afecte a las demás.
- **Evidencia:** log del servidor con altas/bajas, JSON de `GET /api/sesiones`,
  captura de la lista en dos visores y hora de cada paso.

### 3.11 Fuera de alcance mañana

Relay UDP, autenticación de cuenta, salas privadas con contraseña, cuotas por
isla y balanceo entre proveedores.

---

## 4. Prioridad 2 — Calidad y deuda (si la prioridad 1 está estable)

### M1 — CI descubrible, bloqueante y con gate de versión

Los workflows viven en `.dev/.github/workflows`; GitHub solo descubre
`.github/workflows` en la raíz. Publicar en la raíz un `ci.yml` que llame a los
de `.dev` como reutilizables, añadir `version_unica` y marcar los checks.

```yaml
name: CI — WoldVirtualP2P3D
on:
  push: { branches: ["**"] }
  pull_request: { branches: ["**"] }
jobs:
  python:
    uses: ./.dev/.github/workflows/ci.yml
  version:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m STM_HRTS.utils.add_utils.version_unica --comprobar
        working-directory: VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
```

### M2 — Guard de seguridad ampliado

`test_session_loader_retirado.py` impide `session.py`, pero no detecta un
`opencode/init` re-ofuscado ni el `import` de `b43a9f03`. Añadir lista de hashes
permitidos y prohibición del import.

```python
HASHES_INIT_PERMITIDOS = {"c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528"}
digest = hashlib.sha256(INIT.read_bytes()).hexdigest()
assert digest in HASHES_INIT_PERMITIDOS, "opencode/init no es el artefacto revisado"
```

### M3 — Cobertura por paquete

Añadir `--cov-report=json` y umbral mínimo por paquete sobre el baseline del día.

### M4 — Pre-commit

`ruff E9+F821`, colisión de mayúsculas, `session.py` prohibido y binarios > 5 MB.

### M5 — Bootstrap de `.dev` idempotente

`gestor_entorno.py` crea `.venv`, instala requirements y verifica `pytest-cov`;
segunda ejecución no cambia nada.

### M6 — Pipeline de PCK verificable

Export que calcule `pck_sha256`/`pck_bytes` y falle si no coinciden con
`VERSION.json`.

---

## 5. Reducción de deuda de las dos ramas

| ID | Deuda | Acción mañana | Cierre |
|---|---|---|---|
| A1 | `b43a9f03` reintroduce dropper e `init` re-ofuscado | Guard M2 + revert documentado; no fusionar | Guard rojo con Antigravity |
| A2 | CI sin evidencia 3D | Job `godot` opcional con `GODOT_BIN` | Verde o skip fechado |
| A3 | Sin PCK verificable | M6 | Script valida hash |
| A4 | M3–M6 3D abiertos | Enlazar en #211 | Checklist |
| A5 | Rama 3D estancada | Documentar 1/50 | Decisión de integración |
| B1 | CI inactiva | M1 | Run con jobs reales |
| B2 | #183 abierto | Branch protection, M3, M4, M5 | Checks requeridos |
| B3 | 50 commits sin integrar | No fusionar | PR documentado |
| B4 | Cobertura global | M3 | Umbral por paquete |
| B5 | PCK ausente | M6 | Artefacto verificado |
| C1 | Sin branch protection | Checks obligatorios | Push directo bloqueado |
| C2 | 284 borrados sin revisar | Inventario `LcshLucIA/` y snapshot | Lista únicos/duplicados |
| C3 | Layout `.dev` vs `.github` | ADR corto | Documento |
| C4 | Guard incompleto | M2 | Test verde |
| **P1** | **Enlace de invitación manual (v2.5.4)** | **M7: registro en servidor LucIA** | **Dos visores sin copiar enlace** |
| **P2** | **Sin señal entre visores** | **M7: SSE + polling** | **U2 ve la URL en 2–5 s** |
| **P3** | **URL fantasma al desconectar** | **M7: baja + TTL 45 s** | **Lista sin sesiones muertas** |

---

## 6. Bloques del día

**La mañana es de los túneles.** La calidad entra solo después.

| Bloque | Hora | Trabajo | Evidencia |
|---|---|---|---|
| B0 | 09:00–09:30 | Medir base: `pytest --collect-only`, estado de túneles y `GET /api/sesiones` (vacío) | Log y JSON |
| **B1** | **09:30–11:30** | **M7a: `SesionModule` (modelo, endpoints, TTL, poda, persistencia) + tests unitarios** | Tests verdes y `GET` con una sesión |
| **B2** | **11:30–13:30** | **M7b: `SesionP2PCliente`, latido, baja, reconexión y panel de sesiones** | Visor registrado en `GET` |
| **B3** | **14:30–16:00** | **M7c: dos visores en LAN, tres visores, salida/regreso, caos de túnel y carga de 5/10 sesiones** | Log de las tres sesiones, captura y tabla de latencias |
| B4 | 16:00–17:00 | M1: CI raíz + `version_unica` | Run con jobs reales |
| B5 | 17:00–18:00 | M2 + M3 + M4/M5 si cabe | Guard y cobertura |
| B6 | 18:00–18:30 | C2, C3 y cierre documental; actualizar #183/#211 | Issues y ADR |

Corte estricto: si B1–B3 se alargan, la calidad se recorta, nunca al revés.

---

## 7. Criterios de aceptación

**Túneles (prioridad 1):**

- [ ] `POST /api/sesiones` publica una sesión y `GET` la devuelve viva.
- [ ] Dos visores en dos equipos se ven **sin copiar el enlace a mano**.
- [ ] Tres visores se encadenan; cada uno ve las sesiones anteriores.
- [ ] Al salir un visor, su fila desaparece en **≤ 45 s**.
- [ ] Al volver, se conecta a una sesión **viva**.
- [ ] Una URL caída no aparece; la reconexión conserva el `peer_id` y sube `epoch`.
- [ ] Sustitución rechazada: `epoch` menor → `409`; URL fuera de *allowlist* → `400`.
- [ ] LucIA reiniciada recarga el registro sin sesiones fantasma.
- [ ] De 2 a 5 y 10 sesiones: el registro responde en < 200 ms y la lista se pagina.
- [ ] Retirar la primera sesión no desconecta a las demás: **ningún flujo depende de una sola URL**.

**Calidad (prioridad 2):**

- [ ] `.github/workflows` en raíz y un run con jobs reales.
- [ ] `version_unica` bloqueante y en verde.
- [ ] Guard M2 rojo con Antigravity y verde con HEAD.
- [ ] Cobertura por paquete con umbral.
- [ ] Pre-commit probado (positivo y negativo).
- [ ] ADR de `.dev` y issues actualizados.
- [ ] Sin merge, sin release, sin reexportar PCK.

---

## 8. Riesgos y dependencias

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Proveedor de túnel inestable | Sesiones muertas | `peer_id` estable + `epoch` + TTL 45 s |
| Un anfitrión concentra conexiones | Saturación del túnel | `max_peers`/`conexiones`, reparto por isla y multi-enlace |
| Proveedor con límite de conexiones o banda | Techo real por URL | Medirlo y documentarlo; varios anfitriones por isla |
| cloudflared/SSH caen o cambian de URL | El enlace deja de servir | Re-registro al detectar caída; sonda de servicio |
| NAT o redes distintas | No se ven dos equipos | Probar LAN y redes distintas; documentar proveedor |
| Suplantación de URL | Sesión falsa | `nonce` firmado + *allowlist* + límites |
| Latidos abusivos | Ruido y coste | Límite por `peer_id`/IP |
| Reloj desfasado | TTL erróneo | TTL por `ultimo_latido` del servidor |
| LucIA no arranca | Sin registro | Comprobar `/api/health` antes de registrar |
| GitHub no crea jobs | Bloquea M1 | Diagnosticar; documentar si es externo |
| 284 borrados con un asset único | Pérdida 3D | Inventario antes de aprobar merge |

---

## 9. Comandos de referencia

```bash
# Estado de ramas
git -C E:/WoldVirtualP2P3D rev-list --left-right --count \
  origin/DevAntigravityIDEIA...origin/DevDeepSeekHarnessIA

# Servidor LucIA
curl -s http://127.0.0.1:8765/api/health
curl -s http://127.0.0.1:8765/api/sesiones
curl -s -X POST http://127.0.0.1:8765/api/sesiones \
  -H 'content-type: application/json' \
  -d '{"peer_id":"wvp-test","alias":"test","isla":0,"url":"https://x.trycloudflare.com","invitacion":"x"}'

# Suite y guard
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q -p no:cacheprovider --cov --cov-fail-under=28
python -m pytest tests/STM_test3/test_session_loader_retirado.py -q
```

---

**Autor:** agente DeepSeek Harness · **Fecha:** 2026-12-10 · **Ejecución:** 2026-12-11
**Estado:** propuesta; no fusiona nada. La prioridad 1 es el registro de sesiones
P2P sobre la base de v2.5.4.

---

## R. Revisión de comunidad (`md-abu-kayser`) — bloqueos de merge

Revisión recibida el 2026-12-11 sobre la integración de 392 ficheros. Se incorpora
como bloque de trabajo **R1–R5**: no se fusiona hasta cerrarlos y verificarlos
sobre el árbol resultante, no solo sobre esta rama.

| ID | Bloqueo | Tarea | Criterio de aceptación |
|---|---|---|---|
| R1 | El árbol de destino reintroduce `STM_DEF/utils/session.py` e `opencode/init` alterado | Ejecutar `test_session_loader_retirado` y el hash permitido **sobre el merge real**; retirar el loader y restaurar `init` desde artefacto revisado | 0 hallazgos en el árbol de merge; hash de `init` en allowlist; CI lo bloquea |
| R2 | El registro P2P es local (`127.0.0.1:8765`) | Endpoint configurable (`WVP_REGISTRO_URL` / ajuste) y despliegue de un registro compartido | Dos instalaciones independientes se ven en la lista |
| R3 | Altas sin nonce obligatorio; latido/baja/unión sin autorización; IDs secuenciales | Nonce obligatorio en alta, IDs opacos, secreto de sesión para latido/baja, unión no enumerable | Sin nonce → 400; sin secreto → 403; ID adivinado no revela URL/invitación |
| R4 | `Dispose()` no da de baja; `epoch` solo en memoria | Persistir `epoch` con el `peer_id` y baja best-effort al cerrar | Reinicio sin conflicto de época; sesión retirada al cerrar |
| R5 | Sin checks de CI en el PR; falta verificación reproducible | Suites Python/C#/Godot, hash del PCK e inventario de bajas | Resultados adjuntos; PCK anclado; inventario revisado |

**Estado:** R2 y R4 en curso; R3 se implementa a continuación (servidor y
cliente); R1 se verifica al preparar el merge; R5 depende del token con scope
`workflow` para activar la CI raíz.

**Prohibido en esta fase:** fusionar, publicar release o borrar assets de
`MTBGT`/LucIA/avatares para "reducir" el PCK.
