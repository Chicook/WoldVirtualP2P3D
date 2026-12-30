# Nota de evidencia F6 — Saneo del PR #173 (`DevAntigravityIDEIA → DevChatGPTIA`) desde `DevQoderIA`

- **Fecha:** 2026-12-21
- **PR #173:** base `DevChatGPTIA` (`3b95644e`), cabeza `origin/DevAntigravityIDEIA`=`0fff14e0`; `MERGEABLE/UNSTABLE`, 0 conflictos de git, **6 checks en rojo** (2 causas raíz).
- **Rama de trabajo:** `DevQoderIA` (local, sin push). **No se ha tocado** `DevAntigravityIDEIA`, `DevChatGPTIA` ni `DevDAO`; sin merge.
- **Rama base del PR al medir:** `origin/DevChatGPTIA`=`c8d5ce2d` (tiene marcadores en 13 ficheros; ver F5), `origin/DevAntigravityIDEIA`=`0fff14e0` (0 marcadores).
- **Plan:** `PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md`, fase F6 (T1–T5).

## ES — Resumen

| T | Estado | Resultado en `DevQoderIA` |
|---|---|---|
| T1 | Hecho y verificado (con matiz de entorno) | `pyproject.toml` de `add_utils` declara `[tool.setuptools] py-modules`; `pip install -e` pasa de `Multiple top-level modules discovered in a flat-layout` a `Successfully installed lucia-woldvirtualp2p3d-2026.5.0` |
| T2 | Hecho y verificado | 5.999 ficheros destrackeados del índice sin borrar del disco (586 `codex/builds` + 5.413 `rebuild287`); 0 rutas rastreadas > 260 (máx. 189) |
| T3 | Pendiente de decisión del dueño | Duplicación de workflows raíz vs `.dev`; no se toca la cabeza de PR #173 |
| T4 | Solo propuesta | PR #173: 226 ficheros, `+23193/−1869`; proponer PRs separados; no se reescribe la rama |
| T5 | Parcial | `merge-tree` base/cabeza del PR #173 sigue exit 0; CI real pendiente de portar el parche a la cabeza y de orden del dueño |

## ES — T1 · Discovery de `add_utils/pyproject.toml`

**Antes** (reproducido con setuptools 84.2.1 en venv temporal, proyecto `.../STM_HRTS/utils/add_utils`):
```
error: Multiple top-level modules discovered in a flat-layout:
['herramientas', 'registro_hrts', 'rutas', 'sincronizar_rutas', 'version_unica'].
```

**Parche** (`VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/utils/add_utils/pyproject.toml`):
```diff
 [project.scripts]
 lucia = "STMGNRL.mainLCSTM:main"
 hrts = "STM_HRTS.__main__:main"
 stm-qa = "STM_HRTS.STM_QA.__main__:main"
 
+[tool.setuptools]
+py-modules = ["herramientas", "registro_hrts", "rutas", "sincronizar_rutas", "version_unica"]
+
 [tool.ruff]
```

**Después:**
```
build_meta.prepare_metadata_for_build_editable → lucia_woldvirtualp2p3d-2026.5.0.dist-info
pip install -e <add_utils> --no-build-isolation --no-deps --ignore-requires-python
→ Building editable for lucia-woldvirtualp2p3d (pyproject.toml): finished with status 'done'
→ Created wheel ... lucia_woldvirtualp2p3d-2026.5.0-0.editable-py3-none-any.whl
→ Successfully installed lucia-woldvirtualp2p3d-2026.5.0
```

