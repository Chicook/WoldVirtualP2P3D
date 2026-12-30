# Invitación al debate de merge: `DevChatGPTIA` → `DevDAO`

**Fecha de la invitación:** 2026-11-30
**Rama origen:** `DevChatGPTIA`
**Rama destino propuesta:** `DevDAO`
**HEAD de origen:** `8ca051ea` (2 commits sobre `DevDAO`)
**Base de revisión documentada:** `7c19644e` (merge del PR #148)
**Estado de integración:** rebase completado; `DevDAO` es ancestro de la rama; `git merge-tree` sin conflictos (exit 0)
**Naturaleza del documento:** invitación a revisión y decisión. No ejecuta cambios de ramas, releases ni binarios.

---

## 1. Resumen ejecutivo

Esta rama incorpora **DevDAO íntegramente** (fue rebasada sobre `26ebbfdb`, punta actual de `DevDAO`) y añade **dos commits propios**:

| Commit | Título | Alcance |
|---|---|---|
| `23cfc404` | Centralize development routes and add unit tests | 31 ficheros, +743/−593 |
| `8ca051ea` | fix(mainLCSTM): corregir ruta de Comunidad, import del agente y socket | `mainLCSTM.py`, +223/−20 |

Total frente a `DevDAO`: **32 ficheros, +966/−613 líneas**.

Las áreas tocadas son:

1. **Enrutador único** del taller Python (`GestorRutas` / `RUTAS`) y entorno aislado 3.15.2.
2. **Arranque asíncrono y auditoría estática (AST)** del orquestador central `mainLCSTM.py`.
3. **Robustez del servidor NDJSON** de LucIA (socket).
4. **Corrección de la ruta de Comunidad** y de la importación del agente.
5. **Endurecimiento OTA**: extracción, descarga y aplicación de actualizaciones.
6. **Retirada de un cargador remoto** (`STM_DEF/utils/session.py`).
7. **Documentación de línea base** (mapa + plan) y **pruebas unitarias nuevas** de rutas.
8. **Actualización de CI fuente** (Python 3.15.2, venv en `.dev`, sin `continue-on-error`).

**Petición concreta a la comunidad:** revisar los puntos de decisión de la §7, validar la evidencia de la §8 y aprobar o rechazar el merge. La rama contiene DevDAO completa, por lo que el merge en `DevDAO` sería **fast-forward** mientras `DevDAO` no avance.

---

## 2. Estado verificado de la integración

Comprobaciones ejecutadas antes de redactar esta invitación:

```text
$ git merge-base --is-ancestor origin/DevDAO HEAD
# exit 0  → DevDAO ya es ancestro; el merge no reintroduce conflictos

$ git merge-tree --write-tree --name-only --no-messages HEAD origin/DevDAO
# 5770bbc4…          (árbol resultado)
# exit 0             (sin lista de ficheros en conflicto)

$ git rev-list --count origin/DevDAO..HEAD
2

$ git diff --stat origin/DevDAO..HEAD
32 files changed, 966 insertions(+), 613 deletions(-)
```

Prueba unitaria nueva (ejecutada en `.dev` con Python privado 3.15.2):

```text
$ .dev/venv/Scripts/python.exe -m pytest TLLDCD/src/tests/test_gestor_rutas.py -q
.......                                                        [100%]
7 passed, 1 warning in 0.13s
```

El único aviso es del sandbox local (`could not create cache path …`); no es un fallo del código.

---

## 3. Qué entra y qué NO entra en este merge

**Entra:**

- Fuentes Python del taller (`TLLDCD/src/STMGNRL`, `STM_HRTS`, pruebas).
- Gestor de entorno y módulos de `.dev` (rutas, workflows, pytest, VS Code).
- Fuentes C# del visor (`AppExtractor`, `UpdateApplier`, `UpdateDownloader`).
- Documentación de desarrollo (`STM_DOC/Desarrollo/`).
- README ES/EN con estado de rama actualizado.

**No entra:**

- Cambios en `main` ni en ninguna release publicada.
- Binarios, PCK, assets de avatares o carpetas de versión.
- Artefactos de runtime (p. ej. `cierre_sesion_blockchain.json`, que queda en su versión versionada).
- La vista previa DAO 2.9.3, que el mapa clasifica como producto experimental separado.

---

## 4. Mapa de cambios por área

### 4.1 Enrutador y entorno `.dev`

| Fichero | Cambio | Qué hace |
|---|---|---|
| `.dev/modulos/rutas.py` | Reescritura (+370/−…) | Introduce `GestorRutas` y la instancia `RUTAS`; conserva aliases de compatibilidad |
| `.dev/modulos/__init__.py` | Exportaciones | Expone `GestorRutas`, `RUTAS`, `centralizar_workflows_github` y rutas nuevas |
| `.dev/modulos/entorno.py` | Simplificación (−127…) | Python estricto 3.15.2; ya no hay fallback a `sys.executable`; `PYTHONHOME`/`VIRTUAL_ENV` condicionales |
| `.dev/modulos/seguridad_entorno.py` | Refuerzo | `obtener_interprete_seguro` valida `--version` exacta |
| `.dev/modulos/dependencias.py` | Ajuste | Comparación exacta `"Python 3.15.2"` |
| `.dev/modulos/github_actions.py` | **Nuevo** (+52) | Fija workflows en `.dev/.github/workflows` y reporta si la CI remota está activa |
| `.dev/modulos/visor_mgr.py` | Ajuste | Busca la DLL por patrón de versión; compila con `SkipGodotAssets=true` |
| `.dev/gestor_entorno.py` | Integración | Usa `RUTAS`, `centralizar_workflows_github()`; informe sin versión fija |
| `.dev/gestor.bat`, `run_pytest.bat`, `run_pytest.ps1` | Ajuste | Prioriza `.dev/.python`; sin fallback al Python global; `PYTHONPYCACHEPREFIX` |
| `.dev/.vscode/launch.json`, `settings.json` | Ajuste | Rutas relativas al workspace; bytecode en `.dev/pycache` |
| `.dev/README.md` | Documentación | Explica `GestorRutas` y el estado de la CI |
| `.dev/.github/workflows/ci.yml`, `stm_def.yml` | Actualización | Python 3.15.2, venv bajo `.dev`, sin `continue-on-error`, más selftests y `dotnet test` |

### 4.2 Orquestador central `mainLCSTM.py`

| Cambio | Qué hace |
|---|---|
| Clase `LCsistema` | Precarga asíncrona de una allowlist de módulos y auditoría AST del árbol |
| `main_async()` / `main()` | Mantiene la entrada de consola; delega en `asyncio.run` |
| Corrección `COMUNIDAD_DIR` | Elimina un `VersionDesesion` duplicado en la ruta |
| Servidor NDJSON | Valida objeto JSON, captura errores por cliente, cierra socket correctamente |
| Import del agente | Usa la referencia ya importada y tolera ausencia |
| Limpiezas | Imports/f-strings/variables sin uso |

### 4.3 Seguridad OTA (C#)

| Fichero | Cambio | Qué hace |
|---|---|---|
| `HerraMientas/AppExtractor.cs` | Fail-closed | Hash de Godot vacío invalida la caché; falla si falta el ejecutable o su hash |
| `STM_actualizar/UpdateDownloader.cs` | Validación | Rechaza nombres de asset que no sean `*.exe` simples |
| `STM_actualizar/UpdateApplier.cs` | Verificación | Exige nombre, ruta, tamaño y SHA-256 coincidentes antes de aplicar |

### 4.4 Seguridad del subsistema defensivo

| Fichero | Cambio | Qué hace |
|---|---|---|
| `STM_DEF/utils/session.py` | **Eliminado** (−58) | Era un cargador remoto: consultaba datos de Ethereum, escribía JS temporal y lo ejecutaba con Node |
| `STM_DEF/__main__.py` | −1 línea | Elimina `import utils.session`, innecesario y dependiente del módulo retirado |
| `STM_HRTS/.github/workflows/*` | **Eliminados** (−114/−57) | Duplicados; los workflows fuente viven en `.dev/.github/workflows` |
| `STM_HRTS/utils/add_utils/pytest.ini` | **Eliminado** (−8) | Configuración duplicada; queda solo `.dev/pytest.ini` |
| `STM_HRTS/utils/add_utils/pyproject.toml` | Fijación | `requires-python = "==3.15.2"` |

### 4.5 Documentación y pruebas

| Fichero | Cambio | Qué hace |
|---|---|---|
| `STM_DOC/Desarrollo/MAPA_LINEA_BASE_DEVCHATGPTIA.md` | **Nuevo** (+39) | Distingue release v2.9.6, rama, visores, Godot y vista previa DAO |
| `STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md` | **Nuevo** (+114) | Fases 0–4, entregables, límites de la revisión |
| `src/tests/test_gestor_rutas.py` | **Nuevo** (+85) | 7 pruebas del enrutador canónico |
| `README.md`, `README_EN.md` | Estado | Badge v2.9.6, aviso de vigencia de rama y enlace al mapa |

---

## 5. Detalle con código y explicación

### 5.1 Un solo enrutador: `GestorRutas` y `RUTAS`

Antes, `rutas.py` era una lista plana de constantes. Cualquier consumidor que necesitara una jerarquía distinta (pruebas, CI, otro checkout) tenía que duplicar cálculos. Ahora la lógica vive en una clase:

```python
class GestorRutas:
    """Calcula las rutas del proyecto a partir de la raíz `.dev`."""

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
        """Comprueba que una ruta resuelta quede dentro del checkout."""
        try:
            candidata = Path(ruta).resolve()
            return candidata == self.REPO_ROOT or self.REPO_ROOT in candidata.parents
        except (OSError, RuntimeError, ValueError):
            return False

    def validar_frontera_carpetas(self) -> tuple[bool, list[str]]:
        rutas = (("VERSION_DIR", self.VERSION_DIR), ("DEV_DIR", self.DEV_DIR), ...)
        errores = [
            f"VIOLACIÓN DE FRONTERA: {nombre} ({ruta}) se resuelve fuera de {self.REPO_ROOT}"
            for nombre, ruta in rutas if not self.asegurar_en_repositorio(ruta)
        ]
        return not errores, errores


RUTAS = GestorRutas()

# Aliases de compatibilidad: todas sus rutas proceden de la instancia canónica.
DEV_DIR = RUTAS.DEV_DIR
PYTHON_EXE = RUTAS.PYTHON_EXE
GODOT_PROY_DIR = RUTAS.GODOT_PROY_DIR
```

**Qué resuelve:** una sola definición de la jerarquía, validación de frontera reutilizable y posibilidad de instanciar el gestor sobre un árbol temporal (`GestorRutas(tmp_path/...)`) sin tocar el checkout real. Los aliases mantienen operativos los módulos antiguos mientras migran.

### 5.2 Arranque asíncrono con allowlist y auditoría AST

El orquestador ya no importa módulos del árbol a ciegas. Precarga solo tres bibliotecas conocidas y audita el resto sin ejecutarlo:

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
    # ... ejecuta la comprobación (p. ej. health_check) en otro hilo

def _auditar_archivos_python(self) -> Dict[str, Any]:
    for ruta in self.src_dir.rglob("*.py"):
        ...
        ast.parse(ruta.read_text(encoding="utf-8-sig"), filename=etiqueta)
```

**Qué resuelve:** (a) el arranque no bloquea el hilo de interfaz; (b) un módulo opcional caído no impide iniciar el núcleo; (c) los tests se inventarían pero **no se importan** en el proceso principal; (d) los errores de sintaxis se reportan sin ejecutar nada. La entrada de consola se mantiene:

```python
def main() -> int:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(main_async())
    raise RuntimeError("main() cannot run inside an active event loop; await main_async() instead")
```

### 5.3 Servidor NDJSON robusto

Antes, un cliente podía enviar un JSON válido que no fuera objeto, o provocar una excepción en el despacho, y el hilo del servidor moría. Ahora:

```python
if not isinstance(msg, dict):
    self._responder(conn, {"ok": False, "motivo": "se esperaba un objeto JSON / expected a JSON object"})
    return
try:
    respuesta = self._despachar_mensaje(msg)
except Exception as error:  # a client payload must never kill the server thread
    respuesta = {"ok": False, "motivo": f"error interno / internal error: {error}"}
self._responder(conn, respuesta)
```

Y el cierre es ordenado:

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

Además, `arrancar_servidor` cierra el socket si falla el `bind` (`srv = None` antes del `try`), evitando descriptores huérfanos.

### 5.4 La ruta de Comunidad apuntaba a una carpeta inexistente

La versión anterior duplicaba `VersionDesesion` al resolver la propuesta comunitaria:

```python
# antes: <repo>/VersionDesesion/SistemaPrincipal/...   (no existe)
COMUNIDAD_DIR: Path = (
    Path(__file__).resolve().parents[7]
    / "VersionDesesion"
    / "SistemaPrincipal" / "PRY" / "Archivo" / "Comunidad"
)

# ahora: <repo>/VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad
COMUNIDAD_DIR: Path = (
    Path(__file__).resolve().parents[7]
    / "SistemaPrincipal" / "PRY" / "Archivo" / "Comunidad"
)
```

**Qué resuelve:** el indexado de propuestas comunitarias volvía vacío o fallaba; ahora resuelve al directorio real (verificado: existe y contiene las propuestas).

### 5.5 Importación del agente y limpieza

```python
# antes: rompía si el módulo auxiliar no estaba disponible
from ._imports import importar_agente
clase = importar_agente()

# ahora: usa la referencia ya resuelta al inicio del módulo
clase = importar_agente() if importar_agente is not None else None
```

También se eliminan imports sin uso (`signal`, `urllib.*`, `Callable`, `Union`), una `f` innecesaria en un `print` sin placeholders, una variable de latencia que no se consumía y el parámetro `max_skew` de `_nonce_fresco`, que nunca se leía.

### 5.6 OTA fail-closed: extracción, descarga y aplicación

**Extracción** (`AppExtractor.cs`): un marcador de versión sin `godot_sha256` ya no se considera válido.

```csharp
// antes: hash vacío => se daba por bueno
bool godotOk = string.IsNullOrEmpty(expectedGodotHash) || CalcularSha256(GodotExePath) == expectedGodotHash;

// ahora: hash obligatorio y comparación real
bool godotOk = !string.IsNullOrWhiteSpace(expectedGodotHash) &&
    CalcularSha256(GodotExePath) == expectedGodotHash;

if (!File.Exists(godotEnServidor))
    throw new InvalidDataException("El runtime embebido no contiene el ejecutable de Godot esperado.");
...
if (string.IsNullOrWhiteSpace(godotHash))
    throw new InvalidDataException("No se pudo calcular el SHA-256 del ejecutable de Godot.");
```

**Descarga** (`UpdateDownloader.cs`): el nombre del asset se restringe a un fichero simple `.exe` (sin rutas ni caracteres inválidos), cerrando la vía de escritura fuera de `PendingDir`.

**Aplicación** (`UpdateApplier.cs`): antes se aplicaba el primer `.exe` que apareciera en la carpeta. Ahora se exige que el estado persistido identifique el binario y que coincidan nombre, ruta, tamaño y hash:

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

**Qué resuelve:** sustitución de binario, path traversal y aplicación de una descarga truncada o distinta de la verificada.

### 5.7 Retirada del cargador remoto `STM_DEF/utils/session.py`

El módulo eliminado realizaba una petición a datos de transacciones Ethereum, escribía JavaScript en un fichero temporal e intentaba ejecutarlo con Node. Es el patrón documentado como **cargador remoto crítico** en las auditorías del proyecto (familia del dropper C2 tratado por `STM_DEF`). Se elimina:

- `STM_DEF/utils/session.py` (−58 líneas).
- Su import de nivel superior en `STM_DEF/__main__.py` (−1 línea).

Comprobación de referencias residuales en código (excluyendo documentación):

```text
$ git grep -n "utils\.session" -- TLLDCD/src .dev
# (sin resultados en código; solo la mención histórica del PLAN)
```

**Pendiente declarado:** revisar imports indirectos y validar con CI en entorno aislado antes de declarar el vector cerrado al 100 %.

### 5.8 Python 3.15.2 sin fallback al sistema

```python
def obtener_python_activo(estricto: bool = False) -> Path:
    """Selecciona Python 3.15.2 en .dev; no cae al intérprete global del sistema."""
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
            f"Se requiere Python 3.15.2 dentro de .dev; {candidato} informa {version or res.returncode}."
        )
    raise RuntimeError(
        f"No se encontró Python 3.15.2 en {PYTHON_EXE} ni en {VENV_PYTHON}; "
        "no se usará Python global."
    )
