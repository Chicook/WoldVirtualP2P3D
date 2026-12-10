# Plan de desarrollo — 2026-12-11 (v2)

**Rama de trabajo:** `DevDeepSeekHarnessIA` · **HEAD de partida:** `7e5e3273`
**Ramas en debate:** `DevAntigravityIDEIA` (`b43a9f03`) ↔ `DevDeepSeekHarnessIA` (`7e5e3273`)
**Sustituye a:** `PLAN_DESARROLLO_2026-12-11.md` (v1, `7e5e3273`)

> **English summary.** This v2 turns the debt of the two branches under debate
> into one day of verifiable work on `DevDeepSeekHarnessIA`: root CI with a
> `version_unica` gate, a widened security guard for `opencode/init` and
> `session.py`, per-package coverage, pre-commit, an inventory of the 284
> deletions, a PCK pipeline, and **M7: the P2P session registry and viewer
> signaling** that automates the v2.5.4 invitation flow (register the tunnel,
> see live sessions, join, leave and come back to another session). No merge is
> performed; the blocked merge with `DevAntigravityIDEIA` stays blocked until
> `b43a9f03` is cleaned.

---

## 1. Estado de partida

| Dato | Valor |
|---|---|
| Rama | `DevDeepSeekHarnessIA` = `origin/DevDeepSeekHarnessIA` |
| HEAD | `7e5e3273` — *docs(plan): plan de desarrollo 2026-12-11…* |
| Pruebas | 29 ficheros `test_*.py`, 291 `def test_` |
| CI | 2 workflows en `.dev/.github/workflows`; **0 en la raíz** |
| Cobertura | umbral global 28 % (`--cov-fail-under=28`) |
| Versión | `VERSION.json` = 2.9.6 · motor 4.7.2 · `pck_bytes` 509 257 972 |
| SDK | `global.json` = 8.0.100, `rollForward: latestMajor` |
| PCK | **ausente** del árbol: el ancla de `VERSION.json` no es verificable |
| Merge en debate | *Able to merge*, **bloqueado** por `b43a9f03` |
| Divergencia | 1 commit en Antigravity / 50 en Harness |
| Deuda registrada | #183 (esta rama), #211 (A/B/C), #208 (contexto DevDAO) |

**Lectura del día anterior.** La rama de calidad está sana en seguridad (sin
`session.py`, con guard), pero su CI no la ve GitHub y su deuda está declarada,
no cerrada. La rama 3D tiene un commit que reintroduce el cargador y un
`opencode/init` re-ofuscado: eso convierte el merge en un riesgo, no en un
trámite.

---

## 2. Objetivo del día

1. Que GitHub **vea y ejecute** la CI de esta rama, con un gate de versión única.
2. Ampliar el guard para que el `session.py` y el `opencode/init` de Antigravity
   no puedan colarse ni por merge ni por copia.
3. Medir la deuda de verdad: cobertura por paquete, `xfail`/`skip` con issue,
   inventario de los 284 borrados del merge.
4. Dejar instalado lo que evita reincidir: pre-commit, bootstrap de `.dev` y
   decisión escrita del layout `.dev` frente a `.github`.

**No entra mañana:** fusionar `DevAntigravityIDEIA`, publicar release, reexportar
el PCK ni tocar `DevDAO`.

---

## 3. Mejoras propuestas

### M1 — CI descubrible, bloqueante y con gate de versión

**Problema.** Los workflows viven en `.dev/.github/workflows`; GitHub solo
descubre `.github/workflows` en la raíz. Las últimas ejecuciones son rojas (2 del
1-dic).

**Cambio.** Publicar en la raíz un `ci.yml` que llame a los workflows de `.dev`
como reutilizables (`workflow_call`) o los replique, añadir un job
`version_unica` y marcar los checks como obligatorios.

```yaml
# .github/workflows/ci.yml (raíz)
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
      - uses: actions/setup-python@v5
        with: { python-version: "3.15.2" }
      - run: python -m STM_HRTS.utils.add_utils.version_unica --comprobar
        working-directory: VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
```

**Cierre.** Un run con jobs reales; `python`, `csharp`, `stm-def` y `version`
como checks requeridos.

### M2 — Guard de seguridad ampliado

