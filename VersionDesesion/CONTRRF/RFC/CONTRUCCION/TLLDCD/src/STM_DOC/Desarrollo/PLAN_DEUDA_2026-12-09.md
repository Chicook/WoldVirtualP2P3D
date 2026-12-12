# Plan de deuda técnica — rama `DevCursorIA`

| dato | valor medido el 2026-12-08 |
|---|---|
| Rama | `DevCursorIA` = `origin/DevCursorIA` |
| HEAD | `4cc794a6` (`addev`) |
| Árbol de trabajo | limpio tras alinear con origin |
| Taller | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src` |
| Visor Windows | `VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj` → **2.9.5** |
| Visor Linux | `VisorLinux.csproj` → **2.8.0** |
| Mañana | miércoles 2026-12-09 |

`README_DESARROLLO.md` y `README_PLAN_DE_DESARROLLO.md` de esta carpeta quedan como histórico (cierre 2026-11-09, snapshot `actualizacion_4e0f1cf6`, versión 2.7.9). Este archivo es el plan vigente: lo que hay hoy y el orden para ir cerrando la deuda hasta dejar el taller medible, coherente y sin casillas abiertas que el código pueda cerrar.

---

## 1. Estado real de la rama

La rama está publicada y el commit local coincide con origin. El producto ya no vive en el layout que describen los README de noviembre.

| Pieza | Hoy |
|---|---|
| Visor | un ensamblado en `VSC#/Visor3Ddesarrollo/`, con el `.csproj` dentro de `HerraMientas/` |
| Mundo | `MTBGT/WoldVirtualP2P3D/`; `Red.gd` sigue con `const PUERTO_WS := 8911` |
| Defensa | `STM_HRTS/STM_DEF/` presente (`eliminar.py` incluido, 2026-12-08) |
| Cargador R-01 en el árbol | `utils/session.py` (152 B, módulo vacío) y `utils/transport.py` (833 B, stub que lanza `RuntimeError`). El SHA-256 de la muestra de 1585 B no está en esos dos ficheros |
| Pruebas Python | 22 ficheros `test_*.py` repartidos en `tests/STM_test1`, `STM_test2`, `STM_test3` y `tests/godot/STM_GDT` (≥ 206 `def test_`) |
| Pruebas C# | 4 clases: `PasswordHasherTests`, `UpdateCheckerTests`, `WebNodoReleaseTests`, `SmtplcVmPruebas` (24 `[Fact]`/`[Theory]`) |
| PCK | `VSC#/wvp3d.pck` = **508.086.360 B (484,5 MiB)**, mtime 2026-12-04 11:47 |
| CI | solo `STM_HRTS/.github/workflows/ci.yml`. En la raíz del repo no hay `.github/workflows` |
| Fuente única de versión | `version_unica.py` existe; **`VERSION.json` no**. Tampoco `Visor3D.sln`, `Directory.Build.props` ni `VSC#/Nucleo/` |

El intérprete que resuelven `python` y `py` en esta máquina apunta a `E:\WoldVirtualP2P3D\VersionDe_sesion\CONTRRF\TLLDCD\src\LC_STM\python\…`, ruta que no existe (error `0x80070003`). Por eso **pytest no se ha podido ejecutar hoy**. La suite se declara en rojo por construcción (apartado 2), y la cifra exacta de fallos queda para el primer bloque de mañana, en cuanto haya un CPython real.

---

## 2. Deuda técnica viva

Cada fila tiene dueño de día. «Cierre» es la evidencia que apaga la fila. Lo que exige una decisión de producto o dos equipos físicos no se disfraza de tarea de código.

### 2.1 Bloquea medir (P0) — mañana

| ID | Deuda | Evidencia | Cierre |
|---|---|---|---|
| **DT-A** | El Python del puesto no arranca | `py -3` y `python` buscan `VersionDe_sesion\…\python.exe` / `python3.15t.exe` | Un `python -c "import sys; print(sys.version)"` con intérprete real, ruta anotada en este archivo |
| **DT-B** | La allowlist de `STM_DEF` vuelve a mentir | `rutas_ignoradas.txt` incluye `tests/STM_test3/test_stm_def.py`. Ese fichero **no está** (retirado en `2b468252`) | Allowlist solo con rutas que existen; `escanear` en LIMPIO |
| **DT-C** | El CI no puede encontrar el taller ni las pruebas | `ci.yml` usa `VersionDesesion/CONTRRF/TLLDCD/src` (falta `RFC/CONTRUCCION`) y `tests/test_h1_contencion.py` (hoy está en `tests/STM_test1/`). La suite completa lleva `continue-on-error: true` | Workflow con la ruta real, sin `continue-on-error`, y un job que falle si pytest falla |
| **DT-D** | `pytest.ini` apunta el caché fuera del árbol | `cache_dir` sube seis niveles desde `add_utils` y luego vuelve a entrar en `VersionDesesion/…` | `cache_dir` bajo `.dev` del taller, y `pytest --collect-only` termina |

