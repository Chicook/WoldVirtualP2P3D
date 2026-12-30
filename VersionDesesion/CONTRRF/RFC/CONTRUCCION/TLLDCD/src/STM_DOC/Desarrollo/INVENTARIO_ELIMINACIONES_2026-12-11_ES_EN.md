# Inventario de eliminaciones · `DevDeepSeekHarnessIA` vs `WoldVirtualP2P3D`

**Fecha:** 2026-12-11 · **Rama:** `DevDeepSeekHarnessIA` · **Base:** `origin/WoldVirtualP2P3D`

Cierra el punto **C2** del plan de desarrollo: confirmar que las ~284 eliminaciones
no se llevan por delante LucIA, los avatares ni el PCK.

---

## ES

### Método

```bash
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD
```

Git avisa de **varias bases de merge** (la rama divergió en dos puntos). El
número es una cota superior: incluye ficheros que la base tiene y esta rama no,
aunque no los haya borrado un commit propio. El recuento medido es **286**.

### Resultado

| Grupo | Ficheros | Origen |
|---|---:|---|
| `MTBGT/WoldVirtualP2P3D/lucia3D/LcshLucIA/**` (árbol duplicado) | 241 | Commit `efd56bad` *refactor(f5): retirar duplicados legacy y unificar version y PCK* |
| Resto de `CONTRRF/CONTRUCCION` | 44 | Limpieza y consolidación de la rama |
| `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/Index.html` | 1 | Artefacto de colisión de mayúsculas en Windows (`Index.html`/`index.html`), no es pérdida de contenido |
| **Total** | **286** | |

### Comprobaciones de no pérdida

| Comprobación | Resultado |
|---|---|
| Avatares (`avatares/`, `avtrnCRS/`) eliminados | **0** |
| LucIA canónica presente | **Sí**: `lucia3D/GLTF_lucIA/AreaDeTrabajo/Constructor3D_IA/` conserva `LucIA_Interfaz.tscn`, `LucIAbsIA.tscn`, `gdscrip/lucia_cliente.gd`, `lucia_oficina.gd`, `lucia_personaje.gd` |
| ¿Son duplicados? | **Sí**: los 241 borrados viven bajo `lucia3D/LcshLucIA/**`, una copia del árbol que sigue en `lucia3D/GLTF_lucIA/**` |
| PCK del árbol | **Intacto**: 508 086 360 B · SHA-256 `5d1ddef9…` (anclado en `VERSION.json`) |
| PCK declarado | `verificar-pck` → `[OK]` |

### Distribución por extensión

| Ext | Nº | Ext | Nº |
|---|---:|---|---:|
| `.py` | 103 | `.jpg` | 8 |
| `.png` | 99 | `.gd` | 6 |
| `.cs` | 26 | `.uid` | 6 |
| `.md` | 14 | `.json` | 3 |
| `.xaml` | 9 | `.yml` | 2 |

Resto (`.html`, `.tscn`, `.editorconfig`, `.bat`, `.csproj`, `.godot`, `.gdignore`, `.gitignore`): 15.

### Riesgo residual

Las bases de merge múltiples hacen que este diff **no** sea la lista de lo que
borraría un merge. Antes de fusionar hacia `WoldVirtualP2P3D` hay que repetir el
diff contra la base elegida y comprobar que las únicas bajas son las 241 de
`LcshLucIA/**` y el `Index.html` de la colisión de mayúsculas.

### Reproducir

```bash
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | wc -l
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | grep -Ei 'avatares|avtrnCRS'   # 0
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | grep 'lucia3D/LcshLucIA/' | wc -l  # 241
python .dev/gestor_entorno.py verificar-pck
```

---

## EN

### Method

```bash
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD
```

Git reports **multiple merge bases** because the branch diverged twice, so the
count is an upper bound: it includes files the base has and this branch does
not, even when no branch commit removed them. Measured total: **286**.

### Result

| Group | Files | Origin |
|---|---:|---|
| `MTBGT/WoldVirtualP2P3D/lucia3D/LcshLucIA/**` (duplicated tree) | 241 | Commit `efd56bad` *refactor(f5): retire legacy duplicates and unify version/PCK* |
| Remaining `CONTRRF/CONTRUCCION` | 44 | Branch cleanup and consolidation |
| `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/Index.html` | 1 | Windows case-collision artifact (`Index.html`/`index.html`), not content loss |
| **Total** | **286** | |

### No-loss checks

| Check | Result |
|---|---|
| Avatars removed (`avatares/`, `avtrnCRS/`) | **0** |
| Canonical LucIA present | **Yes**: `lucia3D/GLTF_lucIA/AreaDeTrabajo/Constructor3D_IA/` keeps `LucIA_Interfaz.tscn`, `LucIAbsIA.tscn`, `gdscrip/lucia_cliente.gd`, `lucia_oficina.gd`, `lucia_personaje.gd` |
| Duplicates? | **Yes**: the 241 removed files live under `lucia3D/LcshLucIA/**`, a copy of the tree that remains at `lucia3D/GLTF_lucIA/**` |
| Tree PCK | **Untouched**: 508 086 360 B · SHA-256 `5d1ddef9…` (anchored in `VERSION.json`) |
| Declared PCK | `verificar-pck` → `[OK]` |

### Residual risk

Multiple merge bases mean this diff is **not** the list a merge would delete.
Before merging into `WoldVirtualP2P3D`, re-run the diff against the chosen base
and confirm the only removals are the 241 `LcshLucIA/**` files and the
case-collision `Index.html`.

### Reproduce

```bash
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | wc -l
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | grep -Ei 'avatares|avtrnCRS'   # 0
git diff --diff-filter=D --name-only origin/WoldVirtualP2P3D...HEAD | grep 'lucia3D/LcshLucIA/' | wc -l  # 241
python .dev/gestor_entorno.py verificar-pck
```