**Matiz de entorno (honesto):** en este sandbox faltaba `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.python`, por lo que el venv `.dev/venv` no podía ejecutarse (`pyvenv.cfg` apunta a ese intérprete). La verificación se hizo con Python 3.12.7 del sistema + setuptools 84.2.1 en un venv temporal (`.dev/_tmp_f6venv`, borrado al terminar) y con `--ignore-requires-python`, porque el `pyproject.toml` de `DevQoderIA` pide `>=3.15` (en la cabeza del PR #173 pide `==3.15.2`; ver D1). El bloque `[tool.setuptools]` es idéntico para ambos. La confirmación en CI con Python 3.15.2 queda para T5.
Nota operativa: los primeros intentos de pip quedaron colgados porque el `TEMP/TMP` del sandbox no era usable (`No usable temporary directory`); se resolvió apuntando `TEMP/TMP` a `.dev/_tmp_f6tmp`. Los directorios `pip-*` que pip dejó en la raíz fueron borrados y retirados del índice.

## ES — T2 · Destrackear `codex/builds` y `rebuild287`

**Antes:**
```
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/codex/builds   → 586
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287    → 5413
git ls-files | awk 'length($0)>260'                                        → 49 (máx. 287, todos en rebuild287)
```
Ejemplo de ruta problemática:
`VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/.dev/nick_conexion_.../client/Godot/app_userdata/WoldVirtualP2P3D/shader_cache/.../6bb7....cache` (287 chars).

**Acción:**
```
git rm -r --cached -q -- .../.dev/codex/builds .../.dev/rebuild287
```
Los ficheros **siguen en disco** (comprobado: 89 entradas en `rebuild287`, 2 en `codex/builds`). Las reglas `.gitignore` ya existían para `codex/` (L343) y `rebuild287/` (L353/L356); no se añadió duplicado.

**Después:**
```
git ls-files -- .../.dev/rebuild287  → 0
git ls-files -- .../.dev/codex/builds → 0
git ls-files | awk 'length($0)>260'  → 0 (máxima longitud rastreada: 189)
```
El auto-commit externo `109e296f` («adDEV») incluyó este destrackeo junto al `pyproject.toml`; commits propios de la serie: `849e334a` y `9e32503f` (limpieza de temporales pip). El commit `849e334a` añadió una regla `rebuild287` que resultó duplicada de las existentes y se retiró en un commit posterior de esta misma nota.

## ES — T3/T4/T5

- **T3 (duplicación de workflows):** hoy `DevChatGPTIA` y `DevAntigravityIDEIA` tienen workflows en raíz (`ci.yml`, `stm_def.yml`) y en `.dev` (`ci.yml`, `stm_def.yml`, `stm_qa.yml`); `DevQoderIA` tiene raíz (`ci.yml`, `stm_def.yml`) y `.dev/ci.yml`. Decisión del dueño pendiente: eliminar los de raíz en la cabeza del PR #173 (política `.dev`) o separarlo en PR aparte; no se toca la rama ajena.
- **T4 (alcance):** PR #173 toca 226 ficheros (`+23193/−1869`) e incluye caches/runtime. Propuesta: dividir en PRs por eje (hygiene `.dev`/workflows, OTA/NDJSON/rutas, documentación), sin reescribir la rama hoy.
- **T5 (verificación):** `git merge-tree --write-tree --name-only origin/DevChatGPTIA origin/DevAntigravityIDEIA` → exit 0 (el PR sigue sin conflictos de git). El CI del PR sigue en rojo hasta que el parche de T1/T2 se porte a la cabeza (o se integre en `DevChatGPTIA`) y el dueño ordene push/run; no se ha ejecutado ningún run nuevo.

### Comandos reproducibles (ES)
```bash
# T1 (en un venv con setuptools y Python que satisfaga requires-python)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/utils/add_utils
python -m pip install -e . --no-build-isolation --no-deps
# T2 / T5
git ls-files | awk 'length($0)>260' | wc -l                 # 0
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287 | wc -l   # 0
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/codex/builds | wc -l # 0
git merge-tree --write-tree --name-only origin/DevChatGPTIA origin/DevAntigravityIDEIA >/dev/null; echo $?  # 0
```

---

## EN — Summary

| T | Status | Result on `DevQoderIA` |
|---|---|---|
| T1 | Done and verified (with environment caveat) | `add_utils/pyproject.toml` declares `[tool.setuptools] py-modules`; `pip install -e` goes from `Multiple top-level modules discovered in a flat-layout` to `Successfully installed lucia-woldvirtualp2p3d-2026.5.0` |
| T2 | Done and verified | 5,999 files untracked from the index without deleting from disk (586 `codex/builds` + 5,413 `rebuild287`); 0 tracked paths > 260 (max 189) |
| T3 | Owner decision pending | Root vs `.dev` workflow duplication; PR #173 head untouched |
| T4 | Proposal only | PR #173: 226 files, `+23193/−1869`; propose split PRs; branch not rewritten |
| T5 | Partial | PR #173 base/head `merge-tree` still exit 0; real CI pending porting the patch to the head and owner order |

## EN — T1 · `add_utils/pyproject.toml` discovery

**Before** (reproduced with setuptools 84.2.1 in a temporary venv, project `.../STM_HRTS/utils/add_utils`):
```
error: Multiple top-level modules discovered in a flat-layout:
['herramientas', 'registro_hrts', 'rutas', 'sincronizar_rutas', 'version_unica'].
```

**Patch** (`add_utils/pyproject.toml`):
```diff
 [project.scripts]
 lucia = "STMGNRL.mainLCSTM:main"
 hrts = "STM_HRTS.__main__:main"
 stm-qa = "STM_HRTS.STM_QA.__main__:main"
 
+[tool.setuptools]
+py-modules = ["herramientas", "registro_hrts", "rutas", "sincronizar_rutas", "version_unica"]
+
 [tool.ruff]
```

**After:**
```
build_meta.prepare_metadata_for_build_editable → lucia_woldvirtualp2p3d-2026.5.0.dist-info
pip install -e <add_utils> --no-build-isolation --no-deps --ignore-requires-python
→ Building editable for lucia-woldvirtualp2p3d (pyproject.toml): finished with status 'done'
→ Successfully installed lucia-woldvirtualp2p3d-2026.5.0
```

**Environment caveat (honest):** in this sandbox `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.python` was missing, so `.dev/venv` could not run (`pyvenv.cfg` points to that interpreter). Verification used system Python 3.12.7 + setuptools 84.2.1 in a temporary venv (`.dev/_tmp_f6venv`, removed afterwards) with `--ignore-requires-python`, because `DevQoderIA`'s `pyproject.toml` requires `>=3.15` (PR #173 head requires `==3.15.2`; see D1). The `[tool.setuptools]` block is identical for both. CI confirmation with Python 3.15.2 is left to T5.
Operational note: early pip attempts hung because the sandbox `TEMP/TMP` was unusable (`No usable temporary directory`); fixed by pointing `TEMP/TMP` to `.dev/_tmp_f6tmp`. The `pip-*` directories pip left at the repo root were removed from disk and from the index.

## EN — T2 · Untracking `codex/builds` and `rebuild287`

**Before:**
```
git ls-files -- .../.dev/codex/builds  → 586
git ls-files -- .../.dev/rebuild287    → 5413
git ls-files | awk 'length($0)>260'    → 49 (max 287, all under rebuild287)
```
**Action:** `git rm -r --cached -q -- .../.dev/codex/builds .../.dev/rebuild287` — files remain on disk (checked: 89 entries in `rebuild287`, 2 in `codex/builds`). `.gitignore` already had rules for `codex/` (L343) and `rebuild287/` (L353/L356); no duplicate added.

**After:**
```
git ls-files -- .../.dev/rebuild287   → 0
git ls-files -- .../.dev/codex/builds → 0
git ls-files | awk 'length($0)>260'   → 0 (max tracked length: 189)
```
The external auto-commit `109e296f` ("adDEV") included this untracking together with `pyproject.toml`; own commits in the series: `849e334a` and `9e32503f` (pip temp cleanup). Commit `849e334a` added a `rebuild287` rule that duplicated existing ones and was reverted in a later commit with this note.

## EN — T3/T4/T5

- **T3 (workflow duplication):** today `DevChatGPTIA` and `DevAntigravityIDEIA` carry workflows at root (`ci.yml`, `stm_def.yml`) and under `.dev` (`ci.yml`, `stm_def.yml`, `stm_qa.yml`); `DevQoderIA` has root (`ci.yml`, `stm_def.yml`) and `.dev/ci.yml`. Owner decision pending: remove root copies on PR #173 head (`.dev` policy) or split into a separate PR; foreign branch untouched.
- **T4 (scope):** PR #173 touches 226 files (`+23193/−1869`) including caches/runtime. Proposal: split into PRs by theme (`.dev` hygiene/workflows, OTA/NDJSON/routes, docs) without rewriting the branch today.
- **T5 (verification):** `git merge-tree --write-tree --name-only origin/DevChatGPTIA origin/DevAntigravityIDEIA` → exit 0 (PR still git-conflict-free). PR CI stays red until the T1/T2 patch is ported to the head (or merged into `DevChatGPTIA`) and the owner orders push/run; no new run was triggered.

### Reproducible commands (EN)
```bash
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/utils/add_utils
python -m pip install -e . --no-build-isolation --no-deps
git ls-files | awk 'length($0)>260' | wc -l                                        # 0
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287 | wc -l    # 0
git ls-files -- VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/codex/builds | wc -l  # 0
git merge-tree --write-tree --name-only origin/DevChatGPTIA origin/DevAntigravityIDEIA >/dev/null; echo $?  # 0
```

---

## Trazabilidad / Traceability

- Plan F6 en `PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md`.
- Documentos hermanos: `RESPUESTA_OBSERVADORES_DEBATE_INVITACION_2026-12-17_ES_EN.md` (F5), `RESPUESTA_REVIEWS_PR174_DEVCHATGPTIA_A_DEVDAO_2026-12-21_ES_EN.md` (F5-b).
- Sin merge, sin push y sin cambios en ramas ajenas. El parche queda en `DevQoderIA` a disposición del dueño para portarlo a la cabeza del PR #173 cuando lo ordene.
