# Invitación al debate de merge · `DevQoderIA` → `DevDeepSeekHarnessIA`

**Fecha:** 2026-12-02 · **Rama de supervisión:** `DevDeepSeekHarnessIA` · **Rama invitada:** `DevQoderIA`
**Merge preparado:** `eeb6275f` · **Padres:** `bc62f145` (supervisión) + `7512dd9b` (`DevQoderIA`)
**Estado:** merge **ya integrado en el remoto** como fast-forward; este documento abre la revisión y fija los criterios de aceptación.

> Este documento es bilingüe: §1–§12 en español, §13–§24 en inglés.
> No se ha reescrito historia publicada ni se ha usado `--force`.

---

# Parte 1 · Español

## 1. Propósito

Compartir, explicar y someter a debate el merge de `DevQoderIA` en la rama de
supervisión `DevDeepSeekHarnessIA`. Se publica:

- la topología exacta y el commit de merge;
- qué aporta cada rama y qué se ha rechazado;
- el código y la verificación que sostienen la decisión;
- el papel del directorio `.dev` como fuente de dependencias y herramientas;
- los criterios que debe cumplir cualquier merge futuro en esta rama.

La intención no es “pedir confianza”, sino dejar evidencia reproducible.

## 2. Topología medida

```text
DevQoderIA (7512dd9b)
        └── 2 commits propios:
            4e4eddf7 refactor(dev): dejar .github solo dentro de .dev/SubSistemaRTS
            7512dd9b docs(dev): estructura modular .dev + session.py (rechazado)
DevDeepSeekHarnessIA (bc62f145)
        └── 37 commits desde Qoder: F1–F6, deduplicación F5, cobertura F4,
            puerta Godot, pruebas IPFS y puente LucIA
Merge eeb6275f
        ├── padre 1: bc62f145 (supervisión)
        └── padre 2: 7512dd9b (DevQoderIA)
```

Comandos y resultados:

```bash
git rev-list --parents -1 eeb6275f
# eeb6275f bc62f145 7512dd9b

git merge-base --is-ancestor origin/DevQoderIA HEAD   # exit 0
git rev-list --count origin/DevQoderIA..HEAD          # 37

# GitHub compare base=DevQoderIA, compare=DevDeepSeekHarnessIA:
# {"status":"ahead","ahead_by":37,"behind_by":0}
```

**Dato clave:** `git diff bc62f145 eeb6275f` está **vacío**. El merge no cambia
el árbol: solo convierte a `DevQoderIA` en ancestro. Todo el contenido revisable
está en los 37 commits de la rama, no en un diff gigante de merge.

## 3. Qué aporta DevQoderIA y qué se aceptó

### 3.1 Aceptado

| Aporte | Decisión |
|---|---|
| `ESTRUCTURA_MODULAR_DEV_2026-11-30.md` | se incorpora como documentación de `.dev` |
| `RESPUESTA_REVIEW_PR174_2026-11-30.md` | actualización documental |
| `ReubicacionDRTSTM.py`: raíz limpia por defecto y `desplegar` explícito | se acepta la semántica, con el canónico de esta rama |
| `test_reubicacion_drtstm.py`: prueba del comportamiento por defecto | se acepta |
| Eliminación de `.github` de la raíz | ya estaba aplicada en esta rama |

### 3.2 Rechazado (con motivo)

| Aporte | Motivo |
|---|---|
| `STM_DEF/utils/session.py` | dropper EtherHiding: descarga un JS de Ethereum y lo ejecuta con `node` |
| `import utils.session` en `__main__.py` | activa el dropper al importar la consola |
| Canónico `.dev/SubSistemaRTS/.github` | esta rama fijó `.dev/.github` como canónico (F5/F6) |
| Workflow legacy del subsistema | se retiró en F5-03; mantenerlo crea dos fuentes de verdad |

El merge **no reintroduce** `session.py` ni su import. La guarda
`tests/STM_test3/test_session_loader_retirado.py` lo verifica en cada ejecución.

## 4. Qué hace esta rama (los 37 commits)

La rama de supervisión no es solo un destino de merge: ha cerrado un ciclo de
calidad y producto. Resumen verificable:

