# DevDevinIA — Sesión 2026-12-08 / Session 2026-12-08

> Bilingüe ES/EN. Borrador de revisión: sin fusionar, sin liberar / Bilingual ES/EN. Review draft: no merge, no release.

## 1. Resumen / Summary

**ES** — Sesión del 8 de diciembre sobre la red P2P del visor 3D (plano de control HTTP en el puerto 7890), el ciclo de vida de la carpeta semilla de Godot, la replicación del estado del mundo entre pares, la promoción dinámica del anfitrión y la animación de LucIA por amplitud de voz. Se elimina además un loader remoto en `session.py` con su suite `STM_DEF` (preocupación de revisión separada). Verificación local: 60 pruebas C#, `py_compile` de `webnodo/fallback.py` y Godot `--check-only` sobre `Red.gd` y `ChunkManager.gd`.
**EN** — December 8 session on the 3D viewer's P2P network (HTTP control plane on port 7890), the Godot seed-folder lifecycle, world-state replication between peers, dynamic host promotion, and LucIA voice-amplitude animation. A remote loader in `session.py` plus its `STM_DEF` suite are also removed (separate review concern). Local verification: 60 C# tests, `py_compile` of `webnodo/fallback.py`, and Godot `--check-only` on `Red.gd` and `ChunkManager.gd`.

## 2. Índice de commits / Commit index

Commits agrupados cronológicamente (hora +0100). `010d1ee0` es preocupación de revisión separada por su naturaleza de seguridad / grouped chronologically (time +0100); `010d1ee0` is a separate review concern due to its security nature.

| Hora | Hash | Asunto / Subject |
|---|---|---|
| 11:40 | `010d1ee0` | `fix(seguridad): eliminar el loader remoto de session.py y la suite de pruebas STM_DEF` — **separate concern** |
| 11:52 | `11d08cdd` | `feat(redp2p): añadir cliente Cloudflare Access y replicación segura del estado del mundo` |
| 11:53 | `70284718` | `feat(visor3d): aislar la semilla de Godot por sesión y restaurarla al cerrar` |
| 11:54 | `9e708e72` | `feat(redp2p): añadir presencia de usuarios y replicación del estado del mundo al nodo P2P` |
| 11:57 | `fc9fff81` | `feat(redp2p): replicar el estado del mundo entre pares y conservar islas de usuarios desconectados` |
| 12:02 | `a3c09b78` | `feat(redp2p): aislar la semilla por sesión y propagar la invitación en las conexiones P2P` |
| 12:02 | `01a2b3b7` | `feat(redp2p): identificar el origen de réplica y registrar los pares anunciados por el nodo` |
| 12:15 | `c6e91dd2` | `fix(mundo): conservar correctamente las islas sin dueño conectado` |
| 12:37 | `66fbabbe` | `feat(redp2p): usar el túnel del portal y respaldar la semilla con réplicas` |
| 12:38 | `b22e78f4` | `feat(redp2p): respaldar las réplicas en la semilla al cerrar la sesión` |
| 12:57 | `bc1d96ec` | `fix(migracion): el superviviente asume el mundo si los candidatos previos no responden` |
| 13:00 | `8e09d6bd` | `test(redp2p): cubrir el respaldo de réplicas en la carpeta semilla` |
| 13:19 | `f37d3edf` | `feat(visor3d): sincronizar el movimiento de LucIA y mejorar la resolución de enlaces` |
| 13:24 | `4753a626` | `feat(visor3d): validar y recuperar el túnel WebNodo y sincronizar la migración del anfitrión` |

## 3. Ciclo de vida de la semilla / Seed lifecycle

**ES** — `SesionSemillaManager` (`src/VSC#/Visor3Ddesarrollo/Services/SesionSemillaManager.cs`) gestiona la carpeta semilla fija de Godot: al iniciar copia la semilla a un `user://` temporal, la retira de la ruta fija y redirige el `APPDATA` del proceso Godot; al cerrar, restaura la carpeta fija con copia a *staging* + reemplazo y reintentos ante archivos bloqueados.
**EN** — `SesionSemillaManager` (`src/VSC#/Visor3Ddesarrollo/Services/SesionSemillaManager.cs`) manages Godot's fixed seed folder: on start it copies the seed to a temporary `user://`, removes it from the fixed path, and redirects the Godot process's `APPDATA`; on close it restores the fixed folder via copy-to-staging + replace with retries for locked files.

