# Plan de Desarrollo Riguroso — Rama `DevAntigravityIDEIA`

- **Repositorio:** `https://github.com/Chicook/WoldVirtualP2P3D`
- **Rama objetivo:** `DevAntigravityIDEIA` (base actual: `314dd06c`, 1 commit sobre `origin/DevAntigravityIDEIA` `81645534`)
- **Referencia de integración:** PR #174 (`DevChatGPTIA → DevDAO`, HEAD aprobado `a8bbea1b`)
- **Versión de sesión en `TLLDCD/src/VERSION.json`:** `2.9.5` (Motor Godot `4.7.2`, Visor `.NET 8 WPF`)
- **Fecha de elaboración:** 2026-12-01

---

## 1. Principios Innegociables de Ingeniería y Política `.dev`

Toda intervención sobre `DevAntigravityIDEIA` debe cumplir sin excepción las siguientes reglas:

1. **Confinamiento absoluto en `.dev/`:**
   - Directorio único de dependencias, herramientas, intérpretes, cachés y configuración:
     `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev`
   - **Prohibido** recurrir al Python del sistema. Todo comando Python y `pytest` se ejecuta exclusivamente con:
     `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\venv\Scripts\python.exe` (Windows) o `$DEV_DIR/venv/bin/python` (POSIX/CI), respaldado por `.dev/.python` (`Python 3.15.2`).
   - El bytecode (`__pycache__`) debe quedar confinado en `.dev/pycache` (`sys.pycache_prefix`), nunca en el árbol de fuentes.
