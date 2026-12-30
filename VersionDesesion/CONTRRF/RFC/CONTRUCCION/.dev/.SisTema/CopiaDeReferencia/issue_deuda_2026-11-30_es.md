## Contexto

Deuda técnica generada el **2026-11-30** por el trabajo de dos ramas, analizado sin ejecutar ningún merge:

- **DevQoderIA** (13 commits del día): ejecución del plan F0–F5 — higiene de bytecode, retirada del cargador remoto de sesión, versión 2.9.6 unificada, deduplicación de `red_neuronal`, re-anclaje de la suite y puerta Godot a la estructura real, verificador único.
- **DevChatGPTIA** (3 commits del día): centralización de rutas de `.dev`, tests nuevos del gestor, arreglos de `mainLCSTM.py` y documento de debate bilingüe.

Base común: `26ebbfdb`. Divergencia hoy: 3 commits únicos en DevChatGPTIA, 13 en DevQoderIA. Este issue documenta la deuda; **no** propone merge aquí.

## Commits del día

| Rama | Commit | Resumen |
|---|---|---|
| DevQoderIA | `b3780016` | plan de desarrollo profundo |
| DevQoderIA | `d32217f2` | retirada del cargador de sesión remota (`STM_DEF/utils/session.py`) |
| DevQoderIA | `f6cf031c` | higiene: restos de `.dev` y bytecode espejado |
| DevQoderIA | `3f3afe15` | restaurar símbolos perdidos en la edición de v2.9.6 |
| DevQoderIA | `f0b0676e` | estado F0–F1 |
| DevQoderIA | `cbe83bf4` | eliminar nombres indefinidos y silencios peligrosos (F2) |
| DevQoderIA | `765638c3` | versión 2.9.6 unificada en `VERSION.json` y csproj (F5) |
| DevQoderIA | `f9e2fd85` | sincronizador idempotente de `red_neuronal` + alineación ENRN (F3) |
| DevQoderIA | `80473f75` | estado F2/F3/F5 y diagnóstico B-08 |
| DevQoderIA | `841880f0` | suite verde contra la estructura real (F4/D4) |
| DevQoderIA | `9b59700f` | verificador único `.dev/verificar.ps1` (D5) |
| DevQoderIA | `7d3f57c4` | cierre F4 en el plan |
| DevQoderIA | `237bb3fc` | invitación bilingüe al merge debatido |
| DevChatGPTIA | `23cfc404` | centralizar rutas de desarrollo + tests del gestor |
| DevChatGPTIA | `8ca051ea` | fixes de `mainLCSTM.py` (Comunidad, import del agente, socket) |
| DevChatGPTIA | `4b0e2cad` | invitación bilingüe al merge DevChatGPTIA→DevDAO |

## Estado medido (2026-11-30, rama DevQoderIA)

- Suite completa: **191 passed, 5 skipped, 81 xfailed, 6 xpassed, 0 failed** (163 s).
- Puerta Godot headless: **10 passed, 4 skipped, 9 xfailed** (~147 s, modo árbol).
- Ruff `E9,F821`: **0**. Ruff `F` restante: **816** (F401 513, F811 143, F841 81, F405 50, F541 23, F403 6).
- Build WPF (`Visor3D.csproj`, `-p:SkipGodotAssets=true`): **compila**.
- `.dev/verificar.ps1` (puertas por defecto): **VERDE**.
- Sincronizador neuronal: **58/60 idénticos, 1 excepción declarada, SINCRONIZADO**.

## Deuda de DevQoderIA

**DQ-1 — 81 xfail no estrictos (Stage 1 / U4 / G4 sin aterrizar).** 8 módulos con `pytestmark = pytest.mark.xfail(strict=False)`: `test_config_red.py`, `test_g4_privacidad_ip.py`, `test_stage1_s1..s4`, `test_stage1_s5_privacidad.py`, `test_stage1_s6_registro_pares.py`. Los tests describen el contrato futuro (`ConfigRed.cs`, `VSC#/Nucleo/**`, `VisorLinux`, `Red.analizar_args`); ese código no existe en la base. *Siguiente paso:* implementar Stage 1/U4/G4 o retirar los tests con fecha.