| Bloque | Qué se hizo |
|---|---|
| **F1 seguridad** | retirada del dropper; CLI `STM_DEF` operativa; puerta de seguridad en verde |
| **F2 CI/tests** | `PYTEST_CACHE` determinista; `pytest.ini` del paquete; suite reproducible |
| **F3 verificación** | `verificar.ps1` con suite completa por defecto, `dotnet` desde PATH y fallo si falta una puerta |
| **F4 pruebas** | 72 `xfail(strict=True)` fechados, 0 `xpass`; puerta Godot real (10 OK · 4 skip · 9 xfail); cobertura 29,9 % con umbral 28 % |
| **F5 higiene** | duplicados legacy archivados/retirados; versión única; `.sln`; política de assets |
| **F6 producto** | charter de rama; 8 pruebas del puente LucIA; round-trip IPFS con Kubo |

Métricas actuales:

```text
216 passed · 16 skipped · 81 xfailed · 0 xpassed · 0 failed
Cobertura: 29,89 % (umbral 28 %)
Puerta Godot: 10 passed · 4 skipped · 9 xfailed
STM_DEF puerta: ABIERTA
```

## 5. El directorio `.dev`: por qué es la pieza central

`.dev` no es una carpeta de conveniencia: es el **taller canónico** del proyecto.
Todo lo que no es producto vive ahí, y el producto se construye **desde** ahí.

### 5.1 Qué contiene

```text
CONTRUCCION/.dev/
├── .github/workflows/      # workflows canónicos (ci.yml, stm_def.yml)
├── .python/                # intérprete canónico 3.15.2
├── venv/                   # entorno virtual del taller
├── pytest.ini              # configuración de la suite
├── requirements.txt        # dependencias pinneadas (numpy, pytest, coverage…)
├── modulos/                # rutas, entorno, blockchain, LucIA, visor, github
├── SubSistemaRTS/          # higiene del árbol y despliegue de workflows
├── docs/                   # documentación del taller
├── tests/                  # pruebas del propio .dev
├── .vscode/                # configuración del editor
└── CopiaDeReferencia/      # archivos legacy archivados (ignorado)
```

### 5.2 Por qué importa para dependencias

- **Una sola fuente de dependencias:** `.dev/requirements.txt` fija versiones
  (`numpy`, `pytest`, `coverage`, `pytest-cov`, etc.) y `.dev/venv` las aísla.
- **Cero instalaciones globales:** el intérprete canónico vive en `.dev/.python`;
  el taller no depende del Python del sistema.
- **Bytecode confinado:** `PYTHONPYCACHEPREFIX` apunta a `.dev/pycache`; no se
  crean `__pycache__` en el árbol de fuentes.
- **Temporales confinados:** `_tmp_*` y `.pytest_cache` viven en `.dev`; el
  repositorio no se ensucia.
- **Reproducibilidad:** un clon + `gestor_entorno.py sincronizar` reconstruye
  rutas, editor, pytest y dependencias.

### 5.3 Por qué importa para herramientas

- `modulos/rutas.py` (`GestorRutas`) resuelve todas las rutas desde `.dev`:
  no hay rutas mágicas repartidas por el código.
- `gestor_entorno.py` orquesta Python, venv, VS Code, pytest, blockchain,
  LucIA, visor y workflows.
- `GestorGithubDev` (clase añadida en esta rama) centraliza `.github`:

```python
class GestorGithubDev:
    def __init__(self) -> None:
        self.dev_dir = DEV_DIR
        self.canonico = DEV_GITHUB_DIR              # .dev/.github
        self.workflows = DEV_GITHUB_WORKFLOWS_DIR   # .dev/.github/workflows
        self.raiz_github = REPO_GITHUB_DIR          # <raíz>/.github (solo descubrimiento)
        self.raiz_workflows = REPO_GITHUB_DIR / "workflows"

    def estado(self) -> dict: ...
    def sincronizar(self, exportar_a_raiz: bool = False) -> dict: ...
    def desplegar(self) -> dict: ...
```

- `verificar.ps1` es la puerta local: ruff, suite completa, build WPF y, con
  `-Cobertura`, el umbral del 28 %.
- `SubSistemaRTS/ReubicacionDRTSTM.py` mantiene la raíz limpia y despliega los
  workflows solo cuando se pide explícitamente.
- `tests/` del propio `.dev` prueban rutas, entorno, RTS y sincronización.

### 5.4 Política de `.github`

- **Canónico y versionado:** `.dev/.github/workflows/`.
- **Raíz:** solo se materializa para que GitHub Actions descubra la CI.
- **Despliegue explícito:**