2. **Ubicación única canónica de `.github`:**
   - La única fuente de verdad para GitHub Actions es:
     `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\.github\workflows\` (`ci.yml`, `stm_def.yml`).
   - No se mantendrán copias duplicadas en subcarpetas de `TLLDCD/src/` ni activaciones silenciosas en la raíz del repositorio; cualquier exportación temporal a raíz solo se realiza mediante `gestor_entorno.py github desplegar|exportar|desplegar-ci` (con validación previa de copia canónica en `.dev/.github/workflows`).
3. **Orquestación centralizada:**
   - Todas las operaciones de entorno, rutas, fronteras, CI, servicios (Blockchain `:8545`, LucIA `:8765`), compilación del visor y pruebas deben apoyarse en:
     - `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\gestor_entorno.py`
     - `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\modulos\` (`rutas.py`, `entorno.py`, `seguridad_entorno.py`, `dependencias.py`, `visor_mgr.py`, `blockchain_mgr.py`, `lucia_mgr.py`, `temporales.py`).
4. **Frontera Zero Trust:**
   - Ninguna ruta, temporal o escritura puede escapar de `E:\WoldVirtualP2P3D`. Cada fase cierra con `gestor_entorno.py validar-frontera`.

---

## 2. Diagnóstico de Línea Base (Estado Actual de `DevAntigravityIDEIA`)

| Área | Estado actual verificado | Acción requerida |
| :--- | :--- | :--- |
| **Sincronización con PR #174 (`a8bbea1b`)** | `DevAntigravityIDEIA` aún no incorpora los cambios de `.dev`, `ci.yml`, `stm_def.yml`, `GestorRutas` ni el patrón `DAOLCDMWoldVirtualP2P3Dv*.dll`. | Sincronizar con `DevDAO` tras el merge del PR #174 (o cherry-pick controlado). |
| **Bug activo en `STM_DEF`** | `TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py` fue eliminado en `314dd06c`, pero `TLLDCD/src/STM_HRTS/STM_DEF/__main__.py:23` conserva `import utils.session`. | Eliminar el import roto y validar ejecución aislada de `STM_DEF`. |
| **Archivos dispersos fuera de `.dev`** | `gestor_entorno.py desperdigados` detecta 3 archivos fuera de `.dev`: `STM_HRTS/STM_DEF/.github/workflows/stm_def.yml`, `STM_HRTS/.github/workflows/ci.yml` y `STM_HRTS/utils/add_utils/pytest.ini`. | Auditar referencias en tests/CI y consolidar definitivamente en `.dev`. |
| **Higiene del árbol de trabajo** | Carpeta no rastreada `.dev/CopiaDeReferencia/` y `__pycache__` residuales dentro de `.dev/modulos/` y `.dev/tests/`. | Clasificar/ignorar o retirar temporales y asegurar confinamiento en `.dev/pycache`. |
| **Visor 3D (.NET 8 WPF)** | `[NO COMPILADO]` en la copia local; pendiente de build diagnóstico con `-p:SkipGodotAssets=true` y tests de rollback OTA. | Compilar y ejecutar selftests + `dotnet test`. |
| **Seguimiento PR #174 (5 ítems)** | Pendientes de implementación y verificación en profundidad. | Ejecutar en las Fases 2 y 3 de este plan. |

---

## 3. Plan de Ejecución por Fases

### Fase 0 — Higiene, Respaldo y Sincronización con `DevDAO` (PR #174)
**Objetivo:** Partir de una base limpia, sin conflictos ocultos y alineada con el PR #174 aprobado (`a8bbea1b`).

1. **Snapshot de seguridad:**
   - Verificar `git status` y revisar qué contiene `.dev/CopiaDeReferencia/` antes de moverlo o añadirlo a `.gitignore` (nunca commitear binarios/copias pesadas innecesarias).
2. **Integración del PR #174:**
   - Una vez que `DevDAO` incorpore `a8bbea1b` (tras registrar D1–D7 y confirmar fast-forward), actualizar `DevAntigravityIDEIA` mediante `git merge` o `git rebase` controlado sobre `DevDAO`.
   - Resolver cualquier conflicto priorizando:
     - La refactorización modular `STMMDL/MDstm1.py`–`MDstm4.py` de `314dd06c`.
     - El endurecimiento de `.dev/modulos/entorno.py`, `rutas.py`, `seguridad_entorno.py`, `visor_mgr.py`, `gestor_entorno.py`, `ci.yml` y `stm_def.yml` del PR #174.
3. **Verificación de Fase 0:**
   - Ejecutar `gestor_entorno.py` (informe general), `gestor_entorno.py validar-frontera` y `gestor_entorno.py github estado`.
   - **Criterio de salida:** `[OK] AISLADO`, Python `3.15.2` en `.dev/venv`, `github desplegar|exportar|desplegar-ci` operativo y sin copias huérfanas en raíz `.github`.

---

### Fase 1 — Corrección Inmediata de `STM_DEF` y Auditoría `utils.session` (Follow-up #4)
**Objetivo:** Reparar el `ModuleNotFoundError` latente en `STM_DEF` y cerrar la auditoría de `utils.session`.

1. **Auditoría completa:**
   - Ejecutar `git grep -n "utils\.session"` en todo el repositorio.
   - Verificar que la única referencia en código ejecutable es `TLLDCD/src/STM_HRTS/STM_DEF/__main__.py:23` (las demás son solo menciones documentales en `WoldVirtualP2P3D_Security_Review_EN_ES_2026-11-16.md`).
2. **Corrección:**
   - Eliminar `import utils.session` en `TLLDCD/src/STM_HRTS/STM_DEF/__main__.py:23`.
3. **Verificación en entorno aislado (`.dev/venv`):**
   - Ejecutar la CLI de `STM_DEF` en modo aislado:
     - `python -m STM_HRTS.STM_DEF informe`
     - `python -m STM_HRTS.STM_DEF puerta`
   - Ejecutar `pytest` sobre `tests/STM_test3/test_stm_def.py` usando `.dev/venv/Scripts/python.exe` y `-c .dev/pytest.ini`.
   - **Criterio de salida:** `git grep "utils\.session"` devuelve 0 coincidencias en código fuente y toda la suite `test_stm_def.py` pasa en verde.

---

### Fase 2 — Cobertura de Pruebas y Endurecimiento Técnico (Follow-ups #1, #2 y #3)
**Objetivo:** Cerrar las tres brechas de profundidad de verificación señaladas en la revisión del PR #174.

#### 2.1. `UpdateApplier.cs` — Tests de Rollback OTA (Follow-up #1)
- **Archivo objetivo:** `TLLDCD/src/VSC#/Visor3Ddesarrollo/STM_actualizar/UpdateApplier.cs`
- **Casos de prueba obligatorios (`dotnet test`):**
  1. **Restore-on-failure:** simular fallo durante la aplicación/reemplazo de binarios o verificación post-copia y comprobar que el estado previo se restaura íntegramente (hash idéntico al original, sin archivos corruptos ni truncados).
  2. **Cleanup-after-verify:** tras una actualización exitosa y verificada por SHA-256, comprobar que los directorios de staging/backup temporales se limpian por completo sin dejar residuos.
  3. **Integridad de rutas:** validar que `UpdateApplier.cs` rechaza rutas con *path traversal* (`..`) o fuera del directorio objetivo.
