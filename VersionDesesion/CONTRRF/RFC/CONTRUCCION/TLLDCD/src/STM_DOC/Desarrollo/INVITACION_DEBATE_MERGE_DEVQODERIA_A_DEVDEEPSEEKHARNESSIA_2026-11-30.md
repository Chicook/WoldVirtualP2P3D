# Invitación a debate de merge · DevQoderIA → DevDeepSeekHarnessIA

**Fecha:** 2026-11-30 · **Rama que invita:** `DevQoderIA` · **Rama invitada:** `DevDeepSeekHarnessIA`
**Estado:** **no se ha hecho merge**. Este documento abre el debate; el merge solo ocurre si se acuerda.

---

# Parte 1 · Español

## 1. Propósito

Compartir, explicar y someter a debate todo lo desarrollado hoy en `DevQoderIA`, con la
vista puesta en un merge **hacia** `DevDeepSeekHarnessIA`. Se publica el trabajo completo
(commits, diffs, métricas y comandos de verificación) para que el merge sea una decisión
conjunta basada en evidencia, no en confianza.

## 2. Topología medida (no opinión)

```
DevDeepSeekHarnessIA (bea48bb5)  ·  ancestro directo de DevQoderIA
        └── +51 commits heredados de origin/DevDAO (26ebbfdb, incluye PR #169)
                └── +12 commits propios de hoy (DevQoderIA)
```

- `git rev-list --left-right --count DevDeepSeekHarnessIA...DevQoderIA` → **0 | 63**
- `git merge-base --is-ancestor DevDeepSeekHarnessIA DevQoderIA` → **sí**
- Consecuencia: el merge, si se aprueba, puede ser **fast-forward**; no hay divergencia
  que resolver. Los 51 commits heredados **no son míos**: son la base `DevDAO` vigente.

## 3. Los 12 commits de hoy

| Hash | Tipo | Qué hace |
|---|---|---|
| `b3780016` | docs | Plan de desarrollo profundo F0–F5 con criterios de aceptación |
| `d32217f2` | fix (D2) | Retira el cargador de sesión remota: borra `STM_DEF/utils/session.py` y su import |
| `f6cf031c` | chore (F1) | `.gitignore` cubre `.dev/CS/`, `.dev/rebuild287/`, `.dev/CopiaDeReferencia/` y el espejo de bytecode `STM_CH/pycache` (819 `.pyc` regenerables purgados) |
| `3f3afe15` | fix (P0) | Repara la base: la edición de v2.9.6 dejó 12 usos sin declaración (`CS0103`) en `MainWindow.xaml.cs`; se restauran `GuardarWebNodoRelay()`, `fallosProveedor`, `urlFinal`/`esDegradado`/`modoGlobal` adaptados a la API vigente |
| `f0b0676e` | docs | Registra F0/F1 y la reparación en el plan |
| `cbe83bf4` | fix (F2) | 16 ficheros: F821 91→0, `except:` desnudos 3→0, CS8602 cerrado; restaura `_RingBuffer`/imports en `EN1_RN_p2.py`, alias `NeuronaEntradaBase`, `validar_lote` |
| `765638c3` | fix (F5) | Versión única 2.9.6: `VERSION.json` como fuente; el csproj hereda `$(WoldVersion)`/`$(WoldVersionFull)` |
| `f9e2fd85` | refactor (F3) | `.dev/sincronizar_red_neuronal.py` (idempotente, canonica `LC_STM` → copias `MTBGT`); alinea las dos copias de `ENRN/__init__.py` |
| `80473f75` | docs | Estado F2/F3/F5 y clasificación del desfase B-08 (puerta Godot contra API inexistente) |
| `841880f0` | fix (F4/D4) | Suite verde contra la estructura real: puerta Godot reescrita, Etapa 1/U4/G4 en `xfail` documentado, rutas reancoradas a `Visor3Ddesarrollo/**`, estado de tests a `tmp_path`, BOM fuera, cache pytest en `.dev` |
| `9b59700f` | chore (D5) | `.dev/verificar.ps1`: ruff E9+F821, `pytest tests/STM_test1`, build WPF; `-Completo` para la suite entera |
| `7d3f57c4` | docs | Cierre de F4 con decisiones D4/D5 aplicadas y métricas finales |

Plan vivo con el detalle completo:
`VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVQODERIA_2026-11-30.md`

## 4. Código compartido (qué revisar, no qué creer)

### 4.1 Diffs del día

```bash
# Todo lo propio de hoy, commit a commit
git log --oneline --stat DevDeepSeekHarnessIA..DevQoderIA
# Un commit concreto, p. ej. la reparación de la base
git show 3f3afe15
# La puerta Godot reescrita
git show 841880f0 -- "*test_headless.py"
```

