# Merge debate invitation: `DevChatGPTIA` → `DevDAO`

**Invitation date:** 2026-11-30
**Source branch:** `DevChatGPTIA`
**Proposed target branch:** `DevDAO`
**Source HEAD:** `8ca051ea` (2 commits on top of `DevDAO`)
**Documented review baseline:** `7c19644e` (merge of PR #148)
**Integration state:** rebase completed; `DevDAO` is an ancestor of the branch; `git merge-tree` reports no conflicts (exit 0)
**Document nature:** invitation to review and decide. It performs no branch, release, or binary changes.

---

## 1. Executive summary

This branch contains **DevDAO in full** (it was rebased onto `26ebbfdb`, the current `DevDAO` tip) and adds **two of its own commits**:

| Commit | Title | Scope |
|---|---|---|
| `23cfc404` | Centralize development routes and add unit tests | 31 files, +743/−593 |
| `8ca051ea` | fix(mainLCSTM): fix Community path, agent import, and socket | `mainLCSTM.py`, +223/−20 |

Total against `DevDAO`: **32 files, +966/−613 lines**.

Touched areas:

1. **Single router** for the Python workshop (`GestorRutas` / `RUTAS`) and the isolated 3.15.2 environment.
2. **Asynchronous startup and static (AST) auditing** of the central orchestrator `mainLCSTM.py`.
3. **NDJSON server robustness** for LucIA (socket).
4. **Community path fix** and agent import fix.
5. **OTA hardening**: extraction, download, and update application.
6. **Removal of a remote loader** (`STM_DEF/utils/session.py`).
7. **Baseline documentation** (map + plan) and **new unit tests** for routes.
8. **CI source update** (Python 3.15.2, venv under `.dev`, no `continue-on-error`).

**Concrete request to the community:** review the decision points in §7, validate the evidence in §8, and approve or reject the merge. The branch contains DevDAO in full, so merging into `DevDAO` would be a **fast-forward** as long as `DevDAO` does not advance.

---

## 2. Verified integration state

Checks executed before writing this invitation:

```text
$ git merge-base --is-ancestor origin/DevDAO HEAD
# exit 0  → DevDAO is already an ancestor; the merge cannot reintroduce conflicts

$ git merge-tree --write-tree --name-only --no-messages HEAD origin/DevDAO
# 5770bbc4…          (resulting tree)
# exit 0             (no conflicted file list)

$ git rev-list --count origin/DevDAO..HEAD
2

$ git diff --stat origin/DevDAO..HEAD
32 files changed, 966 insertions(+), 613 deletions(-)
```

New unit test (run in `.dev` with the private Python 3.15.2 interpreter):

```text
$ .dev/venv/Scripts/python.exe -m pytest TLLDCD/src/tests/test_gestor_rutas.py -q
.......                                                        [100%]
7 passed, 1 warning in 0.13s
```

The only warning comes from the local sandbox (`could not create cache path …`); it is not a code failure.

---

## 3. What is in and out of this merge

**In:**

- Python sources of the workshop (`TLLDCD/src/STMGNRL`, `STM_HRTS`, tests).
- `.dev` environment manager and modules (routes, workflows, pytest, VS Code).
- C# viewer sources (`AppExtractor`, `UpdateApplier`, `UpdateDownloader`).
- Development documentation (`STM_DOC/Desarrollo/`).
- README ES/EN with updated branch status.

**Out:**

- Changes to `main` or to any published release.
- Binaries, PCK, avatar assets, or version folders.
- Runtime artifacts (e.g. `cierre_sesion_blockchain.json`, kept at its versioned state).
- The DAO 2.9.3 preview, which the map classifies as a separate experimental product.

---

## 4. Change map by area

### 4.1 Router and `.dev` environment

| File | Change | What it does |
|---|---|---|
| `.dev/modulos/rutas.py` | Rewrite (+370/−…) | Introduces `GestorRutas` and the `RUTAS` instance; keeps compatibility aliases |
| `.dev/modulos/__init__.py` | Exports | Exposes `GestorRutas`, `RUTAS`, `centralizar_workflows_github`, and new routes |
| `.dev/modulos/entorno.py` | Simplification (−127…) | Strict Python 3.15.2; no fallback to `sys.executable`; conditional `PYTHONHOME`/`VIRTUAL_ENV` |
| `.dev/modulos/seguridad_entorno.py` | Hardening | `obtener_interprete_seguro` validates the exact `--version` |
| `.dev/modulos/dependencias.py` | Adjustment | Exact `"Python 3.15.2"` comparison |
| `.dev/modulos/github_actions.py` | **New** (+52) | Pins workflows in `.dev/.github/workflows` and reports whether remote CI is active |
| `.dev/modulos/visor_mgr.py` | Adjustment | Finds the DLL by version pattern; builds with `SkipGodotAssets=true` |
| `.dev/gestor_entorno.py` | Integration | Uses `RUTAS`, `centralizar_workflows_github()`; report without hardcoded version |
| `.dev/gestor.bat`, `run_pytest.bat`, `run_pytest.ps1` | Adjustment | Prefers `.dev/.python`; no global Python fallback; `PYTHONPYCACHEPREFIX` |
| `.dev/.vscode/launch.json`, `settings.json` | Adjustment | Workspace-relative paths; bytecode in `.dev/pycache` |
| `.dev/README.md` | Documentation | Explains `GestorRutas` and the CI state |
| `.dev/.github/workflows/ci.yml`, `stm_def.yml` | Update | Python 3.15.2, venv under `.dev`, no `continue-on-error`, more selftests and `dotnet test` |

### 4.2 Central orchestrator `mainLCSTM.py`

| Change | What it does |
|---|---|
| `LCsistema` class | Asynchronous preload of an allowlist plus AST audit of the tree |
| `main_async()` / `main()` | Keeps the console entry point; delegates to `asyncio.run` |
| `COMUNIDAD_DIR` fix | Removes a duplicated `VersionDesesion` in the path |
| NDJSON server | Validates JSON objects, catches per-client errors, closes the socket correctly |
| Agent import | Uses the already-resolved reference and tolerates absence |
| Cleanups | Unused imports/f-strings/variables |

### 4.3 OTA security (C#)

| File | Change | What it does |
|---|---|---|
| `HerraMientas/AppExtractor.cs` | Fail-closed | Empty Godot hash invalidates the cache; fails if the executable or its hash is missing |
| `STM_actualizar/UpdateDownloader.cs` | Validation | Rejects asset names that are not plain `*.exe` |
| `STM_actualizar/UpdateApplier.cs` | Verification | Requires matching name, path, size, and SHA-256 before applying |

### 4.4 Defensive subsystem security

| File | Change | What it does |
|---|---|---|
| `STM_DEF/utils/session.py` | **Deleted** (−58) | Was a remote loader: queried Ethereum data, wrote temporary JS, and ran it with Node |
| `STM_DEF/__main__.py` | −1 line | Removes the unnecessary `import utils.session` that depended on the deleted module |
| `STM_HRTS/.github/workflows/*` | **Deleted** (−114/−57) | Duplicates; source workflows live in `.dev/.github/workflows` |
| `STM_HRTS/utils/add_utils/pytest.ini` | **Deleted** (−8) | Duplicate config; only `.dev/pytest.ini` remains |
| `STM_HRTS/utils/add_utils/pyproject.toml` | Pin | `requires-python = "==3.15.2"` |

### 4.5 Documentation and tests

| File | Change | What it does |
|---|---|---|
| `STM_DOC/Desarrollo/MAPA_LINEA_BASE_DEVCHATGPTIA.md` | **New** (+39) | Separates release v2.9.6, the branch, both viewers, Godot, and the DAO preview |
| `STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md` | **New** (+114) | Phases 0–4, deliverables, review limits |
| `src/tests/test_gestor_rutas.py` | **New** (+85) | 7 tests for the canonical router |
| `README.md`, `README_EN.md` | Status | v2.9.6 badge, branch-status notice, and link to the map |

---

## 5. Code detail and explanation

### 5.1 One router: `GestorRutas` and `RUTAS`

Previously `rutas.py` was a flat list of constants. Any consumer needing a different hierarchy (tests, CI, another checkout) had to duplicate calculations. The logic now lives in one class:

```python
class GestorRutas:
    """Computes project paths from the `.dev` root."""

    def __init__(self, dev_dir: Path | str | None = None) -> None:
        modulo_actual = Path(__file__).resolve().parent
        self.DEV_DIR = Path(dev_dir).resolve() if dev_dir is not None else modulo_actual.parent.resolve()
        self.MODULOS_DIR = self.DEV_DIR / "modulos"
        self.CONTRUCCION_DIR = self.DEV_DIR.parent
        # ...
        self.PYCACHE_DIR = self.DEV_DIR / "pycache"
        self.VISOR_OUTPUT_DIR = (
            self.VISOR_HERRAMIENTAS_DIR / "bin" / "Debug" / "net8.0-windows" / "win-x64"
        )

    def asegurar_en_repositorio(self, ruta: Path | str) -> bool:
        """Checks that a resolved path stays inside the checkout."""
        try:
            candidata = Path(ruta).resolve()
            return candidata == self.REPO_ROOT or self.REPO_ROOT in candidata.parents
        except (OSError, RuntimeError, ValueError):
            return False

    def validar_frontera_carpetas(self) -> tuple[bool, list[str]]:
        rutas = (("VERSION_DIR", self.VERSION_DIR), ("DEV_DIR", self.DEV_DIR), ...)
        errores = [
            f"BOUNDARY VIOLATION: {nombre} ({ruta}) resolves outside {self.REPO_ROOT}"
            for nombre, ruta in rutas if not self.asegurar_en_repositorio(ruta)
        ]
        return not errores, errores


RUTAS = GestorRutas()

# Compatibility aliases: every path comes from the canonical instance.
DEV_DIR = RUTAS.DEV_DIR
PYTHON_EXE = RUTAS.PYTHON_EXE
GODOT_PROY_DIR = RUTAS.GODOT_PROY_DIR
```

**What it solves:** a single definition of the hierarchy, reusable boundary validation, and the ability to instantiate the manager over a temporary tree (`GestorRutas(tmp_path/...)`) without touching the real checkout. The aliases keep old modules working while they migrate.

### 5.2 Asynchronous startup with an allowlist and AST auditing

The orchestrator no longer imports tree modules blindly. It preloads only three known libraries and audits the rest without executing it:

```python
MODULOS_INICIO: Final[Tuple[Tuple[str, Optional[str]], ...]] = (
    ("LC_STM.seq2seq", "health_check"),
    ("STMIPFS.nodo", None),
    ("STM_HRTS.STM_DEF.motor", None),
)

DIRECTORIOS_EXCLUIDOS: Final[frozenset[str]] = frozenset({
    "bin", "obj", "__pycache__", ".pytest_cache", ".ruff_cache",
    "actualizaciones", "versionesderefuerzo", "_herramientas",
})

async def _cargar_modulo(self, nombre: str, comprobacion: Optional[str]) -> Dict[str, Any]:
    modulo = sys.modules.get(nombre)
    if modulo is not None:
        estado = "already_loaded"
    else:
        try:
            modulo = await asyncio.to_thread(importlib.import_module, nombre)
            estado = "loaded"
        except Exception as error:  # optional modules must not block core startup
            return {"modulo": nombre, "estado": "unavailable", "error": str(error)}
    # ... runs the check (e.g. health_check) in another thread

def _auditar_archivos_python(self) -> Dict[str, Any]:
    for ruta in self.src_dir.rglob("*.py"):
        ...
        ast.parse(ruta.read_text(encoding="utf-8-sig"), filename=etiqueta)
```

**What it solves:** (a) startup no longer blocks the UI thread; (b) a failed optional module does not prevent core startup; (c) tests are inventoried but **not imported** into the main process; (d) syntax errors are reported without executing anything. The console entry point is preserved:

```python
def main() -> int:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(main_async())
    raise RuntimeError("main() cannot run inside an active event loop; await main_async() instead")
```

### 5.3 Robust NDJSON server

Previously a client could send valid JSON that was not an object, or trigger an exception during dispatch, and the server thread would die. Now:

```python
if not isinstance(msg, dict):
    self._responder(conn, {"ok": False, "motivo": "expected a JSON object / se esperaba un objeto JSON"})
    return
try:
    respuesta = self._despachar_mensaje(msg)
except Exception as error:  # a client payload must never kill the server thread
    respuesta = {"ok": False, "motivo": f"internal error / error interno: {error}"}
self._responder(conn, respuesta)
```

Shutdown is now orderly:

```python
srv, self._socket_srv = self._socket_srv, None
if srv is not None:
    try:
        srv.close()
    except OSError:
        pass
hilo, self._servidor_hilo = self._servidor_hilo, None
if hilo is not None and hilo.is_alive():
    hilo.join(timeout=2.0)
```

Also, `arrancar_servidor` closes the socket if `bind` fails (`srv = None` before the `try`), avoiding orphaned descriptors.

### 5.4 The Community path pointed to a non-existent folder

The previous version duplicated `VersionDesesion` when resolving the community proposals directory:

```python
# before: <repo>/VersionDesesion/SistemaPrincipal/...   (does not exist)
COMUNIDAD_DIR: Path = (
    Path(__file__).resolve().parents[7]
    / "VersionDesesion"
    / "SistemaPrincipal" / "PRY" / "Archivo" / "Comunidad"
)

# after: <repo>/VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad
COMUNIDAD_DIR: Path = (
    Path(__file__).resolve().parents[7]
    / "SistemaPrincipal" / "PRY" / "Archivo" / "Comunidad"
)
```

**What it solves:** indexing community proposals returned empty or failed; it now resolves to the real directory (verified: it exists and contains the proposals).

### 5.5 Agent import and cleanups

```python
# before: broke when the helper module was unavailable
from ._imports import importar_agente
clase = importar_agente()

# after: uses the reference already resolved at module load
clase = importar_agente() if importar_agente is not None else None
```

Unused imports are also removed (`signal`, `urllib.*`, `Callable`, `Union`), along with an unnecessary `f` on a placeholder-free `print`, an unconsumed latency variable, and the never-read `max_skew` parameter of `_nonce_fresco`.

### 5.6 Fail-closed OTA: extraction, download, and application

**Extraction** (`AppExtractor.cs`): a version marker without `godot_sha256` is no longer considered valid.

```csharp
// before: empty hash => treated as OK
bool godotOk = string.IsNullOrEmpty(expectedGodotHash) || CalcularSha256(GodotExePath) == expectedGodotHash;

// after: hash is mandatory and actually compared
bool godotOk = !string.IsNullOrWhiteSpace(expectedGodotHash) &&
    CalcularSha256(GodotExePath) == expectedGodotHash;

if (!File.Exists(godotEnServidor))
    throw new InvalidDataException("The embedded runtime does not contain the expected Godot executable.");
...
if (string.IsNullOrWhiteSpace(godotHash))
    throw new InvalidDataException("Could not compute the SHA-256 of the Godot executable.");
```

**Download** (`UpdateDownloader.cs`): the asset name is restricted to a plain `.exe` file (no paths, no invalid characters), closing the write-outside-`PendingDir` path.

**Application** (`UpdateApplier.cs`): it used to apply the first `.exe` found in the folder. It now requires the persisted state to identify the binary and all of name, path, size, and hash to match:

```csharp
if (!nuevoExe.StartsWith(pendingPrefix, StringComparison.OrdinalIgnoreCase) || !File.Exists(nuevoExe))
    return false;

var info = new FileInfo(nuevoExe);
if (info.Length != tamanoEsperado) return false;
using (var stream = File.OpenRead(nuevoExe))
{
    string hashReal = Convert.ToHexString(SHA256.HashData(stream));
    if (!hashReal.Equals(hashEsperado, StringComparison.OrdinalIgnoreCase)) return false;
}
```

**What it solves:** binary substitution, path traversal, and applying a truncated or unverified download.

### 5.7 Removal of the remote loader `STM_DEF/utils/session.py`

The deleted module fetched Ethereum transaction data, wrote JavaScript to a temporary file, and attempted to execute it with Node. This is the pattern documented as a **critical remote loader** in the project audits (the C2 dropper family handled by `STM_DEF`). It is removed:

- `STM_DEF/utils/session.py` (−58 lines).
- Its top-level import in `STM_DEF/__main__.py` (−1 line).

Residual reference check in code (excluding documentation):

```text
$ git grep -n "utils\.session" -- TLLDCD/src .dev
# (no results in code; only the historical mention in PLAN)
```

**Declared pending work:** review indirect imports and validate with CI in an isolated environment before declaring the vector fully closed.

### 5.8 Python 3.15.2 with no system fallback

```python
def obtener_python_activo(estricto: bool = False) -> Path:
    """Selects Python 3.15.2 inside .dev; never falls back to the global interpreter."""
    for candidato in (PYTHON_EXE, VENV_PYTHON):
        if not candidato.is_file():
            continue
        res = subprocess.run(
            [str(candidato), "--version"], capture_output=True, text=True, timeout=5, check=False
        )
        version = (res.stdout or res.stderr).strip()
        if res.returncode == 0 and version == "Python 3.15.2":
            return candidato
        raise RuntimeError(
            f"Python 3.15.2 is required inside .dev; {candidato} reports {version or res.returncode}."
        )
    raise RuntimeError(
        f"Python 3.15.2 was not found in {PYTHON_EXE} or {VENV_PYTHON}; "
        "the global Python will not be used."
    )
```

`PYTHONHOME` is exported only if the interpreter is `.dev/.python`, and `VIRTUAL_ENV` only if it really is the venv; otherwise both are removed from the environment so tools are not given false information. Launchers (`.bat`/`.ps1`) also prefer `.dev/.python` and fail with a clear message instead of using the PATH `python`.

### 5.9 Workflows centralized in `.dev` (explicit decision)

`github_actions.py` pins the location and reports the real state:

```python
def centralizar_workflows_github() -> EstadoWorkflows:
    DEV_GITHUB_WORKFLOWS_DIR.mkdir(parents=True, exist_ok=True)
    ...
    raiz_github = REPO_ROOT / ".github"
    workflows_raiz = raiz_github / "workflows"
    ci_activa = workflows_raiz.is_dir() and any(
        ruta.is_file() for patron in ("*.yml", "*.yaml") for ruta in workflows_raiz.glob(patron)
    )
    aviso = (
        "GitHub Actions will not discover the workflows until they are in /.github/workflows."
        if not ci_activa
        else "There are workflows in GitHub's discovery path."
    )
```

**Consequence the community must decide:** with workflows only in `.dev/.github/workflows`, **GitHub runs no CI**. This is an owner decision (2026-11-30), not an oversight. The alternative is keeping a mirror in `/.github/workflows` for remote discovery.

### 5.10 Viewer: versioned DLL and asset-free build

```python
dlls = tuple(path for path in VISOR_OUTPUT_DIR.glob("DAOLCDMWoldVirtualP2P3Dv*.dll") if path.is_file())
dll = max(dlls, key=lambda path: path.stat().st_mtime) if dlls else None
...
"/p:SkipGodotAssets=true",
```

**What it solves:** the manager no longer depends on a fixed `v2.8.4.dll` name; it reports the newest DLL found and allows a diagnostic build without local assets.

### 5.11 New router tests

`src/tests/test_gestor_rutas.py` (7 tests) covers canonical derivation, `.dev` containment, relative resolution, product paths inside the checkout, rejection of external paths, instantiation over a temporary tree, and the boundary validator. Excerpt:

```python
def test_rechaza_rutas_que_salen_del_checkout() -> None:
    exterior = RUTAS.REPO_ROOT.parent / "outside-the-checkout"
    assert not RUTAS.asegurar_en_repositorio(exterior)

def test_instancia_personalizada_deriva_toda_la_jerarquia(tmp_path: Path) -> None:
    dev_temporal = tmp_path / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / ".dev"
    rutas = GestorRutas(dev_temporal)
    assert rutas.DEV_DIR == dev_temporal.resolve()
    assert rutas.REPO_ROOT == tmp_path.resolve()
```

---

## 6. Full file inventory (32)

| # | File | Δ | Group |
|---|---|---|---|
| 1 | `.gitignore` | +5 | Hygiene |
| 2 | `README.md` | 8 | Documentation |
| 3 | `README_EN.md` | 6 | Documentation |
| 4 | `.dev/.github/workflows/ci.yml` | 47 | CI |
| 5 | `.dev/.github/workflows/stm_def.yml` | 20 | CI |
| 6 | `.dev/.vscode/launch.json` | 31 | Environment |
| 7 | `.dev/.vscode/settings.json` | 2 | Environment |
| 8 | `.dev/README.md` | 17 | Documentation |
| 9 | `.dev/gestor.bat` | 5 | Environment |
| 10 | `.dev/gestor_entorno.py` | 43 | Environment |
| 11 | `.dev/modulos/__init__.py` | 15 | Routes |
| 12 | `.dev/modulos/dependencias.py` | 4 | Environment |
| 13 | `.dev/modulos/entorno.py` | 127 | Environment |
| 14 | `.dev/modulos/github_actions.py` | **+52** | CI |
| 15 | `.dev/modulos/rutas.py` | 370 | Routes |
| 16 | `.dev/modulos/seguridad_entorno.py` | 26 | Security |
| 17 | `.dev/modulos/visor_mgr.py` | 10 | Viewer |
| 18 | `.dev/run_pytest.bat` | 9 | Environment |
| 19 | `.dev/run_pytest.ps1` | 6 | Environment |
| 20 | `STMGNRL/SistemaGeneral/mainLCSTM.py` | +223/−20 | Orchestrator |
| 21 | `STM_DOC/Desarrollo/MAPA_LINEA_BASE_DEVCHATGPTIA.md` | **+39** | Documentation |
| 22 | `STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md` | **+114** | Documentation |
| 23 | `STM_HRTS/.github/workflows/ci.yml` | **−114** | CI (duplicate) |
| 24 | `STM_HRTS/STM_DEF/.github/workflows/stm_def.yml` | **−57** | CI (duplicate) |
| 25 | `STM_HRTS/STM_DEF/__main__.py` | −1 | Security |
| 26 | `STM_HRTS/STM_DEF/utils/session.py` | **−58** | Security |
| 27 | `STM_HRTS/utils/add_utils/pyproject.toml` | 2 | Python |
| 28 | `STM_HRTS/utils/add_utils/pytest.ini` | **−8** | Tests |
| 29 | `VSC#/.../HerraMientas/AppExtractor.cs` | 7 | OTA |
| 30 | `VSC#/.../STM_actualizar/UpdateApplier.cs` | 41 | OTA |
| 31 | `VSC#/.../STM_actualizar/UpdateDownloader.cs` | 7 | OTA |
| 32 | `src/tests/test_gestor_rutas.py` | **+85** | Tests |

---

## 7. Decision points for the debate

| # | Decision | Context | Recommendation |
|---|---|---|---|
| D1 | Pin `requires-python = "==3.15.2"` and CI runner to 3.15.2 | May not be available on every runner/machine | Keep it for the workshop; open `>=3.15,<3.16` if the community needs more room |
| D2 | CI only in `.dev/.github/workflows` (remote CI inactive) | Explicit owner decision | Accept with the documented notice; or add an automatic mirror in `/.github/workflows` if GitHub CI is wanted |
| D3 | Removal of `STM_DEF/utils/session.py` | Critical remote loader | Accept; complete indirect-import review and an isolated-environment test |
| D4 | Startup allowlist (3 modules) | Prevents indiscriminate execution | Accept; extend only with library modules that have no side effects |
| D5 | Global Python blocked (no fallback) | Breaks anyone relying on the system interpreter | Accept for the workshop; document the requirement in the collaboration guide |
| D6 | `Index.html` / `index.html` case collision | Windows allows only one file per name; git tracks both | Decide in the debate whether to rename one; not touched by this merge |
| D7 | Publication/release | This merge touches no binaries or tags | Out of scope; handle it in the release debate |

---

## 8. Reproducible evidence

Any reviewer can repeat:

```bash
# 1. Ancestry and conflicts
git fetch origin DevDAO DevChatGPTIA
git merge-base --is-ancestor origin/DevDAO HEAD   # exit 0
git merge-tree --write-tree --name-only --no-messages HEAD origin/DevDAO  # exit 0, no files

# 2. Own commits
git log --oneline origin/DevDAO..HEAD            # 2 commits
git diff --stat origin/DevDAO..HEAD              # 32 files

# 3. Router tests (from .dev, with the private Python)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev
./venv/Scripts/python.exe -m pytest ../TLLDCD/src/tests/test_gestor_rutas.py -q
# 7 passed
```

**Results obtained while writing this invitation:** ancestry ✔, conflict-free `merge-tree` ✔, 7/7 tests ✔.

---

## 9. Limits of this proposal (honesty about what was verified)

- **No CI was run on GitHub**: workflows live in `.dev` and are not discovered from the root by explicit decision.
- **The 3D world and UI were not exercised** in this review; the evidence is static and unit-level.
- **The packaged viewer and end-to-end OTA were not tested**; C# changes were reviewed by reading and are pending compilation.
- **The Windows sandbox** introduces known limitations (Python writes confined to `.dev`, pytest cache denied at the root); these are not presented as code defects.
- The README keeps the `7c19644e` reference as the **review baseline**; the current HEAD after the rebase is `8ca051ea`. It will be updated in a later commit if the community considers it necessary.

---

## 10. How to participate and track

1. **Comment** on the PR/debate thread with D1–D7 marked `approve`, `change`, or `reject`.
2. **Reproduce** §8 and attach the output (OS, interpreter, date).
3. **Security-review** §5.7 (remote loader removal) and §5.6 (OTA).
4. **Validate** the CI state against decision D2.

Approval checklist for the `DevChatGPTIA` → `DevDAO` merge:

- [ ] D1–D7 resolved and recorded in this document (or in the thread).
- [ ] §8 tests green on at least one Windows and one Linux machine.
- [ ] Security review of the `utils.session` removal completed.
- [ ] `git grep "utils\.session"` shows no code references.
- [ ] Remote CI decision (D2) applied.
- [ ] Fast-forward confirmed (or rebase of the target branch if `DevDAO` has advanced).

**Tracking:** this document is updated with the debate outcome. The `DevChatGPTIA` branch is not merged into `DevDAO` until the checklist is complete and the community approves it.

---

*Invitation prepared on 2026-11-30 against HEAD `8ca051ea` of `DevChatGPTIA`. Supporting documentation: `MAPA_LINEA_BASE_DEVCHATGPTIA.md` and `PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md`, in this same folder.*