**Problema.** `test_session_loader_retirado.py` impide `session.py` en esta rama,
pero no detecta un `opencode/init` re-ofuscado ni el `import` que `b43a9f03`
añade en `__main__.py`.

**Cambio.** Ampliar el guard con: lista de hashes permitidos para
`opencode/init`, prohibición del `import utils.session` y comprobación de que el
árbol no contiene `session.py` con el patrón del cargador.

```python
# tests/STM_test3/test_session_loader_retirado.py (ampliación)
HASHES_INIT_PERMITIDOS = {
    "c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528",
}
INIT = SRC_DIR / "STM_HRTS" / "opencode" / "init"
digest = hashlib.sha256(INIT.read_bytes()).hexdigest()
assert digest in HASHES_INIT_PERMITIDOS, "opencode/init no es el artefacto revisado"
```

**Cierre.** El guard falla con el `init` de Antigravity y pasa con el actual.

### M3 — Cobertura por paquete

**Problema.** El 28 % es global; un paquete puede caer sin que el total se mueva.

**Cambio.** Añadir `--cov-report=json` y una tabla por paquete con umbral mínimo
(baseline del día) en `.dev/.github/workflows/ci.yml`.

**Cierre.** Tabla por paquete versionada y umbral que falla si un paquete baja.

### M4 — Pre-commit contra la reincidencia

**Problema.** No hay `.pre-commit-config.yaml`; la colisión
`Index.html`/`index.html` vuelve a ensuciar el árbol.

**Cambio.** Hook con `ruff E9+F821`, detección de colisión de mayúsculas,
prohibición de `session.py` y de binarios > 5 MB.

**Cierre.** Hook instalado y probado con un caso positivo y uno negativo.

### M5 — Bootstrap de `.dev` idempotente

**Problema.** El clon limpio no garantiza `venv`, dependencias ni `coverage`.

**Cambio.** `gestor_entorno.py` crea `.dev/venv`, instala `requirements.txt` y
verifica `pytest-cov`; segunda ejecución no cambia nada.

**Cierre.** Dos ejecuciones seguidas con el mismo resultado.

### M6 — Pipeline de PCK verificable

**Problema.** `VERSION.json` declara 509 257 972 B y un SHA-256, pero no hay
`wvp3d.pck` en el árbol.

**Cambio.** Script de export que calcule `pck_sha256`/`pck_bytes` y falle si no
coinciden con `VERSION.json`.

**Cierre.** El script detecta una discrepancia y la reporta.

### M7 — Registro de sesiones P2P y señal entre visores (base v2.5.4)

**Referencia.** Release `v2.5.4` con
`DMWoldVirtualp2pCNXv2.5.3__actualizacion_f7bfd9ba.exe` (536 MB). Es una prueba
de concepto **inestable pero válida**: un usuario pasaba a mano el enlace de
invitación y ambos se veían en el metaverso, islas y avatares incluidos. Hoy el
enlace se comparte manualmente; el objetivo es automatizar ese paso sin romper
la base.

**Flujo objetivo (el que se refactoriza).**

1. **U1** conecta y se genera su túnel; la URL y el token de invitación quedan
   **registrados en el servidor de LucIA**.
2. **U2** pulsa *CONECTAR* y en 2–5 s ve la URL de U1 como *conectada*; pulsa
   conectar y entra. Es la versión anterior, pero sin copiar el enlace.
3. Al entrar U2 se genera **su** túnel y su URL, que también queda registrada:
   **U3** verá ambas y podrá entrar, y así sucesivamente.
4. Si **U1 se va**, su registro se retira (baja explícita o TTL) y su enlace
   desaparece de la lista.
5. Si **U1 vuelve** más tarde, ve las sesiones vivas (por ejemplo la de U2) y se
   conecta a esa, porque la suya se retiró al desconectarse.

**Diseño propuesto.**

- **Servidor de LucIA:** módulo nuevo
  `Servidor/Modulos/Sesiones/SesionModule.cs`, con registro en memoria +
  persistencia `sesiones.json`, `TTL = 45 s` y latido cada 15 s.
  - `POST /api/sesiones` — alta (`url`, `invitacion`, `peer_id`, `alias`, `isla`).
  - `GET /api/sesiones` — lista viva.
  - `POST /api/sesiones/{id}/latido` — renovación.
  - `DELETE /api/sesiones/{id}` — baja al cerrar.
  - `GET /api/sesiones/stream` — SSE para avisar sin polling; *fallback* a
    `GET` cada 3 s si el *stream* no está disponible.
