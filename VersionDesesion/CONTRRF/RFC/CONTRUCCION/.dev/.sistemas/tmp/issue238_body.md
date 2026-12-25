## ES — Deuda técnica generada hoy (2026-12-14, fase F3 del plan maestro DevDAO)

Contexto: hoy se cerró el núcleo de F3 en `DevDAO` — 429 nunca es salud OK (`08d57c9e`), cuarentena inmediata ≥ max(10 min, Retry-After) con rotación, y motor único parcial (`c53fa3a2`: supervisor fachada −923 líneas, `SshTunnelWatchdog` borrado, puertos a `ConfigRed`, bandera `WVP_TUNNEL_ROTATION`). Registro: §9.5 del plan (`c8db5b07`). Verificación: builds 0/0, xUnit 214/215, pytest config_red+h2_h3 15/15, STM_test1+2 153/0.

Este issue registra la deuda **generada o dejada abierta por el desarrollo de hoy** (F3-3b):

### DT-F3-1 — Cableado E4 incompleto en MainWindow (prioridad alta)
- `MainWindow.Red.cs:965–1071` (`EstablecerTunelEfimeroCoreAsync`) sigue creando el `P2PTunnelManager` directamente; el `P2PTunnelSupervisor` (ya fachada) solo se ejercita en tests, no es el motor vivo tras «Empezar».
- Riesgo: dos dueños potenciales del proceso de túnel si alguien activa el supervisor sin retirar el camino directo.
- DoD: supervisor como motor único tras «Empezar»; retirar la creación directa conservando `AplicarUrlTunelWebNodo` (re-firma de señal, MainWindow.Red.cs:1073–1104); builds 0/0 + suite verde + canario.

### DT-F3-2 — Motor dormido `P2PWebNode` / `EphemeralTunnelRunner` (prioridad media)
- `p2pipfsCS/P2PWebNode.cs` (~1107 líneas, motor propio `TryEstablishTunnelAsync:194`, `TryRunProcessTunnelAsync:332`) y `EphemeralTunnelRunner` compilan pero **nunca se instancian** en ningún flujo vivo.
- Riesgo: código muerto con lógica de túnel duplicada que se desincroniza del catálogo/rotador (p. ej. no conoce cuarentenas ni 429).
- DoD: decidir y ejecutar — borrar (verificando 0 refs, como se hizo con `SshTunnelWatchdog`) o convertir en fachada sobre `P2PTunnelManager`; guarda QA extendida si se conserva.

### DT-F3-3 — Canario en vivo sin ejecutar (prioridad alta, bloquea cierre F3)
- Falta la validación en ejecución real: 10 min de `tunnel.log` sin «Health-check sin respuesta» espurio; 502 real de serveo → rotación al siguiente proveedor sin anunciar URL muerta; conteo de procesos por nodo y 0 huérfanos al cerrar.
- DoD: transcripción del canario adjunta al §9.5; `WVP_TUNNEL_ROTATION=0` probado como reversión.

### DT-F3-4 — Desviación documentada: mutex de turno (prioridad baja)
- El `TurnoProveedor` de TNLC# NO se portó; el turno único por proveedor vive en `CatalogoProveedoresTunel.AdquirirTurnoAsync` (evita dos mutex para el mismo recurso). Desviación registrada en §9.5.
- DoD: validar el turno con 2+ instancias locales simultáneas contra localhost.run (límite 1 túnel/IP); documentar resultado.

### DT-F3-5 — Serialización de tests «Tuneles» (prioridad baja)
- `[Collection("Tuneles")]` serializa 4 clases que mutan `WVP_INSTANCE_ID`/`WVP_TUNNEL_PID_DIR`/UDP (fix de fiabilidad de hoy). Deuda: throughput de la suite y acoplamiento a entorno global.
- DoD (opcional): aislamiento de entorno por test (sin variables de proceso) para devolver paralelismo.

### Contexto — fallos preexistentes (NO generados hoy)
- xUnit `AppExtractorTests.CacheConHashManipulado` → deuda F1 (214/215).
- pytest `test_version_unica` ×4 y Godot headless ×4 → deuda F1/F6, ajenos a F3.