```bash
python .dev/gestor_entorno.py github desplegar   # .dev -> raíz
python .dev/gestor_entorno.py github sincronizar # raíz -> .dev y raíz limpia
```

Esta decisión es la causa de que el merge con Qoder haya requerido resolución:
Qoder propone `.dev/SubSistemaRTS/.github`; esta rama fija `.dev/.github`.

## 6. Resolución de conflictos

| Ruta | Resolución |
|---|---|
| `.dev/.github/workflows/ci.yml` | se conserva la versión de esta rama |
| `.dev/.github/workflows/stm_def.yml` | se conserva la versión de esta rama |
| `.dev/SubSistemaRTS/.github/workflows/ci.yml` | se mantiene eliminado (F5-03) |
| `.dev/SubSistemaRTS/ReubicacionDRTSTM.py` | versión de esta rama (raíz limpia, canónico `.dev/.github`) |
| `.dev/gestor_entorno.py` | versión de esta rama (`GestorGithubDev`) |
| `.dev/modulos/entorno.py` | versión de esta rama |
| `STM_DEF/__main__.py` | versión de esta rama, sin `import utils.session` |
| `STM_DEF/utils/session.py` | eliminado |
| Docs y test de Qoder | aplicados |

Script reproducible para futuros merges de Qoder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File \
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/resolver_conflictos_qoder.ps1
```

## 7. Código que se somete a revisión

No hay un diff de merge que revisar (`git diff bc62f145 eeb6275f` vacío). Lo que
se revisa son los 37 commits de la rama y, en particular:

```bash
git log --oneline --graph -40
git show eeb6275f                      # merge de ancestry
git show 4e4eddf7                      # cambios de Qoder en .dev
git show 7512dd9b                      # docs + session.py (rechazado)
git diff 4e4eddf7^ 4e4eddf7 -- .dev
```

Puntos concretos de revisión:

1. `GestorGithubDev` y la política `.dev/.github`.
2. `rutas.binero_godot()`: búsqueda en `Desktop/AreaDeTrabajo` y `Downloads`.
3. `.coveragerc` y el umbral del 28 %.
4. `verificar.ps1`: suite completa por defecto y `-Cobertura`.
5. `resolver_conflictos_qoder.ps1`: política de resolución y borrado del dropper.
6. Tests: `test_lucia_puente.py`, `test_ipfs_e2e.py`, `test_reubicacion_drtstm.py`.

## 8. Criterios de aceptación en la rama de supervisión

Un merge solo se acepta si cumple **todos** estos puntos:

### 8.1 Historia y árbol

- [ ] `git merge-base --is-ancestor origin/DevQoderIA HEAD` devuelve 0.
- [ ] `git diff <primer-padre> HEAD` no contiene cambios no revisados.
- [ ] `git status` limpio; sin `<<<<<<<`, `=======`, `>>>>>>>`.
- [ ] Sin `--force` ni reescritura de historia publicada.

### 8.2 Seguridad

- [ ] `session.py` **no existe** en `HEAD`.
- [ ] `__main__.py` no contiene `import utils.session`.
- [ ] `python -m STM_HRTS.STM_DEF puerta` → **ABIERTA**, exit 0.
- [ ] `tests/STM_test3/test_session_loader_retirado.py` en verde.
- [ ] Sin muestras de malware fuera de cuarentena/archivo.

### 8.3 Calidad

- [ ] `pytest tests` desde `src`: 0 failed, 0 errors, 0 xpassed.
- [ ] Los `xfail` son `strict=True`, fechados y con motivo.
- [ ] Puerta Godot real: ≥ 10 passed; los 9 `xfail` son defectos conocidos.
- [ ] Cobertura ≥ 28 % (`--cov --cov-fail-under=28`).
- [ ] `ruff E9+F821` sin hallazgos.

### 8.4 `.dev` y dependencias

- [ ] El canónico de workflows es `.dev/.github/workflows`.
- [ ] La raíz no contiene `.github`.
- [ ] Dependencias y venv viven en `.dev` (`requirements.txt`, `venv/`, `.python/`).
- [ ] No hay `__pycache__` ni cachés de pytest/ruff fuera de `.dev`.
- [ ] `python .dev/gestor_entorno.py github estado` informa del canónico correcto.
- [ ] `python .dev/sincronizar_red_neuronal.py` → `SINCRONIZADO`.

### 8.5 Documentación y evidencia

- [ ] Este documento y el acta del merge están versionados.
- [ ] Los comandos de reproducción se ejecutan sin pasos ocultos.
- [ ] El PR incluye salida de tests, cobertura y puerta de seguridad.
- [ ] Las decisiones abiertas (§9) están aceptadas o declaradas como deuda.

### 8.6 Revisión

- [ ] Al menos una revisión humana de los 37 commits y del resolvedor.
- [ ] Aprobación explícita de la política `.dev/.github` frente a `.dev/SubSistemaRTS/.github`.
- [ ] Aprobación explícita de retirar `session.py` del histórico de Qoder o de
      mantenerlo bloqueado en `HEAD`.

## 9. Puntos abiertos para el debate

1. **Layout de `.github`.** ¿Se mantiene `.dev/.github` (esta rama) o se adopta
   `.dev/SubSistemaRTS/.github` (Qoder)? No se puede tener ambos sin conflicto.
2. **Histórico de `session.py`.** Está en el commit `7512dd9b` de Qoder. ¿Se
   purga de esa rama, se rota cualquier credencial y se documenta, o se acepta
   como evidencia histórica?
3. **CI en GitHub.** Los workflows viven en `.dev`; para que Actions los vea hay
   que ejecutar `github desplegar` y aceptar que la raíz tenga `.github`.
4. **Cobertura.** 28 % es un suelo; ¿subimos el umbral por paquete?
5. **Godot en CI.** Local funciona con el motor instalado; el runner necesita
   `GODOT_BIN` o una imagen con Godot 4.7.2.
6. **F9.** Hashcash, `clave_publica` pública/privada y AES-GCM siguen pendientes
   de decisión de producto.

## 10. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Reintroducir el dropper al mergear Qoder | guard test + resolvedor que borra `session.py` |
| Perder el layout `.dev/.github` | criterio 8.4 y revisión de `GestorGithubDev` |
| CI silenciosa (workflows solo en `.dev`) | `github desplegar` documentado y comprobado |
| Deriva de dependencias | `requirements.txt` pinneado + `.dev/venv` |
| Merge no reproducible | comandos de §7 y §11 |

## 11. Cómo revisar y reproducir

```bash
# 1. Topología
git fetch origin
git log --oneline --graph -40
git rev-parse --parents eeb6275f
git merge-base --is-ancestor origin/DevQoderIA HEAD; echo $?

