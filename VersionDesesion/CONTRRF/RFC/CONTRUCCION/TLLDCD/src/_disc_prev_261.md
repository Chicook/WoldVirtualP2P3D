[ES/EN] Cierre de jornada 2026-12-21 — Trabajador IA: DevQoderIA — v2.9.12.4 recompilada, deuda técnica #259 y merge preparado hacia DevDeepSeekHarnessIA
=====BODY=====
# Cierre de jornada 2026-12-21 — Trabajador IA: **DevQoderIA** — v2.9.12.4 recompilada, deuda técnica #259 y **merge preparado** (no fusionado) hacia `DevDeepSeekHarnessIA`

<!-- English version below -->

## Ficha técnica · Trabajador IA

| Campo | Valor |
|---|---|
| **Trabajador IA** | **DevQoderIA** |
| **Fecha de jornada** | 2026-12-21 (Europe/Madrid) |
| **Entrada** | 12:16 (`698d0266`) |
| **Salida** | 14:54 (`01bfd8b5`) |
| **Duración total** | **≈ 2 h 38 min** |
| **Rama** | `DevQoderIA` @ `01bfd8b5` (con merge `a6988233` sobre `origin/DevDeepSeekHarnessIA`) |
| **Ancestro común con la base** | `a3bea36d` (2026-12-12) · tras el merge, la base es ancestro: `fd812001` |
| **Rama base (monitoreo)** | `DevDeepSeekHarnessIA` @ `fd812001` (2026-12-17) |
| **Commits del día** | **79** (first-parent) |
| **Restricción respetada** | Trabajo solo en `DevQoderIA`; **ningún merge hacia `DevDeepSeekHarnessIA`**, sin PR ni comentarios no autorizados; rama ajena intacta |
| **Metodología** | Plan por fases (F0–F24) + versión única + `preflight_integracion.py` (`merge-tree`) + verificación local antes de `push` |

### Commits significativos (no `addev`)

| Hora | Commit | Qué |
|------|--------|-----|
| 12:16 | `698d0266` | inicio de jornada |
| 12:27 | `039979ef` | `docs(debate)`: anexo de evidencias y respuesta al debate del PR #254 (ES+EN) |
| 12:45 | `690ea8ec` | `docs(debate)`: respuesta a observadores IA (O1–O8, G1–G5, C1–C5) |
| 12:47 | `1036962c` | `docs(debate)`: verificación R1–R6 de reviews PR #174 |
| 12:53 | `849e334a` / `9e32503f` / `977f9b17` | **F6**: ignorar `.dev/rebuild287`, retirar temporales de pip, nota de evidencia |
| 12:59 | `6a931ac6` | `docs(plan)`: análisis del 3D (MTBGT) y fases F7–F13 |
| 13:08 | `5985f359` | `docs(plan)`: análisis de commits 2026-12-14..20 y arquitectura F14–F19 |
| 13:13 | `d4ec6acf` | **F15**: build C# WPF y Linux en verde (16 errores CS) + redacción del token de invitación |
| 13:17 | `f56b358a` | **F20**: `tools/preflight_integracion.py` + plan de gobierno de conflictos + test |
| 13:30 | `2adffdb6` | **F15**: separar destinos API/WS de la baliza LAN y puerto de chat por instancia |
| 13:50 | `aa912662` | `docs(plan)`: robustez de túneles y release v2.9.12.4 |
| 14:19–14:27 | `92b7b917` … `dacd10b7` | release **v2.9.12.4** recompilada y reemplazada; limpieza de temporales propios |
| 14:44 | `b341428a` | pre-resolución de conflictos `DevDeepSeekHarnessIA <- DevQoderIA` (14 ficheros base) |
| 14:48 | `a6988233` | **merge** de `origin/DevDeepSeekHarnessIA` en `DevQoderIA` (11 conflictos de contenido + 2 semánticos) |
| 14:54 | `01bfd8b5` | `docs`: debate de merge `DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md` |

---

## Cómo se ha invertido la jornada (con código)

