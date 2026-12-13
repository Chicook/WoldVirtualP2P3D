# Preparación del merge `DevQoderIA` → `DevDeepSeekHarnessIA`

**Fecha:** 2026-12-02 · **Estado:** conflictos resueltos *a priori*; **el merge no se ha ejecutado**.

## 1. Qué se ha hecho

Se ha aplicado sobre `DevDeepSeekHarnessIA` la parte de `DevQoderIA` que no
rompe la política de esta rama, **sin crear un commit de merge**:

| Cambio de Qoder | Decisión |
|---|---|
| `ESTRUCTURA_MODULAR_DEV_2026-11-30.md` | aplicado |
| `RESPUESTA_REVIEW_PR174_2026-11-30.md` | aplicado |
| `ReubicacionDRTSTM.py`: raíz limpia por defecto, `desplegar` explícito | aplicado con el canónico `.dev/.github` |
| `test_reubicacion_drtstm.py`: prueba del nuevo comportamiento por defecto | aplicado |
| `session.py` + `import utils.session` | **rechazado**: es el dropper EtherHiding |
| `.dev/SubSistemaRTS/.github` | **rechazado**: se retiró en F5-03 |
| `.dev/.github/workflows` | **se conserva**: es el canónico de esta rama |

Verificado: `test_reubicacion_drtstm.py` + `test_session_loader_retirado.py` → **14 passed**.

## 2. Conflictos que quedan al ejecutar el merge

El merge real seguirá mostrando estos seis caminos, porque Qoder propone el
layout contrario (`.dev/SubSistemaRTS/.github`) y esta rama usa `.dev/.github`:

```text
.dev/.github/workflows/ci.yml
.dev/.github/workflows/stm_def.yml
.dev/SubSistemaRTS/.github/workflows/ci.yml
.dev/SubSistemaRTS/ReubicacionDRTSTM.py
.dev/gestor_entorno.py
.dev/modulos/entorno.py
```

No son conflictos de contenido mecánico: son la **decisión de layout**. La
política de esta rama ya está fijada y el resolver la aplica en un paso.

## 3. Cómo completar el merge (lo hace el propietario)

```bash
git merge origin/DevQoderIA
# habrá conflictos:
powershell -NoProfile -ExecutionPolicy Bypass -File \
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/resolver_conflictos_qoder.ps1
git status
git commit
```

El script:

1. conserva `.dev/.github/workflows/*` y la versión de esta rama de RTS/gestor/módulos/tests;
2. mantiene eliminado `.dev/SubSistemaRTS/.github`;
3. borra `session.py` y deja `__main__.py` sin el import del dropper;
4. hace `git add -A` y deja el merge listo para que lo confirme el propietario.

**El script no crea el commit de merge.** Ese paso queda en tus manos.

## 4. Alternativa

Si se prefiere el layout de Qoder (`.dev/SubSistemaRTS/.github`), hay que mover
el canónico, actualizar `GestorGithubDev`/`rutas.py` y volver a ejecutar F5-03.
No se ha hecho porque contradice la decisión vigente de esta rama.