- **Verificación:** `dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true` + `dotnet test` + selftests (`--chat-selftest`, `--startup-selftest`, `--webnodo-selftest`).

#### 2.2. NDJSON `MAX_PAYLOAD` — Rechazo Estricto + Test Unitario (Follow-up #2)
- **Archivos objetivo:**
  - `TLLDCD/src/STMGNRL/SistemaGeneral/STMMDL/MDstm1.py` (`MAX_PAYLOAD: int = 65_536` y `_ServidorNDJSON`)
  - `TLLDCD/src/STMGNRL/SistemaGeneral/mainLCSTM.py` (fachada/integración)
- **Requisitos técnicos:**
  1. Verificar que cualquier trama NDJSON cuyo tamaño exceda `MAX_PAYLOAD` (`65_536` bytes) o que no contenga delimitador `\n` dentro del límite sea **rechazada estrictamente** (sin truncar silenciosamente ni permitir crecimiento ilimitado en memoria), devolviendo respuesta de error estructurada o cerrando la conexión de forma segura.
  2. Añadir tests unitarios en `.dev/tests/` o `TLLDCD/src/tests/` cubriendo:
     - Payload válido exactamente en el límite (`<= 65_536` bytes) → aceptado.
     - Payload de `65_537` bytes (y ráfaga sin `\n` > `65_536`) → rechazado estrictamente, servidor sigue operativo para clientes posteriores.
- **Verificación:** ejecución con `.dev/venv/Scripts/python.exe -m pytest`.

#### 2.3. `rutas.py` — Resolución de Rutas POSIX (`bin/python`) (Follow-up #3)
- **Archivo objetivo:** `.dev/modulos/rutas.py`
- **Requisitos técnicos:**
  1. Añadir test unitario dedicado en `.dev/tests/test_rutas_posix.py` que simule un entorno Linux/POSIX (`os.name == "posix"` / `sys.platform == "linux"` mediante `monkeypatch`), validando que:
     - `VENV_PYTHON` resuelve a `<DEV_DIR>/venv/bin/python`.
     - `PYTHON_EXE` resuelve al binario POSIX correspondiente dentro de `.dev`.
     - `asegurar_en_repositorio()` y `validar_frontera_carpetas()` funcionan de forma idéntica con rutas POSIX y rechazan escapes (`../`).
- **Verificación:** `.dev/venv/Scripts/python.exe -m pytest .dev/tests/test_rutas_posix.py -v`.

---

### Fase 3 — Consolidación de Higiene `.dev` y Registro de Decisiones D1–D7 (Follow-up #5)
**Objetivo:** Eliminar la dispersión de configuraciones fuera de `.dev` y formalizar el registro arquitectónico D1–D7.