### 2.2 El código y las pruebas no hablan el mismo idioma (P0) — días 10–11

| ID | Deuda | Evidencia | Cierre |
|---|---|---|---|
| **DT-E** | Versión partida | Windows `2.9.5`, Linux `2.8.0`, notas de `STM_HRTS/README.md` citan un `.exe` 2.9.6 fuera de este árbol. `test_version_unica.py` exige `VERSION.json` + `Directory.Build.*` | Un semver en `VERSION.json` y los dos `.csproj` lo leen. `version_unica --comprobar` en OK |
| **DT-F** | Los tests de red buscan el núcleo de noviembre | `test_config_red.py` abre `VSC#/Nucleo/RedP2P/ConfigRed.cs` y consumidores en `VSC#/MainWindow.xaml.cs`. El visor real está en `Visor3Ddesarrollo/` | La prueba lee las rutas de hoy, o se restaura `ConfigRed.cs` y la prueba pasa |
| **DT-G** | Punto de entrada Python roto en el manifiesto | `pyproject.toml` declara `hrts = "STM_HRTS.__main__:main"`. No hay `STM_HRTS/__main__.py`. Sí hay `STM_PY/__main__.py`, `utils/add_utils/__main__.py` y `STM_DEF/__main__.py` | `python -m` del entry elegido arranca, y el test del manifiesto coincide |
| **DT-H** | Escudo sin suite | `test_stm_def.py` ausente; la allowlist aún lo nombra | Suite hermética de `STM_DEF` otra vez en el árbol y en verde |

### 2.3 Producto y peso (P1) — días 12–16

| ID | Deuda | Evidencia | Cierre |
|---|---|---|---|
| **DT-I** | PCK de 484,5 MiB | 508.086.360 B el 2026-12-04. En octubre el mismo artefacto pesaba 109,28 MiB | Desglose por carpeta del proyecto Godot y una decisión escrita: deduplicar, partir el pack o aceptar el peso |
| **DT-J** | Compresión del single-file sin medir | `EnableCompressionInSingleFile` = `false` en el `.csproj` 2.9.5 | Tabla antes/después, o descarte con el número |
| **DT-K** | Fallos mudos en el visor | `catch { }` vacío en decenas de `.cs`. Concentración medida: `MainWindow.xaml.cs` 36, `WebNodoService.cs` 19, `AlmacenSeguro.cs` 13, `P2PWebNode.cs` 9, `LucIAValidacionManager.cs` 9 | Esas cinco rutas escriben en `VisorLog` antes de seguir. El resto, en la pasada de los días 15–16 |
| **DT-L** | Bóveda con descifrado XOR legado | `STM_SGR/STM_CNX/vault_openrouter.py` aún llama a `_descifrar_legacy_xor` | Lectura solo por AEAD, o el legado aislado detrás de un flag que los tests cubren |
| **DT-M** | CI invisible para GitHub | el único `ci.yml` vive dentro de `STM_HRTS/` | Copia o `workflow_call` en `.github/workflows/` de la raíz, verde en un push de prueba |

### 2.4 Lo que el código no puede cerrar solo (P2)

