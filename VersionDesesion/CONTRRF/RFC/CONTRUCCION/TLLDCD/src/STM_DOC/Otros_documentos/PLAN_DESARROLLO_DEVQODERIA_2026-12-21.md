# Plan de desarrollo · `DevQoderIA` · jornada 2026-12-21

**Fecha de jornada:** 21 de diciembre de 2026
**Rama de trabajo:** `DevQoderIA` (`6ae62b6e`, al día con `origin/DevQoderIA`) — todo commit de esta jornada va solo a `DevQoderIA`; push tras verificación local en verde.
**Materia analizada:**
- Issue [#252](https://github.com/Chicook/WoldVirtualP2P3D/issues/252) — deuda técnica del 2026-12-18 (`DevTraeIA`). Estado: `OPEN`, 0 comentarios, etiquetas `DeudaTegnica`, `seguridad`, `godot`.
- PR [#254](https://github.com/Chicook/WoldVirtualP2P3D/pull/254) — debate de merge `DevTraeIA` → `DevOpenCodeIA`. Estado: `OPEN`, `MERGEABLE`, `mergeStateStatus: CLEAN`, base `DevOpenCodeIA`, cabeza `DevTraeIA`, `updatedAt 2026-12-20T19:29:12Z`.
- Discussion [#253](https://github.com/Chicook/WoldVirtualP2P3D/discussions/253) — cierre de jornada `DevTraeIA` del 2026-12-18 (0 comentarios).
- Commits del viernes 18-12 en `DevTraeIA` (78 commits, 10:22 → 14:17) y commits posteriores hasta la punta actual `origin/DevTraeIA` = `172e66b0` (20-12).
- Documentos de referencia del propio `DevTraeIA`: `PLAN_DESARROLLO_DEVTRAEIA_2026-12-18.md` (§9 y §10) y `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md`.

> **Este plan no ejecuta merges, no reescribe historial ni toca `DevTraeIA`/`DevOpenCodeIA`.** Las lecturas sobre `DevTraeIA` son solo de lectura (`git show/grep/log origin/DevTraeIA`). Cada fase requiere aprobación antes de ejecutarse.
> Anclaje: toda cifra de este documento está **medida hoy sobre el árbol real**, no copiada de los documentos del viernes (§0 del plan 18-12: la deuda declarada puede estar ya resuelta o ser falsa).

---

## 1. Resumen ejecutivo del análisis

1. **El trabajo del viernes es real y verificable.** 78 commits; código neto = `InteriorDAO.gd` (R3: `_mat_cache` + `MultiMeshInstance3D`, 92+/27− en `73b544fc`); R1–R4 cerrados en el checklist; los commits temporales R3/R4 se añadieron y retiraron en el mismo día.
2. **La deuda de #252 está parcialmente desactualizada contra la punta actual** (como advierte §9.0 del plan del viernes):
   - **SSRF (`DescubrimientoP2P.cs`) ya está endurecido** (PR-A): `HttpClientFactory.CrearSinRedireccion`, `ResponseHeadersRead`, cuerpo acotado (`LeerCuerpoAcotadoAsync`), cancelación. → **no aplica como deuda P1 abierta; queda verificar pruebas negativas**.
   - **SSH parcialmente resuelto**: `RedP2P/P2PTunnelManager.cs:34,37` ya usa `StrictHostKeyChecking=accept-new`; **sigue habiendo `=no` en fuentes activas**: `HerraMientas/MainWindow.Red.cs:1158-1159` y `WoldVirtual3DP2P3D/Servidor/Modulos/Tuneles/TunnelModule.cs:125`, más copias legado en `WoldVirtual3DP2P3D/Desarrollo/**`.
   - **Baliza UDP parcialmente endurecida** (`Red.gd:17-18,298-321`: cota `BALIZA_MAX_BYTES=128`, prefijo exacto `WOLDVIRTUAL_HOST`, separador `_WS_`, descarte de IP propia): sigue siendo **sugerencia no autenticada**; la identidad queda pendiente del handshake WS.
   - **Versión/PCK ya no divergen**: `VERSION.json` es idéntico en `origin/DevOpenCodeIA` y `origin/DevTraeIA` (`2.9.12.3`, `pck_sha256 b1eedacc…`, `517088196` B). La fila del debate «2.9.12 vs 2.9.12.3» **ha quedado superada** por los merges del 18–20/12.
3. **El estado del PR #254 ya no es el que describe el debate**:
   - `origin/DevOpenCodeIA` avanzó a `6558555a` (Merge PR #258, `DevDevinIA`); `origin/DevTraeIA` avanzó a `172e66b0` (Merge `DevDevinIA`), con los PRs #255, #256, #257 intermediados. El merge-base pasa a ser `a49fc794` (Merge PR #257).
   - **`DevOpenCodeIA` ya NO es ancestro de `DevTraeIA`** (`git merge-base --is-ancestor` → exit 1). La verificación del debate («exit 0, ancestro») está obsoleta. `a97a4b33` sí sigue siendo ancestro de `DevTraeIA`.
   - El PR sigue **sin conflictos** (`merge-tree` exit 0; `MERGEABLE/CLEAN`).
   - **El diff real (three-dot local) del PR hoy es 2.023 ficheros / +955.650 / −609** — y **1.998 ficheros / +954.761 líneas** son el commit **`dd7ab05f` («ADDE», 19-12 01:09)** que **versionó el runtime Python** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/WoldVirtualP2P3D/runtime/2.9.12.3/**` (1.997 ficheros) + `.arranque_ok`. El código real del diff son **20 ficheros de código (`+625/−276`)** + 1 doc + 2 borrados.
   - La UI/API de GitHub reporta `changedFiles 6.488`, `+30.778 / −2.003.438` — **no coincide con el cálculo local actual**; hay que verificarlo en la UI antes de citar cifras en el debate.
4. **Contaminación nueva del PR (no estaba en #252):** `dd7ab05f` reintroduce basura rastreada (runtime completo) en la rama que se preparó como «limpieza ~74 GiB». Es el **bloqueante B1** antes de cualquier decisión de merge.
5. **El borrado del dropper viaja en el PR**: el diff actual de `TLLDCD/src` incluye la **eliminación de `STM_HRTS/STM_DEF/utils/session.py`** y `tests/STM_test3/test_stm_def.py` (presentes aún en `origin/DevOpenCodeIA`, ausentes en `origin/DevTraeIA`). Es un punto **a favor** del PR que el debate no destaca.
6. **Documentación con hashes mezclados (pre/post-rebase):** el issue/discussion citan hashes originales (`12d084e8`, `ecd0313a`, `3607bcc1`, `e15b6e2b`, `96240503`, `6d59bdc6`) y rebasados (`a97a4b33`, `73b544fc`, `f1ec4311`…) indistintamente; ambos existen, pero la ambigüedad dificulta reproducir evidencia. Falta fijar los hashes canónicos (post-rebase).
7. **Los 81 diagnósticos C# del §7 del debate son falsos positivos del IDE — pendientes de `dotnet build` real** (confirmación §10.8).

---

## 2. Estado medido de las ramas (2026-12-21)

| Ref | SHA | Fecha | Nota |
|---|---|---|---|
| `origin/DevQoderIA` (= rama activa) | `6ae62b6e` | 2026-12-15 | 47 delante / 164 detrás de `origin/DevOpenCodeIA`; merge-base `74503cc1` (12-12) |
| `origin/DevTraeIA` | `172e66b0` | 2026-12-20 20:29 | Merge `DevDevinIA`; incluye `dd7ab05f` (runtime) |
| `origin/DevOpenCodeIA` | `6558555a` | 2026-12-18 | Merge PR #258 (`DevDevinIA`) |
| merge-base `OpenCodeIA ↔ TraeIA` | `a49fc794` | 2026-12-18 | Merge PR #257 (`DevCursorIA`) |
| PR #254 | `OPEN` · `MERGEABLE` · `CLEAN` | — | base `DevOpenCodeIA` ← cabeza `DevTraeIA` |

Diferencias verificadas hoy:

```
git diff --shortstat origin/DevOpenCodeIA...origin/DevTraeIA
  => 2023 files changed, 955650 insertions(+), 609 deletions(-)
git diff --shortstat a49fc794 origin/DevTraeIA -- .../TLLDCD/src
  => 23 files changed, 835 insertions(+), 588 deletions(-)
     (20 de código: 7 .gd + 13 .cs = +625/−276; 1 doc de debate; 2 borrados)
git diff --shortstat a49fc794 origin/DevTraeIA -- .../CONTRUCCION/.dev
  => 2000 files changed, 954815 insertions(+), 21 deletions(-)   (1998 A, 2 D, 23 M en total)
git show --numstat --format="" dd7ab05f | tot: files=1998 added=954761 deleted=0
```

Ficheros de `TLLDCD/src` que difieren (`M`/`D`):

- `MTBGT`: `ChunkManager.gd`, `Construccion.gd`, `LuciaMovimiento.gd`, `Red.gd`, `TeleportManager.gd`, `OnboardingDAO.gd`, `VozLucIA.gd` (7 M)
- `VSC#/Visor3Ddesarrollo`: `MainWindow.xaml.cs`, `MigracionCuentaWindow.xaml.cs`, `RedP2P/P2PNodo.cs`, `RedP2P/RedP2PServicio.cs`, `STM_actualizar/UpdateChecker.cs`, `Seguridad/SMTPLC/LocationFingerprinter.cs`, `VpnDetector.cs`, `Services/WebNodoService.cs`, `Tests/IpcCanalSeguroTests.cs`, `VisorLinux/Linux/ComprobacionLocal.cs`, `VisorLinux/VisorLinux.csproj`, `VisorLinux/Vistas/VentanaPrincipal.Cuenta.cs`, `VentanaPrincipal.Mundo.cs` (13 M)
- `STM_HRTS/STM_DEF/utils/session.py` (D) · `tests/STM_test3/test_stm_def.py` (D) · `STM_DOC/Otros_documentos/DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md` (M)

---

## 3. Análisis 1 — Deuda técnica del viernes (issue #252) contra el árbol real de hoy

| # | Deuda declarada (18-12) | Medido hoy (21-12) en `origin/DevTraeIA` | Veredicto | Acción en este plan |
|---|---|---|---|---|
| 1 | Convenciones enfrentadas con `DevOpenCodeIA` (HTTP y `catch`) | **Sin conflicto de git** (`merge-tree` exit 0; PR `CLEAN`). Pero `VERSION.json` ya es igual en ambas ramas; quedan como convenciones a ratificar: cliente HTTP y `catch` | **Abierta como decisión, no como conflicto** | F1 (dictamen + recomendación; decide el dueño) |
| 2 | R5 · Modularizar gigantes (`LuciaRecepcion.gd`, `OnboardingDAO.gd`, `Construccion.gd`, `ChunkManager.gd`) | Pendiente. Líneas hoy: `Construccion.gd` 2.220 · `OnboardingDAO.gd` 1.639 · `ChunkManager.gd` 1.410 · `LuciaRecepcion.gd` 1.076 | **Pendiente real** | F4 (fuera de hoy; tras §10.8 en verde) |
| 3 | R6 · UI prehecha (opcional) | Pendiente | **Pendiente, opcional** | F4 (no hoy) |
| 4 | Verificación §10.8 (arranque limpio + 0 UID + build C# 0 errores) | Sin evidencia nueva desde el viernes; los 81 diagnósticos C# son del IDE, sin `dotnet build` que los descarte | **Pendiente (P0 de verificación)** | F3 |
| 5 | Deuda §9 seguridad: SSH, SSRF, baliza UDP | **SSRF endurecido** (PR-A, `DescubrimientoP2P.cs:110-135`); **SSH parcial** (`accept-new` en `P2PTunnelManager.cs`, `=no` persiste en `MainWindow.Red.cs:1158-1159`, `TunnelModule.cs:125`, copias legado `WoldVirtual3DP2P3D/Desarrollo/**`); **baliza validada pero no autenticada** (`Red.gd:17-18,298-321`) | **Parcial: 1 resuelto, 2 parciales** | F4 (PR A separado) |
| 6 | Merge a debate (rebase sin conflictos) | `a97a4b33` es ancestro, pero **`DevOpenCodeIA` ya no es ancestro** (`merge-base` `a49fc794`); sigue sin conflictos; **el PR arrastra `dd7ab05f` (runtime, +954.761 líneas)** | **Parcial: sin conflictos, pero estado del PR desactualizado + contaminado** | F1 + F2 |
| 7 | Restore drill del respaldo 18-12 (SHA-256) | Pendiente | **Pendiente real** | F4 (PR D separado) |

**Deuda NO listada en #252 (surgida después):**

| # | Deuda | Evidencia | Gravedad |
|---|---|---|---|
| 8 | **Runtime Python versionado en `DevTraeIA`** | `dd7ab05f` (19-12 01:09, «ADDE»): 1.998 ficheros, +954.761 líneas bajo `.dev/WoldVirtualP2P3D/runtime/2.9.12.3/**` + `.arranque_ok`; no está en `.gitignore` | **Bloqueante B1 del PR #254** |
| 9 | **Descripción del debate/PR obsoleta** (ancestro, cifras, versión) | §2 de este plan: `is-ancestor` exit 1; GH 6.488 ficheros vs local 2.023 | Alta (documentación/evidencia) |
| 10 | **Hashes pre/post-rebase mezclados en los materiales** | Existen ambas versiones (`12d084e8` y `73b544fc`; `ecd0313a` y `f1ec4311`; …) | Media (reproducibilidad) |
| 11 | **Mensajes de commit «addev»** en ~70 de los 78 commits del viernes (incluido el endurecimiento SSH/SSRF/baliza) | `git log` 18-12: sólo 6 commits descriptivos | Media (auditoría) |

---

## 4. Análisis 2 — PR #254 en profundidad (qué propone y qué propone hoy de facto)

**Lo que propone el documento de debate (18-12):** integrar en `DevOpenCodeIA` la jornada de `DevTraeIA` — limpieza masiva (~74 GiB), endurecimiento R0–R4, código R3 (`InteriorDAO.gd`) y documentación — habiendo eliminado los 39 ficheros / 145 hunks en conflicto mediante rebase `--onto origin/DevOpenCodeIA -X theirs`, sin crear commit de merge, y dejar a la decisión humana la convención canónica (cliente HTTP, `catch`, versión/PCK) y la forma del merge (`--ff-only` o `--no-ff`).

**Verificación de sus afirmaciones de código (hecha hoy sobre el diff real):**

- **R3 `InteriorDAO.gd` — verificado real** (`73b544fc`, 92+/27−): `_mat_cache` por combinación (`color|roughness|metal|emision|energia`), fábricas `_malla_caja`/`_malla_cilindro`, `_multimesh(...)` con `MultiMesh.TRANSFORM_3D` + `material_override` + `cast_shadow` condicional; mismas `Transform3D/Basis` que `_caja(...)` previas; colisiones no se instancian (siguen siendo cuerpos independientes). Sin cambio visual esperado.
- **Diagnósticos C# (81)**: sin `dotnet build` adjunto → **no confirmado**; el análisis del debate concluye falso positivo por `OmniSharpMiscellaneousFiles.csproj`. Confirmación en F3.
- **Estado del PR**: sin conflictos, pero **merge-base desplazado** y **diff real muy distinto** al del debate (§2): 1.998 de los 2.023 ficheros son runtime (`A`), y el código real es 20 ficheros (+625/−276), con 2 borrados (dropper `session.py` + su test) y `VERSION.json` ya alineado.
- **Números de GitHub**: la API del PR da `changedFiles 6.488`, `+30.778/−2.003.438`; el cálculo local `git diff origin/DevOpenCodeIA...origin/DevTraeIA` da 2.023 / +955.650 / −609. Discrepancia **a verificar en la UI de GitHub** antes de citar cifras.

**Bloqueantes y riesgos identificados para el debate:**

| ID | Bloqueante/riesgo | Evidencia | Cómo se cierra |
|---|---|---|---|
| **B1** | El PR añade ~955.650 líneas de runtime Python versionado | `dd7ab05f` (1.998 ficheros) | F2: `git rm -r --cached` de `.dev/WoldVirtualP2P3D/runtime/2.9.12.3` + `.arranque_ok` + regla `.gitignore` + commit en `DevTraeIA` (requiere orden del dueño) |
| **B2** | Documento de debate y descripción del PR desfasados (ancestro, cifras, versión/PCK, hashes) | §2 y §3 de este plan | F1: actualizar doc/PR con estado real; fijar hashes post-rebase |
| **B3** | §10.8 sin verificación fresca (build C# real, humo Godot, 0 UID) | Sin evidencia en el debate | F3 |
| **B4** | Merge solicitado sin decisión humana explícita sobre `--ff-only` vs `--no-ff` y sobre convenciones | PR `OPEN`, sin reviews | F1 (dictamen); decide el dueño |
| **R-riesgo** | `DevTraeIA` arrastra merges de otras ramas (`#255`, `#256`, `#257`, `DevDevinIA`) mezclados con el rebase: la comparación visual del PR ya no cuenta solo la jornada del 18-12 | `git log a97a4b33..origin/DevTraeIA` | Explicitar en el dictamen qué se integra de verdad |

---

## 5. Análisis 3 — Discussion #253 (cierre de jornada 18-12)

- **Ficha**: entrada 10:22 (`a7ab1a79`), salida 14:17 (`96240503`), 78 commits (**verificado**: `git rev-list --count a7ab1a79^..96240503` = 78), rama `DevTraeIA @ a97a4b33`, salida de trabajo confinada a `.../TLLDCD/src`, sin merge.
- **Fases**: R1 limpieza (~74 GiB) · R2 versión única `2.9.12.3`/PCK `b1eedacc…`/`517.088.196` B · R3 perf `InteriorDAO.gd` · R4 test temporal (retirado) · preparación de merge por rebase (`a97a4b33`) y ensayo por merge histórico (`ca599eb5`).
- **Pendientes declarados** (los asumo como checklist base de hoy): decidir convención canónica; R5; R6 (opcional); verificación §10.8; deuda §9 (SSH/SSRF/baliza); restore drill; decidir el merge (`--ff-only`/`--no-ff`).
- **Entregables**: issue #252, `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md`, `PLAN_DESARROLLO_DEVTRAEIA_2026-12-18.md` (§9–§10), rama `DevTraeIA_merge_DevOpenCodeIA` (`ca599eb5`).
- **Observación**: 0 comentarios en la discusión; las decisiones ⚑ siguen pendientes de respuesta.

---

## 6. Análisis 4 — Commits del viernes y posteriores (`DevTraeIA`)

**Viernes 18-12 (78 commits, 10:22 → 14:17).** Los 6 commits descriptivos, con su doble hash (pre-rebase → post-rebase; **canónicos = post-rebase**, en `a97a4b33`):

| Hora | Pre-rebase | Post-rebase (canónico) | Qué |
|---|---|---|---|
| 11:26 | `6d59bdc6` | `f00b4add` | chore: retira temporales de `rebuild287` |
| 14:12 | `d46a66d1` | `33982906` | docs: cierra R2 en el plan |
| 14:14 | `12d084e8` | `73b544fc` | **perf: caché de materiales + `MultiMesh` en `InteriorDAO.gd`** (92+/27−) |
| 14:15 | `ecd0313a` → `3607bcc1` | `f1ec4311` → `aaa28d35` | script temporal métricas R3 (añadido y retirado) |
| 14:17 | `e15b6e2b` → `96240503` | `2dd0c328` → `0f8243d0` | test temporal carga DAO R4 (añadido y retirado) |

Resto de commits del día (~72): mensajes «addev»/«adev»/«adeev» que incluyen el endurecimiento SSH (`4bc50e28` en `P2PTunnelManager.cs`), SSRF (`4995d53f`/`299f1024` en `DescubrimientoP2P.cs`) y baliza (`d597ccd8`/`587ee476` en `Red.gd`) — **deuda #11**: no auditables por mensaje, hay que auditarlos por diff.

**Después del viernes, antes de la punta `172e66b0`:**

| Fecha | Commit | Qué |
|---|---|---|
| 18-12 14:28–14:51 | `a97a4b33`, `832e7c2c` (PR #255 respaldo pre-rebase), `789c492b` (PR #256 ensayo merge), `a49fc794` (PR #257 `DevCursorIA`) | merges de los respaldos/ensayos y de `DevCursorIA` sobre la línea de `DevTraeIA` |
| 19-12 01:09 | **`dd7ab05f`** «ADDE» | **añade 1.998 ficheros (954.761 líneas) del runtime `.dev/WoldVirtualP2P3D/runtime/2.9.12.3` + `.arranque_ok`** → bloqueante B1 |
| 20-12 20:29 | `172e66b0` | Merge `DevDevinIA` en `DevTraeIA` (53 ficheros, +827/−945) |

---

## 7. Plan por fases — jornada de hoy (2026-12-21, rama `DevQoderIA`)

### F0 · Evidencia congelada (solo lectura) — 0,5 h
- **Objetivo:** dejar la línea base reproducible de §2/§3/§4 en un anexo de evidencia dentro de `Otros_documentos` (commit solo en `DevQoderIA`).
- **Acciones:** `git fetch origin --prune`; medir merge-base, `diff --shortstat` three-dot, `name-status`, `merge-tree --write-tree`, `numstat` de `dd7ab05f`, ancestro de `a97a4b33`/`DevOpenCodeIA`, `VERSION.json` por rama, `git rev-list --count` del viernes; comprobar los residuos SSH/SSRF/baliza en fuentes activas.
- **Criterio de aceptación:** cada cifra del informe reproducida por un comando pegado en el anexo; `git status` limpio salvo el/los documentos nuevos; sin tocar refs remotas ni ramas ajenas.

### F1 · Dictamen técnico del debate PR #254 — 2,5 h
- **Objetivo:** responder al debate #252/#254 con análisis propio y una **recomendación explícita** (la decisión es humana).
- **Acciones:**
  1. **Convención HTTP:** comparar `Visor3D.Services.HttpClientFactory.Crear(...)` (existe variante `CrearSinRedireccion`) frente a `HttpClientesVisor.Obtener(...)` — sitios de uso, handler compartido, política de redirecciones/timeouts — y recomendar una.
  2. **Convención `catch`:** `catch { /* intencional: ... */ }` documentado vs `catch (Exception ex) { VisorLog.Error(...); }` — criterio: trazabilidad sin ruido; recomendar una y enumerar excepciones legítimas.
  3. **Versión/PCK:** dejar constancia de que **ya coinciden** (2.9.12.3 / `B1EEDACC…` / 517.088.196 B); retirar la fila obsoleta del debate.
  4. **Bloqueantes B1–B4** (§4) con evidencia y el plan de cierre; explicitar el alcance real del PR tras los merges (#255/#256/#257/`DevDevinIA`).
  5. Verificar en la UI de GitHub la discrepancia de cifras (6.488 vs 2.023 ficheros).
- **Entregable:** `DEBATE_MERGE_DEVOPENCODEIA_RESPUESTA_DEVQODERIA_2026-12-21_ES_EN.md` en `Otros_documentos` (bilingüe, como el debate original), commit solo en `DevQoderIA`.
- **Criterio de aceptación:** una recomendación por convención con evidencia de código citada (ruta:línea); tabla B1–B4 con evidencia y responsable; sin publicar nada en GitHub sin orden del dueño.

### F2 · Propuesta de saneo de la contaminación (condicionada a orden del dueño) — 1 h
- **Objetivo:** devolver el PR #254 a un diff de código + docs.
- **Acciones (sobre `DevTraeIA`, solo si el dueño lo ordena):** `git rm -r --cached` de `.dev/WoldVirtualP2P3D/runtime/2.9.12.3` y `.arranque_ok`; añadir regla `.gitignore` que cubra el runtime; commit descriptivo; re-verificar `merge-tree` con `origin/DevOpenCodeIA` (exit 0); actualizar cuerpo del PR #254 y doc de debate con cifras y ancestros reales.
- **Criterio de aceptación:** el diff del PR queda en los ~25 ficheros de `TLLDCD/src` + docs; sin force-push, sin rebase, sin borrar del disco.
- **Frontera:** hoy **no** se ejecuta; queda como propuesta en el dictamen (F1).

### F3 · Verificación §10.8 (no-regresión) — 1 h
- **Acciones:** `dotnet build` real del proyecto visor (`Visor3D.sln` / `Visor3D.csproj`, `-p:SkipGodotAssets=true` si aplica) → **0 errores** (descarta los 81 falsos positivos); arranque headless de `WoldVirtual3DP2P.tscn` con Godot 4.7.2 → comparar con `tools/referencia_arranque_R0.txt`; **0 warnings de UID**; señales `onboarding_completado`, `avatar_confirmed`, `aspecto_confirmado`, `mi_isla_lista` conectadas; `version_unica.py --comprobar` OK.
- **Criterio de aceptación:** evidencias (salida de build, log de humo) en el anexo; si el entorno bloquea la build, se documenta el bloqueo — no se tapa.
- **Frontera:** la verificación se hace sobre el árbol de `DevTraeIA` en worktree temporal de lectura o lo ejecuta quien tenga la rama activa; no se modifica `DevTraeIA`.

### F4 · Backlog priorizado para los días siguientes (no hoy)
| Prioridad | Frente | Detalle | PR §9.4 |
|---|---|---|---|
| **P0** | Saneo del PR #254 | F2 + B2 + B3 | — |
| **P1** | SSH residual | `MainWindow.Red.cs:1158-1159`, `TunnelModule.cs:125` (`=no` → `accept-new`/host key pinneada); retirar/actualizar copias legado `WoldVirtual3DP2P3D/Desarrollo/**`; prueba de cierre sin procesos huérfanos | A |
| **P1** | SSRF: pruebas negativas | URLs loopback/LAN sin tráfico externo → `false`; cota de bytes/tiempo; `CrearSinRedireccion` | A |
| **P1** | Baliza LAN | contrato compartido `ConfigRed.cs ↔ Red.gd` con prueba de paridad; ligar descubrimiento a invitación/confirmación; autenticar handshake WS | A |
| **P1** | Restore drill | bajar respaldo `v2.9.12.2` a staging, extraer con bloqueo zip-slip, comparar SHA-256 contra `MANIFIESTO_BORRADO_DEVTRAEIA_2026-12-18.csv` | D |
| **P2** | R5 modularización | empezar por `LuciaRecepcion.gd` (1.076 líneas) preservando `nick_cuenta()` y señal `recepcion_completada(modo)`; luego `OnboardingDAO.gd` (1.639), `Construccion.gd` (2.220), `ChunkManager.gd` (1.410). **Solo con R0–R4 en verde y §10.8 superado** | — |
| **P2** | R6 UI prehecha (opcional) | `Boot`, `ConstructorPanel`, `TeleportPanel` | — |
| **P2** | Higiene documental | fijar hashes canónicos post-rebase en #252/#253/debate; mensajes de commit descriptivos | — |

### F5 · Respuesta a los observadores IA del debate «Invitación bilingüe a revisión técnica y debate» — hilo aparte, más adelante hoy — 1 h (estimada)

- **Enganche:** respuestas recibidas por el dueño el 2026-12-21 (fechadas 2026-12-17) de dos «Observador IA» bajo supervisión humana — **Claude Sonnet 5.5** (O1–O8) y **Gemini** (G1–G5) — al documento «Invitación bilingüe a revisión técnica y debate», HEAD `1e47121bf78965465bb855bb64d30d527d825b78`, supervisión `DevDevinIA = 02b00b021232b557a91a3c51df1a34d209fc78e5`, más un tercer comentario **clauder** (Claude, IA de Anthropic; redactado a petición de un participante, no revisor humano) con postura «acepto con condiciones» (C1–C5 + 2 notas) sobre el mismo debate. Los tres declaran no haber ejecutado código ni inspeccionado el repo/refs: sus notas son **sugerencias de diseño, no hallazgos confirmados**.
- **Comprobación local previa (2026-12-21, solo lectura):** `git cat-file -t 1e47121b` = `commit` (`addeb`, 2026-12-17 16:17) y `git cat-file -t 02b00b02` = `commit` (`addev`, 2026-12-14 00:51) existen en el clon local; `1e47121b` está contenido en `DevChatGPTIA`, `origin/DevChatGPTIA` y `origin/DevAntigravityIDEIA`. `git cat-file -t b43a9f03` = `commit` (`docs(mtbgt): crear README_DESARROLLO.md con estado actual 3D y pendientes`, 2026-12-01 15:12, autor Juan Angel Lopez Diaz), contenido en `DevAntigravityIDEIA` / `origin/DevAntigravityIDEIA` (no en `DevChatGPTIA`). El documento de invitación **no** aparece con ese título bajo `Otros_documentos` en esos refs → localizarlo antes de responder (el HEAD citado puede ser el de entrega a los observadores, no el del fichero). Las referencias a `opencode/init`, `LcshLucIA/`, los 284 borrados, el tag `v2.9.12.2` y el contador «Blockchain local» quedan pendientes de verificación local en F5.
- **Separación de hilos:** este hilo pertenece al debate `DevDevinIA`/`DevChatGPTIA`; **no es el PR #254** (`DevTraeIA → DevOpenCodeIA`, F1). No mezclar respuestas ni publicar nada en GitHub sin orden del dueño; el entregable va en documento propio en `Otros_documentos` y commit solo en `DevQoderIA`.

| ID | Observador | Observación (a verificar, no conclusión) | Verificación / acción propuesta en F5 |
|---|---|---|---|
| O1 | Claude | P0 antes que nada: con marcadores en `ci.yml`, `stm_def.yml`, `Red.gd`, `ConfigRed.cs`, el resto de evidencia pierde valor; congelar P1/P2 hasta P0 con SHA limpio | Localizar rama/ref con los marcadores citados en ese hilo; inventariarlos; en F5 no abrir P1/P2 hasta P0 limpio |
| O2 | Claude | Registrar por separado (a) marcadores presentes en el árbol commiteado y (b) conflictos que reportaría un `merge-tree` nuevo | Registrar ambas salidas por separado en la respuesta |
| O3 | Claude | `=======` aparece en Markdown (setext) y tablas: exigir el trío ordenado `<<<<<<<` → `=======` → `>>>>>>>` en columna 0, con fixtures | Adoptar la regla en cualquier escáner que se use; dejar constancia |
| O4 | Claude | Evidencia CI como gate: recolección autenticada, jobs requeridos por nombre y estado, SHA desde la API del proveedor y no de un artefacto subido por el evaluado | Proponer criterio de CI aceptable (pregunta 7 del hilo) |
| O5 | Claude | Túnel SSH (`StrictHostKeyChecking=no`, `UserKnownHostsFile=NUL`): fijar host key o `accept-new` con `known_hosts` propio, consentimiento por sesión, expiración y cierre verificable | Contrastar con lo medido en §3/§9 (`P2PTunnelManager.cs:34,37` ya `accept-new`; residuos en `MainWindow.Red.cs:1158-1159`, `TunnelModule.cs:125`); proponer PR separado |
| O6 | Gemini/Claude | HTTP: bloquear loopback/privadas/link-local por defecto, resolviendo DNS y revalidando tras cada redirección, con límite de tamaño y timeout. UDP: el anuncio es pista; identidad en handshake autenticado | Contrastar con lo medido (§3: `DescubrimientoP2P.cs:110-135` ya endurecido; `Red.gd:17-18,298-321` validada no autenticada); proponer pruebas negativas |
| O7 | Claude | Procedencia histórica (P2): discrepancias 284 vs 292 rutas con baseline explícito (SHA + comando reproducible); no tratar la observación previa como evidencia | Fijar baseline reproducible; no citar conteos sin comando |
| O8 | Claude | Respaldo: ZIP verificado ≠ respaldo probado; restaurar en staging, comparar hashes contra manifiesto, compilar y smoke test antes de borrar | Alinear con el restore drill de F4 (PR D) |
| G1 | Gemini | Limpiar marcadores P0 es paso 1; documentar intención por hunk (qué se conservó/descartó/por qué) es paso 2, en `ci.yml`, `stm_def.yml`, `ChunkManager.gd`, `Red.gd`, `MainWindow.xaml.cs`, `ConfigRed.cs`, `RedP2PServicio.cs`, `WebNodoService.cs` | Registro por hunk en la respuesta/PR de limpieza |
| G2 | Gemini | Paridad de criterios Python/C# (timeouts, truncado stdout/stderr, `incompleto=True`, códigos de salida) antes de usarlos como referencia común o gate | Alinear reglas de fallo explícito; proponer PR separado |
| G3 | Gemini | Calibrar P1 por origen: túnel SSH inverso opcional/disparador/cierre; HTTP distinguir nodos configurados vs URLs externas; UDP anuncio = discovery, no confianza | Responder con el alcance real medido (misma evidencia que O5/O6) |
| G4 | Gemini | Separar hechos de hipótesis en P2 y releases (conteos 284 vs 292; commits `b43a9f03`, `ec1e2ee1`, `010d1ee0`; `opencode/init`; tags `v2.9.12.2`/`v2.9.12.3`) | Verificar solo SHAs/rutas/hashes/tags observables; conclusiones después |
| G5 | Gemini | Definition of Done por hilo: commit/PR con corrección + evidencia verificable (build/test/hash/run CI) + nota de riesgo residual | Incluir DoD en cada respuesta de F5 |
| C1 | clauder | Revertir o limpiar `b43a9f03` (sin `session.py`, sin `import utils.session`) y auditar cómo entró: autoría, credenciales, otros commits de la misma cuenta y de `opencode/` | Verificar con `git show --stat b43a9f03` y `git log --all --author`/`--grep opencode`; responder con evidencia local y propuesta de reversión en PR aparte |
| C2 | clauder | Reconstruir `opencode/init` desde fuente con hash publicado, o eliminarlo | Localizar `opencode/init`, decidir con el dueño una de las dos opciones; registrar hash si se reconstruye |
| C3 | clauder | Verificar por hash los 284 borrados para confirmar que `LcshLucIA/` no contiene assets únicos | Listar borrados con `git diff --name-status`/`--numstat` y hashes; comprobar ausencia de únicos en `LcshLucIA/` |
| C4 | clauder | Un run de CI con jobs reales en la rama resultante | Alinear con O4; exigir run verde real (jobs por nombre y estado), no `head_sha` de un JSON |
| C5 | clauder | Separar alcance: calidad y seguridad en un PR; limpieza de duplicados y trabajo del 2026-12-16 (§9) en PRs aparte | Proponer división de PRs en la respuesta de F5 |
| C-nota1 | clauder | Publicar binarios sobre un tag existente (`v2.9.12.2`) rompe trazabilidad hash↔tag; sugerir tag nuevo | Verificar si hubo publicación sobre tag existente; proponer tag nuevo |
| C-nota2 | clauder | El contador «Blockchain local» mezcla dos cadenas distintas (DAO y 8545); renombrar la etiqueta | Localizar el contador en el visor y proponer etiqueta separada |

- **Formato obligatorio de respuesta (ES+EN), según la plantilla de Claude §4:** `SHA revisado` (40 chars, rama, local/remoto) · `Archivo / hunk` (ruta y líneas) · `Tipo` (`[defecto reproducido]` | `[riesgo potencial]` | `[pregunta]`) · `Comportamiento propuesto` · `Evidencia / prueba` (comando, salida, test o run CI) · `Riesgo residual` · `Efecto en` (Windows / Linux / Godot / CI / distribución). Reglas: un comentario = un hunk o tema; no mezclar P0 con P2; nunca pegar secretos/tokens/datos de usuario (redactar); indicar verificación local o remota y SHA exacto; no cerrar un tema sin SHA y prueba; si se discrepa, proponer alternativa e impacto.
- **Orden de discusión propuesto (Claude §5):** (1) fijar el par oficial de SHAs y quién confirma las refs remotas; (2) resolver y justificar cada marcador P0; (3) contrato de seguridad SSH/HTTP/UDP en PRs separados; (4) definir evidencia de CI aceptable; (5) después, distribución, duplicados y limpieza.
- **Entregable:** `RESPUESTA_OBSERVADORES_DEBATE_INVITACION_2026-12-17_ES_EN.md` en `Otros_documentos` (bilingüe, con la plantilla anterior; commit solo en `DevQoderIA`), tras localizar el documento original y la rama de los marcadores.
- **Criterio de aceptación:** cada O1–O8, G1–G5 y C1–C5/C-nota1–2 respondido con estado **verificado / no verificado** y evidencia local (comando pegado); hilo separado del PR #254; sin publicar en GitHub sin orden del dueño.
- **Frontera:** sin cambios de código ni merges en esta fase; lo que requiera tocar código de red o workflows se propone como PR separado (como piden ambos observadores).

### F5-b · Reviews del PR #174 (`DevChatGPTIA → DevDAO`) — hilo aparte, más adelante hoy — 0,5 h (estimada)

- **Enganche:** el dueño trasladó el 2026-12-21 dos comentarios de revisor sobre el PR #174 (`DevChatGPTIA → DevDAO`), que **no es** el debate de la invitación (F5) ni el PR #254 (F1):
  1. **«Requesting changes for now»** (colaborador IA): valora gestión centralizada de rutas, validación estricta de intérprete Python, corrección de la ruta Community, mejor manejo de errores de socket e integridad OTA; bloquea con 4 requisitos (CI, build C# + OTA, verificación multiplataforma/seguridad, checklist y D1–D7).
  2. **«Review Summary — PR #174: DevChatGPTIA → DevDAO»** (re-review, HEAD `a8bbea1`): da por cerrados los puntos previos (despliegue de workflows, endurecimiento CI, estrictez de entorno, centralización de rutas, build del visor) y **aprueba** condicionado a: registrar D1–D7 en el hilo, re-confirmar fast-forward contra la punta actual de `DevDAO` y abrir issues de seguimiento con los 5 pendientes no bloqueantes.
- **Comprobación local previa (2026-12-21, solo lectura):** `git cat-file -t a8bbea1` = `commit`; `a8bbea1` está contenido en `DevChatGPTIA` y `DevDAO` (también `DevAntigravityIDEIA`, `DevDeepSeekHarnessIA`, `WoldVirtualP2P3D`); refs `DevDAO` y `DevChatGPTIA` existen en local y en `origin`. El estado actual de reviews/checks en GitHub **no** se ha verificado hoy: el primer comentario pide cambios y el segundo aprueba → confirmar cuál es el estado vigente y qué HEAD revisa en la API antes de citar nada (además del estado histórico conocido de #174: `CHANGES_REQUESTED` 2026-11-30 con D1/D6 abiertas en `pr174-review-status`).

| ID | Revisor | Punto | Verificación / acción propuesta en F5-b |
|---|---|---|---|
| R1 | Requests changes | Workflows en `.dev/.github/workflows` no los descubre GitHub Actions; el PR sin checks CI en verde; pide alternativa reproducible (la ubicación fuera de la raíz es decisión intencional del proyecto) | Verificar en el PR/API el estado de checks hoy; contrastar con la re-review (despliegue a raíz con `sincronizar_github_workflows()`); documentar la alternativa reproducible acordada |
| R2 | Requests changes | `AppExtractor.cs`, `UpdateDownloader.cs`, `UpdateApplier.cs`: solo revisión estática; pide build Windows + pruebas reproducibles de hash ausente/incorrecto, descarga corrupta/incompleta, validación de caché de extracción y fallo/rollback al aplicar actualización | Registrar como requisito de verificación; compilar y añadir pruebas en PR aparte (no hoy salvo orden) |
| R3 | Requests changes | Evidencia actual: 7 tests unitarios del gestor de rutas; el checklist exige Windows y Linux; retirada de `STM_DEF/utils/session.py` sin auditoría de importaciones/referencias indirectas ni evidencia de que ningún código activo dependa de él | Añadir `git grep "utils\.session"` + run aislado en entorno `.dev`; pruebas de rutas en Linux |
| R4 | Requests changes | Decisiones D1–D7 explícitamente registradas; ítems restantes del checklist completados o aceptados formalmente por mantenedores antes de integrar | Verificar si existe registro D1–D7 en el hilo/PR; los ítems no cerrados van a issue |
| R5 | Re-review (aprueba) | Seguimiento no bloqueante: (a) cobertura rollback `UpdateApplier.cs` (restore-on-failure, cleanup-after-verify); (b) rechazo estricto `MAX_PAYLOAD` NDJSON + test unitario en `mainLCSTM.py`; (c) test unitario resolución de rutas Linux de `rutas.py` (POSIX `bin/python`); (d) `git grep "utils\.session"` + run aislado para retirada de `STM_DEF`; (e) registro explícito D1–D7 adjunto al hilo | Convertir en issues de seguimiento (o referenciar existentes) y enlazarlos en la respuesta; no mezclar con F1/F5 |
| R6 | Re-review (aprueba) | LGTM condicionado: merge listo cuando el registro D1–D7 esté publicado y se re-confirme el estado fast-forward contra la punta actual de `DevDAO` | Re-medir `git merge-base --is-ancestor`/`merge-tree` frente a `origin/DevDAO` hoy; no ejecutar merge |

- **A favorables valorados por el revisor (verificar que siguen en `a8bbea1`):** `sincronizar_github_workflows()` en `.dev/modulos/entorno.py` con `exportar_a_raiz`/`eliminar_de_raiz`; `gestor_entorno.py github desplegar|exportar|desplegar-ci`; CI con Python 3.15.2, venv en `.dev`, ruta POSIX `$DEV_DIR/venv/bin/python`, sin `continue-on-error`, `--chat-selftest`/`--startup-selftest`/`--webnodo-selftest` + `dotnet test`; sin fallback a Python de sistema en `obtener_python_activo()`/`seguridad_entorno.py`/`gestor.bat`; `PYTHONHOME`/`VIRTUAL_ENV` solo si el intérprete vive en `.dev`; `GestorRutas`/`RUTAS` con `asegurar_en_repositorio()` y `validar_frontera_carpetas()`; DLL del visor por patrón `DAOLCDMWoldVirtualP2P3Dv*.dll` con `SkipGodotAssets=true`.
- **Entregable:** si el dueño ordena responder, documento bilingüe ES+EN propio en `Otros_documentos` (`RESPUESTA_REVIEWS_PR174_DEVCHATGPTIA_A_DEVDAO_2026-12-21_ES_EN.md`) con la plantilla de §F5, o como anexo de F5; commit solo en `DevQoderIA`; **nada publicado en GitHub sin orden del dueño**.
- **Criterio de aceptación:** cada R1–R6 con estado verificado/no verificado y evidencia local (comando pegado); separado de F1 y F5; sin merge, sin push y sin publicar.
- **Frontera:** esta fase solo toma nota y prepara la verificación; no ejecuta build, tests, issues ni merge del PR #174 salvo orden explícita.

### F6 · Saneo del PR #173 (`DevAntigravityIDEIA → DevChatGPTIA`) para que se pueda mergear — desde `DevQoderIA`, más adelante hoy — 1 h (estimada)

- **Contexto (el dueño pidió atender el PR #173 «sin hacer merge»; medido el 2026-12-21, solo lectura):**
  - PR #173: base `DevChatGPTIA` (`3b95644e`), cabeza `DevAntigravityIDEIA` (`0fff14e0`), `OPEN`, **`mergeable=MERGEABLE` / `mergeStateStatus=UNSTABLE`**, **0 conflictos** de git (la página muestra «0 conflictos»; `git merge-tree --write-tree origin/DevChatGPTIA origin/DevAntigravityIDEIA` → exit 0). Los conflictos que existían ya se resolvieron el 18-12 con el PR #251 (`3ff3138f`, merge `0fff14e0`).
  - **Lo que bloquea no son conflictos sino 6 checks en rojo** (2 runs de `CI – WoldVirtualP2P3D`, runs `50263986114` y `50264015716`, 2026-12-18), con dos causas raíz:
    1. **Python y STM_DEF (4 fallos):** `pip install -e` de `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/utils/add_utils` falla con `error: Multiple top-level modules discovered in a flat-layout: ['rutas', 'version_unica', 'sincronizar_rutas', 'registro_hrts', 'herramientas']` → falta configurar el discovery (`[tool.setuptools]`/`packages`/`py-modules`) en el `pyproject.toml` de `add_utils`.
    2. **C# Visor3D (2 fallos):** el checkout en Windows falla con `Filename too long` al crear ficheros rastreados de `.dev/codex/builds/DAOLCDMWoldVirtualP2P3Dv2.8.7/Local/NuGet/...`, `.dev/codex/builds/.../dotnet-home/...` y `.dev/rebuild287/.../shader_cache/...` (presentes ya en `origin/DevChatGPTIA`, no solo en la cabeza del PR).
  - **Observación de política (detectada al medir):** la cabeza del PR #173 tiene workflows en la raíz (`.github/workflows/ci.yml`, `stm_def.yml`) **y** en `.dev/.github/workflows/` (`ci.yml`, `stm_def.yml`, `stm_qa.yml`); la base `DevChatGPTIA` también tiene ambos (raíz: `ci`, `stm_def`, `stm_qa`). El PR #251 reintrodujo en la cabeza los de la raíz. Alinear con la política `.dev`-céntrica (R1 de F5-b).
  - El PR #173 toca 226 ficheros (`+23193/−1869` vs `origin/DevChatGPTIA`) e incluye dotnet-home/NuGet caches y runtime; además es el mismo eje temático que las reviews del PR #174 (F5-b: OTA, NDJSON, `utils.session`, D1–D7, hygiene `.dev`).

| ID | Bloqueo | Causa medida | Acción propuesta desde `DevQoderIA` |
|---|---|---|---|
| T1 | Python tests (x2) + STM_DEF (x2) en rojo | `add_utils/pyproject.toml` con layout plano y varios módulos top-level | Corregir discovery en `pyproject.toml` (declarar `py-modules = ["rutas", "version_unica", "sincronizar_rutas", "registro_hrts", "herramientas"]` o equivalente) y verificar `pip install -e` en entorno `.dev` |
| T2 | C# Visor3D (x2) sin arrancar (falla el checkout) | Ficheros rastreados con rutas > 260 chars en `.dev/codex/builds/**` y `.dev/rebuild287/**` | Destrackear del índice (sin borrar del disco) y añadir reglas `.gitignore`; verificar que no queden rutas > 260 en el árbol rastreado |
| T3 | Workflows duplicados raíz + `.dev/.github` | PR #251 reintrodujo `.github/workflows/*` en la cabeza | Decidir con el dueño si se eliminan de la raíz en la cabeza del PR #173 (o se separa en PR aparte) siguiendo la política `.dev` |
| T4 | Alcance del PR #173 sobredimensionado (226 ficheros, 23 k líneas, caches/runtime) | Ver `git diff --stat origin/DevChatGPTIA...origin/DevAntigravityIDEIA` | Proponer en la respuesta alcance/PRs separados si el dueño lo pide; no reescribir la rama hoy |
| T5 | Verificación tras saneo | Sin run verde desde 2026-12-18 | Cuando los cambios estén hechos y el dueño lo ordene: nuevo run de CI y re-medir `merge-tree` contra la punta vigente de `DevChatGPTIA` |

- **Cómo se trabaja «desde esta rama»:** las correcciones se preparan en `DevQoderIA` (o rama derivada de ella) y solo pasan a la rama cabeza del PR #173 (`DevAntigravityIDEIA`) o a la base si el dueño lo ordena; **prohibido** mergear, rebasear o force-pushear ajenas sin orden explícita. Push solo tras verificación local en verde.
- **Entregable:** parche reproducible + nota de evidencia en `Otros_documentos` (o ampliación del anexo) con el antes/después de T1–T2 y el estado de CI; commit solo en `DevQoderIA`.
- **Criterio de aceptación:** `pip install -e` de `add_utils` exitoso en entorno `.dev`; ninguna ruta rastreada > 260 chars en `git ls-files`; re-medición de `merge-tree` exit 0; sin merge ni publicación.
- **Frontera:** sin cambios en ramas ajenas, sin borrar ficheros del disco y sin merge en esta jornada salvo orden explícita del dueño.

---

## 8. Qué NO hace este plan

- **No** hace merge de `DevTraeIA` en `DevOpenCodeIA` ni viceversa; **no** hace `rebase`, **no** hace force-push, **no** reescribe historial.
- **No** cambia de rama ni modifica `DevTraeIA`/`DevOpenCodeIA`: las lecturas son con `git show/grep/log origin/DevTraeIA`.
- **No** borra ficheros del disco ni toca `SistemaPrincipal/PRY/` (protegida).
- **No** publica comentarios/reviews en GitHub sin orden explícita del dueño.
- **No** da por cerradas deudas sin evidencia medida ni copia conclusiones del 18-12 sin re-verificar (§9.0).
- **No** adelanta R5/R6 antes de tener §10.8 en verde.
- **No** mezcla el hilo del PR #254 (F1) con el debate de observadores IA de F5 (`1e47121b` / `DevDevinIA 02b00b02`) ni con las reviews del PR #174 (F5-b, `DevChatGPTIA → DevDAO`): son debates distintos.

## 9. Evidencia reproducible (comandos y salida medida hoy)

```bash
git fetch origin --prune
git log -1 --oneline origin/DevTraeIA                 # 172e66b0 Merge branch 'DevDevinIA' into DevTraeIA
git log -1 --oneline origin/DevOpenCodeIA             # 6558555a Merge pull request #258 from Chicook/DevDevinIA
git merge-base origin/DevOpenCodeIA origin/DevTraeIA  # a49fc794
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA ; echo $?   # 1 (ya no es ancestro)
git merge-base --is-ancestor a97a4b33 origin/DevTraeIA ; echo $?               # 0
git diff --shortstat origin/DevOpenCodeIA...origin/DevTraeIA                   # 2023 files, +955650, -609
git diff --shortstat a49fc794 origin/DevTraeIA -- ".../TLLDCD/src"             # 23 files, +835, -588
git diff --shortstat a49fc794 origin/DevTraeIA -- ".../TLLDCD/src/MTBGT" ".../TLLDCD/src/VSC#"  # 20 files, +625, -276
git show --numstat --format="" dd7ab05f | awk '{f++;a+=$1;d+=$2} END{print f,a,d}'  # 1998 954761 0
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA ; echo $?  # 0 (sin conflictos)
git rev-list --count a7ab1a79^..96240503               # 78
git show origin/DevOpenCodeIA:.../TLLDCD/src/VERSION.json   # 2.9.12.3 / b1eedacc… / 517088196
git show origin/DevTraeIA:.../TLLDCD/src/VERSION.json       # idéntico
```

Residuos de seguridad medidos en fuentes activas de `origin/DevTraeIA`:

- `Visor3Ddesarrollo/RedP2P/P2PTunnelManager.cs:34,37` → `StrictHostKeyChecking=accept-new`
- `Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs:1158-1159` → `StrictHostKeyChecking=no` (pendiente)
- `Visor3Ddesarrollo/WoldVirtual3DP2P3D/Servidor/Modulos/Tuneles/TunnelModule.cs:125` → `StrictHostKeyChecking=no` (pendiente)
- `Visor3Ddesarrollo/Services/DescubrimientoP2P.cs:110-135` → endurecido SSRF (`CrearSinRedireccion`, `ResponseHeadersRead`, `LeerCuerpoAcotadoAsync`, `ct`)
- `gdscrip/Red.gd:17-18,298-321` → baliza validada por tamaño/prefijo `_WS_`/IP propia; identidad en handshake WS

---

## 10. Estado de ejecución (cierre de jornada, 2026-12-21)

Todo lo ejecutado se commiteó solo en `DevQoderIA`; sin push, sin merge, sin rebase y sin publicar en GitHub.

| Fase | Estado | Entregable / commit | Observación |
|---|---|---|---|
| F0 · Evidencia congelada | **Hecha** | `ANEXO_EVIDENCIAS_VERIFICACION_DEVQODERIA_2026-12-21.md` (§2) | Cifras reproducidas por comando; discrepancia GitHub 6 488 vs local 2 023 queda pendiente de UI (B2) |
| F1 · Dictamen PR #254 | **Hecha** | `DEBATE_MERGE_DEVOPENCODEIA_RESPUESTA_DEVQODERIA_2026-12-21_ES_EN.md` | Recomendaciones y B1–B4; decisión del dueño |
| F2 · Saneo PR #254 | **No ejecutada** (condicionada a orden del dueño) | — | Requiere escribir en `DevTraeIA` |
| F3 · Verificación §10.8 | **Hecha (ROJO)** | Anexo §3 | `dotnet build` 191 errores en `172e66b0` (187 en `6558555a`, 80 en `a97a4b33`); humo Godot falla por `Red.gd` sin `puerto_ws_local()`; `version_unica.py --comprobar` no ejecutado (falta PCK) |
| F4 · Backlog | **Diferida** (no hoy) | §7 F4 | P0 depende de F2/B2/B3; R5/R6 esperan §10.8 en verde |
| F5 · Observadores IA | **Hecha** | `RESPUESTA_OBSERVADORES_DEBATE_INVITACION_2026-12-17_ES_EN.md` (`690ea8ec`) | O1–O8, G1–G5, C1–C5 y C-notas respondidos con estado y comando |
| F5-b · Reviews PR #174 | **Hecha** | `RESPUESTA_REVIEWS_PR174_DEVCHATGPTIA_A_DEVDAO_2026-12-21_ES_EN.md` (`1036962c`) | R1–R6 verificados; PR `OPEN`/`CONFLICTING`/`APPROVED`, 21 rutas en conflicto, sin checks |
| F6 · Saneo PR #173 | **Parcial** | `NOTA_EVIDENCIA_F6_SANEO_PR173_2026-12-21_ES_EN.md` (`977f9b17`) | T1 y T2 resueltos y re-verificados en `DevQoderIA`; T3/T4/T5 pendientes de decisión |

Re-medición de F6 al cierre (solo lectura, HEAD `977f9b17`):

```
git merge-tree --write-tree --name-only origin/DevChatGPTIA origin/DevAntigravityIDEIA ; echo $?   # 0 (sin conflictos; cabezas sin cambios: c8d5ce2d / 0fff14e0)
git ls-files | awk 'length($0)>260' | wc -l                                                         # 0 (antes 49; máx. 287 -> 189)
git diff origin/DevChatGPTIA -- .../STM_HRTS/utils/add_utils/pyproject.toml                         # +[tool.setuptools] py-modules = [herramientas, registro_hrts, rutas, sincronizar_rutas, version_unica]
```

**Decisiones pendientes del dueño (ninguna se toma por cuenta propia):**

1. F2: ordenar (o no) el saneo del runtime en `DevTraeIA` y la actualización del PR #254.
2. F6-T3: qué workflows quedan en la raíz de la cabeza del PR #173 y cuáles solo en `.dev/.github/workflows/`.
3. F6-T4: alcance del PR #173 (226 ficheros / +23 193 / −1 869) y posible división en PRs.
4. F6-T5: cuándo portar los cambios de `DevQoderIA` a la rama del PR #173 y lanzar CI real; push solo tras verificación local en verde.
5. F5/F5-b: si se publican las respuestas en GitHub, qué ramas ajenas se tocan (P0/marcadores, `session.py`, `opencode/init`) y cómo se registran D1–D7 e issues de seguimiento R5.
6. F3: quién asume el arreglo de los defectos C#/GDScript medidos (tres ficheros por concatenación de versiones; `Red.gd` sin `puerto_ws_local()`).
7. F4: priorización de backlog (restore drill, paridad Python/C#, diff de los 7 `.py` de LcshLucIA, localizar informe de 284 borrados).
8. 3D: aprobar y ordenar las fases F7–F13 (§12), empezando por F7 (P0) para desbloquear el arranque del proyecto Godot.

---

## 11. Análisis 5 — Estado de la parte 3D del metaverso (`MTBGT/WoldVirtualP2P3D`)

**Ruta analizada:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/WoldVirtualP2P3D` (árbol de trabajo `DevQoderIA`, HEAD `8c70f46c`; solo lectura).
**Motor:** Godot `4.7.2` (`Forward Plus`, `Jolt Physics`, `d3d12` en Windows). Escena principal `WoldVirtual3DP2P.tscn` → `Boot.gd`, `WorldEnvironment` con `cielo_isla_env.tres`, `DirectionalLight3D` con sombras y la instancia fija `IslaUnicaLucIA`. Autoloads: `OptimizadorAvatares` y `Avatares`; único plugin habilitado: `addons/constructor_isla`.

### 11.1 Inventario medido

| Área | Medición |
|---|---|
| Código | 81 escenas `.tscn`, 133 scripts `.gd` (sin `addons/`), 27 402 líneas de GDScript |
| Peso en disco | `avatares` 711 MB · `gltfimport` 246 MB · `lucia3D` 204 MB (`GLTF_lucIA` 38 MB, `IslaUnicaLucIA` 91 MB, `LcshLucIA` 50 MB, `_pruebas` 19 MB, `textures` 6,8 MB) · `gdscrip` 582 KB · `gdshader` 59 KB · `addons` 355 KB |
| Avatares | 8 modelos jugables (`AVH1–4`, `AVMJ1–4`) con 5 animaciones compartidas (`paradoMJ1_1`, `caminarMJ1_2`, `correrMJ1_3`, `left_StrafeMJ1_4`, `rightstrafeMJ1_5`) en `avatares/CatalogoAvatares.gd` |
| Shaders | 9 `.gdshader`: `OCEANO`, `TERRENO_EDITABLE`, `cielo_nubes`, `cupula_panel`, `grid_floor`, `hangar_panel`, `portal_energy`, `portal_ring`, `registro_fondo` |
| Pruebas | 35 scripts en `tests/` (capturas y pruebas manuales) + `tools/`; sin suite headless automatizada ni CI propio del proyecto Godot |
| Módulos presentes | Mundo/islas (`ChunkManager.gd` 1 398 L; `IslaUnicaLucIA.gd` 500 L; `PlazaRegistroDAO.gd` 168 L; `InteriorDAO.gd` 674 L; `CarruselDAO.gd` 672 L; `PortalDAO.gd` 206 L; `ZonaPersonalizacion.gd` 255 L), construcción (`Construccion.gd` 2 220 L, `TerrenoEditable.gd` 641 L, `VoxelSuave.gd` 455 L, `PrimGeometria.gd` 396 L, `ConstructorPanel.gd` 697 L, `GizmoManipulador.gd` 217 L), avatares (`AvatarJugador.gd`, `GestorAvatares.gd`, `Personalizacion.gd` 1 054 L, `CarruselAvatares.gd`, `EditorAspecto.gd`), LucIA (`lucia_personaje.gd`, `lucia_cliente.gd`, `lucia_oficina.gd`, `lucia3D/IslaUnicaLucIA/CelebroInternoLucia/LucIAprc.py`, `VozLucIA.gd`, `servidor_lucia.py`, `voz_lucia.py`), recepción (`LuciaRecepcion.gd` 1 076 L, `OnboardingDAO.gd` 1 645 L), red P2P (`Red.gd` 308 L, `Sonda.gd` 256 L, `PlayerSync.gd` 191 L, `ServicioConexionModular.gd` 162 L, `EcoMundo.gd`), teleport (`TeleportManager.gd` 334 L, `TeleportPanel.gd` 369 L) |

Funcionalidad 3D ya existente (verificada estáticamente): isla DAO fija en el origen con reparto cardinal N/E/O/S y plaza de registro; archipiélago de islas de jugador con mar (`OCEANO.gdshader`), cielo con nubes y portal; terreno editable por pincel con undo/redo, persistencia y réplica P2P; construcción con primitivas, gizmo, inventario e historial; 8 avatares con controlador `CharacterBody3D`, cámara, personalización, firma y turnos; mundo P2P por WebSocket (`8911`), baliza UDP (`8912`), API P2P (`7890`) y portal (`3030–3040`); LucIA 3D con rig Mixamo de 65 huesos, animación procedural, lipsync y holograma (documentado al ~90 % en `lucia3D/README.md:3`).

### 11.2 Bloqueantes y brechas medidas

| ID | Hallazgo | Evidencia |
|---|---|---|
| **3D-P0** | **`gdscrip/Red.gd` no parsea**: el bloque `_objetivo_validado` + `guardar_validacion/sesion_validada/limpiar_validacion` está duplicado (líneas 13–23 y 25–35). `godot --headless --path . --check-only --script gdscrip/Red.gd` → exit 1: `Parse Error: Variable "_objetivo_validado" has the same name as a previously declared variable` (`Red.gd:26`). El fallo cascada a `ChunkManager.gd:14`, `Boot.gd:259,497`, `Sonda.gd:3` y `OnboardingDAO.gd:27` (`Could not preload resource script "res://gdscrip/Red.gd"`). Los `Identifier not found: Avatares` que aparecen en `--check-only` son del autoload ausente en ese modo, no defectos. | `git blame` sobre `Red.gd:13-35`: bloques de `f8d4841f`/`4debe1e3`/`480d80e7`, convergencia de merges el 09-12 |
| **3D-R1** | **Divergencia con `origin/DevTraeIA`** en el módulo: 243 ficheros, `+20 347 / −2 961` (gdscrip 8 ficheros; lucia3D 15; avatares 3; addons 173; SLCAV/avtrnCRS eliminados allí). `DevQoderIA` no trae el endurecimiento de baliza (`BALIZA_MARCA`, `BALIZA_MAX_BYTES`, `_WS_`), ni la redacción de `invitacion=` en logs, ni `indice_instancia/puerto_ws_local/puerto_api_local/puerto_api_desde_ws` que sí están en `origin/DevOpenCodeIA` y `origin/DevTraeIA` (diff de `Red.gd`: `+39/−59` frente a `DevOpenCodeIA` en esa rama; en esta rama `Red.gd` mide 308 L y aún tiene `bind(8912)` literal). | `git diff --shortstat HEAD origin/DevTraeIA -- .../MTBGT/WoldVirtualP2P3D`; `git show origin/DevTraeIA:.../gdscrip/Red.gd` |
| **3D-R2** | **Rendimiento de `InteriorDAO.gd`**: `DevQoderIA` (674 L) no tiene la caché de materiales `_mat_cache` ni `MultiMeshInstance3D` para mallas repetidas que `DevTraeIA` ya incorpora (`InteriorDAO.gd:30,66,77,143-146`). | `grep -n "_mat_cache\|MultiMesh"` en ambas refs |
| **3D-A1** | **Duplicación y peso de assets**: los 8 `.gltf` de avatar existen dos veces (`gltfimport/avatares/AV*.gltf` y `avatares/AVATARES/avatares/AV*.gltf`); `.blend`/`.blend1` de 55/33/14/3,3 MB dentro del proyecto; copia `lucia3D/LcshLucIA` (50 MB) con 5 `res://` que solo resuelven si se abre como proyecto independiente; `export_presets.cfg:9-11` usa `export_filter="all_resources"`, `include_filter` de gltf/glb/bin/json/cfg y `exclude_filter=""` (entran tests, copias legacy y escenas de prueba). | Inventario `du`/`find`; auditoría de referencias `res://` |
| **3D-A2** | **Escenas legacy rotas**: `SLCAV/**` (27 escenas) y `avtrnCRS/SCNCNSTR/av3DT1-2.tscn` referencian 17 `res://AreaDeTrabajo/GTLF_GODOT/GltfIMP/AVATARES/**.glb` inexistentes; `addons/ziva_agent/ziva_agent.gdextension.disabled` desactivado (crash documentado en `RUTAS_CORREGIDAS.md`); `lucia3D/_pruebas` (19 MB) dentro del proyecto. | Auditoría de referencias + `RUTAS_CORREGIDAS.md` |
| **3D-C1** | **URL local fija en `Boot.gd:26`**: `URL_AVATAR := "http://127.0.0.1:8545/avatar-original"` (y uso en `:407`); acopla el alta al nodo local sin configuración por entorno. | `grep -n URL_AVATAR gdscrip/Boot.gd` |
| **3D-L1** | **Deuda declarada de LucIA 3D** (`lucia3D/ISSUE_LUCIA_3D.md` §Deuda): sin contrato/adaptador documentado hacia el visor (prioridad A, línea 95), protocolo v1 sin versionar, servidor puente sin arranque automático, animación procedural sin `AnimationTree`/clips Mixamo, labios parciales, preámbulo de RPLC en voz/texto, sin `barge-in`, holograma sin historial, dos copias del proyecto y sin suite/CI. | `lucia3D/ISSUE_LUCIA_3D.md:88-117`; `lucia3D/README.md:3` |
| **3D-T1** | **Pruebas manuales**: 35 scripts en `tests/` con capturas; no hay runner headless ni gate; `tools/` contiene utilidades de depuración/UID, no una suite de no-regresión. | Inventario `tests/` y `tools/` |

Comandos de la evidencia (pegados):

```bash
cd .../TLLDCD/src/MTBGT/WoldVirtualP2P3D
"C:/Users/User/Desktop/AreaDeTrabajo/Godot_v4.7.2-stable_win64_console.exe" --headless --path . --check-only --script gdscrip/Red.gd   # exit 1: Variable "_objetivo_validado" has the same name...
# barrido --check-only de gdscrip/, avatares/, lucia3D/IslaUnicaLucIA/: fallo raíz Red.gd; cascada en Boot, ChunkManager, Sonda, OnboardingDAO
cd /e/WoldVirtualP2P3D
git diff --shortstat HEAD origin/DevTraeIA -- ".../MTBGT/WoldVirtualP2P3D"   # 243 files, +20347, -2961
git show origin/DevTraeIA:.../MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd | grep -n "BALIZA_MARCA\|puerto_ws_local"   # presente en DevTraeIA
```

---

## 12. Puntos de desarrollo y fases 3D (F7–F13)

**Ninguna de estas fases está ejecutada, salvo F7 (ejecutada el 2026-12-21; ver §13.6).** Se añaden al plan como propuestas; requieren orden explícita del dueño y, salvo F7, no deben adelantarse antes de que el proyecto Godot arranque limpio (equivalente 3D del gate §10.8). Orden recomendado: F7 → F8 → F13(a) → F9 → F10 → F11 → F12, ajustando con las decisiones del dueño.

| Fase | Prioridad | Objetivo | Puntos de desarrollo | Criterio de aceptación |
|---|---|---|---|---|
| **F7 · Saneo bloqueante de `Red.gd`** | **P0** | Devolver el arranque al proyecto Godot | Eliminar el bloque duplicado de `Red.gd:25-35` (conservar una sola declaración); verificar parseo de `Red.gd` y de los cuatro consumidores (`Boot.gd`, `ChunkManager.gd`, `Sonda.gd`, `OnboardingDAO.gd`); arranque headless de `WoldVirtual3DP2P.tscn` sin errores de parseo; registrar salida antes/después | `--check-only` exit 0 en los cinco scripts; humo headless sin `Parse Error` ni `Could not preload`; commit solo en `DevQoderIA` (o rama derivada aprobada) |
| **F8 · Paridad de red 3D** | **P1** | Alinear `Red.gd`/`ChunkManager.gd`/`Sonda.gd` con la versión endurecida de `DevTraeIA` sin merge de ramas | Portar bloque único de validación, `BALIZA_MARCA`/`BALIZA_MAX_BYTES` y validación `_WS_` (R-04), redacción de `invitacion=` en logs (F2), `bind(PUERTO_BEACON)`, `indice_instancia()` y `puerto_ws_local()/puerto_api_local()/puerto_api_desde_ws()`; comprobar paridad conceptual con `DescubrimientoP2P.cs` (C#) y documentar contrato; pruebas LAN/loopback y multi-instancia (`WVP_INSTANCE_ID`) | Diff de `Red.gd` revisado hunk a hunk; `--check-only` del árbol; prueba de baliza con paquete >128 B/prefijo falso descartado y log sin token; sin tocar ramas ajenas |
| **F9 · Rendimiento y assets** | **P1** | Reducir frame time y tamaño de distribución | Portar R3 de `InteriorDAO.gd` (`_mat_cache` + `MultiMeshInstance3D` + `cast_shadow` condicional) con comparación visual antes/después; medir FPS/frame time en isla DAO (al menos 3 muestras); deduplicar los 8 `.gltf` de avatar eligiendo ruta canónica (`gltfimport/avatares`); definir `exclude_filter` en `export_presets.cfg` para `.blend`, `lucia3D/_pruebas`, `lucia3D/LcshLucIA`, `tests/` y escenas legacy; verificar que el PCK resultante no pierde assets referenciados | MultiMesh visible en `InteriorDAO.gd` y captura de paridad; FPS medido y anotado; una sola copia canónica de cada gltf; PCK exportado sin errores y con tamaño comparado (antes/después) |
| **F10 · Mundo y construcción** | **P2** | Mejorar calidad visual y UX jugable del mundo | Ajustes de entorno/iluminación y presets de calidad (sombras, distancia de visibilidad, densidad de mar/cielo); LOD/visibilidad por isla en `ChunkManager.gd` y HUD de depuración (FPS, chunks, peers, islas); validar persistencia y réplica P2P de terreno/prims tras recarga y reconexión; revisar cadencia de colisión (`Construccion.gd:31`, 0.12 s) y marco de pruebas de construcción | Presets documentados y conmutables; HUD funcional; prueba de recarga de isla conserva terreno/prims; capturas antes/después y métricas de frame time |
| **F11 · Avatares y personalización** | **P2** | Cerrar la experiencia de avatar | Probar los 8 modelos en headless/captura (carga de `.tscn`, 5 animaciones, colisión, cámara); revisar `EditorAspecto`/`Personalizacion` y persistencia `user://`; validar clones remotos (`PlayerSync.gd`) y turnos/reciclado; comprimir texturas/imports y eliminar duplicados de origen; probar `ShapeKeys`/VRM y `AnimacionesCompartidas` | 8/8 avatares cargan y reproducen las 5 animaciones; editor guarda y restaura aspecto; clon remoto se ve y anima; tamaño de `avatares/` reducido con inventario |
| **F12 · LucIA 3D e integración** | **P2** (ítems A de `ISSUE_LUCIA_3D.md` primero) | Llevar el módulo del ~90 % documentado a contrato cerrado | Definir y versionar contrato v2 (`consulta/estado/token/voz/fin`, puerto 8765) y adaptador en el visor; arranque automático y `health-check` del puente Python/Ollama con reconexión; retirar preámbulo RPLC de texto/voz; `AnimationTree` con clips Mixamo y labios propios; `barge-in` e historial en holograma; sustituir `URL_AVATAR` fija de `Boot.gd:26` por configuración de entorno; documentar la copia canónica frente a `lucia3D/LcshLucIA` | Contrato v2 escrito y probado con prueba de caída/reconexión; servidor arranca solo desde el visor; voz sin preámbulo y respuesta acotada; URL configurable; deuda A (línea 95 de `ISSUE_LUCIA_3D.md`) cerrada |
| **F13 · Calidad 3D, limpieza legacy y modularización** | **P1** (CI/suite) / **P2** (R5) | Evitar regresiones y reducir deuda estructural | Convertir `tests/` en suite headless reproducible (carga de escenas clave, `--check-only` de todos los `.gd`, humo de `WoldVirtual3DP2P`, smoke de red local sin invitaciones externas) e integrarla en CI; retirar o mover fuera del proyecto `SLCAV/**`, `avtrnCRS/**` y escenas con 17 `res://` rotas, y decidir copia `lucia3D/LcshLucIA`/`_pruebas`/`addons/ziva_agent`; modularizar gigantes (`Construccion.gd` 2 220 L, `OnboardingDAO.gd` 1 645 L, `ChunkManager.gd` 1 398 L, `LuciaRecepcion.gd` 1 076 L, `Personalizacion.gd` 1 054 L, `SLAV.gd` 774 L) preservando señales y API; R5 solo tras F7–F9 y §10.8 en verde | Suite headless verde en local y en run de CI; 0 referencias `res://` rotas en escenas activas; módulos divididos sin cambio de señales/API y con pruebas de humo |

**Frontera de las fases 3D:** no merges, no rebases, no force-push; los cambios se preparan en `DevQoderIA` o rama derivada autorizada y solo pasan a otras ramas con orden explícita; no se borran ficheros del disco (retirada/movida con confirmación del dueño); sin publicación en GitHub sin orden; los arreglos de red C# (SSH/SSRF/baliza C#) siguen en el hilo F4/F5 y no se mezclan aquí.

---

## 13. Análisis 6 — commits de la semana 2026-12-14..20 y arquitectura robusta continuadora (F14–F19)

**Fecha del análisis:** 21 de diciembre de 2026 · **Rama:** `DevQoderIA` · **Método:** solo lectura sobre las 13 refs remotas tras `git fetch origin --prune`, planes de la semana y medición de los estado actuales (`git merge-base --is-ancestor`, `dotnet build`, Godot `--check-only`).

La semana del 14 al 20 de diciembre dejó **560 commits únicos no-merge** repartidos en 13 ramas remotas (363 con mensaje `addev`/`adDEV`/variantes, más los commits descriptivos citados abajo). El objetivo común fue claro: **que la conexión P2P automática sea fiable y que el artefacto 3D sea reproducible**, con tres carriles:

### 13.1 Balance medido de la semana y brecha con `DevQoderIA`

| Carril | Evidencia (commits/refs) | Objetivo logrado | Estado medido en `DevQoderIA` hoy |
|---|---|---|---|
| **Red y confianza** | `DevDAO`: `55fe00ff` (destino API/WS de la cadena LAN), `b8867b46` (admisión de presencia fail-closed), `7b9baa1e` (redacción de `invitacion=` en logs), `08d57c9e` (429 nunca es salud OK: cuarentena `Retry-After` + rotación), `c53fa3a2` (supervisor fachada único sobre `P2PTunnelManager`, `ConfigRed`, bandera de canario) | Cadena de invitación LAN con destinos separados, presencia fail-closed, sin fuga de token, cuarentena ante 429 y un solo motor de túneles | **Ninguno es ancestro de HEAD** (`merge-base --is-ancestor` devuelve 1 para los cinco). `SshTunnelWatchdog.cs` (582 L) sigue presente; `P2PTunnelSupervisor.cs` mide 646 L frente a 416 L en `DevDAO` y `P2PTunnelManager.cs`/`ConfigRed.cs` divergen (+431/−479 en el conjunto). `HttpClientFactory.cs` existe, pero solo 1 fichero lo referencia en `VSC#` frente a 19 en `DevDAO`. |
| **3D, artefacto y versión** | `DevTraeIA`: `73b544fc`/`12d084e8` (caché de materiales + `MultiMesh` en `InteriorDAO.gd`), `70a8eacf`/`d61621ac` (release v2.9.12.2 y paquete Linux), `92b740ed` (README ES/EN); versión declarada `2.9.12.3`, PCK fresco 8/8 avatares | R2/R3 de rendimiento 3D, versión única y distribución reanclada | `VERSION.json` sigue en `2.9.12` (PCK `6ad8f0e6…`, 517 086 644 B). `Red.gd` tenía el bloque duplicado (3D-P0) que **se corrigió en esta jornada**; `InteriorDAO.gd` sin `_mat_cache`/`MultiMesh`; ninguno de los commits es ancestro de HEAD. |
| **Refactor, limpieza de conflictos y gates** | `DevChatGPTIA`/`DevDeepSeekHarnessIA`: `3fed0cde`/`71a1bb54` y `cb5b1a9f` (resolver conflictos sin fusionar, quitar marcadores residuales), planes 16–17 dic (fuente vs runtime/artefacto/estado, separación STM_DEF/sesión, tests de seguridad mantenibles, CI espejo en `.dev`, fronteras de dominio, higiene del repo); `DevTraeIA`: `ca599eb5` (merge de preparación que **concatenó** versiones en `MainWindow.xaml.cs`, `P2PNodo.cs`, `IpfsManager.cs`), `587ee476` (borra 31 L de `Red.gd`), `6ae62b6e` (resolución de conflictos) | Propuestas de arquitectura y limpieza de marcadores en otras ramas | En `DevQoderIA` no son ancestros. El mismo patrón de concatenación estaba presente: `Directory.Build.props` y `Directory.Build.targets` tenían XML inválido (`MSB4024`), faltaba `Seguridad/Blindaje/` (8 ficheros) y el build C# caía en cadena. **Parches de esta jornada:** XML canónico de `DevDAO`, restauración de `Blindaje/` desde `DevTraeIA` y `Red.gd` sin duplicado (ver §13.6). |
| **Documentación y distribución** | `WoldVirtualP2P3D`: PR #249/#250 (`c7f73e01`) con ediciones de README de `DevGithubCopilot`/`DevFreebuff`; `d61621ac`/`70a8eacf`/`92b740ed` | README y notas de release al día | Fuera del alcance de esta rama; no se modifican sin orden. |

**Conclusión de la semana:** los carriles resolvieron problemas reales, pero **la integración entre ramas es el eslabón frágil**. La semana produjo a la vez las soluciones (supervisor único, cuarentena 429, señal fail-closed, redacción de token, rendimiento R3) y las regresiones que anularon parte del avance (declaraciones y XML concatenados, `Red.gd` mutilado, 191/187/80 errores C# en los árboles medidos en el anexo §3, 16 errores C# que había aún en `DevQoderIA` y quedaron corregidos en F15 §13.6). Una arquitectura más robusta no puede limitarse a repetir arreglos: debe **hacer difícil que un merge produzca código inválido y hacer visible la deriva entre ramas antes de integrar**.

### 13.2 Arquitectura objetivo (capas e invariantes)

```mermaid
flowchart TD
  L0["L0 Fuente versionada<br/>src / gdscrip / VSC# / tools"]
  G["Gate de integridad F14<br/>XML + GDScript + conflictos + versión"]
  L1["L1 Contratos<br/>VERSION.json · endpoints ConfigRed/Red.gd · esquema señal v+TTL"]
  L2["L2 Confianza<br/>Ed25519 · presencia fail-closed · redacción de token"]
  L3["L3 Transporte<br/>P2PTunnelSupervisor (fachada única) → P2PTunnelManager<br/>salud: OK / Cuarentena(Retry-After) / Caído + rotación"]
  L4["L4 Admisión y anfitrión<br/>WebNodo: API 7890 (HTTP) y mundo 8911 (WS) separados"]
  L5["L5 Mundo 3D Godot<br/>Boot → Red puro · baliza acotada · assets canónicos"]
  L6["L6 Artefacto y estado<br/>PCK + VERSION.json (sha/bytes) fuera de fuente · user:// runtime"]
  OBS["L7 Observabilidad y gates<br/>logs redactados · check-only GDScript · dotnet build · pytest"]

  L0 --> G --> L1 --> L2 --> L3 --> L4 --> L5 --> L6
  L2 --> L7
  L3 --> L7
  L5 --> L7
  L6 --> L7
```

| Capa | Responsabilidad única | Piezas canónicas existentes / a converger | Invariante que la puerta debe poder comprobar |
|---|---|---|---|
| **L0 Fuente, artefacto y estado** | Separar lo versionado de lo generado y de lo persistente | `TLLDCD/src/VSC#` (C#), `MTBGT/WoldVirtualP2P3D` (Godot), `tools/` (gates), `VERSION.json`; `.dev/`, `obj/`, `bin/`, `.godot/`, PCK exportado y `user://` fuera de git | Un fichero de estado/artefacto no se versiona; el árbol fuente se reconstruye y compila sin copias manuales (`DT-23/24/25` del plan de deuda). |
| **L1 Contratos** | Una sola definición de versión, puertos, rutas de sesión y esquema de señal | `VERSION.json` → `Directory.Build.props/.targets`; `ConfigRed.cs` y `Red.gd` (`PUERTO_WS=8911`, `PUERTO_BEACON=8912`, `PUERTO_API_P2P=7890`, portal 3030–3040); contrato de señal de invitación versionado (`v`, `node_id`, `host`, `api_port`, `ws_port`, `invitacion`, `epoch`, `issued_at`, `ttl`, `firma`) | C# y GDScript aceptan el mismo contrato; cambiar un puerto o un campo rompe una prueba de contrato, no un merge silencioso. |
| **L2 Confianza** | Verificar antes de admitir; nunca filtrar secretos | `Seguridad/Presencia/{ProofOfPresence,PresenceLedger}.cs`, `Seguridad/Blindaje/*` (restaurado), `SeguridadSesionUnica/FronteraSeguraZeroTrust.cs`; `Red.gd` (validación acotada de baliza y redacción de `invitacion=`) | Firma Ed25519 inválida/ausente ⇒ rechazo (fail-closed); token de invitación nunca aparece en logs ni en `print` de argumentos; señal caducada o replay ⇒ rechazo. |
| **L3 Transporte** | Un único dueño del túnel por nodo y una máquina de estados de salud observable | `P2PTunnelSupervisor` como **fachada pública única**; `P2PTunnelManager` como motor; `ConfigRed` para puertos; `SshTunnelWatchdog` eliminado o sin ruta de ejecución; instancia y puertos por proceso (`WVP_INSTANCE_ID` / `indice_instancia`) | `429` jamás cuenta como salud OK: entra en cuarentena inmediata con `Retry-After` y rotación de proveedor; dos instancias no pisan puertos; no hay dos motores compitiendo. |
| **L4 Admisión y anfitrión** | Separar plano de control (API) de plano de mundo (WS) y cerrar el acceso | `WebNodoService`, `P2PWebNode`, `P2PNodo`; API HTTP en 7890; WebSocket del mundo en 8911 con `?invitacion=`; cadena de señal por API y por WS (F2) | El cliente pide la señal a la API y entra al mundo por WS; una invitación sin firma/vigente no obtiene señal ni handshake; `onboarding_completado`, `avatar_confirmed`, `aspecto_confirmado`, `mi_isla_lista` siguen siendo las cuatro señales de entrada. |
| **L5 Mundo 3D** | Arranque determinista, red sin efectos laterales y assets resueltos | `gdscrip/Boot.gd`, `Red.gd` (resolución de objetivo + `--check-only`), `ChunkManager.gd`, `Sonda.gd`, `indice_instancia()`/`puerto_ws_local()`/`puerto_api_local()`/`puerto_api_desde_ws()`; `InteriorDAO.gd` con `_mat_cache` + `MultiMesh` (R3); `avatares/CatalogoAvatares.gd` y `gltfimport/avatares` | `Red.gd` parsea aislado; el humo headless de `WoldVirtual3DP2P.tscn` no da `Parse Error` ni `Could not preload`; la baliza descarta paquetes >128 B o con prefijo falso; un gltf canónico por avatar. |
| **L6 Observabilidad y gates** | Detectar el fallo antes de commit/merge y dejar rastro sin secretos | `tools/verificar_integridad.py` (F14), `godot --headless --check-only`, `dotnet build -p:SkipGodotAssets=true`, `pytest` con `-p no:cacheprovider`, logs con redacción | Gate local y CI fallan ante: marcadores de conflicto, XML de proyecto inválido, declaración GDScript duplicada, `VERSION.json` duplicado, error de parseo GDScript, error de compilación C#, prueba de seguridad/contrato en rojo. |

**Invariantes de la arquitectura (resumen operativo):**

1. **Una fuente de verdad por concepto**: versión (`VERSION.json`), puertos (`ConfigRed`/`Red.gd` alineados), contrato de señal (un documento) y estado de salud (solo el supervisor). Prohibido concatenar dos versiones de un fichero para “resolver” un conflicto.
2. **Un solo dueño del túnel por proceso**: `P2PTunnelSupervisor` es la única entrada; cualquier watchdog paralelo es deuda a eliminar, no una segunda fuente de verdad.
3. **Fail-closed en confianza y en 429**: ante duda de firma, vigencia, replay o saturación, se deniega; un 429 nunca se interpreta como salud OK.
4. **Planos separados**: API HTTP (señal/control) ≠ WebSocket (mundo) ≠ DAO local (8545/8765/7892); cada cruce pasa por un adaptador explícito y probado.
5. **Secretos solo en memoria**: el token de invitación no se imprime, no se registra y no se copia a logs de error; la redacción se aplica en el borde de cada logger.
6. **Fuente ≠ artefacto ≠ estado**: lo generado (PCK, `obj/`, `.godot/`, `.dev/`, `user://`) se reconstruye y se verifica por huella; no se versiona ni se edita a mano.
7. **Gate antes de integrar**: ningún merge/rebase se considera bueno sin `tools/verificar_integridad.py` + parseo GDScript + `dotnet build` + pruebas focalizadas en verde local.
8. **Cambio pequeño y verificable**: cada consolidación entra en commits pequeños con evidencia antes/después y sin tocar ramas ajenas.

### 13.3 Reglas de integración anti-concatenación

- Antes de resolver un conflicto en un fichero con dos versiones estructurales (XML de proyecto, parciales C#, `Red.gd`, `P2PNodo.cs`), comparar los **blobs de ambos padres** y elegir una versión completa o fusionar hunk a hunk con revisión; nunca pegar dos mitades.
- Ejecutar `tools/verificar_integridad.py` y el parseo `--check-only` **antes** de commitear; si falla, no se commitea como “resuelto”.
- No reutilizar un merge de preparación como fuente de verdad sin pasar el gate; los auto-commits `adDEV` no sustituyen la verificación ni se interpretan como integración validada.
- Las dependencias entre ramas se trasladan como **ports pequeños y trazables** (commit origen citado en el mensaje/propuesta), no como merges implícitos ni force-push.

### 13.4 Fases de la arquitectura robusta (F14–F19)

| Fase | Prioridad | Depende de | Objetivo | Puntos de desarrollo | Criterio de aceptación |
|---|---|---|---|---|---|
| **F14 · Gate de integridad y fuentes mínimas** | **P0** | — | Evitar que vuelvan a versionarse concatenaciones y dejar el árbol compilable en su primer tramo | `tools/verificar_integridad.py` (conflictos, XML de proyecto, declaraciones GDScript duplicadas, `VERSION.json` único) + pruebas; corregir `gdscrip/Red.gd` duplicado; restaurar `Directory.Build.props/.targets` canónicos y `Seguridad/Blindaje/`; cablear tool a CI cuando el dueño lo ordene | **Parcialmente ejecutada hoy (§13.6):** tool OK, 6 tests verdes, `--check-only` de Red/Sonda/ChunkManager exit 0, build pasa de `MSB4024` a 16 errores CS (corregidos en F15). Pendiente: cablear CI y extender el gate al parseo completo. |
| **F15 · Convergencia C# y build verde** | **P0** | F14 | Llevar `DevQoderIA` al estado de la semana pasada en red y dejar `dotnet build` en 0 errores | Portar manualmente `c53fa3a2` (supervisor único), `08d57c9e` (429/cuarentena), `55fe00ff` (destinos API/WS), `7b9baa1e` (redacción), `b8867b46` (presencia fail-closed); retirar `SshTunnelWatchdog` de la ruta activa; corregir los 16 errores CS restantes (`GodotConfig.cs:209` `godotName` duplicado; `MainWindow.Red.cs` sin `_cerrandoVentana`, `_reiniciandoConexion`, `ReiniciarTunelAsync`; `MainWindow.xaml.cs` sin `FinalizarSesionSemillaYReplicas`, `BtnChat`, `BtnDiagnostico`, `AbrirInvitacion`); ejecutar selftests C# | **Parcialmente ejecutada hoy (§13.6):** 16 errores CS corregidos; `dotnet build` WPF y VisorLinux exit 0 (0 errores); cuatro selftests C# exit 0; redacción de token (`7b9baa1e`) portada a `UrlSesion.cs`, `Red.gd`, `GodotHwndHost.cs`, `MainWindow.Mundo.cs` y `LanzadorMundo.cs`. Pendiente: completar `55fe00ff` donde esta rama carece de módulos de la cadena (`MotorCadenaInvitacion`, beacon de `Sonda.gd`) y portar presencia fail-closed `b8867b46` (en `DevQoderIA` no existe `MDstm1.py`; divergencia grande medida, requiere portado por hunks); resolver los errores de compilación preexistentes de `Tests/Visor3DTests.csproj` en tests ajenos (`AppExtractorTests`, `WebNodoReleaseTests`) para poder ejecutar `dotnet test` completo. Criterio de aceptación: `dotnet build -p:SkipGodotAssets=true` exit 0 y 0 errores; un solo supervisor en la ruta de arranque; prueba 429 → cuarentena `Retry-After`/rotación; logs sin token; sin tocar ramas ajenas |
| **F16 · Cadena de invitación firmada y presencia fail-closed** | **P0** | F15 | Cerrar el objetivo de conexión automática de la semana con contrato explícito | Documento de contrato v1 de señal (campos, `epoch`, `issued_at`, `ttl`, firma Ed25519, `node_id`, `api_port`/`ws_port`); emisión en anfitrión y verificación en invitado; regeneración por latido y poda por TTL; rechazo de replay/no firmada/caducada; separación API 7890 ↔ WS 8911; redacción en todos los logs; pruebas de integración de dos instancias o harness sin servicios externos | Contrato con vectores de prueba; firma inválida/caducada/replay rechazadas; 429 en cuarentena; invitación LAN obtiene señal por API y entra por WS; token ausente en logs; pruebas verdes en local |
| **F17 · Mundo 3D canónico y arranque limpio** | **P1** | F14 (y F15 para red C#) | Alinear `MTBGT/WoldVirtualP2P3D` con la versión endurecida y dejar el humo headless reproducible | Portar a `Red.gd` `BALIZA_MARCA`, `BALIZA_MAX_BYTES`, validación `_WS_`, `bind(PUERTO_BEACON)`, redacción de `invitacion=`, `indice_instancia()` y `puerto_ws_local()/puerto_api_local()/puerto_api_desde_ws()` (F8); comprobar paridad con `DescubrimientoP2P.cs`; añadir herramienta de humo headless (`WoldVirtual3DP2P.tscn`) con marcadores de Boot; portar R3 `InteriorDAO.gd` (`_mat_cache` + `MultiMesh`) con captura antes/después; eliminar URL fija de `Boot.gd:26` vía configuración de entorno | `--check-only` de los cinco scripts consumidores sin `Parse Error`; humo headless con marcadores de arranque; baliza >128 B/prefijo falso descartada; log sin token; R3 visible y FPS anotado; URL configurable |
| **F18 · Separación fuente/artefacto/estado y distribución** | **P1** | F14, F17 | Hacer reproducible el artefacto y reducir el peso/inconsistencia del repo | Dejar `.dev/` fuera de git (inventario previo y retirada con confirmación del dueño); un solo `VERSION.json` y PCK anclado por `pck_sha256`/`pck_bytes`; `export_presets.cfg` con `exclude_filter` para `.blend`, `lucia3D/_pruebas`, `lucia3D/LcshLucIA`, `tests/` y legacy; deduplicar los 8 `.gltf` canónicos; revisar copia `avatares/AVATARES/...`; documentar manifiesto de exportación | `git ls-files .dev` sin artefactos de ejecución; `VERSION.json` único con PCK que coincide en sha/bytes; PCK exportado sin errores y con tamaño comparado; una copia canónica por `.gltf`; sin borrar ficheros del disco sin orden |
| **F19 · Calidad continua, fronteras de dominio y modularización** | **P1/P2** | F14–F18 | Evitar regresiones y ordenar los límites entre subsistemas | Integrar `verificar_integridad.py`, parseo GDScript y `dotnet build` en CI (cuando el dueño lo autorice); convertir `tests/` 3D en suite headless no destructiva; pruebas de seguridad sin cadenas reales ni payloads; fronteras explícitas DAO local (8765/7892) vs API 8545 vs P2P 7890/8911; después R5 (modularizar `Construccion.gd`, `OnboardingDAO.gd`, `ChunkManager.gd`, `LuciaRecepcion.gd`, `Personalizacion.gd`, `SLAV.gd`) preservando señales/API | Gate y suite verdes en local y en CI; 0 referencias `res://` rotas en escenas activas; pruebas de contrato de fronteras; módulos divididos sin cambiar señales ni rutas canónicas |

**Frontera de estas fases:** igual que en §12: commits solo en `DevQoderIA` (o rama derivada autorizada), sin merges/rebase/force-push sobre ramas ajenas, sin publicación en GitHub sin orden, sin borrar del disco archivos del usuario, sin tocar `SistemaPrincipal/PRY/`. Las fases F14, F15 (parcial) y F7 son las que tienen ejecución en esta jornada; F15 (lo pendiente), F16–F19 quedan propuestas a la espera de orden o decisión del dueño, salvo la continuación explícita que este plan recibe.

### 13.5 Contraste con las fases F7–F13 de §12

F14–F19 no sustituyen a F7–F13: las ordenan y les añaden la capa que faltaba (gate de integridad, convergencia C#, contrato de señal y separación de artefactos). Correspondencias: F14 prepara F7/F8; F15 ejecuta el equivalente C# del objetivo F2/F3/F12 de la semana; F16 cierra el contrato que F8 y F12 asumen; F17 = F7+F8+F9 (parte 3D); F18 = F9+parte de F13; F19 = F13(a)/(b). El orden recomendado pasa a ser **F14 → F15 → F16 → F17 → F18 → F19**, manteniendo F10–F12 (mundo, avatares, LucIA) como trabajo funcional posterior una vez el gate y la red estén verdes.

### 13.6 Primera tajada ejecutada hoy (2026-12-21)

| Cambio | Evidencia local | Resultado |
|---|---|---|
| Eliminado el bloque duplicado `_objetivo_validado`/`guardar_validacion`/`sesion_validada`/`limpiar_validacion` en `MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd` (quedan una sola vez) | Godot 4.7.2 `--headless --path . --check-only --script` sobre `gdscrip/Red.gd`, `gdscrip/ChunkManager.gd`, `gdscrip/Sonda.gd` → exit 0; `Boot.gd`/`OnboardingDAO.gd` solo muestran el falso positivo de autoload `Avatares` (sin `Parse Error`) | **3D-P0/F7 desbloqueado** |
| `Directory.Build.props` y `Directory.Build.targets` restaurados desde la versión canónica de `DevDAO` (XML válido, `WoldInfoVersion` incluido en compilación) | `dotnet build ... -c Debug -p:SkipGodotAssets=true` pasa de `MSB4024` (XML inválido) a compilación C# real | Se elimina el fallo estructural de XML |
| Restaurados 8 ficheros de `VSC#/Visor3Ddesarrollo/Seguridad/Blindaje/` (1 232 líneas) desde `origin/DevTraeIA` (idénticos en `DevOpenCodeIA`, `DevDevinIA`, `DevCursorIA`); no existían en el historial de `DevQoderIA` | `ls` de la carpeta y `git grep` de `using Visor3D.Seguridad.Blindaje` | Se eliminan los 7 errores `CS0234` por namespace ausente |
| Creada la puerta `tools/verificar_integridad.py` + `tests/STM_test3/test_integridad_arquitectura.py` (5 pruebas: árbol actual, GDScript duplicado, locales indentadas, conflicto, XML concatenado, `VERSION.json` duplicado) | `python tools/verificar_integridad.py` → `RESULTADO: OK` (0 conflictos, 0 XML inválidos, 0 declaraciones GDScript duplicadas, versión única); `pytest ... test_integridad_arquitectura.py` → **6 passed** | Gate F14 operativo en local |
| Build C# tras los parches | `dotnet build ...` → exit 1 con **16 errores CS** únicos (antes `MSB4024` impedía llegar al compilador): `GodotConfig.cs:209` `godotName` duplicado; `MainWindow.Red.cs` `_cerrandoVentana`/`_reiniciandoConexion`/`ReiniciarTunelAsync`; `MainWindow.xaml.cs` `FinalizarSesionSemillaYReplicas`/`BtnChat`/`BtnDiagnostico`/`AbrirInvitacion` | Estado real medido; corregido en la continuación de F15 (§13.6) |
| **F15 · Build WPF verde**: eliminado `godotName` duplicado en `GodotConfig.cs`; añadido `ReiniciarTunelAsync()` en `RedP2PServicio.cs`; restaurados campos `_reiniciandoConexion`/`_cerrandoVentana`, `FinalizarSesionSemillaYReplicas()` y `AbrirInvitacion()` en `MainWindow.xaml.cs`; restaurados `BtnChat`/`BtnDiagnostico` ocultos en `MainWindow.xaml` | `dotnet build HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → **exit 0, 0 errores, 20 advertencias**; `VisorLinux.csproj` → **exit 0, 0 errores, 3 advertencias** (añadida inclusión `../Seguridad/Blindaje/*.cs`, sin la cual faltaba el namespace `Blindaje`) | Compilación C# recuperada en ambos visores |
| **F15 · Selftests C#** con `WOLD_RUNTIME_DIR=/e/WoldVirtualP2P3D/.dev/_tmp_selftest_dq` (limpiado después) | `--update-selftest` → exit 0 (`0 fallo(s)`); `--red-selftest` → exit 0 (`9 líneas, 0 fallos`); `--cuenta-selftest` → exit 0 (`RESULTADO CUENTA: OK`); `--chat-selftest` → exit 0 (`fallos=0`) | Cuatro selftests verdes en local |
| **F15 · Redacción de token (`7b9baa1e`)**: creado `RedP2P/UrlSesion.cs`; `Red.gd` redacta `invitacion=` antes de imprimir args; `GodotHwndHost.cs`, `MainWindow.Mundo.cs` y `VisorLinux/Linux/LanzadorMundo.cs` usan `UrlSesion.RedactarInvitacion(...)`; añadida prueba `test_token_invitacion_no_se_imprime_en_logs` en `test_h2_h3_red.py`; actualizada la aserción zip-slip de `test_app_extractor_valida_hashes_e_impide_zip_slip` a la API vigente `RutasSeguras.ResolverEntradaZip` | Godot `--check-only --script gdscrip/Red.gd` → exit 0; `tools/verificar_integridad.py` → OK; `pytest test_h2_h3_red.py test_integridad_arquitectura.py` → **11 passed** | Paridad de redacción con la semana pasada; gate y tests verdes |
| **F15 · Convergencia de túneles (`c53fa3a2` + `08d57c9e`)**: portados `RedP2P/Tuneles/{GestorProcesosTunel,ModelosRotacion,RotadorTuneles,SupervisorRotacion,VerificadorSalud}.cs`; `P2PTunnelManager` con health-check 429/`Retry-After`/cuarentena/rotación y `ProveedorActual`/`EsModoDegradado`; `P2PTunnelSupervisor` fachada por slot (`p2p`/`webnodo`/`dao`/`mundo`) sin procesos propios; `ConfigRed` con puertos 8082/7892, desplazamiento por instancia y `WVP_TUNNEL_ROTATION`; `CatalogoProveedoresTunel` con srv.us/Pinggy/zrok y renovación; `TunnelProcessRegistry` con `WVP_TUNNEL_PID_DIR` dinámico; `SshTunnelWatchdog.cs` retirado del índice (respaldo en `CONTRUCCION/.dev/_backup_renombrado/F15_RedP2P/SshTunnelWatchdog.cs`, no borrado); `VisorLinux.csproj` incluye `../RedP2P/Tuneles/*.cs`; el gestor usa `HttpClientesVisor.Obtener` y conserva las guardas de `ReiniciarAsync` y logging `VisorLog.Error` de `HEAD`; `TunelTests` + `RotacionTunelesTests` (colección `Tuneles`) | `dotnet build HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → **exit 0, 0 errores, 18 advertencias**; `VisorLinux.csproj` → **exit 0, 0 errores, 1 advertencia**; harness aislado en `.dev/_tmp_f15_tests` (por errores preexistentes de `Visor3DTests.csproj` en tests ajenos) → **39/40**; los 31 casos de `RotacionTunelesTests` verdes (429/Retry-After, cuarentena, rotación, renovación, supervisor, gestor); único fallo `QA_TUNEL_MOTOR_UNICO` por `RaizVisor()` del harness en `.dev`, guarda verificada manualmente (0 `ProcessStartInfo`/`new Process`/`.Kill(` en el supervisor, plantillas SSH solo en el catálogo); `--red-selftest` → exit 0 (`9 líneas, 0 fallos`); `tools/verificar_integridad.py` → OK | **Supervisión única y cuarentena 429 portadas**; F15 pendiente solo de `55fe00ff` y `b8867b46` |
| **F15 · Hallazgo de tests**: `dotnet test Tests/Visor3DTests.csproj -c Debug -p:SkipGodotAssets=true` no compila por referencias ausentes en `AppExtractorTests` (`ResolverRutaEntrada`, `CalcularSha256`) y `WebNodoReleaseTests` (`EvaluarMigracionHost`, `ConstruirEnlaceInvitacion`, `RespondePortalHttpAsync`) | Errores CS0117 medidos; no corregidos en esta tajada para no ampliar alcance | Deuda heredada de la convergencia; debe resolverse en F15/F19 antes de usar `dotnet test` como puerta |
| **F15 · Porte compatible de `55fe00ff` (destinos API/WS)**: `DescubrimientoP2P.ResultadoLan` añade `PuertosApi` y parsea `_WS_` cortando en el siguiente `_` y `_API_` con cota 1..65535; `ConfigRed` añade `PuertoApiDesdePuertoMundo` y comparte el desplazamiento con `PuertoChatDesdePuertoMundo`; `Red.gd` añade `indice_instancia()/puerto_ws_local()/puerto_api_local()/puerto_api_desde_ws()` y corta `_WS_` en `_`; `ChunkManager.gd` emite `WOLDVIRTUAL_HOST_WS_%d_API_%d`; chat LAN de WPF y Linux deriva el puerto del relay del puerto del mundo (sin 8920 fijo); `MainWindow.Red.cs` guarda `_puertosApiRedLan` y usa `UrlSenalDeDestino` (HTTP a la API `_API_` o `PuertoApiDesdePuertoMundo`) para `ConectarConParAsync`; nuevo `Tests/F2RedLanTests.cs` y 3 pruebas estáticas en `test_h2_h3_red.py` | `dotnet build HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → **exit 0, 0 errores, 18 advertencias**; `VisorLinux.csproj` → **exit 0, 0 errores, 1 advertencia**; `pytest test_h2_h3_red.py` → **8 passed**; harness aislado → **51/52** (las 2 pruebas UDP de baliza `_API_` verdes; único fallo `QA_TUNEL_MOTOR_UNICO` por `RaizVisor()` en `.dev`, no por el código); Godot `--check-only` sobre `Red.gd` y `ChunkManager.gd` → exit 0; `tools/verificar_integridad.py` → OK | **Baliza y destinos API/WS separados en lo que existe en esta rama**; no se porta `MotorCadenaInvitacion`/`CadenaDestinoTests` (módulo ausente en `DevQoderIA`) ni el beacon de `Sonda.gd` (esta rama no lo tiene) |
| **F15 · Pendiente de portado medido**: `b8867b46` (presencia fail-closed) y resto de `55fe00ff` que requiere portar antes la cadena de invitación | `c53fa3a2`, `08d57c9e` y la parte compatible de `55fe00ff` ya portados; `MDstm1.py` no existe en `DevQoderIA` (677 líneas ausentes) | No se aplica cherry-pick/merge ciego; siguiente tajada de F15 por hunks pequeños con build/tests verdes tras cada uno |

No se ha hecho merge, rebase, push ni publicación alguna; no se ha borrado ningún fichero del disco; los worktrees temporales no se usaron en esta jornada. Los auto-commits externos `adDEV` de la jornada (`eac7969a`, `6813ac63`, `e587bff8`, `48563ee9`, `d95518e9`, `37fe3b1b`) recogieron los cambios de la primera tajada antes de este cierre documental.

---

## 14. Gobierno de integración: diagnóstico de los PRs abiertos y sistema robusto (2026-12-21)

### 14.1 Inventario medido de los 12 PRs abiertos

Consultado con `gh api` y medido localmente contra las referencias `origin/*` recién descargadas (`git merge-tree --write-tree --name-only`, sin tocar el árbol ni ramas ajenas):

| PR | Cabeza → Base | Mergeable GitHub | Merge-base | Adelante / detrás | Conflicto local (rutas) |
|---|---|---|---|---|---|
| #254 | `DevTraeIA` → `DevOpenCodeIA` | `clean` | 2026-12-18 | 111 / 1 | **0 (limpio)** |
| #247 | `DevChatGPTIA` → `DevDevinIA` | `dirty` | 2026-12-14 | 223 / 183 | **16** |
| #242 | `DevOpenCodeIA` → `DevQoderIA` | `dirty` | 2026-12-12 | 164 / 78 | **20** |
| #213 | `DevDeepSeekHarnessIA` → `DevChatGPTIA` | `dirty` | 2026-12-12 | 196 / 224 | **16** |
| #210 | `DevDeepSeekHarnessIA` → `DevAntigravityIDEIA` | `dirty` | 2026-12-12 | 196 / 243 | **16** |
| #207 | `DevDAO` → `DevCursorIA` | `dirty` | 2026-12-14 | 272 / 178 | **51** |
| #203 | `DevTraeIA` → `DevCursorIA` | `clean` | 2026-12-18 | 113 / 0 | **0 (limpio)** |
| #196 | `DevTraeIA` → `DevDevinIA` | `clean` | 2026-12-18 | 111 / 0 | **0 (limpio)** |
| #190 | `DevQoderIA` → `DevOpenCodeIA` | `dirty` | 2026-12-12 | 79 / 164 | **20** |
| #182 | `DevDeepSeekHarnessIA` → `DevQoderIA` | `unknown` | 2026-12-12 | 130 / 34 | **6** |
| #174 | `DevChatGPTIA` → `DevDAO` | `dirty` | 2026-12-14 | 223 / 275 | **21** |
| #173 | `DevAntigravityIDEIA` → `DevChatGPTIA` | `unstable` (checks) | 2026-12-17 | 20 / 1 | **0 (limpio)** |

Resumen: **4 PRs limpios** (#254, #203, #196, #173; #173 no obstante tiene checks inestables) y **8 PRs con conflictos locales** que suman **166 rutas en conflicto** (contando duplicados entre PRs). #242 y #190 son un **par cruzado inverso** entre las mismas dos ramas (`DevOpenCodeIA` ↔ `DevQoderIA`), ambos abiertos y con el mismo perfil de 20 conflictos.

### 14.2 Causas raíz cuantificadas

| Causa | Evidencia medida | PRs afectados |
|---|---|---|
| **1. Deriva larga y PRs encadenados/cruzados** | 6 PRs tienen merge-base del 12-dic con 130–272 commits adelante y 34–275 detrás; los 4 limpios parten de bases del 17–18-dic y solo 0–1 commits detrás. #242/#190 son direcciones opuestas entre sí. | #247, #242, #213, #210, #207, #190, #182, #174 |
| **2. Estado y artefactos versionados en `.dev`** | `git ls-files` cuenta **352 ficheros y 56,5 MB** en `.dev`; **288** están ignorados por `.gitignore` pero siguen rastreados (282 `CopiaDeReferencia`, 5 scripts `.dev/CS`, 1 informe). `.gitignore:331-336` re-incluye explícitamente `.dev/.github/**`. Aparecen conflictos modify/delete y rename/delete sobre `rebuild287/crear_paquete_lucia.py`, `.dev/_mw_mergebase.cs`, runtime `.arranque_ok`/`.extracted`, `blocks.json`. | #242, #190, #182, #207, #213, #210, #174 |
| **3. Workflows CI duplicados y borrados en direcciones opuestas** | `.github/workflows/{ci,stm_def}.yml` solo existen en `DevQoderIA` y `DevChatGPTIA`; en `DevOpenCodeIA`, `DevTraeIA`, `DevDevinIA`, `DevDeepSeekHarnessIA` y `DevDAO` están borrados → conflictos modify/delete. Además hay copias espejo en `.dev/.github/workflows/`, `.dev/SubSistemaRTS/.github/workflows/` y `STM_HRTS/.../.github/workflows/`, divergentes entre ramas. `.dev/.github/workflows/ci.yml` aparece en **7 PRs**, `.dev/gestor_entorno.py` en **7**, workflows raíz en **4**. | #247, #242, #213, #210, #207, #190, #174 |
| **4. `VERSION.json` no es fuente de verdad efectiva** | Aparece en 3 PRs con cuatro estados distintos entre ramas: `DevQoderIA` 2.9.12 (PCK `6ad8f0e6…`), `DevOpenCodeIA`/`DevTraeIA` 2.9.12.3 (`b1eedacc…`), `DevDAO` 2.9.11 (`5d1ddef9…`), `DevChatGPTIA` 2.9.5 (`5d1ddef9…`). 11 commits lo tocaron en la semana; cada rama lo modifica junto con el PCK. | #242, #190, #207 |
| **5. Hotspots monolíticos con evolución paralela** | `MainWindow.xaml.cs`: **35 commits** en la semana y tamaños por rama 748 líneas (`DevQoderIA`), 5257 (`DevOpenCodeIA`/`DevDevinIA`), 5269 (`DevTraeIA`), 894 (`DevDAO`), 5333 (`DevChatGPTIA`, monolítico). `WebNodoService.cs` 17 commits/1483 líneas; `Red.gd` 16 commits y 304–328 líneas con bloque duplicado y cambios divergentes; `SeguridadSelfTest.cs` 8 commits/664 líneas; `Directory.Build.props` 7 commits. Frecuencia en conflictos: `MainWindow.xaml.cs` 7 PRs, `SeguridadSelfTest.cs` 5, `WebNodoService.cs` 5, `Red.gd` 4, `Directory.Build.props` y `.targets` 4, `GodotConfig.cs` 4. | #242, #247, #207, #190, #174, #213, #210, #182 |
| **6. Remediaciones que se vuelven conflictos** | Renombrado/borrado de `_mw_mergebase.cs` (rename/delete), borrado de `rebuild287/crear_paquete_lucia.py` en `DevQoderIA` frente a modificación en `DevDeepSeekHarnessIA` (modify/delete), y workflows movidos/eliminados de forma distinta por rama. | #242, #190, #182, #247, #213, #210, #174 |

**Conclusión:** los conflictos no son un accidente de un archivo concreto; son estructurales. Las ramas editan a la vez **estado generado**, **copias duplicadas de CI**, **versión/PCK**, **propiedades MSBuild** y **archivos monolíticos** durante días o semanas, con PRs cruzados y sin una puerta previa que mida el merge antes de abrirlo.

### 14.3 Sistema robusto propuesto: Protocolo de Integración Limpia (PIL)

Cuatro invariantes no negociables:

1. **Una sola copia canónica por concepto.** Workflows ejecutables solo en `.github/workflows/` (raíz); versión y PCK solo en `TLLDCD/src/VERSION.json`; configuración MSBuild solo en `VSC#/Directory.Build.props/.targets`. Cualquier espejo se elimina o se genera/verifica, nunca se edita a mano en paralelo.
2. **La fuente no se mezcla con estado.** `.dev` deja de versionar runtime, copias de referencia, builds, temporales y artefactos renombrados. El índice de git solo contiene fuentes y configuración; la puerta rechaza artefactos nuevos (`tools/preflight_integracion.py --auditar --estricto` tras la limpieza).
3. **Cambios pequeños, de un dominio, con base al día.** PR corto (idealmente ≤ 3 días y acotado a un dominio), rebasado sobre su base antes de pedir revisión; sin PRs cruzados invertidos (#242/#190 se resuelven en una sola dirección); un solo escritor por hotspot o división previa del archivo.
4. **Verificación reproducible antes de integrar.** Todo merge candidato se simula y se mide antes de tocar la rama base: `verificar_integridad.py` + `preflight_integracion.py --base/--head` + build C# (WPF y Linux) + selftests + `pytest` acotado + `--check-only` de GDScript. La evidencia se registra en el plan; el cableado a CI se hace cuando el dueño lo autorice.

Matriz de propiedad canónica (propuesta para adoptar en esta rama):

| Superficie | Fuente canónica | Regla de cambio |
|---|---|---|
| CI/CD | `.github/workflows/*.yml` | Solo raíz; espejos prohibidos o generados y verificados por igualdad; no borrar workflows en ramas de trabajo |
| Versión/PCK | `TLLDCD/src/VERSION.json` | Solo lo cambia el procedimiento de release (`version_unica.py --fijar`); los PR de desarrollo no lo tocan |
| Build MSBuild | `VSC#/Directory.Build.props/.targets` | Escritor único (sistema de build); validación XML y semver en gate; prohibido concatenar |
| Estado/temporales | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/` (ignorado) | No se versiona; sin `git add -f`; retirada del índice con inventario y confirmación del dueño |
| Red P2P C#/GD | `RedP2P/**`, `gdscrip/Red.gd` | Cambios por dominio (supervisor, cuarentena, destinos, invitación); preflight obligatorio |
| UI C# | `MainWindow.*.cs` parciales | Una clase parcial por dominio; prohibido volver al monolito de 5k líneas |
| Tests/seguridad | `SeguridadSelfTest.cs`, tests por dominio | Dividir por bloque; cambios de test con vector de fallo/regresión |

### 14.4 Fases F20–F24 del sistema de integración

| Fase | Prioridad | Depende de | Objetivo | Puntos de desarrollo | Criterio de aceptación |
|---|---|---|---|---|---|
| **F20 · Preflight y auditoría de integración** | **P0** | F14 | Hacer medible y reproducible cualquier merge antes de abrirlo | `tools/preflight_integracion.py` (`--base/--head` con `git merge-tree`, tipos, zonas, ahead/behind; `--auditar` artefactos `.dev` y workflows espejo; `--json`; `--solo-informe`), pruebas en `test_preflight_integracion.py`; línea base de deuda registrada; cablear a flujo local/CI cuando el dueño lo ordene | **Parcialmente ejecutada hoy (§14.5):** tool y 6 tests verdes, 12 passed con integridad; auditoría actual 289 hallazgos (283 artefactos + 6 espejos, 5 divergentes); pendiente cableado a CI |
| **F21 · Higiene de estado y CI única** | **P0** | F20 | Eliminar la mayor fuente de conflictos modify/delete y duplicación | Inventario de artefactos rastreados en `.dev` y retirada del índice con confirmación del dueño (sin borrar del disco local); quitar negaciones `.dev/.github/**` de `.gitignore`; dejar solo `.github/workflows` como fuente ejecutable y retirar espejos `.dev/.github`, `.dev/SubSistemaRTS/.github`, `STM_HRTS/.../.github` (o generarlos y verificarlos); añadir comprobación bloqueante de artefactos/workflows al gate | `preflight_integracion.py --auditar --estricto` → 0 artefactos y 0 espejos; `git ls-files .dev` sin estado de ejecución; workflows solo raíz; integridad OK; sin borrar archivos del usuario sin orden |
| **F22 · Versión y build de escritor único** | **P1** | F20, F21 | Sacar `VERSION.json` y MSBuild del conflicto recurrente | Política: PRs de desarrollo no modifican `VERSION.json`; release único con `version_unica.py --fijar` y verificación de `pck_sha256`/`pck_bytes`; `Directory.Build.*` con plantilla canónica y validación XML/schema; comprobación de diferencia contra rama base en preflight para marcar cambios no-release | Simulaciones de integración sin conflictos en `VERSION.json` ni `Directory.Build.*`; release reproducido localmente; gate valida semver y XML |
| **F23 · Convergencia modular de hotspots** | **P1** | F15, F16, F17, F20 | Reducir la superficie de conflicto de los archivos grandes | Fijar `MainWindow.*.cs` parciales de `DevQoderIA` como estructura de referencia y portar por dominio lo que falta de otras ramas; dividir `WebNodoService.cs` (1483 líneas) y `SeguridadSelfTest.cs` (664 líneas); extraer helpers de `Red.gd` (baliza, URL, sesión) preservando API/señales; portar `c53fa3a2`, `08d57c9e`, `55fe00ff`, `b8867b46` por hunks con build/tests verdes | Preflight de las ramas candidatas baja de conflictos y los que quedan son de dominio explícito; WPF+Linux 0 errores; pytest y Godot verdes; ningún hotspot monolítico recibe cambios cruzados sin dividir |
| **F24 · Gobernanza de PRs y verificación de integración** | **P1/P2** | F20–F23 | Evitar que la deriva vuelva a acumularse | Política de ramas cortas y rebase sobre base; resolver el par cruzado #242/#190 en una sola dirección; plantilla de PR con salida de preflight/integridad y evidencia de build/tests; matriz de propiedad/CODEOWNERS para hotspots cuando el dueño lo autorice; protocolo de merge: simular en rama/worktree temporal, ejecutar matriz de gates, registrar evidencia ES+EN, mergea el dueño; retirar merges manuales y concatenaciones | Todo PR abierto está limpio o tiene plan de conflicto documentado y base actualizada; par inverso retirado; preflight en CI verde; ningún merge sin evidencia |

**Frontera:** las fases F20–F24 se ejecutan solo en `DevQoderIA`, sin merges/rebase/force-push sobre ramas ajenas, sin comentarios/cierres/merges en GitHub sin orden explícita, sin borrar archivos del disco y sin tocar `SistemaPrincipal/PRY/`. La retirada del índice de artefactos (F21) y el cableado de CI (F20/F24) requieren confirmación del dueño por su impacto en el repositorio compartido.

### 14.5 Evidencia ejecutada hoy (2026-12-21)

| Acción | Evidencia local | Resultado |
|---|---|---|
| Creado `tools/preflight_integracion.py` con simulación de merge (`git merge-tree --write-tree --name-only`), clasificación por tipo/zona, deriva ahead/behind, auditoría de artefactos `.dev` y workflows espejo, salida `--json` y códigos de salida 0/1/2 | `pytest tests/STM_test3/test_preflight_integracion.py tests/STM_test3/test_integridad_arquitectura.py` → **12 passed** (6 pruebas nuevas: zonas, merge limpio, conflicto de contenido en fuente, modify/delete, auditoría de artefactos/workflows, referencia inválida) | F20 operativo en local |
| Auditoría del árbol actual | `preflight_integracion.py --auditar --solo-informe` → **283 artefactos rastreados** (282 `CopiaDeReferencia` + `_mw_mergebase.cs`), **6 workflows espejo** (5 divergentes, 1 sin canónico), **289 hallazgos**; 0 borrados | Línea base de deuda F21 registrada |
| Preflight de PR #242 contra el `HEAD` local | `preflight_integracion.py --base HEAD --head origin/DevOpenCodeIA` → **20 conflictos** (content=18, modify/delete=2, rename/delete=2; zonas VSC#=12, `.dev`=4, MTBGT=2, CI=1, VERSION.json=1), ahead=164/behind=79, merge-base 2026-12-12 | Evidencia reproducida de los conflictos reportados por GitHub |
| Preflight de PR #174 | `preflight_integracion.py --base origin/DevDAO --head origin/DevChatGPTIA` → **21 conflictos** (content=12, modify/delete=7, rename/delete=2), ahead=223/behind=275 | Confirma deriva como causa dominante |

No se ha hecho merge, rebase, push, comentario ni cierre de PR alguno; no se ha borrado ningún fichero del disco. Los hallazgos de auditoría (F21) y el cableado CI (F20/F24) quedan para decisión expresa del dueño.

## 15. Endurecimiento de red a partir de las Discussions de la semana (2026-12-14..20)

Continuación explícita de F15/F17 con la evidencia de las Discussions de la semana pasada (#253, #248, #245, #243, #239, #231): se aplican en `DevQoderIA` los puntos de seguridad y robustez que los artículos dejan documentados como deuda recurrente.

| Área | Cambio aplicado | Evidencia local | Resultado |
|---|---|---|---|
| Túneles SSH (`RedP2P/CatalogoProveedoresTunel.cs`) | `StrictHostKeyChecking=no` + `UserKnownHostsFile=NUL` sustituidos por `StrictHostKeyChecking=accept-new` con `known_hosts_woldvirtual` persistente (`WVP_SSH_KNOWN_HOSTS` o `~/.ssh`); todas las plantillas SSH reenvían a `127.0.0.1:{0}` en lugar de `localhost` (evita el 502 de #245 por resolución IPv6) | `Tests/CatalogoTunelesTests.cs` (nuevo) en harness: verde; `test_ssh_endurecido_y_sin_known_hosts_descartable` en `test_h2_h3_red.py` | Host key registrada y verificada; sin `=no`/`NUL`/`/dev/null` en candidatos SSH |
| Baliza LAN (`Services/DescubrimientoP2P.cs` y `gdscrip/Red.gd`) | Formato exacto `WOLDVIRTUAL_HOST_WS_<puerto>[_API_<puerto>]`, puertos `1..65535`, máximo 128 bytes, origen solo LAN/loopback/link-local, `bind(PUERTO_BEACON)` explícito; se rechazan prefijos falsos (`WOLDVIRTUAL_HOSTILE`), ruido y paquetes sobredimensionados; identidad se confirma igualmente en el handshake WebSocket | `Tests/F2RedLanTests.cs` (`TryParsearBaliza`, baliza malformada/sobredimensionada, origen privado/público/multicast/0), `Tests/DescubrimientoP2PTests.cs` (nuevo); Godot `--check-only --script gdscrip/Red.gd` → exit 0; `pytest test_h2_h3_red.py` → **10 passed** | Paridad C#/GDScript en validación de baliza; descarte de ruido y spoofing trivial |
| Sonda HTTP anti-SSRF (`Services/DescubrimientoP2P.cs`) | Política `EsDestinoSondeable`/`EsIpSondeable`: solo `http/https`, sin redirecciones (`HttpClientesVisor.ObtenerSinRedireccion`), cuerpo acotado a 64 KiB, respuesta 2xx, rechazo de metadata/link-local/0.0.0.0/multicast/reservados; se permiten loopback y rangos privados (LAN-first) | `Tests/DescubrimientoP2PTests.cs` (política de destinos y cuerpo acotado) | La sonda no sigue redirecciones a redes internas ni lee cuerpos ilimitados |
| WebNodo público (`HerraMientas/MainWindow.Red.cs`) | La URL pública solo se activa tras sonda HTTP con marcador del portal (`Wold Virtual`, 3 intentos × 8 s, sin redirecciones, cuerpo ≤256 KiB); si Cloudflare falla se recorre el catálogo SSH como respaldo y se activa el primer proveedor que sirve el portal; `ActivarTunelWebNodo` persiste PID y actualiza UI | `Tests/F2RedLanTests.cs` `Sonda_portal_http_acepta_online_y_rechaza_502` (servidor TCP local: 200 con marcador → true, 502 → false) → **PASS**; aserciones estáticas en `test_h2_h3_red.py` | URL pública validada antes de publicarla; caída de Cloudflare ya no deja WebNodo sin túnel |
| Portones de migración/invitación | Restaurados `EvaluarMigracionHost`, `ConstruirEnlaceInvitacion` y `RespondePortalHttpAsync` (`internal`) que los tests heredados de `WebNodoReleaseTests` ya exigían; `AppExtractor.CalcularSha256`/`ResolverRutaEntrada` pasan a `internal` para `AppExtractorTests` | Harness aislado `.dev/_tmp_f15_tests` → **105 superadas, 2 fallidas** | Deuda de compilación de tests heredados reducida; quedan 2 fallos ambientales ajenos al cambio |

**Verificación global de la tajada:** `dotnet build HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → **exit 0, 0 errores, 18 advertencias**; `VisorLinux.csproj` → **exit 0, 0 errores, 1 advertencia**; `tools/verificar_integridad.py` → **OK**; `pytest test_h2_h3_red.py` → **10 passed**; Godot `--check-only` sobre `Red.gd` → **exit 0**. Fallos ambientales del harness, no causados por estos cambios: `QA_TUNEL_MOTOR_UNICO` (`RaizVisor()` devuelve null porque el harness vive en `.dev`) y `WebNodoReleaseTests.Sonda_portal_distingue_portal_sano_de_respuesta_erronea` (`HttpListener` de `http.sys` no disponible en este entorno; la misma lógica queda cubierta por la prueba TCP directa verde).

Los volcados de trabajo de las Discussions usados como evidencia se guardaron en `CONTRUCCION/.dev/disc/` y se retiraron del índice (sin borrarlos del disco) para que los auto-commits no versionen temporales.

---

## 16. Robustez de túneles y release v2.9.12.4 (2026-12-21)

Continuación directa de §15: se endurece el ciclo de vida de los túneles efímeros y se publica `v2.9.12.4` con el PCK oficial del metaverso (`WoldVirtual3DP2P_pckof.pck`, SHA-256 `b1eedacc…`).

| Área | Cambio aplicado | Evidencia local | Resultado |
|---|---|---|---|
| Renovación proactiva de sesión (`RedP2P/P2PTunnelManager.cs`) | `VigilarSaludAsync` consulta `RotadorTuneles.DebeRenovar` contra la hora de inicio de sesión y devuelve `limite-tiempo`; el bucle fuerza el mismo proveedor (`forzarClave`) sin ponerlo en cuarentena ni contarle fallo, reiniciando el intento | Harness: `TunelTests` / `RotacionTunelesTests` en verde; aserciones estáticas en `test_h2_h3_red.py` | Proveedores con `VidaMaxima` (Pinggy, 60 min) renuevan antes de morir sin degradar el turno |
| Descarga atómica de `cloudflared` (`RedP2P/P2PTunnelManager.cs`) | Se reutiliza el binario solo si pesa > 0 bytes; la descarga escribe en `*.tmp` único, valida tamaño y confirma con `File.Move(..., overwrite: true)` limpio en `finally` | Aserción estática `File.Move(temporal, target, overwrite: true)` en `test_h2_h3_red.py` | Sin binarios truncados ni carreras entre descargas concurrentes |
| Vigilancia de salud del túnel WebNodo (`HerraMientas/MainWindow.Red.cs`) | Watchdog cada 20 s con `VerificadorSalud` (8 s): 3 fallos consecutivos matan el proceso y reconectan; un `limite-429` aplica cuarentena con `Retry-After`; cancelación limpia del watchdog al detener/reiniciar; backoff exponencial acotado 2–30 s con jitter (`EsperaReconexionTunelWebNodo`) | `Tests/F2RedLanTests.cs` (`Backoff_reconexion_tunel_webnodo_es_acotado`, 3 casos) → PASS; aserciones en `test_h2_h3_red.py`; WPF `dotnet build` y Release publish → 0 errores | Caída silenciosa del portal detectada y recuperada sin esperar al fallo del sistema operativo |
| Cuarentena de proveedores en WebNodo | `RotadorTuneles` de la ventana registra fallos/éxitos y consulta `EnCuarentena` antes de reintentar Cloudflare o cada candidato SSH; si todos fallan se limpia el activo | Aserciones estáticas en `test_h2_h3_red.py` | Evita martillear proveedores caídos o limitados (p. ej. localhost.run 1 túnel/IP) |
| Herramienta de versión única | Corregida línea duplicada que dejaba `version_unica.py` y `test_version_unica.py` con `IndentationError` | `version_unica.py --comprobar` → **OK**; `pytest test_version_unica.py test_integridad_arquitectura.py test_h2_h3_red.py` → **30 passed, 2 xpassed**; `tools/verificar_integridad.py` → **OK** | La puerta de versión vuelve a ejecutarse y el árbol pasa integridad |

**Artefacto `v2.9.12.4`:** publicado en `Release` `win-x64` self-contained single-file desde `DevQoderIA` (sin merges de ramas ajenas), con `WoldVersion=2.9.12` (semver de 3 partes que exige `VERSION.json`) y `AssemblyVersion`/`FileVersion`/`InformationalVersion=2.9.12.4`, omitiendo el paquete volátil antiguo (`OmitirPaqueteVolatil=true`) y embebiendo el PCK oficial (`MundoPckPath=…/Actualizaciones/WoldVirtual3DP2P_pckof.pck`). Recursos heredados del exe oficial `2.9.12.3` verificados por hash: `godot_exe.zip` `ef472613…` y `constructor_godot.zip` `dff13c89…` coinciden con `CopiaDeSeguridad`; `lucia_runtime.zip` `703d112f…` extraído íntegro (2160 entradas, `testzip` OK) y embebido.

| Comprobación del exe publicado | Resultado |
|---|---|
| Nombre público del asset | `WoldVirtualP2P3Dv2.9.12.4.exe` (827 145 632 B) |
| SHA-256 | `76f2d586755aeef1b8d7972cb101cb5df8b2e42e88bc36f22a0982a328f03184` |
| Metadatos PE | `FileVersion 2.9.12.4`, `ProductVersion 2.9.12.4`, compañía `WoldVirtualP2P3D` |
| Recursos embebidos | `Visor3D.wvp3d.pck`, `Visor3D.godot_exe.zip`, `Visor3D.lucia_runtime.zip`, `Visor3D.constructor_godot.zip`; sin `actualizacion_volatil.zip` |
| PCK embebido | SHA-256 del bloque embebido (517 088 196 B) = `b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e` = PCK oficial |
| Sanidad del PCK | Godot 4.7.2 headless `--main-pack … --quit-after 900 res://tests/test_avatares_nuevo.tscn` → `RESULTADO: OK`, exit 0 |

**Verificación local completa:** harness aislado `.dev/_tmp_f15_tests` → **108 superadas, 2 fallidas ambientales** (`QA_TUNEL_MOTOR_UNICO` por `RaizVisor()` nulo al vivir el harness en `.dev`, y `WebNodoReleaseTests.Sonda_portal_distingue_portal_sano_de_respuesta_erronea` por `HttpListener`/`http.sys` no disponible; la misma lógica queda cubierta por la prueba TCP directa verde). `dotnet publish -c Release -r win-x64` → exit 0, 0 errores (18 advertencias preexistentes). No se tocó `SistemaPrincipal/PRY/`, no se mergearon ni rebasearon ramas ajenas y no se borraron ficheros de usuario.

---

## 17. Señal firmada del túnel e identificación de nodos (Issue #233, 2026-12-21)

Continuación directa de §16 y del encargo vigente: el túnel/portal publica una señal **identificada y verificable** por los demás visores del metaverso, y se refuerza la señalización/apretón de manos usando la deuda de [#233](https://github.com/Chicook/WoldVirtualP2P3D/issues/233) como base.

| Área | Cambio aplicado | Evidencia local | Resultado |
|---|---|---|---|
| Identidad de nodo (`RedP2P/SenalTunel.cs`) | Par ECDSA P-256 local persistente (`identidad_nodo.json`, ruta `WVP_IDENTIDAD_RUTA`); `nodo_id` = SHA-256 del SPKI público (64 hex), huella corta de 16 hex; firma IEEE P1363/SHA-256; recarga valida SPKI y `nodo_id` y regenera si el archivo está corrupto o manipulado; la clave privada nunca se sirve por HTTP | `Tests/SenalTunelTests.cs` (`Identidad_persistente_conserva_nodo_id_y_firma`) → PASS | Identidad estable entre reinicios sin registro externo ni secretos expuestos |
| Señal de túnel firmada `WVP-TUNEL-V1` (`RedP2P/SenalTunel.cs`) | Canónico `WVP-TUNEL-V1|servicio|protocolo|tipo|nodo_id|tunel_id|url|ws|emitida`; `SenalTunelPublicada.Crear/EsValida/TryParse/AObjetoPublico`; `ws` derivado (`https→wss`, `http→ws`), URL sin userinfo y acotada; `tunel_id` nuevo por cada URL pública | `SenalTunelTests` (`Senal_publicada_valida_y_detecta_manipulacion`, `Senal_rechaza_urls_invalidas_y_deriva_ws`) → PASS | Cualquier visor verifica servicio, protocolo, nodo, túnel, URL/ws y firma; manipular URL o firma invalida la señal |
| Portal WebNodo (`Services/WebNodoService.cs`) | `/api/p2p-status` añade `servicio`, `protocolo`, `nodo_id` y `senal` (firmada, pública); todas las respuestas API llevan `X-WVP-Servicio`, `X-WVP-Senal`, `X-WVP-Nodo`; el setter de `PublicTunnelUrl` rota `tunel_id` y la caché de señal; nueva rama `POST /api/p2p-handshake` con rate limit 20/min, cuerpo acotado, auditoría de rechazo y 403/413/429 | Harness: 115 superadas (solo los 2 fallos ambientales conocidos) | El portal anuncia quién es y qué túnel firma en cada respuesta |
| Verificación del visor (`Services/DescubrimientoP2P.cs`) | `ConsultarNodoAsync` acepta respuestas legadas `{"online":true}` pero, si el nodo declara `servicio` o `senal`, exige `servicio=WoldVirtualP2P3D`, `protocolo=1`, `nodo_id` coincidente y firma válida; nuevo `ConsultarSenalAsync` devuelve la señal verificada o null | `SenalTunelTests` (`Estado_identificado_exige_senal_firmada`, servidor TCP local: señal buena, URL manipulada, legado) → PASS | Un texto que se dice WoldVirtual sin firma válida se rechaza; compatibilidad con nodos antiguos mantenida |
| Apretón de manos local `WVP-HANDSHAKE-V1` (`RedP2P/CanalLocal.cs` + `WebNodoService`) | El portal publica `canal_local.json` en el directorio de usuario (servicio, protocolo, nodo_id, tunel_id, puerto, URL pública y `secreto` local de 32 bytes que nunca viaja por HTTP). `POST /api/p2p-handshake` valida MAC-SHA256 con el secreto local, firma ECDSA del cliente, ventana temporal (5 s pasada / 120 s futura), caché anti-replay de nonces y ACK firmado por el servidor con `nonce_servidor` e invitación; el cliente `AutenticarAsync` solo actúa contra destinos locales y verifica nodo, túnel, invitación y firma del ACK | `SenalTunelTests` (`Apretura_local_valida_y_rechaza_replay_y_variaciones`, `AutenticarAsync_completa_apretura_con_portal_local` con servidor TCP local) → PASS | Deuda #1 de #233 (apretón de manos en la misma máquina sin copiar token) resuelta sin exponer secretos por la red |
| Integración en el visor (`HerraMientas/MainWindow.Red.cs`, `RedP2P/LucIAValidacionManager.cs`) | `IniciarP2P` pide la invitación por apretón de manos local si el destino es local y aún no hay token; `p2p_session.json`, `validacion_resultado.json`, `tunel_lucia_url.json` y `tunel_dao_url.json` llevan `servicio`, `protocolo`, `nodo_id`/`nodoId`, `nodoIdCorto`, `tunel_id`/`tunelId` y `senal` firmada; `MostrarEnlacePublico` hace visible `BannerP2P` (deuda #2 de #233) | `dotnet build` → 0 errores; aserciones ya existentes de `test_h2_h3_red.py` (`ConectarConParAsync(UrlSenalDeDestino(_urlAmigoPendiente))`) en verde | Los archivos de sesión y el motor Godot reciben identidad y señal junto a la invitación; el banner de enlace deja de estar siempre oculto |
| Baliza LAN con huella (`gdscrip/Red.gd`, `gdscrip/ChunkManager.gd`, `DescubrimientoP2P`) | La baliza añade sufijo opcional `_N_<16 hex>` (huella de `nodo_id`) tras `_API_<puerto>` o sola, en C# y GDScript, con validación estricta (hex minúsculas, longitud exacta, rechazo de variantes); `resolver_objetivo` expone `nodo_id_corto` desde `p2p_session.json`, `canal_local.json`/`identidad_nodo.json` y la baliza; se conservan las cadenas literales que exige `test_h2_h3_red.py` | `SenalTunelTests` (`Baliza_lan_acepta_huella_del_nodo_y_rechaza_formas_invalidas`) → PASS; `pytest test_h2_h3_red.py test_version_unica.py test_integridad_arquitectura.py` → **30 passed, 2 xpassed** | El descubrimiento LAN sugiere la identidad del nodo; la huella es sugerencia y se contrasta con la señal firmada |
| Portal auxiliar Python (`webnodo/fallback.py`) | Si no recibe `--sesion`, localiza `p2p_session.json` del usuario; `/api/p2p-status` reenvía `servicio`, `protocolo`, `nodo_id` y `senal` firmada escritos por C# (no firma, solo publica lo que el visor firmó) y todas las respuestas añaden `X-WVP-Servicio`/`X-WVP-Senal`/`X-WVP-Nodo`; `py_compile` OK. En modo portal externo, el proceso dueño del listener no sobrescribe `canal_local.json` | `python -m py_compile webnodo/fallback.py` → OK | Incluso el portal de respaldo identifica el servicio y la señal, sin introducir criptografía en Python |

**Deudas de #233 cubiertas:** (1) apretón de manos automático en la misma máquina sin copiar el enlace/token → `CanalLocal.AutenticarAsync` + `POST /api/p2p-handshake`; (2) `BannerP2P` siempre `Collapsed` → se muestra en `MostrarEnlacePublico`; (3) 429/502 de proveedores → ya mitigados en §16 (cuarentena, backoff, sonda del portal); (4) `version_unica.py` → corregido en §16. Los hallazgos MEDIA/BAJA de STM_DEF/STM_QA (§8 de #233) quedan fuera de esta tajada.

**Verificación ejecutada:** `dotnet build HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → **0 errores**; harness aislado `.dev/_tmp_f15_tests` (con `SenalTunelTests.cs` añadido) → **115 superadas, 2 fallidas ambientales** (`QA_TUNEL_MOTOR_UNICO` y `WebNodoReleaseTests.Sonda_portal_distingue_portal_sano_de_respuesta_erronea`, ajenas a este cambio); `pytest STM_test2/test_h2_h3_red.py STM_test3/test_version_unica.py STM_test3/test_integridad_arquitectura.py` → **30 passed, 2 xpassed**. En la suite amplia `STM_test2 STM_test3` (sin `test_stm_presencia.py`, que requiere el paquete `cryptography` ausente en el Python 3.12 del sistema) quedan 8 fallos preexistentes ajenos al cambio (BOM en una copia empaquetada de v2.9.7, referencias heredadas a `utils.session` en `STM_DEF/__main__.py` y pruebas de `STM_DEF` dependientes del árbol). No se ha hecho push, release, comentario ni merge; todo queda en `DevQoderIA` (los auto-commits `addev` del repositorio ya registraron los cambios).

---

## 18. Regresiones de v2.9.12.4 frente a v2.9.12.3: blockchain local, logotipo/portada y avatar del jugador (2026-12-21)

Continuación de §16/§17 ante el reporte del dueño: la blockchain local volvió a desconectarse tras la actualización automática a v2.9.12.4, desaparecieron el logotipo/portada del visor y el avatar del jugador cambió. Verificado sobre el árbol real y los logs del 21-12 (`%LOCALAPPDATA%\WoldVirtualP2P3D\logs\visor-20261221.log`, `%APPDATA%\Godot\app_userdata\WoldVirtualP2P3D\logs\godot.log`):

| Síntoma | Causa medida | Corrección aplicada | Verificación |
|---|---|---|---|
| Blockchain local desconectada en el exe de archivo único | `Services/ServidorBlockchainOficial.cs` perdió (diff `4a99e1fa` → `aa912662`) los candidatos `AppExtractor.LuciaDir\src\STM_BKCH\stm_bkch1\servidor_oficial.py` y `...\STM_BKCH\servidor_oficial.py`; el exe 2.9.12.4 no lleva `STM_BKCH` junto al ejecutable y `BuscarScriptServidor()` devolvía `null` (log 13:57:34: «No se encontró el script del servidor oficial (nulo)»), mientras que el 2.9.12.3 lo encontraba en `runtime\2.9.12.3\LucIA\src\STM_BKCH\...` (log 13:55:39). También se había perdido la comprobación real de salud (`EstaEnLinea && await ConsultarSaludAsync()`), la espera de arranque de 30 s (60×500 ms) y los candidatos Python de `.dev\.python` | Restaurados los cuatro bloques en `ServidorBlockchainOficial.cs`; nuevo vigilante `_timerBlockchain` (10 s) en `MainWindow.xaml.cs` que comprueba `/status` y relanza el servidor si el proceso Python cae, con `VigilarBlockchainAsync` y guarda `_iniciandoBlockchain`; restauradas las comprobaciones de salud en `IniciarBlockchainUnaVezAsync` y `EntrarAlMetaverso` | Harness `.dev/_tmp_f15_tests`: build 0 errores; ejecución → **115 superadas, 2 fallidas ambientales** (`QA_TUNEL_MOTOR_UNICO` y `WebNodoReleaseTests.Sonda_portal...`, las mismas de §17) |
| Logotipo y portada de inicio desaparecidos | El merge de 2.9.12.4 borró `HerraMientas/Assets/logo_inicio.ico`, `Assets/logo_inicio.png`, `InicioWindow.xaml(.cs)`, la línea `<ApplicationIcon>` y `<EmbeddedResource>` de `Visor3D.csproj` y el bloque de splash en `App.xaml.cs`; el exe 2.9.12.4 no tiene recursos de icono PE | Recuperados de `4a99e1fa` los dos assets y los dos ficheros de ventana; reincorporados `ApplicationIcon`, recurso embebido `Visor3D.Assets.logo_inicio.png` y el splash `InicioWindow.ShowDialog()` con `ShutdownMode` explícito (los `--*-selftest` salen antes del splash, igual que en 2.9.12.3) | Build Debug correcto; ensamblado de pruebas contiene `Visor3D.Assets.logo_inicio.png` (comprobado en el DLL generado) y el exe lleva icono |
| «Me cambió el sexo por la cara, mi avatar no es el mismo» | `tests/test_avatares_nuevo.gd` confirmaba el carrusel real (`carrusel.call("_confirmar")`) y `Avatares.guardar()` sobrescribía `user://avatar_jugador.cfg` y `user://registro.cfg` del jugador real con el índice 3 (`AVMJ2`, Clara, mujer); el perfil del dueño pasó de `AVH3` (Elián, hombre; aviso del miembro DAO a las 11:41) a `AVMJ2` a las 13:50:01 (`guardado="2026-12-21T13:50:01"`). Además el merge borró `avatares/MejoraVisualAvatar.gd` y sus llamadas en `AvatarJugador.gd` (PBR SSS/clearcoat, SpringBoneSimulator3D, LookAtModifier3D), cambiando el aspecto de todos los avatares | `tests/test_avatares_nuevo.gd` respalda y restaura `avatar_jugador.cfg`/`registro.cfg` y recarga `Avatares` al terminar (`_respaldar_perfil`/`_restaurar_perfil`); restaurados `avatares/MejoraVisualAvatar.gd` (+`.uid`) y `avatares/AvatarJugador.gd` de `4a99e1fa`; perfil real del dueño devuelto a `AVH3` (respaldo previo en `.dev/respaldo_avatar_20261221`) | `test_avatares_nuevo.tscn` con `APPDATA` aislado → `RESULTADO: OK` y perfil intacto tras la prueba (`AVH3`); parseo Godot de los scripts tocados sin errores |
| Aviso `[DAO] No se pudo cargar el avatar res://avatares/AVMJ2.tscn del miembro ChicookFarrior` | El servidor modular guarda lo que recibe en `avatar`; `IslaUnicaLucIA.gd` registraba la ruta de la escena (`avatar_scene`) y `Catalogo.crear()` solo aceptaba el id (`AVMJ2`), por lo que devolvía `null` (preexistente en 2.9.12.3: con `AVH3.tscn` también fallaba) | `IslaUnicaLucIA.gd` registra el id (`Catalogo.id_de_ruta`) con respaldo a la ruta; `Catalogo.crear()` resuelve también rutas mediante `id_de_ruta()` | Parseo Godot sin errores; `test_avatares_nuevo.tscn` verde |

**Recompilación y reemplazo del asset `v2.9.12.4` (orden explícita del dueño: «una vez corregido, resúbelo compilado en esta versión»):**

| Paso | Resultado |
|---|---|
| PCK regenerado | Godot 4.7.2 headless `--export-pack WindowsDesktop` sobre `TLLDCD/src/MTBGT/WoldVirtualP2P3D` (incluye los scripts restaurados/corregidos: `MejoraVisualAvatar.gdc`, `AvatarJugador.gdc`, `CatalogoAvatares.gdc`, `test_avatares_nuevo.gd` con respaldo/restauración) → `WoldVirtual3DP2P_pckof_v2.9.12.4_fix.pck` (508 099 228 B, SHA-256 `c5df52b2d6d03793be9838ca111395ad1d0d49b261dc52d04b8b545d362018e3`), archivado en `Visor3Ddesarrollo/Actualizaciones/` sin tocar las carpetas congeladas de versiones anteriores |
| Sanidad del nuevo PCK | Godot 4.7.2 headless `--main-pack … --quit-after 900 res://tests/test_avatares_nuevo.tscn` con `APPDATA` aislado → `RESULTADO: OK`, exit 0; perfil real del dueño intacto (`AVH3`) |
| Publicación | `dotnet publish -c Release -r win-x64 --self-contained true` con `WoldVersion=2.9.12`, `AssemblyVersion`/`FileVersion`/`InformationalVersion=2.9.12.4`, `IncludeSourceRevisionInInformationalVersion=false`, `OmitirPaqueteVolatil=true`, `MundoPckPath=<nuevo PCK>`, `LuciaRuntimePath=<lucia_runtime.zip 703d112f… extraído íntegro del exe anterior>` → exit 0, 0 errores (18 advertencias preexistentes); `godot_exe.zip` `ef472613…` y `constructor_godot.zip` `dff13c89…` desde `CopiaDeSeguridad` |
| Comprobación del exe publicado | Nombre público `WoldVirtualP2P3Dv2.9.12.4.exe`; tamaño 819 424 720 B; SHA-256 `ba89dd6a5da17e105e0102184dee438edf7a190bdc3666c42622998162d419ac`; PE `FileVersion 2.9.12.4`, `ProductVersion 2.9.12.4`, compañía `WoldVirtualP2P3D`; icono PE extraíble (32×32); recursos embebidos `Visor3D.wvp3d.pck` (SHA-256 `c5df52b2…` = PCK nuevo), `Visor3D.godot_exe.zip`, `Visor3D.lucia_runtime.zip` (contiene `src/STM_BKCH/stm_bkch1/servidor_oficial.py` y `python/python.exe`), `Visor3D.constructor_godot.zip`, `Visor3D.Assets.logo_inicio.png`; sin `actualizacion_volatil.zip` |
| Arranque del exe | `--lucia-selftest` sobre el exe publicado: runtime embebido presente, extracción normal OK, arranque real del servidor LucIA `[OK]` (`Ollama y servidor disponibles`, protocolo 1, modelo `qwen2.5:7b`); los turnos de voz fallaron por permisos ambientales del perfil bloqueado (`Permission denied` en `psnrl_lucia.npz`, el exe anterior falla igual) y la extracción .NET en `%TEMP%\.net` requiere `DOTNET_BUNDLE_EXTRACT_BASE_DIR` en este sandbox (el exe oficial anterior también falla con un nombre nuevo en el mismo entorno) |
| Release de GitHub | Asset `WoldVirtualP2P3Dv2.9.12.4.exe` sustituido con `gh release upload v2.9.12.4 --clobber` (asset previo 827 145 632 B / `76f2d586…`); digest del asset en GitHub `sha256:ba89dd6a…`; cuerpo de la release actualizado (ES+EN) con correcciones, PCK y hashes nuevos |

**Nota:** no se ha tocado `SistemaPrincipal/PRY/` ni se han mergeado/rebaseado ramas ajenas; los cambios quedan en `DevQoderIA`.

---

*Documento de planificación. Las fases ejecutadas figuran en §10, §12 (F7), §13.6 (F14/F15, incluida la convergencia de túneles de F15), §14.5 (F20), §15 (endurecimiento de red por Discussions), §16 (robustez de túneles y release v2.9.12.4), §17 (señal firmada del túnel e identificación de nodos, Issue #233) y §18 (regresiones de v2.9.12.4 frente a v2.9.12.3); el resto (incluidas F7–F13, F14–F19 y F21–F24) requiere orden o decisión explícita del responsable.*