- **Visor:** `RedP2P/SesionP2PCliente.cs` (nuevo) registra tras obtener la URL,
  mantiene el latido, se da de baja en `Dispose` y refresca la lista.
- **UI:** `MainWindow` muestra *Sesiones disponibles* (alias, isla, estado) y el
  botón *CONECTAR* arma la URL con `?invitacion=`, que `gdscrip/Red.gd` ya
  entiende.
- **Seguridad:** el token de invitación existente se usa como credencial; el
  visor demuestra que la URL es suya con un desafío `nonce` firmado; *allowlist*
  de dominios de túnel (`trycloudflare.com`, `serveo.net`, `lhr.life`); límite de
  altas por minuto; se rechazan URLs privadas o de bucle local.
- **Reconexión:** el `peer_id` es estable; si el túnel cae, el visor se
  re-registra con la URL nueva y conserva el mismo id.

**Contrato mínimo.**

```json
POST /api/sesiones
{ "peer_id": "wvp-7f3a", "alias": "Juan", "isla": 3,
  "url": "https://x.trycloudflare.com", "invitacion": "…" }
→ 201 { "id": "s-01", "epoch": 12, "expira_en": 45 }

GET /api/sesiones
→ 200 [ { "id": "s-01", "alias": "Juan", "isla": 3,
          "url": "https://x.trycloudflare.com", "estado": "viva" } ]
```

**Archivos previstos.** `Servidor/Modulos/Sesiones/SesionModule.cs` (nuevo),
`Servidor/Program.cs`, `Servidor/FileBridgeModule.cs`, `RedP2P/SesionP2PCliente.cs`
(nuevo), `RedP2P/RedP2PServicio.cs`, `RedP2P/LucIAValidacionManager.cs`,
`HerraMientas/MainWindow.xaml.cs` y `Tests/SesionRegistroTests.cs`.

**Cierre esperado.** Dos visores en dos equipos se ven sin copiar el enlace;
tres visores se encadenan; al salir, la sesión desaparece en ≤ 45 s; al volver,
se conecta a una sesión viva; una URL caída no aparece; una reconexión
re-registra el mismo `peer_id`.

**No entra mañana.** Relay UDP, autenticación de cuenta y salas privadas con
contraseña.

---

## 4. Reducción de deuda de las dos ramas

| ID | Deuda | Acción mañana en esta rama | Cierre |
|---|---|---|---|
| A1 | `b43a9f03` reintroduce dropper e `init` re-ofuscado | Preparar revert documentado + guard M2; no fusionar | Guard falla con Antigravity |
| A2 | CI sin evidencia para el 3D | Job `godot` opcional con `GODOT_BIN` | Job verde o skip fechado |
| A3 | Sin PCK verificable | M6 | Script valida hash |
| A4 | M3–M6 3D abiertos | Enlazar en el issue, no codificar aún | Checklist en #211 |
| A5 | Rama 3D estancada | Documentar divergencia 1/50 | Decisión de integración |
| B1 | CI inactiva por diseño | M1 | Run con jobs reales |
| B2 | Deuda #183 abierta | Branch protection, M3, M4, M5, SDK pin | Checks requeridos activos |
| B3 | 50 commits sin integrar | No fusionar; dejar PR preparado | PR documentado |
| B4 | Cobertura global | M3 | Umbral por paquete |
| B5 | PCK ausente | M6 | Artefacto verificado |
| C1 | Sin branch protection | Configurar checks obligatorios | Push directo bloqueado |
| C2 | 284 borrados sin revisar | Inventario `LcshLucIA/` y snapshot | Lista de únicos/duplicados |
| C3 | Layout `.dev` vs `.github` | ADR corto con decisión | Documento en `STM_DOC/Desarrollo` |
| C4 | Guard incompleto | M2 | Test nuevo en verde |
| P1 | Enlace de invitación manual (v2.5.4) | M7: registro en el servidor de LucIA | Dos visores sin copiar enlace |
| P2 | Sin señal entre visores | M7: SSE + polling de respaldo | U2 ve la URL en 2–5 s |
| P3 | URL fantasma al desconectar | M7: baja explícita + TTL 45 s | Lista sin sesiones muertas |