# 2. Diff real de Qoder
git show 4e4eddf7 -- .dev
git show 7512dd9b

# 3. Seguridad
test ! -f VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
grep -R "import utils.session" VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src || true

# 4. Suite
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q --cov --cov-fail-under=28

# 5. Puerta de seguridad
python -m STM_HRTS.STM_DEF puerta

# 6. .dev
python ../../.dev/gestor_entorno.py github estado
python ../../.dev/sincronizar_red_neuronal.py
```

## 12. Decisión solicitada

Se pide al propietario y a los revisores:

1. aceptar o rechazar la política `.dev/.github`;
2. aceptar la retirada de `session.py` y el tratamiento de su histórico;
3. ratificar los criterios §8 como puerta de entrada de futuros merges;
4. decidir si el CI se activa con `github desplegar` o queda local por ahora.

---

# Part 2 · English

## 13. Purpose

Share, explain and open for debate the merge of `DevQoderIA` into the supervision
branch `DevDeepSeekHarnessIA`. This document publishes:

- the exact topology and merge commit;
- what each branch contributes and what was rejected;
- the code and verification behind the decision;
- the role of the `.dev` directory as the source of dependencies and tools;
- the criteria any future merge into this branch must satisfy.

The goal is reproducible evidence, not trust.

## 14. Measured topology

```text
DevQoderIA (7512dd9b)
        └── 2 own commits:
            4e4eddf7 refactor(dev): keep .github only inside .dev/SubSistemaRTS
            7512dd9b docs(dev): modular .dev structure + session.py (rejected)
DevDeepSeekHarnessIA (bc62f145)
        └── 37 commits since Qoder: F1–F6, F5 deduplication, F4 coverage,
            Godot gate, IPFS tests and LucIA bridge
Merge eeb6275f
        ├── parent 1: bc62f145 (supervision)
        └── parent 2: 7512dd9b (DevQoderIA)