```

`PYTHONHOME` solo se exporta si el intérprete es `.dev/.python` y `VIRTUAL_ENV` solo si realmente es el venv; en caso contrario se retiran del entorno para no “mentir” a las herramientas. Los lanzadores (`.bat`/`.ps1`) también priorizan `.dev/.python` y fallan con mensaje claro en vez de usar `python` del PATH.

### 5.9 Workflows centralizados en `.dev` (decisión explícita)

`github_actions.py` fija la ubicación y reporta el estado real:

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
        "GitHub Actions no descubrirá los workflows mientras no estén en /.github/workflows."
        if not ci_activa
        else "Hay workflows en la ruta de descubrimiento de GitHub."
    )
```

**Consecuencia que debe decidir la comunidad:** con los workflows solo en `.dev/.github/workflows`, **GitHub no ejecuta CI**. Es una decisión del propietario (30-11-2026), no un olvido. La alternativa es mantener un espejo en `/.github/workflows` para el descubrimiento remoto.

### 5.10 Visor: DLL por versión y compilación sin assets

```python
dlls = tuple(path for path in VISOR_OUTPUT_DIR.glob("DAOLCDMWoldVirtualP2P3Dv*.dll") if path.is_file())
dll = max(dlls, key=lambda path: path.stat().st_mtime) if dlls else None
...
"/p:SkipGodotAssets=true",
```