**DQ-2 — 12 defectos Godot conocidos con xfail estricto y fecha.** En `tests/godot/STM_GDT/test_headless.py` (`DEFECTOS_CONOCIDOS`): 5 medidos el 2026-11-05 (SCRIPT ERROR en `Personalizacion.gd:952`, `validar_anim_glb` verde ciego, etc.) y 7 medidos el 2026-11-30 (`probar_construccion` 232 OK/1 FALLOS, `probar_ganchos` fallos=1, `probar_islas_fantasma` Parse Error, `probar_red_invitacion` fallos=1, `probar_reparar_avatar` `new` en base `GDScript`, `probar_turnos` sin `AVMJ4.tscn`, `validar_avatares` 8/8, `validar_ch3d` 16/16). Son deuda real del visor en modo árbol, no del test. *Siguiente paso:* re-medir con PCK exportado y arreglar.

**DQ-3 — El PCK no está donde la puerta lo monta.** `VSC#/wvp3d.pck` no existe; el empaquetado 2.9.6 vive en `.dev/codex/builds/DAOLCDMWoldVirtualP2P3Dv2.9.6/wvp3d.pck`. `VERSION.json` declara `pck_sha256 9c9439…` que la puerta **no puede verificar**. *Siguiente paso:* publicar el PCK en `VSC#` (o parametrizar la ruta) y correr la puerta con `--main-pack`.

**DQ-4 — `medicion_modos.py` apunta a una API que no existe** (parte del refactor U4 no aterrizado). Queda fuera de la puerta.

**DQ-5 — `probar_red_puerto.gd` ausente.** Está en `PENDIENTES` de la puerta: el guion antiguo requería `Red.analizar_args`, que no existe en `Red.gd` actual (9 funciones, sin ese parser). *Siguiente paso:* reintroducirlo sobre la API real.

**DQ-6 — Estado de producto dentro de `src/`.** `PSNRL_DIR` y `LEDGER_PATH` se escriben dentro del árbol de fuentes en producción; los tests lo redirigen a `tmp_path` por fixture autouse, pero el producto sigue ensuciando el checkout. *Siguiente paso:* mover el estado a `USER_DATA_DIR`.

**DQ-7 — `cache_dir` relativo en `pytest.ini` rompe pytest sin `-p no:cacheprovider`.** Medido hoy: `pytest tests` → `ValueError: 'cache/lastfailed' is not allowed to escape the cache directory` (pytest 3.15.2). El verificador lo esquiva con `-p no:cacheprovider`; cualquier ejecución manual sin ese flag falla con INTERNALERROR.

**DQ-8 — Sincronización de `red_neuronal` manual.** Hay canonical + 2 copias en MTBGT; `.dev/sincronizar_red_neuronal.py` las alinea (idempotente, con fallback PowerShell por EACCES del sandbox) pero **no corre en CI** ni en el verificador.

**DQ-9 — 816 avisos `F` restantes** (F401 513, F811 143, F841 81, F405 50, F541 23, F403 6), incluidos 6 `import *` (F403) que impiden el análisis estático de nombres en esos módulos. Informativo, no bloqueante, pero F405/F403 deberían priorizarse.

**DQ-10 — Fixtures `test_user_data` inexistentes en toda la historia de git.** Los tests de H1 dependen de un directorio que nunca existió; se marcaron `xfail(strict=False)` con motivo explícito. *Siguiente paso:* decidir si el contrato de datos de usuario existe o se descarta.

**DQ-11 — Reubicaciones locales sin commitear.** 7 elementos movidos por el usuario a `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/copiadeseguridad/` siguen sin stage; no se tocaron. Pendiente decisión.

## Deuda de DevChatGPTIA

**CG-1 — CI inerte.** `23cfc404` mueve los workflows a `CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows/` y el propio `ci.yml` afirma que «GitHub Actions solo ejecuta workflows desde `.github/workflows/` en la raíz». No existe `.github/` en la raíz del repositorio → **no se ejecuta ningún workflow**, y `uses: ./.github/workflows/stm_def.yml` solo resolvería desde la raíz. *Siguiente paso:* mover a `.github/workflows/` de la raíz o eliminar la ilusión de CI.

**CG-2 — `ci.yml` pide `--timeout` sin `pytest-timeout`.** Los extras `dev` de `add_utils/pyproject.toml` solo incluyen `pytest` y `ruff`; los pasos `pytest … --timeout=30/60` fallarían por argumento desconocido. Además fija `python-version: "3.15.2"` en `setup-python`.