| ID | Deuda | Qué falta |
|---|---|---|
| **DT-N** | Prueba LAN de dos equipos (issue #1, antiguo DT-04) | Dos máquinas en la misma red, capturas y `--red-selftest` en cada una |
| **DT-O** | SMTPLC: bloqueo duro frente a puntuación (D5) y destino del ledger de ubicación (D8) | Decisión de producto. `LocationAccountLedger.ExportJson` / `MergeExternalRecords` siguen sin llamador productivo |
| **DT-P** | Meta de peso del issue #15 (D3) | Número escrito después del desglose de DT-I. Propuesta histórica: ≤ 250 MiB en Windows. Con un PCK de 484 MiB esa meta exige partir el mundo, no recomprimir el `.exe` |
| **DT-Q** | Firma de commits, 2FA y nota de incidente R-01 en GitHub | Gobernanza. El árbol de construcción ya no contiene la muestra; el historial sí |

---

## 3. Qué significa «acabar con la deuda»

La deuda de esta rama se da por cerrada cuando se cumplen las ocho puertas, en este orden. Una puerta verde no se reabre con producto nuevo.

1. Hay un Python real y `pytest --collect-only` termina (DT-A, DT-D).
2. `STM_DEF escanear` sale LIMPIO con allowlist vigente, y su suite propia está verde (DT-B, DT-H).
3. `pytest` del taller: 0 failed, 0 errors. Lo que se excluya lleva motivo escrito en `pytest.ini` (DT-F y el triaje del día 11).
4. `version_unica --comprobar` en OK y los dos visores anuncian el mismo semver (DT-E).
5. `dotnet build` del `.csproj` 2.9.5 y `dotnet test` de `Visor3Ddesarrollo/Tests` en verde.
6. El workflow de la raíz falla si Python, C# o `STM_DEF puerta` fallan (DT-C, DT-M).
7. Los `catch { }` de OTA, portal, arranque y almacén seguro dejan rastro (DT-K).
8. El PCK tiene desglose y una decisión D3/DT-I escrita. La prueba de dos equipos y D5/D8 quedan como únicas casillas que esperan a una persona, no a más código.

Hasta que la puerta 6 esté verde, no se publica release ni se reexporta el PCK.

---

## 4. Hoja de ruta hasta el cierre

Cada día deja una puerta. Si el día se alarga, se corta al final del bloque y se anota; no se adelanta el día siguiente.

| Día | Fecha | Trabajo | Puerta que queda verde |
|---|---|---|---|
| 1 | 2026-12-09 | DT-A, DT-B, DT-C, DT-D y la primera medición de pytest | se puede medir |
| 2 | 2026-12-10 | DT-E: `VERSION.json`, props/targets, alinear Linux 2.8.0 → el semver único | `version_unica --comprobar` |
| 3 | 2026-12-11 | DT-F y DT-G: tests contra `Visor3Ddesarrollo`, entry de `pyproject.toml`, triaje de pytest | pytest 0 failed |
| 4 | 2026-12-12 | DT-H: devolver `tests/STM_test3/test_stm_def.py` y correr `escanear` / `puerta` / `arranque` | escudo con suite |
| 5 | 2026-12-13 | DT-M: workflow en la raíz, jobs bloqueantes, selftests con `WOLD_RUNTIME_DIR` temporal | CI rojo bloquea |
| 6 | 2026-12-14 | DT-K en `WebNodoService`, `UpdateDownloader`, `App`/`ArranqueSeguro`, `AlmacenSeguro` | esos catch escriben log |
| 7 | 2026-12-15 | DT-K resto de `MainWindow` y red (`P2PWebNode`, `LucIAValidacionManager`, túneles) | mismo criterio |
| 8 | 2026-12-16 | DT-I: desglose del proyecto Godot (avatares, `gltfimport`, `lucia3D`) sin reexportar todavía | tabla de MiB |
| 9 | 2026-12-17 | DT-J medido, y DT-L (vault: AEAD o flag de legado con test) | número o descarte |
| 10 | 2026-12-18 | Escribir D3 con la tabla del día 8. Dejar D5, D8 y la prueba de dos equipos como casillas explícitas, no como código a medias | puertas 1–8 |

Los README de noviembre no se reescriben en esta pasada. El día 10 se añade una línea al inicio de cada uno: «histórico; el plan vigente es `PLAN_DEUDA_2026-12-09.md`».

---

## 5. Mañana, 2026-12-09 — día 1 en detalle

Objetivo del día: **que el taller se pueda medir**. No se toca el visor, no se reexporta el PCK, no se publica.

Regla de corte: un bloque termina con su evidencia pegada al final de este archivo (sección 6). Si DT-A no se resuelve antes del mediodía, el resto del día es documentar el rojo conocido y preparar los diffs de DT-B/DT-C/DT-D para aplicarlos en cuanto haya intérprete. No se improvisa producto.

### Bloque 1 — 09:00 a 11:00 — DT-A, intérprete

1. Localizar un CPython 3.12 o 3.13 que exista en disco (el de `py` y el de `WindowsApps` hoy no lanzan proceso).
2. Anotar la ruta absoluta. No hace falta cambiar el `py.ini` del sistema si se invoca ese ejecutable con la ruta completa.
3. Desde `src/`:

```powershell
& "<python>" -c "import sys; print(sys.executable); print(sys.version)"
& "<python>" -m pytest tests --collect-only -q -p no:cacheprovider -c STM_HRTS/utils/add_utils/pytest.ini
```

Evidencia: las dos salidas, con el número de tests coleccionados o el primer error de colección.

### Bloque 2 — 11:00 a 13:00 — DT-B, allowlist

1. Quitar de `STM_HRTS/STM_DEF/rutas_ignoradas.txt` la línea `tests/STM_test3/test_stm_def.py` (el fichero no está; dejarla hace que `allowlist_obsoleta()` marque el escudo).
2. Comprobar que el resto de entradas de esa lista existen en disco.
3. Ejecutar, con el Python del bloque 1:

```powershell
& "<python>" -m STM_HRTS.STM_DEF escanear
& "<python>" -m STM_HRTS.STM_DEF arranque
& "<python>" -m STM_HRTS.STM_DEF puerta
```

Evidencia esperada: `LIMPIO`, `PERMITIDO`, `ABIERTA`, las tres con exit 0. Si `escanear` marca los README de esta carpeta, la ruta ya está en la allowlist: se corrige la ruta, no se silencia el hallazgo a mano.

`eliminar.py` se deja como está mañana. Vacía solo un fichero cuyo nombre es `session.py` o `transport.py` y cuyo SHA-256 es el de la muestra ya publicada en `STM_HRTS/README.md`. No es la tarea del día.

### Bloque 3 — 14:00 a 16:30 — DT-C y DT-D, puertas de prueba

1. En `STM_HRTS/utils/add_utils/pytest.ini`, sustituir el `cache_dir` de seis `../` por una ruta relativa que caiga en `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.pytest_cache` contada desde `add_utils` (siete niveles hasta el repo, no seis hasta `RFC` más un `VersionDesesion` repetido).
2. En `STM_HRTS/.github/workflows/ci.yml`:
   - `working-directory` → `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src` (y el de `add_utils` con el mismo prefijo).
   - `tests/test_h1_contencion.py` → `tests/STM_test1/test_h1_contencion.py`.
   - Quitar `continue-on-error: true` de la suite completa.
   - Quitar el `--ignore` de H1 solo si el paso anterior ya no se repite; si se mantiene un segundo paso, que sea la suite entera una sola vez.
3. Volver a coleccionar. Guardar la lista de errores de import (`version_unica`, `ConfigRed.cs`, `STM_HRTS.__main__`). Esa lista es la entrada del día 3; mañana no se reescriben esos tests.

Evidencia: diff de los dos ficheros y la segunda colección.

### Bloque 4 — 16:30 a 18:00 — línea base y corte

1. Si la colección pasa, lanzar la suite una vez:

```powershell
& "<python>" -m pytest tests -q -p no:cacheprovider -c STM_HRTS/utils/add_utils/pytest.ini --tb=line
```

2. Rellenar la sección 6 con: tests coleccionados, passed/failed/errors, veredicto de `STM_DEF`, y la frase exacta del fallo más repetido.
3. No commitear salvo orden explícita. Si se pide commit, un solo mensaje: `docs(deuda): medir el taller y corregir las puertas de pytest y STM_DEF`.

### Qué no se hace mañana

- No `dotnet publish`, no tag, no OTA.
- No reexportar `wvp3d.pck`.
- No ejecutar `purgar_repositorio.ps1`, `borrar_packs_viejos.ps1` ni `limpiar_cache_godot.ps1`.
- No abrir ni ejecutar el cargador del historial. La evidencia de R-01 sigue siendo estática.
- No mover el visor de `Visor3Ddesarrollo` a `Nucleo`. El día 3 adapta los tests al layout actual.

---

## 6. Registro de evidencias

Se rellena al cerrar cada bloque. Vacío significa que el bloque no se ha ejecutado.

| Bloque | Hora | Resultado | Exit |
|---|---|---|---|
| 1. Intérprete y colección | 2026-12-09 12:25 | CPython 3.12.7 en `C:\Users\User\AppData\Local\Programs\Python\Python3127\python.exe`. `py`/`python` del PATH siguen rotos. Colección: **230** tests. Sin errores de import | 0 |
| 2. `escanear` / `arranque` / `puerta` | 2026-12-09 12:34 | `escanear`: 4 hallazgos, veredicto **MEDIA** (no LIMPIO). `arranque`: PERMITIDO. `puerta`: ABIERTA | 1 / 0 / 0 |
| 3. Diff de `pytest.ini` y `ci.yml` | 2026-12-09 12:28 | Hecho. Segunda colección: 230, exit 0. Caché creada en `CONTRUCCION/.dev/.pytest_cache` | 0 |
| 4. `pytest` completo | 2026-12-09 12:32 | **114 passed, 112 failed, 4 xfailed, 0 errors**, 16.93 s | 1 |
| 5. `pytest` día 3 | 2026-12-09 13:10 | **153 passed, 64 skipped, 12 xfailed, 0 failed, 0 errors**, 104 s. Intérprete 3.15.2 | 0 |
| 6. Suite STM_DEF y escudo | 2026-12-09 13:28 | Suite **54 passed**. `escanear` MEDIA (4 hallazgos, exit 1). `arranque` PERMITIDO. `puerta` ABIERTA | 1 / 0 / 0 |
| 7. CI en la raíz | 2026-12-09 13:30 | `.github/workflows/ci.yml` y `stm_def.yml`. Selftests con `WOLD_RUNTIME_DIR` temporal. Sin push | — |
| 8. DT-K OTA, portal, arranque, almacén | 2026-12-09 13:45 | `VisorLog.FalloMudo` en 54 sitios. `dotnet build` de `Visor3D.csproj`: 0 errores | 0 |
| 9. DT-K ventana y red | 2026-12-09 13:55 | 82 `FalloMudo` más 4 avisos de consola en `TunnelModule`. `Visor3D.csproj` y `WoldVirtual.Servidor.csproj`: 0 errores | 0 |
| 10. DT-I desglose del PCK | 2026-12-09 14:05 | Fuente `MTBGT/WoldVirtualP2P3D`: avatares 710,07 MiB, gltfimport 245,56 MiB, lucia3D 201,74 MiB. PCK 484,55 MiB. Sin reexportar | — |
| 11. DT-J y DT-L | 2026-12-09 14:10 | Compresión single-file sigue en `false`; no hay exe 2.9.5 que medir y no se publicó. Bóveda: XOR legado solo con `OPENROUTER_VAULT_LEGACY=1`. 3 tests vault en verde | 0 |
| 12. D3 y casillas humanas | 2026-12-09 14:12 | D3 escrita: partir el pack, meta 250 MiB. D5, D8 y la LAN de dos equipos quedan sin marcar | — |
| 13. Puerta 5, `dotnet test` | 2026-12-09 14:20 | `Visor3DTests`: 51 superadas, 0 errores, 429 ms. Se repitió después del resto de catch | 0 |
| 14. DT-K resto del visor | 2026-12-09 14:25 | 172 `FalloMudo` nuevos. Linux con `-p:SkipGodotAssets=true`: 0 errores. Servidor: 0 errores. `VisorLog` y `Actualizaciones/` no se tocaron | 0 |

Primera medición conocida, sin intérprete (2026-12-08): `python` y `py -3` fallan antes de importar pytest, porque el lanzador apunta a `VersionDe_sesion\…\LC_STM\python`, directorio ausente.

### 6.1 Día 1 — notas de la medición

Intérprete usado, con ruta completa (el `py.ini` del sistema no se tocó):

`C:\Users\User\AppData\Local\Programs\Python\Python3127\python.exe` — 3.12.7 (tags/v3.12.7, MSC v.1941 64 bit). En ese intérprete se instaló `pytest` 9.2.0 y `numpy` 2.5.5; no estaban.

Intérprete del taller, a partir de esta misma mañana: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.python/python.exe`, CPython **3.15.2**. `python_actual()` lo devuelve si el fichero existe. `requires-python` pasa a `>=3.15`, ruff a `py315`, y los workflows a `python-version: "3.15"`. Con ese binario la colección sigue en 230 tests, exit 0. `pytest` 9.2.0 y `numpy` 2.5.4 ya estaban en ese prefijo.

`cache_dir` queda en `../../../../../.dev/.pytest_cache` contado desde `add_utils` (rootdir cuando se usa `-c` sin `--rootdir`). Cinco niveles llegan a `CONTRUCCION`, no siete: seis `../` caen en `RFC` y el repo está a nueve. Pytest 9.2 rechaza un `cache_dir` con `..` si el plugin de caché está activo (`ValueError: 'cache/lastfailed' is not allowed to escape the cache directory`). Los comandos del día llevan `-p no:cacheprovider`, así que la suite corre. El directorio sí se creó en `.dev/.pytest_cache`.

`python -m STM_HRTS.STM_DEF` no arrancaba: `__main__` hacía `import utils.*` y ese nombre no es visible con `-m`. El import pasa a `STM_DEF/utils` (módulos vacíos; `transport.py` no se importa y no se ejecutó).

Allowlist: fuera `tests/STM_test3/test_stm_def.py` del txt y de `IGNORADOS_POR_DEFECTO`. El resto de entradas existe. Se añadieron los dos `SECURITY_ROADMAP_*.md`: el `runOn: folderOpen` está en el texto del incidente, igual que el resto de la documentación ya listada. No se silenció código.

`escanear` no sale LIMPIO. Quedan cuatro hallazgos, a propósito:

- `ziva_input_harness.gd:3120` — método `eval` del arnés (MEDIA).
- `STM_HRTS/opencode/init:37` — cola ofuscada (`TextDecoder`, `while(true)`, nombre `init`). No se abrió como programa ni se allowlisteó.

`pytest` no tuvo errores de colección. La lista para el día 3 es de ejecución, no de import:

- `VERSION.json` no existe (`version_unica`).
- `VSC#/Nucleo/RedP2P/ConfigRed.cs` y el resto de `VSC#/Nucleo/` no están.
- No hubo fallo de `STM_HRTS.__main__` en esta pasada.

Frase más repetida (17): `AttributeError: 'Herramienta' object has no attribute 'montar_pck'`.

La suite escribió `STM_CH/PSNRL/cierre_sesion_blockchain.json` (cambió `deriva`). Se restauró. Sin commit. Rama: `DevCursorIA`.

### 6.2 Día 2 — DT-E, semver único (adelantado el 2026-12-09)

`src/VERSION.json` declara **2.9.5**, motor **4.7.2**, y el SHA-256 del PCK de 508.086.360 B. Linux deja el literal `2.8.0` y los dos visores leen `$(WoldVersion)`. MSBuild devuelve `2.9.5` en `Visor3D.csproj` y en `VisorLinux.csproj`. `version_unica --comprobar` sale **OK**, exit 0. `test_version_unica.py`: 15 passed. Las copias bajo `Actualizaciones/` no entran en el barrido: son exe ya publicados.

### 6.3 Día 3 — DT-F, DT-G y triaje de pytest (2026-12-09)

Intérprete: `.dev/.python/python.exe` (CPython 3.15.2). `python -m STM_HRTS` muestra la ayuda y sale 0. `test_manifiesto_declara_la_consola` pasa.

`ConfigRed.cs` vive en `VSC#/Visor3Ddesarrollo/RedP2P/`. Los dos visores delegan el corte del destino en `ConfigRed.ProbarDestino`. `Red.gd` declara la misma tabla (`PUERTO_WS`, `PUERTO_BEACON`, `PUERTO_API_P2P`, `PUERTO_PORTAL_MIN`, `PUERTO_PORTAL_MAX`) y `parsear_url_host_puerto` usa esos nombres. `ChunkManager.gd` lee `Red.PUERTO_WS` y `Red.PUERTO_BEACON`. Los consumidores que el test lista ya no escriben 8911, 8912, 7890, 3030, 3040 ni 8920 sueltos en código. `test_config_red.py`: 6 passed.

Suite completa, mismo intérprete, `-p no:cacheprovider`:

**153 passed, 64 skipped, 12 xfailed, 0 failed, 0 errors**, 104 s.

Los 64 skip son el contrato de noviembre que el fuente de hoy no declara (token de chat, proyecto `Nucleo`, cabeceras reenviadas, cubo de prims, campo `ip` del roster, registro de pares). El motivo está en `pytest.ini`. Las pruebas que sí leen el visor actual siguen verdes. Los 12 xfail son la puerta Godot: el motor arranca y el defecto queda escrito en `DEFECTOS_CONOCIDOS` (medido 2026-12-09). `probar_red_puerto.gd` no está; la puerta cuenta `probar_sonda_invitado`. `validar_personalizacion` ya pasa y salió de esa lista. No se reexportó el PCK. La suite volvió a escribir `STM_CH/PSNRL/cierre_sesion_blockchain.json`; se restauró con `git restore`. Sin commit. Rama: `DevCursorIA`.

Siguiente bloque: día 4, restaurar `tests/STM_test3/test_stm_def.py` y volver a medir `escanear` / `puerta` / `arranque`. El escudo sigue en MEDIA por `ziva_input_harness.gd` y `opencode/init`.

### 6.4 Día 4 — DT-H, suite del escudo (2026-12-09)

El blob de `d58a0706` no se puede dejar en disco: Windows devuelve `Errno 22` y retira el fichero. La suite se reescribió, sin ejecutar el cargador, en tres módulos de menos de 300 líneas: `test_stm_def.py`, `test_stm_def_puerta.py` y `test_stm_def_arranque.py`. La muestra completa solo vive en memoria; en disco queda el indicador `api.ethplorer.io`. Los tres módulos y este plan están en `rutas_ignoradas.txt` porque son la prueba y el acta, no un implante. `opencode/init` y `ziva_input_harness.gd` no se allowlistearon.

Suite: **54 passed**, 2.91 s. `escanear`: 4 hallazgos, veredicto **MEDIA**, exit 1. `arranque`: **PERMITIDO**, exit 0. `puerta`: **ABIERTA**, exit 0. No es LIMPIO: siguen `opencode/init` (dos MEDIA y un BAJA) y el `eval` de `ziva_input_harness.gd:3120`. Sin commit. Rama: `DevCursorIA`.

Siguiente bloque: día 5, workflow de la raíz (DT-M).

### 6.5 Día 5 — DT-M, CI en la raíz (2026-12-09)

GitHub solo lee `.github/workflows` de la raíz. Ahí quedan `ci.yml` (Python, C# y la puerta) y `stm_def.yml` (`workflow_call`). Ningún job lleva `continue-on-error`. Los selftests de C# usan `WOLD_RUNTIME_DIR` en el temporal del runner. No hubo push de prueba: el workflow queda escrito, no ejecutado en GitHub. Sin commit. Rama: `DevCursorIA`.

Siguiente bloque: día 6, los `catch` vacíos de OTA, portal, arranque y almacén seguro (DT-K).

### 6.6 Día 6 — DT-K, catch mudos del portal y del almacén (2026-12-09)

`VisorLog.FalloMudo` escribe tipo y mensaje en el log local y no lanza. Los catch de `VisorLog` siguen vacíos: un fallo de log no se vuelve a registrar. Sitios que ahora llaman a `FalloMudo`: `WebNodoService.cs` 23, `AlmacenSeguro.cs` 17, `UpdateDownloader.cs` 7, `ArranqueSeguro.cs` 5, `App.xaml.cs` 2. El control no cambia: `continue`, `return 0`, `return null` y `break` se conservan. Los catch que ya ponían `LastError` o un `VisorLog` propio no se tocaron. `dotnet build` de `Visor3D.csproj`: 0 errores, 2 advertencias previas. El escudo no se reescaneó: este cambio es C#. Sin commit. Rama: `DevCursorIA`.

Siguiente bloque: día 7, el resto de `MainWindow` y la red (`P2PWebNode`, `LucIAValidacionManager`, túneles).

### 6.7 Día 7 — DT-K, ventana principal y red (2026-12-09)

Mismo helper. Sitios: `MainWindow.xaml.cs` 42, `P2PWebNode.cs` 11, `LucIAValidacionManager.cs` 9, `TunnelProcessRegistry.cs` 8, `EphemeralTunnelRunner.cs` 8, `P2PTunnelManager.cs` 4. `return "?"`, `return 0` y el resto del control se conservan. `TunnelModule.cs` vive en `WoldVirtual.Servidor` y no ve `VisorLog`; sus 4 catch escriben en la consola del servidor, que ya es su registro. `dotnet build` de `Visor3D.csproj`: 0 errores. `dotnet build` de `WoldVirtual.Servidor.csproj`: 0 errores. Las copias bajo `Actualizaciones/` no se tocaron. Sin commit. Rama: `DevCursorIA`.

Siguiente bloque: día 8, desglose del proyecto Godot (DT-I) sin reexportar el PCK.

### 6.8 Día 8 — DT-I, peso del proyecto Godot (2026-12-09)

Proyecto medido: `MTBGT/WoldVirtualP2P3D`. El visor anidado en `WoldVirtual3DP2P3D/Visor` pesa 0,02 MiB y no es el origen del pack. No se abrió el PCK ni se reexportó. `wvp3d.pck` sigue en 508.086.360 B (484,55 MiB).

| Carpeta | MiB | Lo que pesa |
|---|---:|---|
| `avatares/` | 710,07 | 380,82 MiB `.fbx`, 89,39 `.glb`, 80,47 `.blend`, 80,47 `.blend1`, 73,02 `.png` |
| `gltfimport/` | 245,56 | 222,01 MiB `.png` (220,02 en `avatares/`, 25,53 en `terrenoblok/`), 18,22 `.bin` |
| `lucia3D/` | 201,74 | 124,87 MiB `.png`, 45,06 `.glb`. Subcarpetas: IslaUnicaLucIA 89,90, LcshLucIA 49,21, GLTF_lucIA 37,11 |
| resto del árbol | 4,14 | escenas, scripts, addons |
| `.godot/` (caché, fuera del fuente) | 508,34 | 331,05 MiB `.ctex`, 153,00 `.scn` |

El filtro de `export_presets.cfg` (`*.gltf, *.glb, *.bin, *.json, *.cfg`) suma 157,49 MiB de fuente. El pack se acerca a la caché de importación, no a ese filtro. Sin commit. Rama: `DevCursorIA`.

### 6.9 Día 9 — DT-J y DT-L (2026-12-09)

`EnableCompressionInSingleFile` permanece en `false` en `Visor3D.csproj`. En el árbol no hay `DAOLCDMWoldVirtualP2P3Dv2.9.5.exe`. Medir el después exigiría un publish single-file y esta pasada no publica. El número queda así: compresión apagada, artefacto ausente.

`descifrar_blob` sigue leyendo el formato con prefijo `V`. El XOR sin sal solo corre si `OPENROUTER_VAULT_LEGACY=1`. Sin el flag lanza `ValueError`; `obtener_key` ya convierte esa excepción en clave vacía. `test_vault_legado_queda_detras_del_flag`, `test_vault_pbkdf2_determinista_opcional` y `test_vault_openrouter`: 3 passed. Sin commit. Rama: `DevCursorIA`.

### 6.10 Día 10 — D3 y las casillas que esperan a una persona (2026-12-09)

**D3.** La meta del issue #15 queda en **250 MiB** para el PCK base de Windows. Hoy pesa 484,55 MiB. La decisión es partir el pack: el base se queda con el mundo y los scripts; `avatares/` y `gltfimport/` pasan a paquetes aparte. Antes de ese export se retiran los pares `.blend`/`.blend1` (80,47 MiB cada uno) y se decide cuál de las dos copias de LucIA se conserva (`LcshLucIA` 49,21 MiB, `GLTF_lucIA` 37,11 MiB). Este día no reexporta.

Casillas abiertas, sin código a medias:

- [ ] **D5.** SMTPLC: bloqueo duro frente a puntuación.
- [ ] **D8.** Destino de `LocationAccountLedger` (`ExportJson` / `MergeExternalRecords` siguen sin llamador productivo).
- [ ] **DT-N.** Prueba LAN de dos equipos, con capturas y `--red-selftest` en cada máquina.

Los dos README de noviembre llevan una línea al inicio que apunta a este plan. El resto de su texto no se tocó.

Puertas, con el estado real de esta pasada: la colección, pytest con 0 failed, el semver único y el desglose del PCK están escritos. El escudo sigue en MEDIA por `opencode/init` y el `eval` de `ziva_input_harness.gd`. El workflow de la raíz está escrito y no se ha ejecutado en GitHub. `dotnet build` del visor y del servidor salió con 0 errores; la suite `Visor3Ddesarrollo/Tests` no se lanzó. Los catch de los días 6 y 7 dejan rastro; el resto del visor sigue para la pasada de los días 15–16. Sin commit. Rama: `DevCursorIA`.

### 6.11 Puerta 5 — suite C# del visor (2026-12-09)

`dotnet test` de `Visor3Ddesarrollo/Tests/Visor3DTests.csproj`: **51 superadas, 0 con error, 0 omitidas**, 429 ms en la segunda pasada. `WOLD_RUNTIME_DIR` apuntó a un temporal. Quedan las dos advertencias previas del visor. Sin commit. Rama: `DevCursorIA`.

### 6.12 DT-K, el resto de los catch mudos (2026-12-09)

La pasada que el plan deja para los días 15–16. 172 sitios nuevos llaman a `VisorLog.FalloMudo`: chat, Godot, IPFS, perfil, selftests, visor Linux, sesión única y SMTPLC. `return ""` se conserva. `VisorLog` sigue tragándose su propio fallo de escritura. Las copias de `Actualizaciones/` no se tocaron. `TcpPortFinder` tampoco: ahí la excepción significa que el puerto está libre.

El servidor no ve `VisorLog`. `FileBridgeModule` y el catch de persistencia de `BlockchainModule` escriben en la consola, igual que `TunnelModule`.

`dotnet test`: 51 superadas. `dotnet build` de `VisorLinux.csproj` con `-p:SkipGodotAssets=true`: 0 errores, sin empaquetar el PCK. `dotnet build` de `WoldVirtual.Servidor.csproj`: 0 errores. Sin commit. Rama: `DevCursorIA`.

Sigue abierto lo que esta pasada no puede cerrar sola: el escudo en MEDIA (`opencode/init` y el `eval` de `ziva_input_harness.gd`), el workflow de la raíz sin ejecución en GitHub, y las casillas D5, D8 y la LAN de dos equipos.