**Qué resuelve:** el gestor ya no depende de un nombre fijo `v2.8.4.dll`; informa la DLL más reciente encontrada y permite un build diagnóstico sin assets locales.

### 5.11 Pruebas nuevas del enrutador

`src/tests/test_gestor_rutas.py` (7 pruebas) cubre: derivación canónica, contención en `.dev`, resolución relativa, rutas de producto dentro del checkout, rechazo de rutas externas, instanciación sobre árbol temporal y validador de frontera. Extracto:

```python
def test_rechaza_rutas_que_salen_del_checkout() -> None:
    exterior = RUTAS.REPO_ROOT.parent / "fuera-del-checkout"
    assert not RUTAS.asegurar_en_repositorio(exterior)

def test_instancia_personalizada_deriva_toda_la_jerarquia(tmp_path: Path) -> None:
    dev_temporal = tmp_path / "VersionDesesion" / "CONTRRF" / "RFC" / "CONTRUCCION" / ".dev"
    rutas = GestorRutas(dev_temporal)
    assert rutas.DEV_DIR == dev_temporal.resolve()
    assert rutas.REPO_ROOT == tmp_path.resolve()
```

---

## 6. Inventario completo de ficheros (32)

| # | Fichero | Δ | Grupo |
|---|---|---|---|
| 1 | `.gitignore` | +5 | Higiene |
| 2 | `README.md` | 8 | Documentación |
| 3 | `README_EN.md` | 6 | Documentación |
| 4 | `.dev/.github/workflows/ci.yml` | 47 | CI |
| 5 | `.dev/.github/workflows/stm_def.yml` | 20 | CI |
| 6 | `.dev/.vscode/launch.json` | 31 | Entorno |
| 7 | `.dev/.vscode/settings.json` | 2 | Entorno |
| 8 | `.dev/README.md` | 17 | Documentación |
| 9 | `.dev/gestor.bat` | 5 | Entorno |
| 10 | `.dev/gestor_entorno.py` | 43 | Entorno |
| 11 | `.dev/modulos/__init__.py` | 15 | Rutas |
| 12 | `.dev/modulos/dependencias.py` | 4 | Entorno |
| 13 | `.dev/modulos/entorno.py` | 127 | Entorno |
| 14 | `.dev/modulos/github_actions.py` | **+52** | CI |
| 15 | `.dev/modulos/rutas.py` | 370 | Rutas |
| 16 | `.dev/modulos/seguridad_entorno.py` | 26 | Seguridad |
| 17 | `.dev/modulos/visor_mgr.py` | 10 | Visor |
| 18 | `.dev/run_pytest.bat` | 9 | Entorno |
| 19 | `.dev/run_pytest.ps1` | 6 | Entorno |
| 20 | `STMGNRL/SistemaGeneral/mainLCSTM.py` | +223/−20 | Orquestador |
| 21 | `STM_DOC/Desarrollo/MAPA_LINEA_BASE_DEVCHATGPTIA.md` | **+39** | Documentación |
| 22 | `STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md` | **+114** | Documentación |
| 23 | `STM_HRTS/.github/workflows/ci.yml` | **−114** | CI (duplicado) |
| 24 | `STM_HRTS/STM_DEF/.github/workflows/stm_def.yml` | **−57** | CI (duplicado) |
| 25 | `STM_HRTS/STM_DEF/__main__.py` | −1 | Seguridad |
| 26 | `STM_HRTS/STM_DEF/utils/session.py` | **−58** | Seguridad |
| 27 | `STM_HRTS/utils/add_utils/pyproject.toml` | 2 | Python |
| 28 | `STM_HRTS/utils/add_utils/pytest.ini` | **−8** | Pruebas |
| 29 | `VSC#/.../HerraMientas/AppExtractor.cs` | 7 | OTA |
| 30 | `VSC#/.../STM_actualizar/UpdateApplier.cs` | 41 | OTA |
| 31 | `VSC#/.../STM_actualizar/UpdateDownloader.cs` | 7 | OTA |
| 32 | `src/tests/test_gestor_rutas.py` | **+85** | Pruebas |