```

```bash
git rev-list --parents -1 eeb6275f
# eeb6275f bc62f145 7512dd9b

git merge-base --is-ancestor origin/DevQoderIA HEAD   # exit 0
git rev-list --count origin/DevQoderIA..HEAD          # 37

# GitHub compare base=DevQoderIA, compare=DevDeepSeekHarnessIA:
# {"status":"ahead","ahead_by":37,"behind_by":0}
```

**Key fact:** `git diff bc62f145 eeb6275f` is **empty**. The merge does not change
the tree: it only makes `DevQoderIA` an ancestor. All reviewable content lives in
the branch's 37 commits, not in a huge merge diff.

## 15. What DevQoderIA contributes

### 15.1 Accepted

| Contribution | Decision |
|---|---|
| `ESTRUCTURA_MODULAR_DEV_2026-11-30.md` | incorporated as `.dev` documentation |
| `RESPUESTA_REVIEW_PR174_2026-11-30.md` | documentation update |
| `ReubicacionDRTSTM.py`: clean root by default, explicit `deploy` | semantics accepted, using this branch's canonical path |
| `test_reubicacion_drtstm.py`: default-behaviour test | accepted |
| Removal of root `.github` | already applied on this branch |

### 15.2 Rejected (with reason)

| Contribution | Reason |
|---|---|
| `STM_DEF/utils/session.py` | EtherHiding dropper: downloads JS from Ethereum and runs it with `node` |
| `import utils.session` in `__main__.py` | activates the dropper when the CLI is imported |
| `.dev/SubSistemaRTS/.github` canonical | this branch fixed `.dev/.github` as canonical (F5/F6) |
| Legacy subsystem workflow | removed in F5-03; keeping it creates two sources of truth |

The merge **does not reintroduce** `session.py` or its import. The guard
`tests/STM_test3/test_session_loader_retirado.py` checks this on every run.

## 16. What this branch does (the 37 commits)

The supervision branch is not just a merge target: it closed a quality and
product cycle.

| Block | Work done |
|---|---|
| **F1 security** | dropper removed; `STM_DEF` CLI operational; security gate green |
| **F2 CI/tests** | deterministic `PYTEST_CACHE`; package `pytest.ini`; reproducible suite |
| **F3 verification** | `verificar.ps1` runs the full suite by default, resolves `dotnet` from PATH, fails if a gate is missing |
| **F4 tests** | 72 dated `xfail(strict=True)`, 0 `xpass`; real Godot gate (10 OK · 4 skip · 9 xfail); coverage 29.9 % with a 28 % threshold |
| **F5 hygiene** | legacy duplicates archived/removed; single version; `.sln`; asset policy |
| **F6 product** | branch charter; 8 LucIA bridge tests; Kubo IPFS round-trip |

Current metrics:

```text
216 passed · 16 skipped · 81 xfailed · 0 xpassed · 0 failed
Coverage: 29.89 % (28 % threshold)
Godot gate: 10 passed · 4 skipped · 9 xfailed
STM_DEF gate: OPEN
```

## 17. The `.dev` directory: the central piece

`.dev` is not a convenience folder: it is the project's **canonical workshop**.
Everything that is not product lives there, and the product is built **from** it.

### 17.1 Contents

```text
CONTRUCCION/.dev/
├── .github/workflows/      # canonical workflows (ci.yml, stm_def.yml)
├── .python/                # canonical 3.15.2 interpreter
├── venv/                   # workshop virtual environment
├── pytest.ini              # suite configuration
├── requirements.txt        # pinned dependencies (numpy, pytest, coverage…)
├── modulos/                # routes, environment, blockchain, LucIA, viewer, github
├── SubSistemaRTS/          # tree hygiene and workflow deployment
├── docs/                   # workshop documentation
├── tests/                  # tests for .dev itself
├── .vscode/                # editor configuration
└── CopiaDeReferencia/      # archived legacy files (ignored)
```

### 17.2 Why it matters for dependencies

- **Single dependency source:** `.dev/requirements.txt` pins versions
  (`numpy`, `pytest`, `coverage`, `pytest-cov`, etc.) and `.dev/venv` isolates them.
- **No global installs:** the canonical interpreter lives in `.dev/.python`; the
  workshop does not depend on the system Python.
- **Confined bytecode:** `PYTHONPYCACHEPREFIX` points to `.dev/pycache`; no
  `__pycache__` is created in the source tree.
- **Confined temporaries:** `_tmp_*` and `.pytest_cache` live in `.dev`; the
  repository stays clean.
- **Reproducibility:** a clone + `gestor_entorno.py sincronizar` rebuilds routes,
  editor config, pytest and dependencies.

### 17.3 Why it matters for tools

- `modulos/rutas.py` (`GestorRutas`) resolves every path from `.dev`: no magic
  paths scattered across the code.
- `gestor_entorno.py` orchestrates Python, venv, VS Code, pytest, blockchain,
  LucIA, viewer and workflows.
- `GestorGithubDev` (added on this branch) centralises `.github`:

```python
class GestorGithubDev:
    def __init__(self) -> None:
        self.dev_dir = DEV_DIR
        self.canonico = DEV_GITHUB_DIR              # .dev/.github
        self.workflows = DEV_GITHUB_WORKFLOWS_DIR   # .dev/.github/workflows
        self.raiz_github = REPO_GITHUB_DIR          # <root>/.github (discovery only)
        self.raiz_workflows = REPO_GITHUB_DIR / "workflows"

    def estado(self) -> dict: ...
    def sincronizar(self, exportar_a_raiz: bool = False) -> dict: ...
    def desplegar(self) -> dict: ...