**CG-3 — Pin exacto de intérprete.** `requires-python` pasa de `>=3.10` a `==3.15.2`; cualquier entorno con otra 3.15.x deja el paquete no instalable. *Siguiente paso:* `>=3.15,<3.16` si se busca ese contrato.

**CG-4 — Configuración de pytest dividida (conflicto directo con DevQoderIA).** `23cfc404` **elimina** `TLLDCD/src/STM_HRTS/utils/add_utils/pytest.ini` (testpaths, pythonpath, cache en `.dev`) y crea `.dev/pytest.ini` con `testpaths`/`cache_dir` relativos a `.dev`. DevQoderIA usa ese `pytest.ini` de paquete en `rutas.PYTEST_INI`, `comando_pytest()` y la aserción de `tests/STM_test2/test_regresion.py` (`.dev` en el texto del ini). Tras el merge: **la aserción falla y `comando_pytest()` queda roto**. *Siguiente paso:* decidir un único ini canónico antes de mergear.

**CG-5 — `tests/test_gestor_rutas.py` no es coleccionable con la config de DevQoderIA.** Importa `modulos.rutas`, que solo resuelve con `.dev` en `sys.path` (su `.dev/pytest.ini` añade `pythonpath = … .` con cwd/rootdir `.dev`). Con rootdir `TLLDCD/src` y `pythonpath = .` → ImportError. *Siguiente paso:* conftest que añada `.dev` o mover el test junto a `modulos/`.

**CG-6 — `LCsistema` (nuevo en `mainLCSTM.py`) sin pruebas.** Carga asíncrona con allowlist (`LC_STM.seq2seq`, `STMIPFS.nodo`, `STM_HRTS.STM_DEF.motor`), degrada a `"unavailable"` en silencio y ejecuta `rglob("*.py")` + `ast.parse` de todo `src/` en cada arranque. Sin test ni medición de coste de arranque.

**CG-7 — BOM conservado en `mainLCSTM.py`.** DevChatGPTIA mantiene el `\ufeff` inicial; DevQoderIA lo eliminó (rompía `ast.parse` en herramientas). Conflicto trivial pero política de codificación indefinida. Recomendado: UTF-8 sin BOM.

**CG-8 — Rutas por profundidad (`parents[7]`) para `COMUNIDAD_DIR`.** El fix es correcto (apuntaba a `VersionDesesion/VersionDesesion`), pero sigue dependiendo de la profundidad del árbol; debería resolverse por un módulo de rutas como el que la propia rama centraliza.

**CG-9 — Cargador remoto retirado en ambas ramas (deuda cerrada, auditoría pendiente).** `STM_DEF/utils/session.py` descargaba el `input` de una transacción Ethereum y lo ejecutaba con `node`. Eliminado en DevQoderIA (`d32217f2`) y DevChatGPTIA (`23cfc404`). Pendiente: barrer patrones equivalentes (ejecución de contenido remoto) en el resto del árbol.

## Riesgo de merge (sin ejecutar merge)

Archivos con doble edición del día: `TLLDCD/src/STMGNRL/SistemaGeneral/mainLCSTM.py` (ellos +223/−20 y BOM; nosotros BOM fuera), `add_utils/pytest.ini` (ellos borran; nosotros lo referenciamos), `TLLDCD/src/tests/**` (ellos añaden `test_gestor_rutas.py`; nosotros reescribimos STM_test1/2/3 y la puerta), `.dev/**` (ellos `modulos/rutas.py` + workflows; nosotros `verificar.ps1` + `sincronizar_red_neuronal.py`), `.gitignore` (ambos añaden cachés; texto distinto).

Checklist mínima antes de cualquier merge:

- [ ] Un solo `pytest.ini` canónico y `rutas.PYTEST_INI` apuntando a él.
- [ ] CI real en la raíz o retirada de la promesa de CI.
- [ ] `test_gestor_rutas.py` coleccionable desde `TLLDCD/src`.
- [ ] `mainLCSTM.py` sin BOM y con test mínimo de `LCsistema`.
- [ ] `requires-python` decidido (`>=3.15` vs `==3.15.2`).
- [ ] PCK 2.9.6 montado en la puerta (o DQ-2/DQ-3 siguen abiertos).

## Qué NO se hizo

Sin merge, sin push de ramas, sin reescritura de historia, sin tocar el visor ni los archivos reubicados por el usuario. Solo lectura de ambas ramas y esta documentación.

Versión en inglés de este issue: #177.
