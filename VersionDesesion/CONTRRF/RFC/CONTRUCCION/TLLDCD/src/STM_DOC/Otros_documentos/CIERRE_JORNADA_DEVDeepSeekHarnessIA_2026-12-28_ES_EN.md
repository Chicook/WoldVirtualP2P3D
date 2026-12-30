# Cierre de jornada 2026-12-28 — `DevDeepSeekHarnessIA` — plan #263/#264/#265

<!-- English version below / versión en inglés más abajo -->

## Ficha técnica

| Campo | Valor |
|---|---|
| **Rama** | `DevDeepSeekHarnessIA` |
| **Fecha** | 2026-12-28 (Europe/Madrid) |
| **Plan de referencia** | `STM_DOC/Desarrollo/PLAN_DESARROLLO_2026-12-28_DEVDeepSeekHarnessIA.md` |
| **Estado** | B0–B5 avanzados; B6 con bloqueos de entorno |
| **Restricciones respetadas** | Sin cambio de rama, sin merge de #264, sin release/tag/OTA, sin tocar `DevGithubCopilot` |

## Qué se hizo

1. **B1 — Referencias tras la reubicación `.dev`.** Actualizadas a
   `.dev/.SisTema` en `Visor3D.csproj` (ruta por defecto, comentario y búsqueda
   adaptativa), los lanzadores `Lanzar_VistaPrevia.bat/.ps1` y la ruta del
   subsistema RTS en `tests/STM_test3/test_reubicacion_drtstm.py`.
2. **B2 — Guarda del ancla PCK.** `VSC#/Directory.Build.props` extrae
   `pck_sha256` y `pck_bytes` de `VERSION.json`; `Visor3D.csproj` añade el target
   `WoldVerificarAnclaPck` y la tarea `WoldHashPck`.
3. **B3 — Empaquetador del runtime LucIA.** Nuevo
   `STM_HRTS/empaquetado/crear_paquete_lucia.py`: parte del
   `lucia_runtime_base.zip` versionado, superpone fuentes actuales de
   `STM_BKCH`, `STM_HRTS` y `celebro_3D` y genera un ZIP determinista con
   `manifest.json`.
4. **B4 — Selector de sesiones P2P.** Se extrajo la lógica a
   `RedP2P/SesionP2PSelector.cs`, `MainWindow.Red.cs` la usa y se añadieron
   `Tests/SesionP2PSelectorTests.cs`.
5. **B5 — Matriz de portabilidad.** Completada en §1.4 del plan, con decisión por
   pieza y sin ejecutar merges ni cherry-picks.
6. **B6 — Este cierre** y el avance registrado en el plan.

## Evidencia

- **Guarda PCK:** `-t:WoldVerificarAnclaPck` termina con **exit 0** con el PCK
  canónico (`6ad8f0e6…`) y con **exit 1** con el divergente
  (`ce040262…`), con mensaje de SHA-256 esperado/actual.
- **Build:** `dotnet build` de `Visor3D` con `ArtifactsPath` en `.SisTema/tmp`:
  **0 errores** (21 advertencias, incluidas `NU1900` por la red).
- **Tests nuevos:** `Visor3DTests` compila con **0 errores**. La ejecución del host
  de pruebas no se pudo completar: con el runtime `Microsoft.WindowsDesktop.App`
  8.0.31 instalado en `E:` el `testhost` sigue fallando con **acceso denegado** al
  abrir el proceso padre (restricción del entorno). No se declaran verdes.
- **Runtime LucIA:** el empaquetador generó en `.SisTema/tmp` un ZIP de
  **57,08 MiB**, `v2.9.12 / cp315-win_amd64`, **2159 archivos + manifest.json**.
  `BKSVCB.py`, `bksvcb_net.py`, `servidor_oficial.py` y `STM_HRTS/seguridad.py`
  coinciden byte a byte con las fuentes; `servidor_lucia.py --help` arrancó con el
  Python embebido (`exit 0`).
- **Búsqueda de referencias antiguas:** quedan menciones en documentación histórica
  de `STM_DOC`; no en el código/scripts tocados.

## Pendiente / bloqueos