1. **Limpieza de los 3 archivos dispersos fuera de `.dev`:**
   - Auditar qué scripts o tests todavía apuntan a:
     - `TLLDCD/src/STM_HRTS/STM_DEF/.github/workflows/stm_def.yml`
     - `TLLDCD/src/STM_HRTS/.github/workflows/ci.yml`
     - `TLLDCD/src/STM_HRTS/utils/add_utils/pytest.ini`
   - Migrar cualquier referencia restante hacia `.dev/.github/workflows/` y `.dev/pytest.ini`, y retirar las copias redundantes para que `gestor_entorno.py desperdigados` reporte **0 elementos dispersos**.
2. **Confinamiento de `__pycache__`:**
   - Limpiar `__pycache__` residuales en `.dev/modulos/` y `.dev/tests/` y confirmar que las ejecuciones subsecuentes escriben exclusivamente en `.dev/pycache/`.
3. **Registro explícito de decisiones D1–D7:**
   - Documentar en un ADR formal (en `STM_DOC/Desarrollo/` y enlazado al hilo del PR #174) cada decisión `D1` a `D7` con: contexto, decisión tomada, alternativas descartadas, impacto en `.dev`/CI y criterios de reversión.

---

### Fase 4 — Validación Integral Pre-PR (Puerta de Calidad)
Antes de abrir PR desde `DevAntigravityIDEIA` hacia `DevDAO`, todos los controles siguientes deben pasar en verde sin `continue-on-error`:

| # | Control | Comando canónico (desde `E:\WoldVirtualP2P3D`) | Criterio de éxito |
| :-: | :--- | :--- | :--- |
| 1 | Frontera Zero Trust | `.dev\venv\Scripts\python.exe .dev\gestor_entorno.py validar-frontera` | Exit `0` (`[OK] AISLADO`) |
| 2 | Archivos dispersos | `.dev\venv\Scripts\python.exe .dev\gestor_entorno.py desperdigados` | 0 elementos dispersos |
| 3 | Estado `.github` | `.dev\venv\Scripts\python.exe .dev\gestor_entorno.py github estado` | Solo canónico en `.dev/.github` |
| 4 | Tests `.dev` + POSIX | `.dev\venv\Scripts\python.exe -m pytest .dev\tests -v` | 100 % PASS |
| 5 | Suite Python completa | `.dev\venv\Scripts\python.exe .dev\gestor_entorno.py pytest` | 100 % PASS (H1 + STM_DEF + NDJSON) |
| 6 | Build diagnóstico Visor | `dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true` | 0 errores |
| 7 | Tests C# + Selftests | `dotnet test` + `--chat-selftest`, `--startup-selftest`, `--webnodo-selftest` | 100 % PASS |
| 8 | Puerta `STM_DEF` | `.dev\venv\Scripts\python.exe -m STM_HRTS.STM_DEF puerta` | Exit `0` |

*(Nota: sustituir `.dev\` por la ruta completa `VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\` al ejecutar desde la raíz).*

---

## 4. Gestión de Riesgos y Plan de Rollback

| Riesgo | Impacto | Mitigación / Rollback |
| :--- | :--- | :--- |
| Conflictos al integrar PR #174 con la refactorización `STMMDL/MDstm1..4.py` de `314dd06c` | Alto | Crear rama de respaldo `backup/DevAntigravityIDEIA-pre-sync` antes de merge/rebase; validar `MDstm1.py` y `mainLCSTM.py` con tests unitarios. |
| Activación accidental de CI en raíz `.github` | Medio | Usar exclusivamente `gestor_entorno.py github` y verificar `git status` antes de cada commit para garantizar que no existe `.github/` en raíz. |
| Ruptura de tests legacy al retirar `STM_HRTS/utils/add_utils/pytest.ini` | Medio | Ejecutar `git grep "pytest.ini"` antes de eliminar y actualizar todas las invocaciones a `.dev/pytest.ini`. |
| Fallo en `UpdateApplier.cs` sobre archivos reales | Alto | Ejecutar tests exclusivamente sobre directorios temporales aislados dentro de `.dev/tmp/` o `Path.GetTempPath()` bajo control de limpieza `finally`. |

---

## 5. Deuda Técnica Pendiente (Detectada al Cerrar Fases 1 y 2)

Durante la ejecución y verificación de las Fases 1 y 2 sobre `DevAntigravityIDEIA` se identificaron los siguientes puntos de deuda técnica que conviene rastrear y cerrar de forma controlada:

| ID | Componente / Archivo | Hallazgo técnico | Severidad | Acción recomendada |
| :-: | :--- | :--- | :-: | :--- |
| **DT-01** | `TLLDCD/src/STM_HRTS/STM_DEF/monitor.py` (`conexiones_actuales` / `_parsear_netstat`) | En Windows con consola en español (CP850/OEM), `netstat` emite bytes no-UTF8 (`0xa2`) y `subprocess` lanza `UnicodeDecodeError`, dejando `salida = None` y provocando `AttributeError: 'NoneType' object has no attribute 'splitlines'`. | Alta | Decodificar `netstat` con `encoding="mbcs"` o `errors="replace"` y validar `salida or ""` antes de `_parsear_netstat`. |
| **DT-02** | `pytest 9.2` + `Python 3.15.2` sobre `tests/STM_test3/test_stm_def.py` | La reescritura de asserts de `pytest` (`_pytest.assertion.rewrite`) produce `OSError: [Errno 22] Invalid argument` en Windows si no se ejecuta con `--assert=plain`. | Media | Investigar compatibilidad de `pytest 9.2` / Python `3.15.2` o estandarizar `--assert=plain` en `.dev/pytest.ini` mientras dure el preview de 3.15. |
| **DT-03** | `TLLDCD/src/MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/CelebroInternoLucia/LucIAprc.py:1580` | `DeprecationWarning: datetime.datetime.utcnow() is deprecated` en Python 3.15.2. | Baja | Sustituir por `datetime.now(datetime.UTC)`. |
| **DT-04** | `TLLDCD/src/VSC#/Visor3Ddesarrollo/Seguridad/SeguridadSesionUnica/SeguridadSelfTest.cs:248` | Warning de compilación `CS8602: Desreferencia de una referencia posiblemente NULL`. | Baja | Añadir comprobación de nulabilidad explícita. |
| **DT-05** | `.dev/gestor_entorno.py` y `.dev/modulos/visor_mgr.py` | Aún pendientes de sincronizar con el HEAD `a8bbea1b` del PR #174 (`github desplegar|exportar|desplegar-ci`, descubrimiento `DAOLCDMWoldVirtualP2P3Dv*.dll` y `ci.yml` en Python `3.15.2`). | Media | Completar en Fase 0 tras el merge oficial del PR #174 en `DevDAO`. |
| **DT-06** | `.dev/CopiaDeReferencia/` y `__pycache__` residuales | Carpeta local sin rastrear en `.dev/` y `__pycache__` antiguos en `.dev/modulos/` y `.dev/tests/`. | Baja | Añadir `.dev/CopiaDeReferencia/` a `.gitignore` (o retirarla) y limpiar `__pycache__` fuera de `.dev/pycache/`. |

---

## 6. Orden Recomendado de Trabajo (Estado Actual)

1. ~~**Fase 1:** eliminar `import utils.session` en `STM_DEF/__main__.py` y validar `STM_DEF`.~~ **[COMPLETADA]**
2. ~~**Fase 2:** tests de `UpdateApplier.cs` (`3/3 PASS`), rechazo estricto + tests de `MAX_PAYLOAD`, y tests POSIX de `rutas.py` (`24/24 PASS` en `.dev/tests`).~~ **[COMPLETADA]**
3. **Fase 3 (en curso):** auditar/consolidar los 3 archivos dispersos fuera de `.dev` y redactar el registro de decisiones **D1–D7**.
4. **Fase 0:** sincronizar `DevAntigravityIDEIA` con `DevDAO` una vez mergeado el PR #174.
5. **Fase 4:** ejecutar la puerta de calidad completa y preparar el PR hacia `DevDAO`.
