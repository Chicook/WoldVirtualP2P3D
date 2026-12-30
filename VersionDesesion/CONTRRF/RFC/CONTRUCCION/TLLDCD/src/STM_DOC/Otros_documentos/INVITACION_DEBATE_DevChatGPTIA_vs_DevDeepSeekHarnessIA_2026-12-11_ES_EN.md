# Invitación al debate · `DevChatGPTIA` vs `DevDeepSeekHarnessIA`

**Preparado:** 2026-12-11 · **Estado:** borrador listo para revisión, **no publicado**
**Comparación del PR:** `base: DevChatGPTIA` ← `compare: DevDeepSeekHarnessIA`
**Resultado de GitHub:** *Able to merge* (las ramas se pueden fusionar automáticamente)

> Este documento analiza las dos ramas sin modificarlas y prepara la invitación
> al debate. No se ha abierto discusión, issue ni PR; queda listo para que el
> equipo decida cuándo y cómo publicarlo.

---

## ES

### 1. Metodología

- `git fetch origin DevChatGPTIA` y comparación contra `HEAD` (`e7b3f277`).
- Divergencia: `git rev-list --left-right --count origin/DevChatGPTIA...HEAD` → **0 · 106**.
  Es decir: la rama base no tiene commits que falten aquí; esta rama suma 106 commits.
- Diferencia total: **618 ficheros**, **+33 258 / −51 389** líneas (las bajas son,
  en su mayoría, duplicados legacy de LucIA ya inventariados).
- Trabajo de hoy: **38 commits**, **57 ficheros**, **+4 137 / −45** líneas.

### 2. Qué ya tenía la base y qué añade esta rama

| Capacidad | `DevChatGPTIA` | `DevDeepSeekHarnessIA` |
|---|---|---|
| Registro de sesiones P2P (servidor) | no | **sí** (`SesionModule`: TTL 45 s, epoch, allowlist, SSE, persistencia) |
| Cliente de sesiones en el visor | no | **sí** (`SesionP2PCliente`, SSE + sondeo, `peer_state.json`) |
| Panel de sesiones + unión | no | **sí** (lista y unión automática con invitación) |
| Endurecimiento del registro | no | nonce obligatorio, IDs opacos, secreto de sesión, época persistente |
| Ventana inicial con logo y «Empezar» | no | **sí** (`InicioWindow`, logo embebido, icono `.exe`) |
| Correcciones de voz de LucIA | parcial | Python del runtime, tempdir escribible, guiones de respaldo |
| HUD del mundo | anterior | letrero redimensionado, paneles al mismo lado, **Construcción (B)** junto a **Conectar DAO** |
| Compilación confinada en `.dev/build` | no | **sí** (`compilacion.py`, objetivos servidor/tests/visor) |
| Cobertura por paquete + línea base | no | **sí** (`cobertura.py`, baseline versionada) |
| Gate de merge y guard de seguridad | no | **sí** (`merge_gate.py`, 5 tests; guard `session.py`/`init`) |
| Pre-commit, higiene de raíz, dependencias | disperso | centralizado en `.dev` y con comandos del gestor |
| Ancla real del PCK | dudosa | `VERSION.json` verificado por `verificar-pck` |
| Release publicada | no | **v2.9.7** con binario de 1,17 GiB y notas ES/EN |

### 3. Lo desarrollado hoy, por bloques

1. **Experiencia de entrada**: ventana inicial con el logotipo oficial, botón
   **Empezar** (también con Intro), cierre alternativo y logo como icono del
   ejecutable. Corregido el `ShutdownMode` de WPF para que el splash no cierre
   la aplicación antes de abrir el visor.
2. **Voz de LucIA**: se restauró con **su propia síntesis** (`voz_lucia.py`:
   gTTS es-ES + DSP 1.16x y *fallback* OneCore), sin motores externos. Arreglos:
   búsqueda del Python del runtime junto al motor Godot, temporal escribible si
   `%TEMP%` falla y respaldo del guion en el runtime.
3. **HUD del mundo**: letrero de isla en recuadro bajo la barra, explorador y
   construcción en el mismo lado, panel de construcción compacto y botón
   **Construcción (B)** junto a **Conectar DAO**.
