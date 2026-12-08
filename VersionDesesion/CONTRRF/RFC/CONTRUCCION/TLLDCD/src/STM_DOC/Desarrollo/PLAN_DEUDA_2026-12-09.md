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
| 1. Intérprete y colección | | | |
| 2. `escanear` / `arranque` / `puerta` | | | |
| 3. Diff de `pytest.ini` y `ci.yml` | | | |
| 4. `pytest` completo | | | |

Primera medición conocida, sin intérprete (2026-12-08, esta sesión): `python` y `py -3` fallan antes de importar pytest, porque el lanzador apunta a `VersionDe_sesion\…\LC_STM\python`, directorio ausente.