- Copiar `lucia_runtime.zip` a `.dev/.SisTema/rebuild287/` está **bloqueado por
  ACL** en este entorno; el build de distribución sin `SkipGodotAssets=true` no se
  pudo cerrar.
- Ejecutar la suite xUnit completa con runtime .NET 8 y permisos de proceso
  normales. El `testhost` no pudo lanzarse aquí.
- Decisiones B5 abiertas: `CanalLocal`, cadena de invitación, credenciales/CLI,
  `/api/senal` + DAO y puerto P2P por instancia.
- No se ha ejecutado el merge #264, ni release, ni OTA, ni se ha creado CI en la
  raíz.

## Nota de higiene

Los commits intermedios del día añadieron directorios de extracción temporal bajo
`.dev/.SisTema/tmp`; se retiraron en el commit
`88ccbdc5` (`chore: retirar temporales de prueba de .SisTema/tmp`). El `HEAD` no
contiene esos temporales. No se reescribió el historial.

---

## English version

### Worklog closeout 2026-12-28 — `DevDeepSeekHarnessIA` — plan #263/#264/#265

**Branch:** `DevDeepSeekHarnessIA` · **Status:** B0–B5 advanced, B6 blocked by
environment errors.

**Done:**

1. **B1 — `.dev` relocation references:** updated to `.dev/.SisTema` in
   `Visor3D.csproj` (default path, comment and adaptive lookup), the
   `Lanzar_VistaPrevia.bat/.ps1` launchers and the RTS subsystem path in
   `tests/STM_test3/test_reubicacion_drtstm.py`.
2. **B2 — PCK anchor guard:** `VSC#/Directory.Build.props` extracts `pck_sha256`
   and `pck_bytes` from `VERSION.json`; `Visor3D.csproj` adds the
   `WoldVerificarAnclaPck` target and the `WoldHashPck` task.
3. **B3 — LucIA runtime packager:** new
   `STM_HRTS/empaquetado/crear_paquete_lucia.py`, based on the versioned
   `lucia_runtime_base.zip` plus current `STM_BKCH`, `STM_HRTS` and `celebro_3D`
   sources, producing a deterministic ZIP with `manifest.json`.
4. **B4 — P2P session selector:** pure logic moved to
   `RedP2P/SesionP2PSelector.cs`, used by `MainWindow.Red.cs`, with
   `Tests/SesionP2PSelectorTests.cs`.
5. **B5 — Portability matrix:** completed in §1.4 of the plan; no merges or
   cherry-picks were executed.
6. **B6 — This closeout** and the plan progress record.

**Evidence:**

- PCK guard: canonical PCK → exit 0; divergent `ce040262…` PCK → exit 1.
- `dotnet build` of `Visor3D` with `ArtifactsPath` in `.SisTema/tmp`: 0 errors
  (21 warnings, including `NU1900` network warnings).
- New tests compile with 0 errors, but the test host could not run here: even with
  the `Microsoft.WindowsDesktop.App` 8.0.31 runtime in `E:`, `testhost` fails with
  access denied opening the parent process (environment restriction). Not declared
  green.
- LucIA runtime: 57.08 MiB ZIP, `v2.9.12 / cp315-win_amd64`, 2159 files plus
  `manifest.json`; `BKSVCB.py`, `bksvcb_net.py`, `servidor_oficial.py` and
  `STM_HRTS/seguridad.py` match source hashes; `servidor_lucia.py --help` exited 0
  with the embedded Python.
- Old `.dev` paths remain only in historical `STM_DOC` documents, not in the
  touched code/scripts.

**Pending / blockers:**

- Copying the ZIP to `.dev/.SisTema/rebuild287/` is blocked by ACL in this
  environment; the distribution build without `SkipGodotAssets=true` remains open.
- Run the full xUnit suite with a .NET 8 runtime and normal process permissions.
- Open B5 decisions: `CanalLocal`, invitation chain, credentials/CLI,
  `/api/senal` + DAO, and per-instance P2P port.
- No #264 merge, release, OTA or root CI was performed.

**Hygiene note:** intermediate commits added temporary extraction directories below
`.dev/.SisTema/tmp`; they were removed in `88ccbdc5`. HEAD does not contain them;
history was not rewritten.