```

- `verificar.ps1` is the local gate: ruff, full suite, WPF build and, with
  `-Cobertura`, the 28 % threshold.
- `SubSistemaRTS/ReubicacionDRTSTM.py` keeps the root clean and deploys workflows
  only on explicit request.
- `.dev/tests/` tests routes, environment, RTS and synchronisation.

### 17.4 `.github` policy

- **Canonical and versioned:** `.dev/.github/workflows/`.
- **Root:** only materialised so GitHub Actions can discover CI.
- **Explicit deployment:**

```bash
python .dev/gestor_entorno.py github desplegar   # .dev -> root
python .dev/gestor_entorno.py github sincronizar # root -> .dev and clean root
```

This decision is why the Qoder merge needed resolution: Qoder proposes
`.dev/SubSistemaRTS/.github`; this branch fixes `.dev/.github`.

## 18. Conflict resolution

| Path | Resolution |
|---|---|
| `.dev/.github/workflows/ci.yml` | keep this branch's version |
| `.dev/.github/workflows/stm_def.yml` | keep this branch's version |
| `.dev/SubSistemaRTS/.github/workflows/ci.yml` | stay deleted (F5-03) |
| `.dev/SubSistemaRTS/ReubicacionDRTSTM.py` | this branch's version (clean root, `.dev/.github` canonical) |
| `.dev/gestor_entorno.py` | this branch's version (`GestorGithubDev`) |
| `.dev/modulos/entorno.py` | this branch's version |
| `STM_DEF/__main__.py` | this branch's version, without `import utils.session` |
| `STM_DEF/utils/session.py` | deleted |
| Qoder docs and test | applied |

Reproducible resolver for future Qoder merges:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File \
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/resolver_conflictos_qoder.ps1
```

## 19. Code under review

There is no merge diff to review (`git diff bc62f145 eeb6275f` is empty). Review
the 37 commits and, in particular:

```bash
git log --oneline --graph -40
git show eeb6275f                      # ancestry merge
git show 4e4eddf7                      # Qoder's .dev changes
git show 7512dd9b                      # docs + session.py (rejected)
git diff 4e4eddf7^ 4e4eddf7 -- .dev
```

Specific review points:

1. `GestorGithubDev` and the `.dev/.github` policy.
2. `rutas.binero_godot()`: lookup in `Desktop/AreaDeTrabajo` and `Downloads`.
3. `.coveragerc` and the 28 % threshold.
4. `verificar.ps1`: full suite by default and `-Cobertura`.
5. `resolver_conflictos_qoder.ps1`: resolution policy and dropper deletion.
6. Tests: `test_lucia_puente.py`, `test_ipfs_e2e.py`, `test_reubicacion_drtstm.py`.

## 20. Acceptance criteria for the supervision branch

A merge is accepted only if it satisfies **all** of these:

### 20.1 History and tree

- [ ] `git merge-base --is-ancestor origin/DevQoderIA HEAD` returns 0.
- [ ] `git diff <first-parent> HEAD` has no unreviewed changes.
- [ ] `git status` clean; no `<<<<<<<`, `=======`, `>>>>>>>`.
- [ ] No `--force` and no rewriting of published history.