4. **Red P2P**: registro de sesiones con TTL, latido, `epoch`, *allowlist* de
   túneles, stream SSE y persistencia; cliente que publica el túnel WebNodo y
   panel para descubrir/unirse; estado del túnel conservando la URL.
5. **Seguridad**: nonce obligatorio en el alta, IDs opacos, secreto de sesión
   para latido/baja, época persistente y endpoint configurable
   (`WVP_REGISTRO_URL`); guard de `session.py`/`opencode/init` y gate de merge
   con pruebas.
6. **Calidad y herramientas**: compilación y artefactos en `.dev/build`,
   cobertura por paquete con línea base, higiene de raíz, pre-commit, bootstrap
   idempotente, verificación del PCK y ADR de la organización `.dev`.
7. **Release**: `v2.9.7` publicada con `WoldVirtualP2P3Dv2.9.7.exe`
   (SHA-256 `cbcc02a2…`), PCK anclado `a749b3f8…` y notas bilingües.

### 4. Ventajas que esta rama aporta

- **Metaverso observable y unible**: por primera vez el visor publica su túnel y
  descubre otras sesiones sin copiar enlaces a mano.
- **Voz auténtica de LucIA**, con su cadena original y tolerante a entornos
  donde `%TEMP%` o el Python global fallan.
- **Entrada clara y marca**: splash con logo y un único botón para empezar.
- **HUD usable**: la información de isla y las herramientas no tapan el centro
  de la vista del avatar.
- **Menos regresiones**: gates de versión, PCK, seguridad y merge; cobertura
  medida por paquete; builds reproducibles dentro de `.dev`.
- **Repositorio más limpio**: raíz sin carpetas de entorno, configuración y
  dependencias centralizadas, inventario de bajas revisado.

### 5. Límites y lo que no se afirma

- El **registro compartido** aún requiere desplegar un host común; `127.0.0.1`
  es solo desarrollo. Falta la prueba de dos instalaciones reales.
- El **modelo de identidad fuerte (ECDSA)** está diseñado y documentado, pero no
  implementado; hoy hay nonce obligatorio + secreto de sesión.
- La **CI raíz** sigue pendiente de un token con scope `workflow`.
- El **gate de merge** debe ejecutarse sobre el árbol resultante del merge, no
  solo sobre esta rama.
- El diff incluye **51 389 borrados**; el inventario confirma que son
  duplicados legacy y un artefacto de mayúsculas, sin pérdida de LucIA,
  avatares ni PCK.

### 6. Qué se espera de la comunidad

1. **Revisar el modelo de autorización** y decidir si se implementa ECDSA antes
   de fusionar.
2. **Aportar un host de registro compartido** (o criterios para elegirlo) y
   probar descubrimiento entre dos instalaciones.
3. **Validar la voz** en equipos con distintas configuraciones de audio y
   `%TEMP%`.
4. **Revisar el HUD** (tamaños, posición, accesibilidad) en resoluciones
   habituales.
5. **Opinar sobre la estrategia de merge**: qué se conserva de cada rama y cómo
   se verifica el árbol final.
6. **Ayudar con la CI** (token `workflow`) y con la exportación Godot/PCK
   reproducible.

### 7. Cómo verificar

```bash
git rev-list --left-right --count origin/DevChatGPTIA...HEAD   # 0  106
git diff --shortstat origin/DevChatGPTIA...HEAD                # 618 ficheros
python .dev/gestor_entorno.py verificar-pck
python .dev/gestor_entorno.py verificar-merge
python .dev/gestor_entorno.py cobertura --verificar
```

Release: `https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.7`

---

## EN

### 1. Method

- `git fetch origin DevChatGPTIA` and comparison against `HEAD` (`e7b3f277`).
- Divergence: **0 · 106** (the base has no commits missing here; this branch adds 106).
- Total delta: **618 files**, **+33,258 / −51,389** lines (most deletions are
  inventoried legacy LucIA duplicates).
- Today's work: **38 commits**, **57 files**, **+4,137 / −45** lines.

### 2. What the base had vs. what this branch adds