## 4. Promoción dinámica del roster / Dynamic roster promotion

**ES** — La migración del anfitrión vive en `ChunkManager.gd`; Godot escribe `user://session_host.txt` al migrar y el visor C# lo relea (`ComprobarHostMigrado` en `MainWindow.xaml.cs`). Antes de `bc1d96ec`, si el anfitrión y el siguiente del roster caían a la vez, el tercer par reintentaba siempre contra el mismo candidato muerto; tras `bc1d96ec`, prueba en orden a quienes le preceden y, si ninguno responde, asume el mundo como último superviviente.
**EN** — Host migration lives in `ChunkManager.gd`; Godot writes `user://session_host.txt` on migration and the C# viewer re-reads it (`ComprobarHostMigrado` in `MainWindow.xaml.cs`). Before `bc1d96ec`, if the host and the next roster entry fell at once, the third peer kept retrying the same dead candidate; after `bc1d96ec`, it tries preceding candidates in order and, if none responds, takes over the world as the last survivor.

## 5. RPC vs respaldos de réplica al cerrar / RPC vs shutdown replica backups

**ES** — Dos caminos: (1) RPC en vivo del plano de control (`RedP2PServicio`/`P2PNodo`, HTTP 7890) que replica el estado del mundo entre pares con huella y versión; el plano de datos sigue siendo el WebSocket de Godot. (2) Respaldo al cerrar (`b22e78f4`, `8e09d6bd`): las réplicas recibidas se guardan en la semilla fija y no se aplican al mundo activo; `AplicarRespaldoEnDestino` escribe la captura JSON solo cuando la sesión ya está cerrada.
**EN** — Two paths: (1) live RPC of the control plane (`RedP2PServicio`/`P2PNodo`, HTTP 7890) replicating world state between peers with fingerprint and version; the data plane remains Godot's WebSocket. (2) Shutdown backup (`b22e78f4`, `8e09d6bd`): received replicas are saved into the fixed seed and are not applied to the active world; `AplicarRespaldoEnDestino` writes the JSON capture only when the session is already closed.

## 6. Autenticación: túnel único de control vs mundo / Auth: single control tunnel vs world

**ES** — El visor reutiliza el túnel del portal WebNodo; el portal expone el plano de control P2P bajo el prefijo `/p2p` con el mismo `cloudflared` que transporta el WebSocket del mundo. La invitación de sesión (`TokenInvitacion`) la exige el proxy `/p2p` del portal remoto: todo par debe anunciarse con el token para registrarse. Un solo túnel público controla mundo y plano de control.
**EN** — The viewer reuses the WebNodo portal tunnel; the portal exposes the P2P control plane under the `/p2p` prefix with the same `cloudflared` that carries the world WebSocket. The session invitation (`TokenInvitacion`) is required by the remote portal's `/p2p` proxy: every peer must announce itself with the token to register. A single public tunnel controls both world and control plane.

## 7. Movimiento de LucIA: cámara y amplitud, no fonemas / LucIA motion: camera and amplitude, not phonemes

**ES** — `f37d3edf` anima la boca de LucIA por amplitud de voz, no por fonemas. `VozLucIA.gd` expone `apertura_labios(delta)` midiendo solo el bus de voz vía `AudioServer.get_bus_peak_volume_left_db/right_db`; el morph de labios lo aplica `OnboardingDAO.gd` (`_process` llama a `fijar_apertura_boca` con `apertura_labios`). El mismo commit suaviza movimientos y transiciones de cámara (`set_trans(Tween.TRANS_SINE)`) y resuelve enlaces con esquemas `http`, `https` y `woldvirtual`.
**EN** — `f37d3edf` animates LucIA's mouth from voice amplitude, not phonemes. `VozLucIA.gd` exposes `apertura_labios(delta)` measuring only the voice bus via `AudioServer.get_bus_peak_volume_left_db/right_db`; the lip morph is applied by `OnboardingDAO.gd` (`_process` calls `fijar_apertura_boca` with `apertura_labios`). The same commit smooths motion and camera transitions (`set_trans(Tween.TRANS_SINE)`) and resolves links with `http`, `https`, and `woldvirtual` schemes.

## 8. Fragmentos de código compartidos / Shared code snippets

