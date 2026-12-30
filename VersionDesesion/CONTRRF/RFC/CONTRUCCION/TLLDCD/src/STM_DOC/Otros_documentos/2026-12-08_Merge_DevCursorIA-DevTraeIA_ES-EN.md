# Merge propuesto `DevCursorIA ← DevTraeIA` — análisis y debate / Proposed merge analysis and debate

> **Estado / Status: PREPARADO, NO FUSIONADO / PREPARED, NOT MERGED.**
> GitHub ya indica **"Able to merge"**. Este documento explica qué se consigue con el merge e invita al debate antes de pulsar el botón.
> GitHub already shows **"Able to merge"**. This document explains what the merge achieves and invites debate before pressing the button.

---

## 🇪🇸 Español

### 1. Relación real entre las ramas (verificada con Git)

`DevCursorIA` (`4cc794a6`) **es ancestro directo** de `DevTraeIA` (`73675440`). Es decir: el merge es trivial/fast-forward, sin posibilidad de conflictos. No es una convergencia de dos líneas divergentes pendiente de resolver — es una **incorporación de trabajo ya integrado aguas abajo**.

La cadena de integración que lo hizo posible (preparada el 2026-12-08, sin fusionar ningún PR):

```
DevCursorIA (4cc794a6) ──┐
                         ├─► merge 1027fc28 en DevDevinIA ─► cad175ef ──┐
DevDevinIA (trabajo P2P) ┘                                              ├─► merge 73675440 en DevTraeIA
DevTraeIA (trabajo propio 7-dic) ───────────────────────────────────────┘
```

### 2. Qué gana `DevCursorIA` con este merge (38 commits)

**a) Multijugador P2P completo (de `DevDevinIA`):**
- Migración de host con fallback del roster: si PC1 cae, el superviviente recorre candidatos en orden y asume el mundo (`bc1d96ec`); las islas de usuarios desconectados se conservan por UUID (`c6e91dd2`, `fc9fff81`).
- Túneles efímeros WebNodo/Cloudflare **verificados de extremo a extremo** (sonda HTTP del portal local antes de lanzar, reintentos para la propagación DNS de `*.trycloudflare.com`), cancelación limpia sin procesos huérfanos (contador de generación) y auto-recuperación si el túnel cae en mitad de la sesión (`4753a626`).
- Resolución correcta de URLs WebSocket en migración — adiós a `wss://https://…` (`f37d3edf`).
- Persistencia de semillas: aislamiento por sesión y respaldo de réplicas al cerrar sin sobrescribir archivos locales más nuevos (`70284718`, `a3c09b78`, `b22e78f4`, `8e09d6bd`).
- Presencia de usuarios, replicación del estado del mundo y registro de pares (`9e708e72`, `01a2b3b7`, `66fbabbe`).

**b) LucIA (de `DevDevinIA`):** intro de cámara cinematográfica (1.9 s + aproximación 2.7 s con easing sinusoidal), transiciones de gestos suavizadas y movimiento labial por amplitud de voz (`f37d3edf`).

**c) Trabajo propio de `DevTraeIA`:** informe de desarrollo del 7 de diciembre y sus cambios asociados, ya integrados en la resolución de conflictos del PR #196 (donde ganaron las versiones verificadas de túnel y arranque único del servicio P2P).

**d) Higiene de seguridad consolidada:** el loader remoto de `session.py` permanece eliminado en toda la cadena; el stub benigno de 152 bytes satisface el import de `__main__.py`. Los ~1.000 artefactos de máquina (cachés dotnet/nuget, telemetría, shaders Vulkan) quedan excluidos y `.gitignore` endurecido.

### 3. Qué NO se consigue (deuda que arrastra el merge)

- La validación real en 3 PCs sigue pendiente (issue #201): split-brain, promoción y reconexión nunca se han probado en red real.
- El lip-sync es amplitud, no visemas; falta validación visual en el visor real.
- La copia de referencia `.dev/CopiaDeReferencia/` (~6.000 archivos) entrará en `DevCursorIA`: ¿la aceptamos en el repo?
- Sin backoff/disyuntor en el auto-reinicio del túnel; sonda de salud HTTP en vez de WebSocket real al 8911.

### 4. Invitación al debate

1. ¿Fusionamos ya, o primero se ejecuta la prueba de aceptación de 3 PCs del issue #201?
2. ¿Se acepta `CopiaDeReferencia` dentro del repo o se mueve fuera antes del merge?
3. ¿El orden del roster como criterio de promoción de host es suficiente, o exigimos heurística de latencia antes de consolidar en `DevCursorIA`?
4. ¿Quién revisa la resolución de conflictos ya aplicada (documentada en los comentarios de los PR #196 y #199)?

**Recordatorio: este merge no se ha hecho. La decisión es del debate.**

---

## 🇬🇧 English

### 1. Real branch relationship (verified with Git)

`DevCursorIA` (`4cc794a6`) **is a direct ancestor** of `DevTraeIA` (`73675440`). The merge is trivial/fast-forward — conflicts are impossible. It is not a divergent convergence pending resolution but an **incorporation of work already integrated downstream**, through the preparation chain executed on 2026-12-08 without merging any PR: `DevCursorIA` was merged into `DevDevinIA` (`1027fc28`), and that into `DevTraeIA` (`73675440`).

### 2. What `DevCursorIA` gains (38 commits)

- **Complete P2P multiplayer:** host migration with roster fallback (`bc1d96ec`), ownerless-island preservation by UUID (`c6e91dd2`), end-to-end verified ephemeral Cloudflare tunnels with DNS-propagation tolerance, generation-counter cancellation with no orphaned processes, mid-session self-healing (`4753a626`), correct WebSocket URL resolution (`f37d3edf`), per-session seed isolation and replica backup (`70284718`…`8e09d6bd`), user presence and world-state replication (`9e708e72`, `01a2b3b7`, `66fbabbe`).
- **LucIA:** cinematic camera intro and voice-amplitude lip movement (`f37d3edf`).
- **DevTraeIA's own work:** December 7 development report and associated changes, integrated through the PR #196 conflict resolution.
- **Security hygiene consolidated:** the `session.py` remote loader stays removed across the whole chain; ~1,000 machine artifacts excluded, `.gitignore` hardened.

### 3. What the merge does NOT achieve (inherited debt)

- Real 3-PC validation still pending (issue #201); split-brain risk untested.
- Lip sync is amplitude-based, not visemes; visual validation pending.
- The `CopiaDeReferencia` snapshot (~6,000 files) would enter `DevCursorIA` — accept it in-repo?
- No backoff/circuit breaker on tunnel auto-restart; health probe is HTTP, not a real WebSocket probe.

### 4. Invitation to debate

1. Merge now, or run the 3-PC acceptance test first?
2. Accept `CopiaDeReferencia` in-repo or relocate it before merging?
3. Is roster-order host promotion enough, or do we require a latency heuristic?
4. Who reviews the conflict resolution already applied (documented in PRs #196/#199)?

**Reminder: this merge has NOT been performed. The decision belongs to the debate.**

---

Generated with [Devin](https://devin.ai)
