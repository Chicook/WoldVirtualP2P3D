## Context

Technical debt generated on **2026-11-30** by the work on two branches, analysed without running any merge. Spanish version: #176.

- **DevQoderIA** (13 commits that day): F0–F5 plan execution — bytecode hygiene, removal of the remote session loader, unified 2.9.6 version, `red_neuronal` deduplication, test suite and Godot gate re-anchored to the real tree, single verifier.
- **DevChatGPTIA** (3 commits that day): `.dev` route centralization, new gestor tests, `mainLCSTM.py` fixes and a bilingual debate document.

Common base: `26ebbfdb`. Divergence today: 3 commits unique to DevChatGPTIA, 13 to DevQoderIA. This issue records the debt; it does **not** propose a merge here.

## Commits of the day

| Branch | Commit | Summary |
|---|---|---|
| DevQoderIA | `b3780016` | in-depth development plan |
| DevQoderIA | `d32217f2` | removal of the remote session loader (`STM_DEF/utils/session.py`) |
| DevQoderIA | `f6cf031c` | hygiene: `.dev` leftovers and mirrored bytecode ignored |
| DevQoderIA | `3f3afe15` | restore symbols lost in the v2.9.6 edit |
| DevQoderIA | `f0b0676e` | F0–F1 status |
| DevQoderIA | `cbe83bf4` | remove undefined names and dangerous silences (F2) |
| DevQoderIA | `765638c3` | 2.9.6 unified in `VERSION.json` and csproj (F5) |
| DevQoderIA | `f9e2fd85` | idempotent `red_neuronal` synchronizer + ENRN alignment (F3) |
| DevQoderIA | `80473f75` | F2/F3/F5 status and B-08 diagnosis |
| DevQoderIA | `841880f0` | green suite against the real tree (F4/D4) |
| DevQoderIA | `9b59700f` | single verifier `.dev/verificar.ps1` (D5) |
| DevQoderIA | `7d3f57c4` | F4 closure in the plan |
| DevQoderIA | `237bb3fc` | bilingual invitation to the debated merge |
| DevChatGPTIA | `23cfc404` | centralize development routes + gestor tests |
| DevChatGPTIA | `8ca051ea` | `mainLCSTM.py` fixes (Comunidad, agent import, socket) |
| DevChatGPTIA | `4b0e2cad` | bilingual invitation to merge DevChatGPTIA→DevDAO |

## Measured state (2026-11-30, DevQoderIA)

- Full suite: **191 passed, 5 skipped, 81 xfailed, 6 xpassed, 0 failed** (163 s).
- Godot headless gate: **10 passed, 4 skipped, 9 xfailed** (~147 s, tree mode).
- Ruff `E9,F821`: **0**. Remaining `F`: **816** (F401 513, F811 143, F841 81, F405 50, F541 23, F403 6).
- WPF build (`Visor3D.csproj`, `-p:SkipGodotAssets=true`): **succeeds**.
- `.dev/verificar.ps1` (default gates): **GREEN**.
- Neural synchronizer: **58/60 identical, 1 declared exception, SYNCHRONIZED**.

## DevQoderIA debt

**DQ-1 — 81 non-strict xfails (Stage 1 / U4 / G4 not landed).** 8 modules carry `pytestmark = pytest.mark.xfail(strict=False)`: `test_config_red.py`, `test_g4_privacidad_ip.py`, `test_stage1_s1..s4`, `test_stage1_s5_privacidad.py`, `test_stage1_s6_registro_pares.py`. They encode the future contract (`ConfigRed.cs`, `VSC#/Nucleo/**`, `VisorLinux`, `Red.analizar_args`); that code does not exist in this base. *Next step:* implement Stage 1/U4/G4 or retire the tests with a date.

**DQ-2 — 12 known Godot defects, strict dated xfails.** In `tests/godot/STM_GDT/test_headless.py` (`DEFECTOS_CONOCIDOS`): 5 measured on 2026-11-05 (SCRIPT ERROR at `Personalizacion.gd:952`, blind-green `validar_anim_glb`, etc.) and 7 measured on 2026-11-30 (`probar_construccion` 232 OK/1 FAIL, `probar_ganchos` fallos=1, `probar_islas_fantasma` Parse Error, `probar_red_invitacion` fallos=1, `probar_reparar_avatar` `new` on `GDScript` base, `probar_turnos` missing `AVMJ4.tscn`, `validar_avatares` 8/8, `validar_ch3d` 16/16). This is viewer debt in tree mode, not test debt. *Next step:* re-measure with the exported PCK and fix.

**DQ-3 — The PCK is not where the gate mounts it.** `VSC#/wvp3d.pck` does not exist; the 2.9.6 package lives at `.dev/codex/builds/DAOLCDMWoldVirtualP2P3Dv2.9.6/wvp3d.pck`. `VERSION.json` declares `pck_sha256 9c9439…` that the gate **cannot verify**. *Next step:* publish the PCK under `VSC#` (or parameterize the path) and run the gate with `--main-pack`.

**DQ-4 — `medicion_modos.py` targets an API that does not exist** (U4 refactor not landed). Kept out of the gate.

**DQ-5 — `probar_red_puerto.gd` missing.** Listed in the gate's `PENDIENTES`: the old script required `Red.analizar_args`, absent from today's `Red.gd` (9 functions, no such parser). *Next step:* reintroduce it on the real API.

**DQ-6 — Product state inside `src/`.** `PSNRL_DIR` and `LEDGER_PATH` are written inside the source tree in production; tests redirect them to `tmp_path` via an autouse fixture, but the product still dirties the checkout. *Next step:* move state to `USER_DATA_DIR`.