### 8.1 Guardar réplica local / Save a local replica

```gdscript
return idx >= 0 and _islas.has(idx)
```

Fuente / Source: [`src/MTBGT/WoldVirtualP2P3D/gdscrip/Construccion.gd:378`](../../MTBGT/WoldVirtualP2P3D/gdscrip/Construccion.gd) — `_puede_guardar(idx)`.
**ES** — Cada par conserva una réplica local de toda isla recibida; si el anfitrión y otros eslabones desaparecen, el superviviente sigue mostrando el mundo y, al cerrar como último usuario, deja la semilla completa. La guarda es permisiva porque la edición la acota `_puedo_editar`/`_validar_remitente`.
**EN** — Each peer keeps a local replica of every received island; if the host and other links vanish, the survivor keeps showing the world and, on closing as the last user, leaves the complete seed. Saving is permissive because editing is gated by `_puedo_editar`/`_validar_remitente`.

### 8.2 Reutilizar el túnel del portal / Reuse the portal tunnel

```csharp
_p2pServicio = new RedP2PServicio(user, 7890, iniciarTunelPropio: false);
```

Fuente / Source: [`src/VSC%23/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs:2445`](../../VSC%23/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs).
**ES** — `iniciarTunelPropio: false` indica que el enlace público ya lo da el túnel del portal WebNodo (`/p2p` reenvía al 7890 local), así que no se lanza un segundo `cloudflared`. En `IniciarAsync` este flag solo arranca `Tunel.IniciarAsync()` cuando es `true`; el nodo HTTP local y el bucle de sincronización arrancan siempre.
**EN** — `iniciarTunelPropio: false` means the public link is already provided by the WebNodo portal tunnel (`/p2p` forwards to local 7890), so a second `cloudflared` is not launched. In `IniciarAsync` this flag only starts `Tunel.IniciarAsync()` when `true`; the local HTTP node and the sync loop always start.

## 9. Verificación local / Local verification

**ES** — Tres frentes, comandos exactos desde la raíz del repo / Three fronts, exact commands from the repo root:

```bash
cd "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD" || exit 1
# 1) Pruebas C# (60) / C# tests (60)
dotnet test "src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj" --nologo
# 2) Compilación Python / Python compile
python -m py_compile "src/VSC#/Visor3Ddesarrollo/webnodo/fallback.py"
# 3) Godot headless check-only / Godot headless check-only
godot --headless --check-only --path "src/MTBGT/WoldVirtualP2P3D" --script res://gdscrip/Red.gd
godot --headless --check-only --path "src/MTBGT/WoldVirtualP2P3D" --script res://gdscrip/ChunkManager.gd
```

**ES** — `--check-only` comprueba los scripts, no una migración. Las aserciones de URL se ejecutaron por separado en Godot 4.7.2. Si `godot` no está en `PATH`, usa la ruta al ejecutable.
**EN** — `--check-only` checks the scripts, not a migration. URL assertions were run separately in Godot 4.7.2. If `godot` is not on `PATH`, use the executable path.

## 10. Residuales / Residuals