### 20.2 Security

- [ ] `session.py` **does not exist** in `HEAD`.
- [ ] `__main__.py` has no `import utils.session`.
- [ ] `python -m STM_HRTS.STM_DEF puerta` → **OPEN**, exit 0.
- [ ] `tests/STM_test3/test_session_loader_retirado.py` green.
- [ ] No malware samples outside quarantine/archive.

### 20.3 Quality

- [ ] `pytest tests` from `src`: 0 failed, 0 errors, 0 xpassed.
- [ ] `xfail` entries are `strict=True`, dated and justified.
- [ ] Real Godot gate: ≥ 10 passed; the 9 `xfail` are known defects.
- [ ] Coverage ≥ 28 % (`--cov --cov-fail-under=28`).
- [ ] `ruff E9+F821` clean.

### 20.4 `.dev` and dependencies

- [ ] Canonical workflows live in `.dev/.github/workflows`.
- [ ] The root contains no `.github`.
- [ ] Dependencies and venv live in `.dev` (`requirements.txt`, `venv/`, `.python/`).
- [ ] No `__pycache__` or pytest/ruff caches outside `.dev`.
- [ ] `python .dev/gestor_entorno.py github estado` reports the right canonical.
- [ ] `python .dev/sincronizar_red_neuronal.py` → `SYNCHRONISED`.

### 20.5 Documentation and evidence

- [ ] This document and the merge record are versioned.
- [ ] Reproduction commands run without hidden steps.
- [ ] The PR includes test, coverage and security-gate output.
- [ ] Open decisions (§21) are accepted or declared as debt.

### 20.6 Review

- [ ] At least one human review of the 37 commits and the resolver.
- [ ] Explicit approval of `.dev/.github` versus `.dev/SubSistemaRTS/.github`.
- [ ] Explicit approval of removing `session.py` from Qoder's history or keeping
      it permanently blocked in `HEAD`.

## 21. Open points for debate

1. **`.github` layout.** Keep `.dev/.github` (this branch) or adopt
   `.dev/SubSistemaRTS/.github` (Qoder)? Both cannot coexist without conflict.
2. **`session.py` history.** It lives in Qoder's commit `7512dd9b`. Should it be
   purged from that branch, any credentials rotated and documented, or accepted
   as historical evidence?
3. **CI on GitHub.** Workflows live in `.dev`; for Actions to see them, run
   `github desplegar` and accept a root `.github`.
4. **Coverage.** 28 % is a floor; should we raise it per package?
5. **Godot in CI.** It works locally with the installed engine; the runner needs
   `GODOT_BIN` or a Godot 4.7.2 image.
6. **F9.** Hashcash, public/private `clave_publica` and AES-GCM still need a
   product decision.

## 22. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Reintroducing the dropper when merging Qoder | guard test + resolver deletes `session.py` |
| Losing the `.dev/.github` layout | criterion 20.4 and `GestorGithubDev` review |
| Silent CI (workflows only in `.dev`) | documented and tested `github desplegar` |
| Dependency drift | pinned `requirements.txt` + `.dev/venv` |
| Unreproducible merge | commands in §19 and §23 |

## 23. How to review and reproduce

```bash
# 1. Topology
git fetch origin
git log --oneline --graph -40
git rev-parse --parents eeb6275f
git merge-base --is-ancestor origin/DevQoderIA HEAD; echo $?

# 2. Qoder's actual diff
git show 4e4eddf7 -- .dev
git show 7512dd9b

# 3. Security
test ! -f VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
grep -R "import utils.session" VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src || true

# 4. Suite
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q --cov --cov-fail-under=28

# 5. Security gate
python -m STM_HRTS.STM_DEF puerta

# 6. .dev
python ../../.dev/gestor_entorno.py github estado
python ../../.dev/sincronizar_red_neuronal.py
```

## 24. Requested decision

The owner and reviewers are asked to:

1. accept or reject the `.dev/.github` policy;
2. accept the removal of `session.py` and the treatment of its history;
3. ratify §20 as the gate for future merges;
4. decide whether CI is activated with `github desplegar` or kept local for now.

---

*Documento preparado para el debate. No se ha reescrito historia ni se ha usado
`--force`; el merge ya está en el remoto como fast-forward y este texto fija la
evidencia y los criterios de supervisión.*