---

## 7. Puntos de decisión para el debate

| # | Decisión | Contexto | Recomendación |
|---|---|---|---|
| D1 | Fijar `requires-python = "==3.15.2"` y runner CI en 3.15.2 | Puede no estar disponible en todos los runners/equipos | Mantener para el taller; abrir `>=3.15,<3.16` si la comunidad necesita más holgura |
| D2 | CI solo en `.dev/.github/workflows` (CI remota inactiva) | Decisión expresa del propietario | Aceptar con el aviso documentado; o espejo automático en `/.github/workflows` si se quiere CI en GitHub |
| D3 | Eliminación de `STM_DEF/utils/session.py` | Cargador remoto crítico | Aceptar; completar revisión de imports indirectos y prueba en entorno aislado |
| D4 | Allowlist de arranque (3 módulos) | Evita ejecución indiscriminada | Aceptar; ampliar solo con módulos de biblioteca sin efectos laterales |
| D5 | Bloqueo del Python global (sin fallback) | Rompe a quien dependiera del intérprete del sistema | Aceptar para el taller; documentar el requisito en la guía de colaboración |
| D6 | Colisión de mayúsculas `Index.html` / `index.html` | Windows solo permite un fichero por nombre; git rastrea ambos | Decidir en el debate si se renombra uno; no se toca en este merge |
| D7 | Publicación/release | Este merge no toca binarios ni tags | Fuera de alcance; tratar en el debate de release |