---

## 5. Bloques del día

| Bloque | Hora | Trabajo | Evidencia |
|---|---|---|---|
| B0 | 09:00–09:30 | Verificar intérprete real y `pytest --collect-only` | Log del comando |
| B1 | 09:30–11:00 | M1: workflows en raíz + job `version_unica` | Run con jobs creados |
| B2 | 11:00–12:30 | M2: guard ampliado + test nuevo | Test rojo con Antigravity, verde con HEAD |
| B3 | 12:30–13:30 | M3 + triaje de `xfail`/`skip` con issue por caso | Tabla por paquete y lista fechada |
| B4 | 14:30–16:00 | M7a: `SesionModule` en el servidor de LucIA (alta, lista, latido, baja, TTL) | Tests de endpoint y lista viva |
| B5 | 16:00–17:30 | M7b: `SesionP2PCliente` + UI de sesiones + señal SSE/polling | Dos visores ven la misma lista |
| B6 | 17:30–18:30 | M7c: prueba de 2 y 3 visores, salida/regreso + C2/M4/M5 si cabe + cierre | Log de las tres sesiones y lista limpia |

Corte estricto al final de cada bloque: lo que no quepa se anota, no se arrastra.

---

## 6. Criterios de aceptación

- [ ] `.github/workflows` en la raíz y un run con jobs reales (no `0 jobs`).
- [ ] Job `version_unica` bloqueante y en verde.
- [ ] Guard M2: rojo con `opencode/init` de Antigravity, verde con el actual.
- [ ] Tabla de cobertura por paquete versionada; umbral que falla al bajar.
- [ ] Inventario de los 284 borrados con decisión provisional.
- [ ] `.pre-commit-config.yaml` instalado y probado (positivo y negativo).
- [ ] Bootstrap de `.dev` idempotente en dos ejecuciones.
- [ ] M7: dos visores se ven sin copiar el enlace; tres se encadenan.
- [ ] M7: al salir, la sesión desaparece en ≤ 45 s; al volver, conecta a una viva.
- [ ] M7: una URL caída no aparece y la reconexión conserva el `peer_id`.
- [ ] ADR del layout `.dev` y issues #183/#211 actualizados.
- [ ] Sin merge, sin release, sin reexportar PCK.

---

## 7. Riesgos y dependencias

| Riesgo | Impacto | Mitigación |
|---|---|---|
| GitHub no crea jobs (cuota/permisos) | Bloquea M1 | Diagnosticar primero; documentar si es externo |
| Python de 3.15.2 no disponible en local | Bloquea la suite | Usar el intérprete del `.dev/venv`; anotar versión real |
| Godot no instalado | M2/A2 sin puerta real | Skip fechado y issue propio |
| 284 borrados incluyen un asset único | Pérdida de material 3D | Inventario antes de aprobar cualquier merge |
| El guard bloquea el merge legítimo | Fricción | El guard solo exige el `init` revisado y la ausencia de `session.py` |
| Los túneles (Cloudflare/SSH) caen o cambian de URL | M7 con sesiones muertas | `peer_id` estable + re-registro + TTL 45 s |
| NAT, redes distintas o proveedor caído | No se ven dos equipos | Probar en LAN y en redes distintas; documentar el proveedor usado |
| Suplantación de una URL en el registro | Sesión falsa | Desafío `nonce` firmado + allowlist de dominios |
| Cola de altas o latidos abusivos | Ruido y coste | Límite por `peer_id` y por IP; TTL corto |

---

## 8. Comandos de referencia

```bash
# Estado
git -C E:/WoldVirtualP2P3D rev-list --left-right --count \
  origin/DevAntigravityIDEIA...origin/DevDeepSeekHarnessIA

# Suite con cobertura (con el intérprete del venv de .dev)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q -p no:cacheprovider --cov --cov-report=term --cov-fail-under=28

# Guard
python -m pytest tests/STM_test3/test_session_loader_retirado.py -q

# Hash del init
git show origin/DevAntigravityIDEIA:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/opencode/init \
  | sha256sum
```

---

**Autor:** agente DeepSeek Harness · **Fecha:** 2026-12-10 · **Ejecución:** 2026-12-11
**Estado:** propuesta; no fusiona nada y no sustituye al plan hasta que se revise.