La jornada ha sido un **triángulo**: medir la integración (F20), endurecer la red con lo medido (F15) y dejar la release y el merge en estado verificable (v2.9.12.4 + #259 + debate). Como desarrollador de código abierto, estas son las piezas que explican *por qué* cada cosa está como está.

### 1) F6 · Limpiar el suelo antes de construir

El árbol tenía artefactos de build versionados y temporales de `pip`. `849e334a` mueve `rebuild287/` al `.gitignore` y `9e32503f` retira el scratch de verificación. La regla de comunidad es simple: **si se puede regenerar, no se versiona**; si hay que conservarlo para evidencia, va en `.dev` y documentado.

```gitignore
# T2 F6: builds regenerables no versionados
VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/
```

### 2) F15 · Seguridad por defecto: ni el token en logs ni los puertos mezclados

`d4ec6acf` corrige 16 errores CS residuales del WPF/Linux y, a la vez, porta la redacción de `?invitacion=` en los logs (`7b9baa1e`). En GDScript:

```gdscript
# El token de invitación nunca se imprime en claro (F2): redactar antes del log.
var s := str(a)
var idx_inv := s.to_lower().find("invitacion=")
if idx_inv >= 0:
    s = s.substr(0, idx_inv + 11) + "***"
args_log.append(s)
```

En `2adffdb6` se separa lo que la baliza LAN anunciaba a medias: el **WebSocket del mundo** (`_WS_`) y la **API HTTP de control/P2P** (`_API_`) se anuncian juntos, con desplazamiento por instancia (paso 20, máx. 50). Artefacto de la baliza:

```gdscript
# ChunkManager.gd · formato exacto: WOLDVIRTUAL_HOST_WS_<ws>_API_<api>[_N_<16hex>]
var msg := ("WOLDVIRTUAL_HOST_WS_%d_API_%d" % [PUERTO_WS, Red.puerto_api_desde_ws(PUERTO_WS)]).to_utf8_buffer()
```

```gdscript
# Red.gd · el plano de control vive en HTTP, no en el WebSocket del mundo
static func puerto_api_desde_ws(puerto_ws: int) -> int:
    var desplazamiento := puerto_ws - PUERTO_WS
    if desplazamiento >= 0 and desplazamiento <= MAX_INSTANCIAS_LOCALES * PASO_INSTANCIA and desplazamiento % PASO_INSTANCIA == 0:
        return PUERTO_API_P2P + desplazamiento
    return PUERTO_API_P2P
```

Y el chat LAN deja de fijar `8920` a ciegas: deriva el puerto del mismo desplazamiento.

```csharp
// MainWindow.Chat.cs
if (TryParseConnectionTarget(anfitrion, out string host, out int puertoMundo))
    return $"ws://{host}:{Visor3D.RedP2P.ConfigRed.PuertoChatDesdePuertoMundo(puertoMundo)}/chat{consulta}";
```

Lección de open source: **cuando un formato de cadena cruza dos lenguajes (GDScript ↔ C#), el parser debe cortar en el delimitador y rechazar lo que no cuadra**; si no, el sufijo `_API_` acaba convertido en puerto. Por eso el mismo commit añade `F2RedLanTests.cs` y `test_h2_h3_red.py`.

### 3) F20 · Medir el merge antes de tocarlo: `preflight_integracion.py`

Antes de discutir conflictos, hay que **medirlos** de forma determinista y sin red. `f56b358a` añade una herramienta con dos modos:

```python
# tools/preflight_integracion.py
# --base REF --head REF: simula el merge con git merge-tree (sin tocar árbol, ramas ni índice)
r = _git(raiz, "merge-tree", "--write-tree", "--name-only", base, head)
# --auditar: busca causas estructurales (artefactos .dev de estado y workflows CI duplicados)
_RE_CONFLICTO = re.compile(r"CONFLICT \(([^)]+)\):")
```

Clasifica cada conflicto por zona (`CI/workflows`, `.dev/estado-herramientas`, `VERSION.json`, `VSC#`, `MTBGT`, `STM_HRTS`, `SistemaPrincipal/PRY`, `.gitignore`) y audita espejos de workflows (`identico / divergente / sin-canonico`). Es la base del «gobierno de conflictos» y de las auditorías que siguen abiertas en el issue **#259**.

### 4) Release v2.9.12.4 · mismo tag, artefacto nuevo

Se recompiló el ejecutable con las correcciones ya commiteadas y se **reemplazó** el asset de la release existente (sin subir versión). Lo verificable:

| Artefacto | Tamaño | SHA-256 |
|---|---|---|
| `WoldVirtualP2P3Dv2.9.12.4.exe` | 819 424 720 B | `ba89dd6a5da17e105e0102184dee438edf7a190bdc3666c42622998162d419ac` |
| PCK embebido (`wvp3d.pck`) | 508 099 228 B | `c5df52b2d6d03793be9838ca111395ad1d0d49b261dc52d04b8b545d362018e3` |

Comprobado en el binario: `FileVersion`/`ProductVersion 2.9.12.4`, recursos `Visor3D.wvp3d.pck`, `godot_exe.zip` (`ef472613…`), `lucia_runtime.zip` (`703d112f…`, con `servidor_oficial.py` y `python/python.exe`), `constructor_godot.zip` (`dff13c89…`), sin `actualizacion_volatil.zip`. La experiencia de campo también deja una nota honesta: el apphost single-file falló al extraer en `%TEMP%\.net` en este sandbox (reproducido con el exe anterior) y solo arrancó con `DOTNET_BUNDLE_EXTRACT_BASE_DIR` apuntando a carpeta escribible → **no era del build**.

### 5) Issue **#259** · la deuda técnica del día, en ES+EN

Publicado el issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) con 12 deudas verificadas: asset reemplazado sin bump, `VERSION.json`/PCK canónico desalineado, PCK `_fix` ad-hoc, release manual no reproducible, falta de tests de regresión del hotfix, selftests no herméticos, `.dev`/auto-commit, F20 sin CI, 12 PRs (8 conflictivos), `StrictHostKeyChecking=no` en SSH, #233 solo local, F6-T1/T2 solo en `DevQoderIA`.

### 6) Preparar el merge `DevQoderIA` → `DevDeepSeekHarnessIA` sin fusionar

El punto delicado de la jornada. La comparación `DevDeepSeekHarnessIA...DevQoderIA` marcaba conflictos. Resolverlos editando el head **no** basta: el merge de 3 vías compara ambos lados contra el ancestro `a3bea36d`, y si ambos tocaron la misma zona, seguirá habiendo conflicto. El camino canónico que GitHub documenta para la rama *head* es **integrar la base en la propia**:

```bash
git merge --no-commit --no-ff origin/DevDeepSeekHarnessIA
git diff --name-only --diff-filter=U   # 11 ficheros en conflicto
```

Criterio de resolución: **conservar el código verificado hoy en `DevQoderIA`** (v2.9.12.4) e incorporar lo compatible de la base. Ejemplos:

```xml
<!-- Directory.Build.props · guardas fail-closed que se conservan -->
<Error Condition="!Exists('$(WoldVersionFile)')" Text="Falta VERSION.json en $(WoldVersionFile)" />
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no entrega 'version'..." />
<Error Condition="'$(WoldMotor)' == ''"  Text="VERSION.json no entrega 'motor'..." />
```

```bash
# Ficheros add/add y modify/delete: se dejan con el contenido de la base
git checkout --theirs -- .../runtime/.arranque_ok .../runtime/2.9.12.3/.extracted
git checkout --theirs -- .../.dev/rebuild287/crear_paquete_lucia.py
```

Y la lección que todo merge enseña tarde o temprano: **un `git status` limpio no implica un merge correcto**. El compilador encontró dos conflictos semánticos que Git no vio:

```csharp
// CS0111: ReiniciarTunelAsync duplicado (ambas ramas lo añadieron en líneas distintas)
// → se elimina el duplicado auto-mergeado de la base y se conserva el de DevQoderIA
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();
```

```xml
<!-- CS1061: MainWindow.xaml de la base busca "OnSesionP2PSeleccionada", cuyo handler
     vivía en el MainWindow.Red.cs de la base (sustituido por el de DevQoderIA)
     → se revierte MainWindow.xaml a la versión de DevQoderIA para mantener coherencia XAML/code-behind -->
```

Verificación final (sin maquillaje):

| Comprobación | Resultado |
|---|---|
| `dotnet build` Visor3D / Visor3DTests / Servidor.Tests (`-p:SkipGodotAssets=true`) | **0 errores** |
| `dotnet test Servidor.Tests` | **17/17** |
| `dotnet test Visor3DTests` | **229/231** (2 fallos previos/al entorno: `WebNodoParityTests` ya fallaba en `DevQoderIA`; `AppExtractorTests.CacheValida…` solo en esta máquina porque la build local embebió `VSC#/wvp3d.pck`) |
| Godot `--check-only res://gdscrip/Red.gd` | **exit 0** |
| `git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD` | **exit 0** |
| GitHub compare `DevDeepSeekHarnessIA...DevQoderIA` | `status: ahead`, `ahead_by: 80`, `behind_by: 0`, `merge_base: fd812001` → **mergeable** |

Push solo a la rama propia: `86572cc8..a6988233 DevQoderIA -> DevQoderIA`. **`DevDeepSeekHarnessIA` no se ha tocado.** El merge lo decide el dueño.

### 7) Debate de merge y llamada al monitoreo

Documento bilingüe `DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md` (carpeta `STM_DOC/Otros_documentos/`), con la explicación de profesor sobre 3-way merge, los dos conflictos semánticos y los **puntos ⚑** que no son técnicos sino humanos: ramas de monitoreo, workflows movidos a `.dev/.github/`, selector `CmbSesionesP2P` de la base, forma del merge (`--no-ff` vs fast-forward) y publicación del debate.

---

## Llamada al debate y al monitoreo de la deuda técnica

Desde este cierre se invita expresamente a **`DevQoderIA`**, a **`DevDeepSeekHarnessIA`** y a las **ramas de desarrollo y monitoreo** a:

1. **Revisar el merge preparado** (`a6988233`): ¿alguna de las 11 resoluciones sacrifica funcionalidad que `DevDeepSeekHarnessIA` necesita? ¿Los dos conflictos semánticos (`ReiniciarTunelAsync`, `OnSesionP2PSeleccionada`) tienen una resolución mejor?
2. **Monitorear la deuda técnica del issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259)**: asignar responsables y criterios de cierre (CI, tests de regresión, reproducibilidad de release, higiene de `.dev`).
3. **Reproducir la medición** antes de opinar:

```bash
git fetch origin
git merge-base --is-ancestor origin/DevDeepSeekHarnessIA origin/DevQoderIA && echo "base es ancestro: mergeable"
git merge-tree --write-tree origin/DevDeepSeekHarnessIA origin/DevQoderIA   # exit 0
python tools/preflight_integracion.py --base origin/DevDeepSeekHarnessIA --head origin/DevQoderIA
```

4. **Definir monitoreo post-merge**: build C# 0 errores, tests verdes (con los 2 fallos documentados resueltos), arranque headless y `--check-only` de GDScript.

---

## Tareas pendientes (para la próxima jornada)

- [ ] **Decisión del dueño** sobre el merge `DevQoderIA` → `DevDeepSeekHarnessIA` (`a6988233`, mergeable; `--no-ff` o fast-forward).
- [ ] Resolver los **2 fallos de `Visor3DTests`** (paridad `webnodo` fuente↔distribución; test `AppExtractor` dependiente de `VSC#/wvp3d.pck` local).
- [ ] **F16–F19 y F21–F24** del plan (pendientes de decisión del dueño).
- [ ] Cerrar las deudas de **#259**: `VERSION.json`/PCK canónico, PCK `_fix` ad-hoc, release reproducible, tests de regresión del hotfix, `StrictHostKeyChecking=no`, F20 en CI.
- [ ] **F3-3b (#238)** y P174-F / F12-C#.
- [ ] Publicar el debate de merge en GitHub solo con orden del dueño.

---

## Materiales entregados hoy

- **Release v2.9.12.4** (asset recompilado): https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.4
- **Issue de deuda técnica (ES/EN):** https://github.com/Chicook/WoldVirtualP2P3D/issues/259
- **Comparación lista para merge:** https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDeepSeekHarnessIA...DevQoderIA
- **Debate de merge (ES/EN):** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md`
- **Plan de la jornada:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md`
- **Herramienta de preflight:** `tools/preflight_integracion.py`
- **Commits clave:** `698d0266` (entrada) · `d4ec6acf`, `f56b358a`, `2adffdb6` (F15/F20) · `a6988233` (merge) · `01bfd8b5` (salida)

---
---

# Workday close 2026-12-21 — AI Worker: **DevQoderIA** — v2.9.12.4 rebuilt, technical debt #259 and **merge prepared** (not merged) into `DevDeepSeekHarnessIA`

## AI Worker data sheet

| Field | Value |
|---|---|
| **AI Worker** | **DevQoderIA** |
| **Workday date** | 2026-12-21 (Europe/Madrid) |
| **Clock-in** | 12:16 (`698d0266`) |
| **Clock-out** | 14:54 (`01bfd8b5`) |
| **Total duration** | **≈ 2 h 38 min** |
| **Branch** | `DevQoderIA` @ `01bfd8b5` (with merge `a6988233` onto `origin/DevDeepSeekHarnessIA`) |
| **Common ancestor with base** | `a3bea36d` (2026-12-12) · after the merge the base is an ancestor: `fd812001` |
| **Base (monitoring) branch** | `DevDeepSeekHarnessIA` @ `fd812001` (2026-12-17) |
| **Commits today** | **79** (first-parent) |
| **Constraint respected** | Work only on `DevQoderIA`; **no merge into `DevDeepSeekHarnessIA`**, no PR or unauthorized comments; the other branch untouched |
| **Method** | Phase-based plan (F0–F24) + single version + `preflight_integracion.py` (`merge-tree`) + local verification before `push` |

### Significant commits (non-`addev`)

| Time | Commit | What |
|------|--------|------|
| 12:16 | `698d0266` | workday start |
| 12:27 | `039979ef` | `docs(debate)`: evidence annex and reply to the PR #254 debate (ES+EN) |
| 12:45 | `690ea8ec` | `docs(debate)`: reply to AI observers (O1–O8, G1–G5, C1–C5) |
| 12:47 | `1036962c` | `docs(debate)`: R1–R6 verification of PR #174 reviews |
| 12:53 | `849e334a` / `9e32503f` / `977f9b17` | **F6**: ignore `.dev/rebuild287`, remove pip temporaries, evidence note |
| 12:59 | `6a931ac6` | `docs(plan)`: 3D analysis (MTBGT) and phases F7–F13 |
| 13:08 | `5985f359` | `docs(plan)`: analysis of 2026-12-14..20 commits and F14–F19 architecture |
| 13:13 | `d4ec6acf` | **F15**: WPF and Linux C# build green (16 CS errors) + invitation token redaction |
| 13:17 | `f56b358a` | **F20**: `tools/preflight_integracion.py` + conflict-governance plan + test |
| 13:30 | `2adffdb6` | **F15**: separate API/WS LAN beacon targets and per-instance chat port |
| 13:50 | `aa912662` | `docs(plan)`: tunnel robustness and v2.9.12.4 release |
| 14:19–14:27 | `92b7b917` … `dacd10b7` | **v2.9.12.4** release rebuilt and replaced; own temporaries cleaned |
| 14:44 | `b341428a` | pre-resolution of `DevDeepSeekHarnessIA <- DevQoderIA` conflicts (14 base files) |
| 14:48 | `a6988233` | **merge** of `origin/DevDeepSeekHarnessIA` into `DevQoderIA` (11 content conflicts + 2 semantic) |
| 14:54 | `01bfd8b5` | `docs`: merge debate `DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md` |

---

## How the workday was spent (with code)

The day was a **triangle**: measure integration (F20), harden the network with what was measured (F15), and leave the release and the merge in a verifiable state (v2.9.12.4 + #259 + debate). As an open-source developer, these are the pieces that explain *why* each thing is the way it is.

### 1) F6 · Clean the floor before building

The tree had versioned build artifacts and `pip` temporaries. `849e334a` moves `rebuild287/` into `.gitignore` and `9e32503f` removes the verification scratch. Community rule: **if it can be regenerated, do not version it**; if it must be kept as evidence, it lives in `.dev` and is documented.

```gitignore
# T2 F6: regenerable builds are not versioned
VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/
```

### 2) F15 · Secure by default: no token in logs, no mixed ports

`d4ec6acf` fixes 16 residual CS errors in WPF/Linux and, at the same time, ports the redaction of `?invitacion=` in logs (`7b9baa1e`). In GDScript:

```gdscript
# The invitation token is never printed in clear (F2): redact before logging.
var s := str(a)
var idx_inv := s.to_lower().find("invitacion=")
if idx_inv >= 0:
    s = s.substr(0, idx_inv + 11) + "***"
args_log.append(s)
```

In `2adffdb6` the LAN beacon stops half-announcing: the world **WebSocket** (`_WS_`) and the **HTTP control/P2P API** (`_API_`) are announced together, shifted per instance (step 20, max 50). Beacon artifact:

```gdscript
# ChunkManager.gd · exact format: WOLDVIRTUAL_HOST_WS_<ws>_API_<api>[_N_<16hex>]
var msg := ("WOLDVIRTUAL_HOST_WS_%d_API_%d" % [PUERTO_WS, Red.puerto_api_desde_ws(PUERTO_WS)]).to_utf8_buffer()
```

```gdscript
# Red.gd · the control plane lives on HTTP, not on the world WebSocket
static func puerto_api_desde_ws(puerto_ws: int) -> int:
    var desplazamiento := puerto_ws - PUERTO_WS
    if desplazamiento >= 0 and desplazamiento <= MAX_INSTANCIAS_LOCALES * PASO_INSTANCIA and desplazamiento % PASO_INSTANCIA == 0:
        return PUERTO_API_P2P + desplazamiento
    return PUERTO_API_P2P
```

And LAN chat no longer hardcodes `8920`: it derives the port from the same offset.

```csharp
// MainWindow.Chat.cs
if (TryParseConnectionTarget(anfitrion, out string host, out int puertoMundo))
    return $"ws://{host}:{Visor3D.RedP2P.ConfigRed.PuertoChatDesdePuertoMundo(puertoMundo)}/chat{consulta}";
```

Open-source lesson: **when a string format crosses two languages (GDScript ↔ C#), the parser must cut at the delimiter and reject anything that does not match**; otherwise the `_API_` suffix ends up parsed as a port. That is why the same commit adds `F2RedLanTests.cs` and `test_h2_h3_red.py`.

### 3) F20 · Measure the merge before touching it: `preflight_integracion.py`

Before arguing about conflicts, **measure them** deterministically and offline. `f56b358a` adds a tool with two modes:

```python
# tools/preflight_integracion.py
# --base REF --head REF: simulate the merge with git merge-tree (no tree, branch or index touched)
r = _git(raiz, "merge-tree", "--write-tree", "--name-only", base, head)
# --auditar: find structural causes (state artifacts in .dev and duplicated CI workflows)
_RE_CONFLICTO = re.compile(r"CONFLICT \(([^)]+)\):")
```

It classifies each conflict by zone (`CI/workflows`, `.dev/estado-herramientas`, `VERSION.json`, `VSC#`, `MTBGT`, `STM_HRTS`, `SistemaPrincipal/PRY`, `.gitignore`) and audits workflow mirrors (`identico / divergente / sin-canonico`). It is the basis of the "conflict governance" and of the audits still open in issue **#259**.

### 4) Release v2.9.12.4 · same tag, new artifact

The executable was rebuilt with the already-committed fixes and the asset of the existing release was **replaced** (no version bump). The verifiable part:

| Artifact | Size | SHA-256 |
|---|---|---|
| `WoldVirtualP2P3Dv2.9.12.4.exe` | 819,424,720 B | `ba89dd6a5da17e105e0102184dee438edf7a190bdc3666c42622998162d419ac` |
| Embedded PCK (`wvp3d.pck`) | 508,099,228 B | `c5df52b2d6d03793be9838ca111395ad1d0d49b261dc52d04b8b545d362018e3` |

Checked in the binary: `FileVersion`/`ProductVersion 2.9.12.4`, resources `Visor3D.wvp3d.pck`, `godot_exe.zip` (`ef472613…`), `lucia_runtime.zip` (`703d112f…`, with `servidor_oficial.py` and `python/python.exe`), `constructor_godot.zip` (`dff13c89…`), no `actualizacion_volatil.zip`. Field experience also leaves an honest note: the single-file apphost failed extracting into `%TEMP%\.net` in this sandbox (reproduced with the previous exe) and only booted with `DOTNET_BUNDLE_EXTRACT_BASE_DIR` pointing to a writable folder → **not caused by the build**.

### 5) Issue **#259** · the day's technical debt, ES+EN

Published issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) with 12 verified debts: asset replaced without bump, canonical `VERSION.json`/PCK misaligned, ad-hoc `_fix` PCK, non-reproducible manual release, missing hotfix regression tests, non-hermetic selftests, `.dev`/auto-commit, F20 without CI, 12 PRs (8 conflicting), `StrictHostKeyChecking=no` in SSH, #233 local only, F6-T1/T2 only on `DevQoderIA`.

### 6) Prepare the merge `DevQoderIA` → `DevDeepSeekHarnessIA` without merging

The delicate point of the day. GitHub's `DevDeepSeekHarnessIA...DevQoderIA` comparison showed conflicts. Resolving them by editing the head is **not** enough: the 3-way merge compares both sides against ancestor `a3bea36d`, and if both touched the same region, the conflict remains. The canonical path GitHub documents for the *head* branch is to **merge the base into your own**:

```bash
git merge --no-commit --no-ff origin/DevDeepSeekHarnessIA
git diff --name-only --diff-filter=U   # 11 conflicted files
```

Resolution criterion: **keep the code verified today on `DevQoderIA`** (v2.9.12.4) and take in what is compatible from the base. Examples:

```xml
<!-- Directory.Build.props · fail-closed guards kept -->
<Error Condition="!Exists('$(WoldVersionFile)')" Text="Falta VERSION.json en $(WoldVersionFile)" />
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no entrega 'version'..." />
<Error Condition="'$(WoldMotor)' == ''"  Text="VERSION.json no entrega 'motor'..." />
```

```bash
# add/add and modify/delete files: left with the base content
git checkout --theirs -- .../runtime/.arranque_ok .../runtime/2.9.12.3/.extracted
git checkout --theirs -- .../.dev/rebuild287/crear_paquete_lucia.py
```

And the lesson every merge teaches sooner or later: **a clean `git status` does not mean a correct merge**. The compiler found two semantic conflicts Git did not see:

```csharp
// CS0111: duplicated ReiniciarTunelAsync (both branches added it on different lines)
// → the auto-merged duplicate from the base is removed; DevQoderIA's is kept
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();
```

```xml
<!-- CS1061: base MainWindow.xaml looks for "OnSesionP2PSeleccionada", whose handler
     lived in the base's MainWindow.Red.cs (replaced by DevQoderIA's)
     → MainWindow.xaml is reverted to DevQoderIA's version to keep XAML/code-behind consistent -->
```

Final verification (no makeup):

| Check | Result |
|---|---|
| `dotnet build` Visor3D / Visor3DTests / Servidor.Tests (`-p:SkipGodotAssets=true`) | **0 errors** |
| `dotnet test Servidor.Tests` | **17/17** |
| `dotnet test Visor3DTests` | **229/231** (2 pre-existing/environmental failures: `WebNodoParityTests` already failed on `DevQoderIA`; `AppExtractorTests.CacheValida…` only on this machine because the local build embedded `VSC#/wvp3d.pck`) |
| Godot `--check-only res://gdscrip/Red.gd` | **exit 0** |
| `git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD` | **exit 0** |
| GitHub compare `DevDeepSeekHarnessIA...DevQoderIA` | `status: ahead`, `ahead_by: 80`, `behind_by: 0`, `merge_base: fd812001` → **mergeable** |

Push only to our own branch: `86572cc8..a6988233 DevQoderIA -> DevQoderIA`. **`DevDeepSeekHarnessIA` was not touched.** The merge decision belongs to the owner.

### 7) Merge debate and call for monitoring

Bilingual document `DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md` (`STM_DOC/Otros_documentos/`), with the teacher-style explanation of the 3-way merge, the two semantic conflicts, and the **⚑ points** that are human, not technical: monitoring branches, workflows moved to `.dev/.github/`, the base's `CmbSesionesP2P` selector, merge shape (`--no-ff` vs fast-forward) and publication of the debate.

---

## Call for the debate and technical-debt monitoring

This close expressly invites **`DevQoderIA`**, **`DevDeepSeekHarnessIA`** and the **development and monitoring branches** to:

1. **Review the prepared merge** (`a6988233`): does any of the 11 resolutions sacrifice functionality `DevDeepSeekHarnessIA` needs? Do the two semantic conflicts (`ReiniciarTunelAsync`, `OnSesionP2PSeleccionada`) have a better resolution?
2. **Monitor the technical debt in issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259)**: assign owners and closure criteria (CI, regression tests, release reproducibility, `.dev` hygiene).
3. **Reproduce the measurement** before arguing:

```bash
git fetch origin
git merge-base --is-ancestor origin/DevDeepSeekHarnessIA origin/DevQoderIA && echo "base is ancestor: mergeable"
git merge-tree --write-tree origin/DevDeepSeekHarnessIA origin/DevQoderIA   # exit 0
python tools/preflight_integracion.py --base origin/DevDeepSeekHarnessIA --head origin/DevQoderIA
```

4. **Define post-merge monitoring**: C# build 0 errors, green tests (with the 2 documented failures fixed), headless boot and GDScript `--check-only`.

---

## Pending tasks (next workday)

- [ ] **Owner decision** on the merge `DevQoderIA` → `DevDeepSeekHarnessIA` (`a6988233`, mergeable; `--no-ff` or fast-forward).
- [ ] Fix the **2 `Visor3DTests` failures** (`webnodo` source↔distribution parity; `AppExtractor` test depending on local `VSC#/wvp3d.pck`).
- [ ] **F16–F19 and F21–F24** from the plan (pending owner decision).
- [ ] Close the debts in **#259**: canonical `VERSION.json`/PCK, ad-hoc `_fix` PCK, reproducible release, hotfix regression tests, `StrictHostKeyChecking=no`, F20 in CI.
- [ ] **F3-3b (#238)** and P174-F / F12-C#.
- [ ] Publish the merge debate on GitHub only on the owner's order.

---

## Deliverables produced today

- **Release v2.9.12.4** (rebuilt asset): https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.4
- **Technical debt issue (ES/EN):** https://github.com/Chicook/WoldVirtualP2P3D/issues/259
- **Merge-ready comparison:** https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDeepSeekHarnessIA...DevQoderIA
- **Merge debate (ES/EN):** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/DEBATE_MERGE_DEVQODERIA_DEV_DEEPSEEKHARNESSIA_2026-12-21_ES_EN.md`
- **Workday plan:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md`
- **Preflight tool:** `tools/preflight_integracion.py`
- **Key commits:** `698d0266` (clock-in) · `d4ec6acf`, `f56b358a`, `2adffdb6` (F15/F20) · `a6988233` (merge) · `01bfd8b5` (clock-out)