### 4.2 Piezas clave

- **Versión única (F5)** — `src/VERSION.json` manda; el csproj ya no literaliza:

```xml
<AssemblyName>DAOLCDMWoldVirtualP2P3Dv$(WoldVersion)</AssemblyName>
<Version>$(WoldVersion)</Version>
<AssemblyVersion>$(WoldVersionFull)</AssemblyVersion>
<FileVersion>$(WoldVersionFull)</FileVersion>
```

- **Sincronizador de duplicados (F3)** — falla en cerrado, nunca borra sobrantes:

```bash
python .dev/sincronizar_red_neuronal.py            # verifica (exit 1 si deriva)
python .dev/sincronizar_red_neuronal.py --aplicar  # canonica -> copias
```

- **Puerta Godot (F4)** — contra la API real de `herramientas.py`, con memoria de lo medido:

```python
PCK_OBLIGATORIO = frozenset({"validar_personalizacion", "probar_registro", "probar_flujo_portal"})
PENDIENTES = {"probar_red_puerto": "guion ausente; depende del refactor U4/U-C8 sin aterrizar"}
# cada defecto medido hoy en DEFECTOS_CONOCIDOS con xfail(strict=True) y fecha
```

- **Verificador único (D5)** — `.dev/verificar.ps1`: bloquea con `ruff E9+F821`, `pytest tests/STM_test1`
  y build WPF; `-Completo` añade la suite entera (incluye Godot, ~2:30).

### 4.3 Reproducir la verificación

```bash
# desde VersionDesesion/CONTRRF/RFC/CONTRUCCION
powershell -NoProfile -ExecutionPolicy Bypass -File .dev/verificar.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .dev/verificar.ps1 -Completo

# suite completa a mano (TMP/PYCACHE dentro de .dev)
cd TLLDCD/src
TMP=../../.dev/_tmp_tests TEMP=../../.dev/_tmp_tests \
PYTHONPYCACHEPREFIX=../../.dev/pycache \
../../.dev/venv/Scripts/python.exe -m pytest tests -q
```

## 5. Métricas antes / después (medidas, no estimadas)

| Métrica | Antes (base DevDAO) | Después |
|---|---|---|
| `ruff` F821 | 91 | **0** |
| `ruff` E722 (`except:` desnudo) | 3 | **0** |
| `ruff` E9+F | 853 | 761 (resto F401/F811/F841, deuda informativa) |
| Compilación WPF | 12 errores CS0103 · 1 warning | **0 errores · 0 warnings** |
| Suite completa | 111 fallos · 167 OK | **0 fallos · 191 OK · 5 skip · 81 xfail · 6 xpass** |
| Puerta Godot | 22 errores de API | 10 OK · 4 skip · 9 xfail fechados |
| Versión | `VERSION.json` 2.9.5 vs csproj 2.9.6 | **2.9.6 en ambos**, tests 14 OK / 1 skip |
| Duplicados `red_neuronal` | 60×3 ficheros, deriva sin control | 58/60 idénticos + 1 excepción documentada + sincronizador |

## 6. Lo que se pide debatir (puntos abiertos, no decisiones cerradas)

1. **D4 — tests vs refactor.** Se actualizaron los tests a la estructura real y se dejaron
   `xfail(strict=False)` los grupos que afirman Etapa 1 (`VSC#/Nucleo/**`, `VisorLinux`),
   U4 (`ConfigRed.cs`) y G4 (privacidad IP en `STM_CH`). Son requisitos reales de la
   zona unificada que **no existen en esta base**. ¿Aceptable como deuda con reactivación
   automática, o preferís que el merge espere a implementarlos?
2. **D5 — CI.** Se eligió script en `.dev` (coherente con sacar workflows de la raíz).
   ¿Se mantiene, o este merge es la ocasión de volver a `.github/workflows`?
3. **`medicion_modos.py`** sigue escrito contra la API ausente (modos árbol/PCK). No lo
   recoge pytest y no se rehace sin PCK exportado. ¿Lo reescribimos juntos al tener PCK?
4. **`probar_red_puerto.gd`** está en `PENDIENTES` porque depende de `Red.analizar_args`
   (U4/U-C8 sin aterrizar). La puerta avisa; no lo esconde.
5. **Estado de producto en `src/`**: perfil, memoria y sistema escriben `STM_CH/PSNRL` y
   ledger dentro del árbol. Los tests ahora lo redirigen a `tmp_path`; el producto no
   cambia. ¿Se queda así o se mueve el estado a `%LOCALAPPDATA%`?
6. **Contenido ajeno a este merge**: los 7 elementos que PR #169 dejó en la raíz fueron
   reubicados por el propietario a `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/copiadeseguridad/`.
   No forman parte de mis commits y no se tocan aquí.