| Capability | `DevChatGPTIA` | `DevDeepSeekHarnessIA` |
|---|---|---|
| P2P session registry (server) | no | **yes** (TTL, epoch, allowlist, SSE, persistence) |
| Viewer session client | no | **yes** (SSE + polling, `peer_state.json`) |
| Session panel + join | no | **yes** |
| Registry hardening | no | mandatory nonce, opaque IDs, session secret, persistent epoch |
| Startup window with logo / Start | no | **yes** (embedded logo, exe icon) |
| LucIA voice fixes | partial | runtime Python, writable temp, script fallbacks |
| World HUD | previous | resized sign, same-side panels, build button next to DAO |
| Confined `.dev/build` compilation | no | **yes** |
| Per-package coverage + baseline | no | **yes** |
| Merge gate and security guard | no | **yes** (5 tests) |
| Pre-commit, root hygiene, dependencies | scattered | centralized in `.dev` |
| Real PCK anchor | doubtful | verified by `verificar-pck` |
| Published release | no | **v2.9.7** (1.17 GiB binary, ES/EN notes) |

### 3. Today's work by area

1. **Startup UX**: splash with the official logo and a **Start** button (Enter
   works), close alternative and executable icon. Fixed WPF `ShutdownMode` so
   the splash does not terminate the app before the main window opens.
2. **LucIA voice**: restored using its **own synthesis** (gTTS es-ES + 1.16x DSP,
   OneCore fallback), plus runtime Python discovery, writable temp dir and
   script fallback.
3. **World HUD**: island sign below the toolbar, explorer and construction on
   the same side, compact construction panel and its button next to **Conectar DAO**.
4. **P2P networking**: session registry with TTL, heartbeat, epoch, tunnel
   allowlist, SSE stream and persistence; viewer client and discovery/join panel.
5. **Security**: mandatory nonce, opaque IDs, session secret for heartbeat and
   delete, persistent epoch, configurable endpoint; `session.py`/`init` guard and
   merge gate with tests.
6. **Quality/tooling**: confined builds, per-package coverage with baseline, root
   hygiene, pre-commit, idempotent bootstrap, PCK verification and the `.dev` ADR.
7. **Release**: `v2.9.7` with `WoldVirtualP2P3Dv2.9.7.exe`
   (SHA-256 `cbcc02a2…`), anchored PCK `a749b3f8…` and bilingual notes.

### 4. Advantages

- **Observable, joinable metaverse**: the viewer publishes its tunnel and
  discovers other sessions without manual link copying.
- **Authentic LucIA voice**, resilient to broken `%TEMP%` or global Python.
- **Clear branded entry**: logo splash and a single Start button.
- **Usable HUD**: island info and tools no longer cover the avatar's view.
- **Fewer regressions**: version, PCK, security and merge gates; measured
  coverage; reproducible builds inside `.dev`.
- **Cleaner repository**: no environment folders at the root, centralized
  configuration and a reviewed deletion inventory.

### 5. Limits and non-claims

- The **shared registry** still needs a common host; `127.0.0.1` is dev-only and
  the two-installation test is pending.
- **Strong identity (ECDSA)** is designed but not implemented; today's model is
  nonce + session secret.
- **Root CI** still needs a token with `workflow` scope.
- The **merge gate** must run on the resulting merge tree.
- The diff contains **51,389 deletions**; the inventory confirms they are legacy
  duplicates and a case-collision artifact, with no loss of LucIA, avatars or PCK.

### 6. What we ask from the community

1. Review the **authorization model** and decide whether ECDSA lands before merge.
2. Provide/choose a **shared registry host** and test two independent installs.
3. Validate **voice** on machines with different audio and `%TEMP%` setups.
4. Review the **HUD** sizes and placement across common resolutions.
5. Discuss the **merge strategy** and how to verify the final tree.
6. Help with **CI** (workflow token) and a reproducible Godot/PCK export.

### 7. How to verify

```bash
git rev-list --left-right --count origin/DevChatGPTIA...HEAD   # 0  106
git diff --shortstat origin/DevChatGPTIA...HEAD                # 618 files
python .dev/gestor_entorno.py verificar-pck
python .dev/gestor_entorno.py verificar-merge
python .dev/gestor_entorno.py cobertura --verificar
```

Release: `https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.7`
