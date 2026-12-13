# Respuesta a la review del PR #174 (DevChatGPTIA → DevDAO)

**Fecha:** 2026-11-30 · **Rama de esta respuesta:** `DevQoderIA` · **PR revisado:** #174 (`CHANGES_REQUESTED` por `md-abu-kayser`)

La review pide cuatro cosas antes de aprobar: (1) validación automatizada reproducible aunque los workflows vivan en `.dev`, (2) build de Windows y pruebas OTA reproducibles, (3) validación cruzada Windows/Linux y auditoría del cargador retirado, y (4) decisiones D1–D7 registradas y checklist cerrada. Este documento responde punto por punto con evidencia medida, y declara lo que sigue pendiente. **No hay merge ni push de la rama del PR desde aquí.**

---

## 1. CI y validación automatizada

**Hecho en esta rama:** `.github/workflows/ci.yml` en la raíz del repositorio (único lugar que GitHub Actions descubre), sin mover nada de `.dev`:

| Job | Runner | Qué ejecuta |
|---|---|---|
| `python-linux` | `ubuntu-latest` | ruff `E9,F821` (bloqueante) + suite completa (pytest 3.15.2) |
| `python-windows` | `windows-latest` | suite completa (pytest 3.15.2) |
| `dotnet-windows` | `windows-latest` | build WPF (`SkipGodotAssets`) + `dotnet test` del visor |

Es un **espejo declarado** de `.dev/verificar.ps1`, no una segunda fuente: invoca los mismos comandos y añade Linux y las pruebas OTA. El canónico vive en `.dev/SubSistemaRTS/.github/workflows` y la raíz queda limpia: el despliegue a `/.github/workflows/` lo hace explícitamente el subsistema (`github desplegar`) solo cuando se quiere que Actions ejecute.

**Primer run real** (`addDev`, run 46428569652): el job `dotnet-windows` pasó (build + 75 pruebas OTA); los jobs de Python fallaron por **dos pruebas preexistentes que asertan estado del taller, no lógica**: `test_config_pytest_unica_en_raiz` (exige que exista `.dev/.pytest_cache`) y `test_ipfs_deteccion_resiliente` (exige un repo `STMIPFS/.ipfs` inicializado). Linux y Windows fallaron exactamente igual; el resto de la suite coincidió (181 pasadas / 72 xfailed en ambos). Se añadió un paso «Contexto local de la suite» que crea esos dos directorios como fixture; el comando de pytest quedó idéntico al de `verificar.ps1` (`pytest tests -q -p no:cacheprovider`). Endurecer esas dos pruebas para que no dependan del estado de la máquina queda como deuda.

**Segundo run (run 46429462487, commit `d39eb3a0`): verde completo** — `python-linux`, `python-windows` y `dotnet-windows` en `success`.

