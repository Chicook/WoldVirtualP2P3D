# ADR 0001 · `.dev` canónico y raíz limpia

**Estado:** aceptado · **Fecha:** 2026-12-11 · **Ámbito:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION`

---

## ES

### Contexto

Las herramientas, dependencias, configuraciones y workflows vivían repartidos
entre la raíz del repositorio, `TLLDCD/src` y `.dev`. Eso producía:

- `.pre-commit-config.yaml` y `.coveragerc` fuera del taller.
- `.dev/build` y otros restos en la raíz (`/_build`, `/.dev`).
- Workflows canónicos en `.dev/.github` que GitHub no descubre.
- Copias congeladas dentro de payloads `.exe` rompiendo barridos de sintaxis.

### Decisión

1. **`.dev` es la única casa de la herramienta**:
   `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`.
2. La **raíz solo** contiene `.git`, `.github` (solo si se despliega la CI),
   `VersionDesesion`, `README*.md`, `LICENSE`, `.gitignore` y `.gitattributes`.
3. Configuraciones canónicas dentro de `.dev`:
   - `coveragerc` → se consume con `COVERAGE_RCFILE`.
   - `pre-commit-config.yaml` → se consume con `--config` o con el guard directo.
4. Artefactos de compilación, cobertura, datos de runtime y temporales:
   `.dev/build/**` (ignorado por git).
5. Workflows canónicos en `.dev/.github/workflows`; `/.github/workflows` es una
   **copia de despliegue** que se materializa solo para que GitHub Actions lo
   descubra.
6. La raíz se vigila con `gestor_entorno.py higiene` y el hook de pre-commit.

### Consecuencias

- `pytest --cov` ya no descubre `.coveragerc` por sí solo: CI y `verificar.ps1`
  fijan `COVERAGE_RCFILE`; el gestor expone `cobertura --ejecutar`.
- `pre-commit install` necesita `--config`; el gestor lo hace por ti con
  `pre-commit --instalar`.
- Desplegar la CI exige un token con scope `workflow`; sin él el push de
  `/.github/workflows` se rechaza y la rama no debe quedar a medias.
- El guard bloquea `session.py`, `opencode/init` no revisado, binarios > 5 MB y
  colisiones de mayúsculas.

### Cumplimiento

| Puerta | Comando |
|---|---|
| Raíz limpia | `python gestor_entorno.py higiene` |
| Hook local | `python gestor_entorno.py pre-commit` |
| Cobertura | `python gestor_entorno.py cobertura --ejecutar` |
| PCK anclado | `python gestor_entorno.py verificar-pck` |
| CI | `.dev/.github/workflows/ci.yml` (job `Versión única`) |

### Alternativas descartadas

- **Dejar la configuración en la raíz**: GitHub la descubre, pero rompe la
  regla de raíz limpia y duplica fuentes de verdad.
- **Mover todo a `/.github`**: empeora el ruido de raíz y no cubre build ni
  coverage.

---

## EN

### Context

Tooling, dependencies, configs and workflows were spread across the repository
root, `TLLDCD/src` and `.dev`, causing stray `.dev/build` and `/_build` dirs,
root-level configs, workflows GitHub could not discover, and frozen copies
inside `.exe` payloads breaking syntax scans.

### Decision

1. **`.dev` is the single tooling home**:
   `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`.
2. The **root only** holds `.git`, `.github` (only when CI is deployed),
   `VersionDesesion`, `README*.md`, `LICENSE`, `.gitignore` and `.gitattributes`.
3. Canonical configs inside `.dev`:
   - `coveragerc` → consumed through `COVERAGE_RCFILE`.
   - `pre-commit-config.yaml` → consumed through `--config` or the guard itself.
4. Build artifacts, coverage, runtime data and temporaries:
   `.dev/build/**` (git-ignored).
5. Canonical workflows in `.dev/.github/workflows`; `/.github/workflows` is a
   **deployment copy** materialized only for GitHub Actions discovery.
6. The root is checked by `gestor_entorno.py higiene` and the pre-commit hook.

### Consequences

- `pytest --cov` no longer auto-discovers `.coveragerc`: CI and `verificar.ps1`
  set `COVERAGE_RCFILE`; the manager exposes `cobertura --ejecutar`.
- `pre-commit install` needs `--config`; the manager handles it with
  `pre-commit --instalar`.
- Deploying CI requires a token with `workflow` scope; otherwise the push to
  `/.github/workflows` is rejected and the branch must not be left half-done.
- The guard blocks `session.py`, unreviewed `opencode/init`, binaries > 5 MB and
  case collisions.

### Enforcement

| Gate | Command |
|---|---|
| Clean root | `python gestor_entorno.py higiene` |
| Local hook | `python gestor_entorno.py pre-commit` |
| Coverage | `python gestor_entorno.py cobertura --ejecutar` |
| Anchored PCK | `python gestor_entorno.py verificar-pck` |
| CI | `.dev/.github/workflows/ci.yml` (`Versión única` job) |

### Rejected alternatives

- **Keep configs at the root**: GitHub discovers them, but breaks the clean-root
  rule and duplicates sources of truth.
- **Move everything into `/.github`**: worsens root noise and covers neither
  build nor coverage.