**DQ-7 — Relative `cache_dir` breaks pytest without `-p no:cacheprovider`.** Measured today: `pytest tests` → `ValueError: 'cache/lastfailed' is not allowed to escape the cache directory` (pytest 3.15.2). The verifier works around it with `-p no:cacheprovider`; any manual run without that flag dies with INTERNALERROR.

**DQ-8 — `red_neuronal` sync is manual.** One canonical tree + 2 MTBGT copies; `.dev/sincronizar_red_neuronal.py` aligns them (idempotent, PowerShell fallback for the sandbox EACCES) but it is **not** wired into CI or the verifier.

**DQ-9 — 816 remaining `F` warnings** (F401 513, F811 143, F841 81, F405 50, F541 23, F403 6), including 6 `import *` (F403) that defeat static name analysis in those modules. Informational, non-blocking, but F405/F403 deserve priority.

**DQ-10 — `test_user_data` fixtures never existed in git history.** The H1 tests depend on a directory absent from every commit; they are marked `xfail(strict=False)` with an explicit reason. *Next step:* decide whether the user-data contract exists or is dropped.

**DQ-11 — Uncommitted local relocations.** 7 items moved by the user to `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/copiadeseguridad/` remain unstaged and untouched. Decision pending.

## DevChatGPTIA debt

**CG-1 — Inert CI.** `23cfc404` moves the workflows to `CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows/` and `ci.yml` itself states that "GitHub Actions only runs workflows from `.github/workflows/` at the repository root". No root `.github/` exists → **nothing runs**, and `uses: ./.github/workflows/stm_def.yml` would only resolve from the root. *Next step:* move them to the root `.github/workflows/` or drop the CI promise.

**CG-2 — `ci.yml` passes `--timeout` without `pytest-timeout`.** The `dev` extras in `add_utils/pyproject.toml` only list `pytest` and `ruff`; the `pytest … --timeout=30/60` steps would fail on an unknown argument. It also pins `python-version: "3.15.2"` in `setup-python`.

**CG-3 — Exact interpreter pin.** `requires-python` goes from `>=3.10` to `==3.15.2`; any other 3.15.x environment cannot install the package. *Next step:* `>=3.15,<3.16` if that is the intended contract.

**CG-4 — Split pytest configuration (direct conflict with DevQoderIA).** `23cfc404` **deletes** `TLLDCD/src/STM_HRTS/utils/add_utils/pytest.ini` (testpaths, pythonpath, cache under `.dev`) and adds `.dev/pytest.ini` with `testpaths`/`cache_dir` relative to `.dev`. DevQoderIA relies on the package ini through `rutas.PYTEST_INI`, `comando_pytest()` and the assertion in `tests/STM_test2/test_regresion.py` (`.dev` present in the ini text). After a merge the **assertion fails and `comando_pytest()` breaks**. *Next step:* agree on one canonical ini before merging.

**CG-5 — `tests/test_gestor_rutas.py` is not collectable under DevQoderIA's config.** It imports `modulos.rutas`, which only resolves with `.dev` on `sys.path` (their `.dev/pytest.ini` adds `pythonpath = … .` with cwd/rootdir `.dev`). With rootdir `TLLDCD/src` and `pythonpath = .` → ImportError. *Next step:* a conftest adding `.dev` or move the test next to `modulos/`.

**CG-6 — `LCsistema` (new in `mainLCSTM.py`) is untested.** Async allowlisted loading (`LC_STM.seq2seq`, `STMIPFS.nodo`, `STM_HRTS.STM_DEF.motor`), silent degradation to `"unavailable"`, and an `rglob("*.py")` + `ast.parse` audit of the whole `src/` on every startup. No test, no startup-cost measurement.

**CG-7 — BOM kept in `mainLCSTM.py`.** DevChatGPTIA keeps the leading `\ufeff`; DevQoderIA removed it (it broke `ast.parse` in tooling). Trivial conflict, but the encoding policy is undefined. Recommend UTF-8 without BOM.

**CG-8 — Depth-based paths (`parents[7]`) for `COMUNIDAD_DIR`.** The fix is correct (it pointed at `VersionDesesion/VersionDesesion`), but it still depends on tree depth; it should resolve through the routes module the same branch is centralizing.

**CG-9 — Remote loader removed on both branches (debt closed, audit pending).** `STM_DEF/utils/session.py` downloaded the `input` of an Ethereum transaction and executed it with `node`. Removed on DevQoderIA (`d32217f2`) and DevChatGPTIA (`23cfc404`). Pending: sweep the rest of the tree for equivalent remote-content execution patterns.

## Merge risk (no merge executed)

Files edited on both sides today: `TLLDCD/src/STMGNRL/SistemaGeneral/mainLCSTM.py` (theirs +223/−20 and BOM; ours BOM stripped), `add_utils/pytest.ini` (theirs deleted; ours referenced), `TLLDCD/src/tests/**` (theirs add `test_gestor_rutas.py`; ours rewrite STM_test1/2/3 and the gate), `.dev/**` (theirs `modulos/rutas.py` + workflows; ours `verificar.ps1` + `sincronizar_red_neuronal.py`), `.gitignore` (both add caches; different text).

Minimum checklist before any merge:

- [ ] One canonical `pytest.ini` with `rutas.PYTEST_INI` pointing at it.
- [ ] Real CI at the repository root, or the CI promise removed.
- [ ] `test_gestor_rutas.py` collectable from `TLLDCD/src`.
- [ ] `mainLCSTM.py` without BOM and with a minimal `LCsistema` test.
- [ ] `requires-python` decided (`>=3.15` vs `==3.15.2`).
- [ ] PCK 2.9.6 mounted in the gate (or DQ-2/DQ-3 stay open).

## What was NOT done

No merge, no branch push, no history rewrite, no changes to the viewer or to the files the user relocated. Only read-only analysis of both branches plus this documentation.