**Límites declarados:** el motor Godot no existe en los runners, así que la puerta headless se omite (`pytest.skip`, no se falsea) y los casos que exigen PCK también se omiten; el PCK real sigue pendiente (DQ-3 en #176).

## 2. Build C# y verificación OTA

**Build:** `dotnet build …/HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true` → *Compilación correcta* (Windows, SDK 8/11).

**Pruebas nuevas** en `VSC#/Visor3Ddesarrollo/Tests/` (xUnit, proyecto ya existente con `InternalsVisibleTo`):

- `UpdateDownloaderTests.cs` — digest ausente, digest incorrecto, descarga incompleta (conserva `.part`), descarga completa con estado `apply`, **reanudación por rangos** (`bytes=100-`) y invalidación del estado anterior.
- `UpdateApplierTests.cs` — sin estado, `apply:false`, sin carpeta pendiente, sin ejecutable, ejecutable actual ausente (no lanza el `.bat` → el visor sigue en la versión actual) y contenido del script de reemplazo: espera por PID, copia de seguridad `.old`, reintentos y autodestrucción, sin elevación (`runas`).
- `AppExtractorTests.cs` — zip-slip (rutas absolutas y `..`), SHA-256 conocido y ausente, reutilización de la caché solo con marcador/hashes válidos, y descarte + re-extracción cuando un hash fue manipulado.

Suturas mínimas para poder probar: `ConstruirScript` (UpdateApplier), `ResolverRutaEntrada` y `CalcularSha256` (AppExtractor) pasan de `private` a `internal`; el csproj ya tenía `InternalsVisibleTo Visor3DTests`.

**Evidencia local (2026-11-30):** `dotnet test` → **75/75** (51 previas + 24 nuevas). Comando:

```powershell
dotnet test VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj `
  -c Debug -p:SkipGodotAssets=true
```

## 3. Validación cruzada y auditoría del cargador retirado

- **Windows/Linux:** Windows se valida en local (suite completa: 194 pasadas, 0 fallos); Linux solo puede validarse en GitHub Actions (esta máquina no tiene WSL ni Docker). El primer run de Actions ya ejecutó la suite en Ubuntu y en Windows: ambos coincidieron en todo salvo las dos pruebas de estado del taller descritas en la sección 1, ya cubiertas con fixtures. El run verde del commit corregido es la evidencia definitiva.
- **Gestor de rutas del PR:** sus 7 tests no están en esta rama. Al portar este CI (o al mergear) correrán en ambos runners; queda anotado el conflicto CG-5 (necesitan `.dev` en `sys.path`) para resolverlo en el puerto.
- **Auditoría de `session.py`:** barrido completo de `STM_HRTS/STM_DEF` y de todo `src/`:
  - 0 referencias a `STM_DEF.utils.session`, `utils import session` o `from .session import`.
  - 0 imports AST cuyo último componente sea `session`.
  - 0 menciones de `session` dentro de `STM_HRTS/STM_DEF` (el CLI ya no lo importa).
  - Las apariciones de `ethplorer` en `STM_DEF` e `iocs` son **indicadores de compromiso** del subsistema defensivo, no cargadores.
  - Automatizado en `tests/STM_test3/test_session_loader_retirado.py` (3 pruebas): si el fichero, un import o una referencia textual vuelven, la suite falla.

## 4. Decisiones D1–D7 y checklist

Registro de las decisiones del PR #174 con el estado que esta respuesta deja:

| ID | Decisión | Estado tras esta respuesta |
|---|---|---|
| D1 | `requires-python = "==3.15.2"` | **Propuesta:** `>=3.15,<3.16` con CI fijado a 3.15.2 (el pin exacto rompe cualquier 3.15.x). Requiere confirmación del propietario en el hilo. |
| D2 | CI solo en `.dev/.github/workflows` | **Resuelta por el propietario:** canónico en `.dev/SubSistemaRTS/.github/workflows`; la raíz queda limpia por defecto. Despliegue a `/.github/workflows/` solo explícito (`github desplegar`) para que Actions ejecute. |
| D3 | Retirada de `STM_DEF/utils/session.py` | **Aceptada y auditada:** 0 referencias (sección 3) + test de regresión. |
| D4 | Allowlist de arranque (3 módulos) | **Aceptada con condición:** ampliarla exige un test mínimo por módulo (hoy `LCsistema` no tiene ninguno; CG-6 en #177). |
| D5 | Bloqueo del intérprete global de Python | **Aceptada para el taller:** documentar el requisito en la guía de colaboración. |
| D6 | Colisión `Index.html` / `index.html` | **Pendiente de debate:** no se toca aquí; renombrar uno antes de publicar en Linux. |
| D7 | Publicación/release | **Fuera de alcance:** sin tags ni binarios en este cambio. |

Checklist de merge del PR #174:

- [x] CI ejecutable desde la raíz (jobs Linux + Windows + C#).
- [x] Build de Windows reproducido + pruebas OTA de hashes, descargas y extracción.
- [x] Auditoría del cargador retirado con test de regresión.
- [x] D1–D7 registradas (D1 y D6 abiertas a confirmación/debate).
- [x] Primer run verde en GitHub Actions (run 46429462487: Linux, Windows y C# en `success`).
- [ ] Validación con motor Godot y PCK 2.9.6 reales (requiere binario; sigue abierto).
- [ ] Portar este CI y los tests al PR #174 / resolver CG-5 en `test_gestor_rutas.py`.

## Reproducir en local (Windows)

```powershell
# Puertas del taller (canónicas)
powershell -File VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/verificar.ps1 -Completo

# OTA aislado
dotnet test VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj -c Debug -p:SkipGodotAssets=true
```

---

## English summary

This branch answers the PR #174 review without merging it: a root-level `.github/workflows/ci.yml` mirrors `.dev/verificar.ps1` and adds Ubuntu (Python 3.15.2), Windows pytest, and a `dotnet-windows` job that builds the WPF viewer and runs the xUnit suite. New tests cover the OTA surface the reviewer requested — missing and wrong digests, corrupted/incomplete downloads with `.part` retention, range resume, extraction-cache revalidation, zip-slip rejection, and update-application failure paths (no `.bat` launched, current viewer untouched). Local evidence: **75/75 dotnet tests** and a green Python suite; Linux results can only come from Actions (no WSL/Docker here). The removed remote loader is now guarded by three automated checks: no file, no import, no textual reference. D1–D7 are recorded, with D1 (`>=3.15,<3.16` proposed instead of the exact pin) and D6 (`Index.html`/`index.html`) still open for maintainer confirmation. Godot-engine and real-PCK validation remain outstanding, and the route-manager tests still need the `.dev` sys.path fix (CG-5) when this CI is ported to PR #174.

---

## Adenda 2026-12-04 (ES)

- **P0 #183 cerrado en la punta:** el commit `7512dd9b` había reintroducido el
  dropper `utils/session.py` y su import. Retirados en `eb63ab0a` siguiendo el
  contrato del guard (ausencia del fichero). Histórico conservado como
  evidencia de auditoría, sin reescritura. Guard 3/3 verde, puerta ABIERTA,
  suite 151 passed / 5 skipped / 81 xfailed / 6 xpassed / 0 failed.
- **D6 resuelta** (ratificada por el mantenedor con el plan 2026-12-04):
  `Comunidad/Index.html` (ES) → `index.html`; `Comunidad/index.html` (EN) →
  `index_en.html`. Commit `d6d27f2f`.
- **DQ-7:** `cache_dir` corregido al rootdir real; pytest 9.2 rechaza cualquier
  `..` en `cache_dir` (limitación upstream documentada en el ini).
- **DQ-8 / F2 mínimo:** puerta STM_DEF y sincronizador neuronal son puertas
  bloqueantes de `verificar.ps1` (D4 se respeta: sin `.github` en raíz).
- **DQ-3 hallazgo:** el PCK 2.9.6 real (`5d1ddef9…`, 508.086.360 B) no coincide
  con lo declarado en `VERSION.json` (`9c9439…`, 509.257.972 B). Decisión
  pendiente; la declaración no se toca.
- Build WPF no verificable hoy en el sandbox (denegación de escrituras a
  procesos .NET, quirk ambiental conocido); sin cambios C# en estos commits.

## Addendum 2026-12-04 (EN)

- **#183 P0 closed at the tip:** commit `7512dd9b` had reintroduced the
  `utils/session.py` dropper and its import. Removed in `eb63ab0a` per the
  guard contract (file must be absent). History kept as audit evidence, no
  rewrite. Guard 3/3 green, gate OPEN, suite 151 passed / 0 failed.
- **D6 resolved** (maintainer ratified via the 2026-12-04 plan): ES page is now
  `index.html`, EN page `index_en.html` (commit `d6d27f2f`).
- **DQ-7:** `cache_dir` fixed against the real rootdir; pytest 9.2 rejects any
  `..` in `cache_dir` (upstream limitation documented in the ini).
- **DQ-8 / F2 minimum:** STM_DEF gate and neural synchronizer are now blocking
  gates in `verificar.ps1` (D4 respected: no root `.github`).
- **DQ-3 finding:** the real 2.9.6 PCK (`5d1ddef9…`, 508,086,360 B) does not
  match `VERSION.json` (`9c9439…`, 509,257,972 B). Decision pending.
- WPF build unverifiable in today's sandbox (.NET write denials, known
  environmental quirk); these commits touch no C#.