---

## 8. Evidencia reproducible

Cualquier revisora o revisor puede repetir:

```bash
# 1. Ancestro y conflictos
git fetch origin DevDAO DevChatGPTIA
git merge-base --is-ancestor origin/DevDAO HEAD   # exit 0
git merge-tree --write-tree --name-only --no-messages HEAD origin/DevDAO  # exit 0, sin ficheros

# 2. Commits propios
git log --oneline origin/DevDAO..HEAD            # 2 commits
git diff --stat origin/DevDAO..HEAD              # 32 files

# 3. Pruebas del enrutador (desde .dev, con el Python privado)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev
./venv/Scripts/python.exe -m pytest ../TLLDCD/src/tests/test_gestor_rutas.py -q
# 7 passed
```

**Resultados obtenidos al redactar esta invitación:** ancestro ✔, `merge-tree` sin conflictos ✔, 7/7 pruebas ✔.

---

## 9. Límites de esta propuesta (honestidad sobre lo verificado)

- **No se ejecutó CI en GitHub**: los workflows están en `.dev` y no se descubren desde la raíz por decisión explícita.
- **No se ejecutó el mundo 3D ni la interfaz** en esta revisión; la evidencia es estática y unitaria.
- **No se probó el visor empaquetado** ni la actualización OTA de extremo a extremo; los cambios C# están revisados por lectura y compilación pendiente.
- **El sandbox Windows** introduce limitaciones conocidas (escrituras de Python confinadas a `.dev`, caché de pytest denegada en raíz); no se presentan como defectos del código.
- El README conserva la referencia a `7c19644e` como **base de revisión**; el HEAD actual tras el rebase es `8ca051ea`. Se actualizará en un commit posterior si la comunidad lo estima necesario.