**ES** — Riesgos abiertos no cubiertos por la verificación local: **split-brain** (la promoción del superviviente `bc1d96ec` asume el mundo si ningún candidato responde, pero no garantiza un único anfitrión; dos supervivientes aislados podrían proclamarse a la vez); **sonda HTTP, no WebSocket** (el plano de control se sondea por HTTP `PingParAsync`; la salud del WebSocket del mundo no se comprueba con la misma profundidad); **sin three-PC real** (no hay prueba con tres máquinas que valide la promoción y la consistencia del estado); **visual no probado** (la verificación es headless; la animación de LucIA, las transiciones de cámara y el render del mundo no se validan visualmente).
**EN** — Open risks not covered by local verification: **split-brain** (survivor promotion `bc1d96ec` takes over the world if no candidate responds, but does not guarantee a single host; two isolated survivors could both proclaim themselves); **HTTP probe, not WebSocket** (the control plane is probed over HTTP `PingParAsync`; the world WebSocket's health is not checked with the same depth); **no real three-PC** (no test with three machines validating promotion and state consistency); **visual not tested** (verification is headless; LucIA animation, camera transitions, and world rendering are not visually validated).

## 11. Cómo colaborar / How to collaborate

**ES/EN** — Contribuciones acotadas a un residual concreto (split-brain, sonda WS, three-PC o verificación visual). Un PR por residual, con un comando reproducible (§9) y el resultado esperado en la descripción. No subas ejecutables, `.dll` ni `.zip`; respeta `.gitignore` y `REGLAS_DE_ACTUALIZACION.md`. No fusiones ni liberes. / Contributions scoped to a specific residual (split-brain, WS probe, three-PC, or visual verification). One PR per residual, with a reproducible command (§9) and the expected result in the description. Do not upload executables, `.dll`, or `.zip`; respect `.gitignore` and `REGLAS_DE_ACTUALIZACION.md`. Do not merge or release.

## 12. Aceptación con tres PCs / Three-PC (three machines) acceptance

**ES** — "Three-PC" significa tres máquinas, no un commit de tres fases. Antes de aceptar, demostrar con una invitación nueva y logs redactados / "Three-PC" means three machines, not a three-phase commit. Before acceptance, demonstrate with a fresh invitation and redacted logs:
1. **Invitación fresca / Fresh invitation** — generar un token nuevo para la prueba; no reutilizar tokens previos / generate a new token for the test; do not reuse prior tokens.
2. **Caída solo de PC1 / PC1-only failure** — detener únicamente el anfitrión (PC1); PC2 debe promocionarse y PC3 debe reconectarse al nuevo anfitrión. Tras la promoción, PC3 se reconecta con una **nueva** invitación posterior / stop only the host (PC1); PC2 must promote and PC3 must reconnect to the new host. After promotion, PC3 reconnects with a **new** invitation afterwards.
3. **Pérdida simultánea / Simultaneous loss** — por separado, detener PC1 y PC2 a la vez; PC3 debe convertirse en el único anfitrión sin que PC2 también se proclame (sin split-brain) / separately, stop PC1 and PC2 at once; PC3 must become the sole host without PC2 also proclaiming itself (no split-brain).
4. **Prueba de semilla / Seed test** — por separado, verificar que al cerrar la sesión las réplicas se respaldan en la carpeta semilla y no se aplican al mundo activo / separately, verify that on session close replicas are backed up into the seed folder and are not applied to the active world.
5. **Consistencia / Consistency** — el estado del mundo en el nuevo anfitrión coincide con la última réplica aceptada (huella y versión) y las islas de usuarios desconectados se conservan / the world state on the new host matches the last accepted replica (fingerprint and version) and disconnected users' islands are preserved.
6. **Logs redactados / Redacted logs** — adjuntar logs con tokens, URLs de túnel y direcciones redactadas (`***`); conservar marcas de tiempo y los mensajes `[Migracion]` / attach logs with tokens, tunnel URLs, and addresses redacted (`***`); keep timestamps and the `[Migracion]` messages.

## 13. Razón de fusión como unidad / Merge-as-a-unit rationale

**ES** — Los commits forman una unidad coherente: la semilla por sesión (`70284718`, `a3c09b78`) habilita el aislamiento que el respaldo al cerrar (`b22e78f4`, `8e09d6bd`) necesita para escribir solo en la semilla fija; la replicación (`11d08cdd`, `9e708e72`, `fc9fff81`, `01a2b3b7`, `66fbabbe`) alimenta esas réplicas; la promoción (`bc1d96ec`) y la conservación de islas sin dueño (`c6e91dd2`) garantizan que el superviviente tenga algo que respaldar; la validación del túnel y la migración (`4753a626`) y el movimiento de LucIA (`f37d3edf`) cierran el ciclo del visor. Fusionarlos por separado rompería el contrato entre semilla, replicación y promoción. La fusión queda **condicional** a cerrar los residuales de §10 con la demostración de §12; hasta entonces, sin fusión, sin liberación.
**EN** — The commits form a coherent unit: per-session seed (`70284718`, `a3c09b78`) enables the isolation that shutdown backup (`b22e78f4`, `8e09d6bd`) needs to write only to the fixed seed; replication (`11d08cdd`, `9e708e72`, `fc9fff81`, `01a2b3b7`, `66fbabbe`) feeds those replicas; promotion (`bc1d96ec`) and ownerless-island preservation (`c6e91dd2`) ensure the survivor has something to back up; tunnel validation and migration (`4753a626`) and LucIA motion (`f37d3edf`) close the viewer loop. Merging them separately would break the contract between seed, replication, and promotion. The merge is **conditional** on closing the §10 residuals with the §12 demonstration; until then, no merge, no release.

---

*Fin del documento / End of document.* Fuentes citadas inline en §3-§9 / Sources cited inline in §3-§9.

---

## 15. Preparación del merge `DevCursorIA ← DevDevinIA` / Merge preparation `DevCursorIA ← DevDevinIA` (commit `1027fc28`)

**ES** — El merge inverso está **preparado pero NO ejecutado**: `DevCursorIA` quedó integrada en `DevDevinIA` mediante el commit de merge `1027fc28`, de modo que cuando se fusione `DevDevinIA` hacia `DevCursorIA` en GitHub será un merge limpio. No se ha tocado `DevCursorIA` ni ninguna otra rama.

Hallazgos del análisis previo / Findings from the pre-analysis:

1. **El "Can't automatically merge" de GitHub** se debía a que la `DevDevinIA` del repositorio oficial (`Chicook/WoldVirtualP2P3D`, en `9ea43f00`) estaba 15 commits por detrás del trabajo local y tenía un conflicto add/add en `STM_DEF/utils/session.py` — el loader remoto malicioso que `010d1ee0` eliminó. Con el HEAD actual, `git merge-tree` sale **limpio (0 conflictos)**.
2. **Riesgo silencioso detectado y resuelto:** un merge limpio habría reintroducido `session.py` desde `DevCursorIA`. Se verificó que la versión de `DevCursorIA` es un *stub benigno* de 152 bytes (sin loader, solo satisface el `import utils.session` de `__main__.py`, que en `DevDevinIA` quedaba roto al haberse borrado el fichero). Se conserva el stub: **STM_DEF vuelve a ser importable y no hay ejecución remota**.
3. **Higiene del merge:** `DevCursorIA` arrastraba ~1.000 artefactos locales de máquina (cachés de dotnet/nuget, telemetría, `*.vulkan.cache`, temporales de pytest, runtimes extraídos en `.dev/CS/` y `.dev/tmp/`). Se excluyeron del resultado y se añadió `.dev/CS/` a `.gitignore`. Los objetos de la copia de referencia intencionada (`.dev/CopiaDeReferencia/F5_20261202/`, documentación `STM_HRTS`, subsistema defensivo `STM_DEF` y ajustes de `CargaVolatil`/`Visor3D.csproj`) sí se incorporan.

**EN** — The reverse merge is **prepared but NOT executed**: `DevCursorIA` was integrated into `DevDevinIA` via merge commit `1027fc28`, so merging `DevDevinIA` into `DevCursorIA` on GitHub will now be a clean merge. `DevCursorIA` and all other branches are untouched. GitHub's "Can't automatically merge" was caused by the stale `DevDevinIA` on the official repo (15 commits behind, add/add conflict on the removed malicious loader). With current HEAD, `git merge-tree` is clean. A silent risk was found and fixed: the clean merge would have reintroduced `session.py`; the `DevCursorIA` version is a benign 152-byte stub (no loader) which also repairs the broken `import utils.session` in `__main__.py`. ~1,000 machine-local artifacts (dotnet/nuget caches, telemetry, Vulkan shader caches, pytest temp files under `.dev/CS/` and `.dev/tmp/`) were excluded and `.dev/CS/` added to `.gitignore`; intentional content (the `CopiaDeReferencia` snapshot, `STM_HRTS` docs, the defensive `STM_DEF` subsystem, `CargaVolatil`/`Visor3D.csproj` adjustments) is included.

**Verificación tras el merge / Post-merge verification:**

```bash
dotnet test   # 60/60 superadas / passed
python -m py_compile webnodo/fallback.py   # OK
godot --headless --check-only gdscrip/Red.gd gdscrip/ChunkManager.gd   # sin errores / no errors
git merge-tree --write-tree HEAD oficial/DevCursorIA   # limpio / clean
```

**Qué queda por hacer (manual, en GitHub) / What remains (manual, on GitHub):** abrir el compare `base: DevCursorIA ← compare: DevDevinIA` en `Chicook/WoldVirtualP2P3D`; con esta preparación el merge debe aparecer como automático. **La fusión real no se ha hecho ni se hará desde aquí.**