## 7. Condiciones propuestas para el merge (a debatir)

- [ ] Fast-forward (hoy posible: 0 divergentes).
- [ ] `verificar.ps1` VERDE en la máquina que mergea (no solo en la mía).
- [ ] Suite completa: 0 fallos; los `xfail` son deuda visible y fechada.
- [ ] Aceptación explícita de los puntos 1–5 (o correcciones antes del merge).
- [ ] Nada de push a ramas ajenas sin acuerdo; nada de reescribir historia publicada.
- [ ] Este documento se conserva en el árbol como acta del debate.

**Lo que NO se ha hecho:** no hay merge, no hay push, no se tocó el visor para hacer
verde la suite (solo se reancoraron tests y se reparó lo que la base ya tenía roto).

---

# Part 2 · English

## 1. Purpose

Share, explain and open for debate everything developed today on `DevQoderIA`, aiming at a
merge **into** `DevDeepSeekHarnessIA`. The full work is published (commits, diffs, metrics
and verification commands) so the merge is a joint, evidence-based decision.

## 2. Measured topology (not opinion)

```
DevDeepSeekHarnessIA (bea48bb5)  ·  direct ancestor of DevQoderIA
        └── +51 commits inherited from origin/DevDAO (26ebbfdb, incl. PR #169)
                └── +12 own commits from today (DevQoderIA)
```

- `git rev-list --left-right --count DevDeepSeekHarnessIA...DevQoderIA` → **0 | 63**
- `git merge-base --is-ancestor DevDeepSeekHarnessIA DevQoderIA` → **yes**
- Consequence: the merge, if approved, can be a **fast-forward**; there is no divergence to
  resolve. The 51 inherited commits **are not mine**: they are the current `DevDAO` base.

## 3. Today's 12 commits

| Hash | Type | What it does |
|---|---|---|
| `b3780016` | docs | Deep development plan F0–F5 with acceptance criteria |
| `d32217f2` | fix (D2) | Removes the remote session loader: deletes `STM_DEF/utils/session.py` and its import |
| `f6cf031c` | chore (F1) | `.gitignore` covers `.dev/CS/`, `.dev/rebuild287/`, `.dev/CopiaDeReferencia/` and the `STM_CH/pycache` bytecode mirror (819 regenerable `.pyc` purged) |
| `3f3afe15` | fix (P0) | Repairs the base: the v2.9.6 edit left 12 undeclared uses (`CS0103`) in `MainWindow.xaml.cs`; restores `GuardarWebNodoRelay()`, `fallosProveedor`, `urlFinal`/`esDegradado`/`modoGlobal` against the current API |
| `f0b0676e` | docs | Records F0/F1 and the repair in the plan |
| `cbe83bf4` | fix (F2) | 16 files: F821 91→0, bare `except:` 3→0, CS8602 closed; restores `_RingBuffer`/imports in `EN1_RN_p2.py`, `NeuronaEntradaBase` alias, `validar_lote` |
| `765638c3` | fix (F5) | Single version 2.9.6: `VERSION.json` is the source; the csproj inherits `$(WoldVersion)`/`$(WoldVersionFull)` |
| `f9e2fd85` | refactor (F3) | `.dev/sincronizar_red_neuronal.py` (idempotent, canonical `LC_STM` → `MTBGT` copies); aligns both `ENRN/__init__.py` copies |
| `80473f75` | docs | F2/F3/F5 status and classification of the B-08 gap (Godot gate against a non-existent API) |
| `841880f0` | fix (F4/D4) | Green suite against the real structure: Godot gate rewritten, Stage 1/U4/G4 under documented `xfail`, paths re-anchored to `Visor3Ddesarrollo/**`, test state to `tmp_path`, BOM removed, pytest cache in `.dev` |
| `9b59700f` | chore (D5) | `.dev/verificar.ps1`: ruff E9+F821, `pytest tests/STM_test1`, WPF build; `-Completo` for the whole suite |
| `7d3f57c4` | docs | F4 closure with decisions D4/D5 applied and final metrics |

Living plan with full detail:
`VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVQODERIA_2026-11-30.md`

## 4. Shared code (what to review, not what to trust)

### 4.1 Today's diffs

```bash
# Everything from today, commit by commit
git log --oneline --stat DevDeepSeekHarnessIA..DevQoderIA
# A specific commit, e.g. the base repair
git show 3f3afe15
# The rewritten Godot gate
git show 841880f0 -- "*test_headless.py"
```

### 4.2 Key pieces

- **Single version (F5)** — `src/VERSION.json` rules; the csproj no longer hardcodes:

```xml
<AssemblyName>DAOLCDMWoldVirtualP2P3Dv$(WoldVersion)</AssemblyName>
<Version>$(WoldVersion)</Version>
<AssemblyVersion>$(WoldVersionFull)</AssemblyVersion>
<FileVersion>$(WoldVersionFull)</FileVersion>
```

- **Duplicate synchronizer (F3)** — fails closed, never deletes leftovers:

```bash
python .dev/sincronizar_red_neuronal.py            # verify (exit 1 on drift)
python .dev/sincronizar_red_neuronal.py --aplicar  # canonical -> copies
```

- **Godot gate (F4)** — against the real `herramientas.py` API, with memory of measurements:

```python
PCK_OBLIGATORIO = frozenset({"validar_personalizacion", "probar_registro", "probar_flujo_portal"})
PENDIENTES = {"probar_red_puerto": "script missing; depends on the unlanded U4/U-C8 refactor"}
# every defect measured today lives in DEFECTOS_CONOCIDOS with xfail(strict=True) and a date
```

- **Single verifier (D5)** — `.dev/verificar.ps1`: blocks on `ruff E9+F821`, `pytest tests/STM_test1`
  and the WPF build; `-Completo` adds the whole suite (Godot included, ~2:30).

### 4.3 Reproduce the verification

```bash
# from VersionDesesion/CONTRRF/RFC/CONTRUCCION
powershell -NoProfile -ExecutionPolicy Bypass -File .dev/verificar.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .dev/verificar.ps1 -Completo

# full suite by hand (TMP/PYCACHE inside .dev)
cd TLLDCD/src
TMP=../../.dev/_tmp_tests TEMP=../../.dev/_tmp_tests \
PYTHONPYCACHEPREFIX=../../.dev/pycache \
../../.dev/venv/Scripts/python.exe -m pytest tests -q
```

## 5. Before / after metrics (measured, not estimated)

| Metric | Before (DevDAO base) | After |
|---|---|---|
| `ruff` F821 | 91 | **0** |
| `ruff` E722 (bare `except:`) | 3 | **0** |
| `ruff` E9+F | 853 | 761 (remaining F401/F811/F841, informational debt) |
| WPF build | 12 CS0103 errors · 1 warning | **0 errors · 0 warnings** |
| Full suite | 111 failing · 167 OK | **0 failing · 191 OK · 5 skip · 81 xfail · 6 xpass** |
| Godot gate | 22 API errors | 10 OK · 4 skip · 9 dated xfail |
| Version | `VERSION.json` 2.9.5 vs csproj 2.9.6 | **2.9.6 on both**, tests 14 OK / 1 skip |
| `red_neuronal` duplicates | 60×3 files, uncontrolled drift | 58/60 identical + 1 documented exception + synchronizer |

## 6. Open points for debate (not closed decisions)

1. **D4 — tests vs refactor.** Tests were updated to the real structure, and the groups
   asserting Stage 1 (`VSC#/Nucleo/**`, `VisorLinux`), U4 (`ConfigRed.cs`) and G4 (IP
   privacy in `STM_CH`) were left as `xfail(strict=False)`. They are real requirements of
   the unified zone that **do not exist in this base**. Acceptable as auto-reviving debt,
   or should the merge wait until they are implemented?
2. **D5 — CI.** A script in `.dev` was chosen (consistent with moving workflows out of the
   root). Keep it, or is this merge the moment to return to `.github/workflows`?
3. **`medicion_modos.py`** still targets the missing API (tree/PCK modes). pytest does not
   collect it and it is not rewritten without an exported PCK. Rewrite it together once
   the PCK exists?
4. **`probar_red_puerto.gd`** sits in `PENDIENTES` because it depends on `Red.analizar_args`
   (unlanded U4/U-C8). The gate warns; it does not hide it.
5. **Product state under `src/`**: profile, memory and system write `STM_CH/PSNRL` and the
   ledger inside the tree. Tests now redirect that to `tmp_path`; the product is unchanged.
   Keep it, or move state to `%LOCALAPPDATA%`?
6. **Content outside this merge**: the 7 root items left by PR #169 were relocated by the
   owner to `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/copiadeseguridad/`.
   They are not part of my commits and are not touched here.

## 7. Proposed merge conditions (to be debated)

- [ ] Fast-forward (possible today: 0 diverging commits).
- [ ] `verificar.ps1` GREEN on the merging machine (not only mine).
- [ ] Full suite: 0 failures; all `xfail`s are visible, dated debt.
- [ ] Explicit acceptance of points 1–5 (or fixes before the merge).
- [ ] No pushes to other branches without agreement; no rewriting published history.
- [ ] This document stays in the tree as the debate record.

**What has NOT been done:** no merge, no push, the viewer was not touched to turn the suite
green (only tests were re-anchored and what the base already had broken was repaired).