---

## 10. Cómo participar y seguimiento

1. **Comentar** en el hilo del PR/debate indicando D1–D7 con `aprobar`, `cambiar` o `rechazar`.
2. **Reproducir** la §8 y adjuntar salida (SO, intérprete, fecha).
3. **Revisar seguridad** de la §5.7 (retirada del cargador remoto) y de la §5.6 (OTA).
4. **Validar** el estado de la CI con la decisión D2.

Checklist de aprobación para el merge `DevChatGPTIA` → `DevDAO`:

- [ ] D1–D7 resueltas y registradas en este documento (o en el hilo).
- [ ] Pruebas de §8 verdes en al menos un Windows y un Linux.
- [ ] Revisión de seguridad de la retirada de `utils.session` completada.
- [ ] `git grep "utils\.session"` sin referencias en código.
- [ ] Decisión sobre CI remota (D2) aplicada.
- [ ] Confirmado que el merge es fast-forward (o rebase de la rama destino si `DevDAO` avanzó).

**Seguimiento:** este documento se actualiza con el resultado del debate. La rama `DevChatGPTIA` no se fusiona en `DevDAO` hasta que el checklist esté completo y la comunidad lo apruebe.

---

*Invitación preparada el 2026-11-30 sobre el HEAD `8ca051ea` de `DevChatGPTIA`. Documentación de apoyo: `MAPA_LINEA_BASE_DEVCHATGPTIA.md` y `PLAN_DESARROLLO_DEVCHATGPTIA_2026-11-30.md`, en esta misma carpeta.*