Documento didáctico bilingüe del desarrollo (llega con el push de `DevDAO`): `TLLDCD/src/STM_DOC/Otros_documentos/EXPLICACION_F3_TUNELES_ROTACION_2026-12-14.md`.

---

## EN — Technical debt generated today (2026-12-14, phase F3 of the DevDAO master plan)

Context: the F3 core closed today on `DevDAO` — 429 is never health OK (`08d57c9e`), immediate quarantine ≥ max(10 min, Retry-After) with rotation, and partial single engine (`c53fa3a2`: supervisor facade −923 lines, `SshTunnelWatchdog` deleted, ports moved to `ConfigRed`, `WVP_TUNNEL_ROTATION` flag). Record: master plan §9.5 (`c8db5b07`). Verification: builds 0/0, xUnit 214/215, pytest config_red+h2_h3 15/15, STM_test1+2 153/0.

This issue tracks the debt **generated or left open by today's development** (F3-3b):

### DT-F3-1 — Incomplete E4 wiring in MainWindow (high priority)
- `MainWindow.Red.cs:965–1071` (`EstablecerTunelEfimeroCoreAsync`) still creates `P2PTunnelManager` directly; the (now facade) `P2PTunnelSupervisor` is only exercised in tests, it is not the live engine behind "Empezar".
- Risk: two potential owners of the tunnel process if someone activates the supervisor without removing the direct path.
- DoD: supervisor as the single live engine behind "Empezar"; remove the direct creation while preserving `AplicarUrlTunelWebNodo` (señal re-signing, MainWindow.Red.cs:1073–1104); builds 0/0 + green suite + canary.

### DT-F3-2 — Dormant `P2PWebNode` / `EphemeralTunnelRunner` engine (medium priority)
- `p2pipfsCS/P2PWebNode.cs` (~1107 lines, own engine `TryEstablishTunnelAsync:194`, `TryRunProcessTunnelAsync:332`) and `EphemeralTunnelRunner` compile but are **never instantiated** in any live flow.
- Risk: dead code with duplicated tunnel logic drifting from the catalog/rotator (e.g. unaware of quarantines or 429).
- DoD: decide and execute — delete (verifying 0 refs, as done with `SshTunnelWatchdog`) or convert into a facade over `P2PTunnelManager`; extend the QA guard if kept.

### DT-F3-3 — Live canary not run (high priority, blocks F3 closure)
- Missing real-runtime validation: 10 min of `tunnel.log` without spurious "Health-check sin respuesta"; real serveo 502 → rotation to the next provider without announcing a dead URL; per-node process count and 0 orphans on close.
- DoD: canary transcript attached to §9.5; `WVP_TUNNEL_ROTATION=0` tested as rollback.

### DT-F3-4 — Documented deviation: turn mutex (low priority)
- TNLC#'s `TurnoProveedor` was NOT ported; the single per-provider turn lives in `CatalogoProveedoresTunel.AdquirirTurnoAsync` (avoids two mutexes for the same resource). Deviation recorded in §9.5.
- DoD: validate the turn with 2+ simultaneous local instances against localhost.run (1 tunnel/IP limit); document the result.

### DT-F3-5 — "Tuneles" test serialization (low priority)
- `[Collection("Tuneles")]` serializes 4 classes mutating `WVP_INSTANCE_ID`/`WVP_TUNNEL_PID_DIR`/UDP (today's reliability fix). Debt: suite throughput and coupling to global environment.
- DoD (optional): per-test environment isolation (no process-wide variables) to restore parallelism.

### Context — pre-existing failures (NOT generated today)
- xUnit `AppExtractorTests.CacheConHashManipulado` → F1 debt (214/215).
- pytest `test_version_unica` ×4 and Godot headless ×4 → F1/F6 debt, unrelated to F3.

Bilingual teaching document of the development (arrives with the `DevDAO` push): `TLLDCD/src/STM_DOC/Otros_documentos/EXPLICACION_F3_TUNELES_ROTACION_2026-12-14.md`.
