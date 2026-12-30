# Registro de Decisiones Arquitectónicas (ADR) — D1 a D7

- **Repositorio:** `WoldVirtualP2P3D`
- **Referencia:** PR #174 (`DevChatGPTIA → DevDAO`, HEAD `a8bbea1b`) y rama `DevAntigravityIDEIA`
- **Estado:** Propuesto para ratificación formal de mantenedores antes/durante la consolidación en `DevDAO`
- **Fecha:** 2026-12-01

---

## Resumen de Decisiones (D1–D7)

| ID | Decisión | Alcance | Estado |
| :-: | :--- | :--- | :-: |
| **D1** | **Política `.dev`-céntrica estricta** | Todas las dependencias, intérpretes (`.dev/.python`, `.dev/venv`), cachés (`.dev/.pytest_cache`, `.dev/pycache`, `.dev/.ruff_cache`) y configuraciones viven exclusivamente dentro de `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/`. | Adoptada |
| **D2** | **Ubicación única canónica de `.github` en `.dev/.github`** | `.dev/.github/workflows/` es la única fuente de verdad para `ci.yml` y `stm_def.yml`. Se eliminan copias duplicadas en `STM_HRTS/`. La exportación a raíz solo ocurre de forma explícita y guardada vía `gestor_entorno.py github desplegar|exportar|desplegar-ci` (sin activación silenciosa de CI). | Adoptada |
| **D3** | **Aislamiento estricto del intérprete Python (sin fallback al sistema)** | `obtener_python_activo()`, `seguridad_entorno.py` y `gestor.bat` no hacen fallback al Python del sistema; `PYTHONHOME` y `VIRTUAL_ENV` solo se exportan cuando el intérprete reside dentro de `.dev`. Resolución multiplataforma (`Scripts/python.exe` en Windows, `bin/python` en POSIX). | Adoptada |
| **D4** | **Centralización de rutas y frontera Zero Trust** | `rutas.py` (`GestorRutas` / `RUTAS`) + `ValidadorFronteraSegura` (`asegurar_en_repositorio()`, `validar_frontera_carpetas()`) definen una jerarquía única y bloquean cualquier escape fuera de la raíz del repositorio. | Adoptada |
| **D5** | **Endurecimiento de CI en Python `3.15.2` sin `continue-on-error`** | `ci.yml` y `stm_def.yml` usan Python `3.15.2` en venv dentro de `.dev` (`$DEV_DIR/venv/bin/python`), retiran `continue-on-error` de la suite completa y ejecutan `--chat-selftest`, `--startup-selftest`, `--webnodo-selftest` y `dotnet test`. | Adoptada |
| **D6** | **Descubrimiento dinámico del Visor y build diagnóstico sin assets** | El ensamblado del visor se descubre por patrón `DAOLCDMWoldVirtualP2P3Dv*.dll` y se soporta `-p:SkipGodotAssets=true` para compilaciones y pruebas diagnósticas sin assets pesados de Godot en CI. | Adoptada |
| **D7** | **Higiene de seguridad en `STM_DEF`, NDJSON y OTA** | Retirada definitiva de `utils.session` en `STM_DEF`, rechazo estricto de payloads NDJSON `> MAX_PAYLOAD` (`65_536` bytes) en `_ServidorNDJSON`, y cobertura unitaria de rollback (`restore-on-failure` y `cleanup-after-verify`) en `UpdateApplier.cs`. | Adoptada |

---

## Criterios de Reversión y Gobernanza

- Ninguna decisión `D1–D7` puede revertirse sin actualizar simultáneamente `gestor_entorno.py`, `.dev/modulos/` y la suite `.dev/tests/`.
- La activación de GitHub Actions en la raíz del repositorio (`.github/workflows/`) queda sujeta exclusivamente a la invocación manual y auditada de `gestor_entorno.py github`.
