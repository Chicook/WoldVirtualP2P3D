# Estructura modular: `.dev` para dependencias y herramientas / Modular structure: `.dev` for dependencies and tooling

**Fecha / Date:** 2026-11-30 · **Rama / Branch:** `DevQoderIA` · **Commit / Commit:** [`4e4eddf7`](https://github.com/Chicook/WoldVirtualP2P3D/commit/4e4eddf7723fb94e23c064b043802652841697df)

Documento bilingüe de referencia para publicar en el PR #174 / Discussion #178. Bilingual reference for posting in PR #174 / Discussion #178.

---

## ES

**El directorio `.dev` es el hogar de las dependencias y herramientas del proyecto; la raíz del repositorio queda solo para lo esencial.**

`VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev` concentra todo lo que da soporte al desarrollo y no forma parte del producto: entornos de Python y venv, dependencias, cachés, temporales, scripts de verificación y las herramientas de gestión. Así la raíz contiene únicamente el contenido versionable y visible del repositorio (`.gitattributes`, `.gitignore`, `LICENSE`, READMEs y `VersionDesesion`), lo que mantiene una **estructura modular**: cada pieza tiene un lugar predecible y nada se dispersa.

Los workflows de GitHub siguen la misma lógica. Su canónico vive en `.dev/SubSistemaRTS/.github/workflows`, junto al subsistema que los gestiona (`ReubicacionDRTSTM.py`). La rutina `sincronizar` absorbe cualquier workflow suelto que aparezca en la raíz, lo respalda y deja la raíz limpia. Dado que GitHub Actions solo descubre `<raíz>/.github/workflows`, la publicación es una acción explícita:

```
python .dev/gestor_entorno.py github desplegar
```

de modo que la raíz se mantiene limpia por defecto y solo se despliega cuando se quiere que Actions ejecute.

**En resumen:** producto en `VersionDesesion`; dependencias, herramientas y andamiaje en `.dev`; la raíz, mínima y estable.

## EN

**The `.dev` directory is the home for the project's dependencies and tooling; the repository root is kept for essentials only.**

`VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev` holds everything that supports development but is not part of the product: Python environments and venv, dependencies, caches, temporaries, verification scripts and management tooling. This leaves the root with only the repository's versionable, visible content (`.gitattributes`, `.gitignore`, `LICENSE`, READMEs and `VersionDesesion`), preserving a **modular structure**: every piece has a predictable place and nothing sprawls.

GitHub workflows follow the same rule. Their canonical home is `.dev/SubSistemaRTS/.github/workflows`, next to the subsystem that manages them (`ReubicacionDRTSTM.py`). The `sincronizar` routine absorbs any stray workflow found at the root, backs it up and leaves the root clean. Since GitHub Actions only discovers `<root>/.github/workflows`, publishing is an explicit action:

```
python .dev/gestor_entorno.py github desplegar
```

so the root stays clean by default and is only deployed when you want Actions to run.

**In short:** product in `VersionDesesion`; dependencies, tooling and scaffolding in `.dev`; the root, minimal and stable.

---

## Referencias técnicas / Technical references

| Pieza / Piece | Ruta / Path |
|---|---|
| Subsistema que reubica y gestiona `gitHub` / Relocation & GitHub subsystem | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/SubSistemaRTS/ReubicacionDRTSTM.py` |
| Workflows canónicos / Canonical workflows | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/SubSistemaRTS/.github/workflows/{ci,stm_def}.yml` |
| Rutas canónicas de `.dev` / Canonical `.dev` paths | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/modulos/rutas.py` (`DEV_GITHUB_DIR`) |
| Fachada de entorno / Environment facade | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/modulos/entorno.py` |
| Gestor de entorno (CLI) / Environment manager (CLI) | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/gestor_entorno.py` (`github [sincronizar\|desplegar\|verificar]`) |
| Pruebas del subsistema / Subsystem tests | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_reubicacion_drtstm.py` |

Verificación local del commit `4e4eddf7` / Local verification of commit `4e4eddf7`:

- ruff `--select E9,F821`: sin errores / no errors.
- Pruebas del subsistema / Subsystem tests: 11/11.
- Suite completa / Full suite: 205 passed, 5 skipped, 81 xfailed, 6 xpassed.

**Nota / Note:** con la raíz limpia, los pushes no disparan workflows de GitHub Actions hasta desplegarlos explícitamente con `github desplegar` / With a clean root, pushes do not trigger GitHub Actions workflows until explicitly deployed with `github desplegar`.
