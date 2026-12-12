# `MTBGT` — README de Desarrollo 3D (`WoldVirtualP2P3D` · Godot 4.7.2)

- **Ubicación:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/WoldVirtualP2P3D`
- **Motor y Pipeline:** Godot `4.7.2` · `Forward Plus` (`d3d12` en Windows) · `Jolt Physics`
- **Escena principal fijada (inmutable):** `res://WoldVirtual3DP2P.tscn` (`uid://5bh8su08n101`)
- **Rama de referencia:** `DevAntigravityIDEIA`
- **Última actualización:** 2026-12-01

---

## 1. Qué hay desarrollado / What Is Built

### 1.1. Arranque y Flujo de Sesión
- **`gdscrip/Boot.gd`:** Orquestador de entrada (recepción DAO, carrusel, editor de aspecto, registro, portal e isla propia), lectura de flags del visor C# (`reset_flag.txt`, `abrir_recepcion.flag`) y carga bajo demanda / precarga en hilo secundario (`ResourceLoader.load_threaded_request`) sin `preload()` bloqueantes.
- **`gdscrip/Turnos.gd`:** Gestión de 24 plazas en 3 turnos con reserva y sustitución por género (limpio de warnings `INTEGER_DIVISION`).

### 1.2. Onboarding, LucIA 3D y Cinemática de Inicio
- **`lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd` + `VozLucIA.gd`:** Despacho de LucIA, recepción de ciudadanos, diálogos, voz/lipsync y estaciones DAO.
- **`lucia3D/IslaUnicaLucIA/ONBOARDING/CamaraOnboarding.gd`:** Submódulo modular de cámara cinematográfica con amortiguación exponencial independiente de FPS (`1.0 - exp(-k * delta)`), micro-respiración en planos de diálogo, transiciones cúbicas de FOV y soporte automático para `PhantomCameraHost`.
- **`gdscrip/Lucia*.gd`:** Módulos de boca, *idle*, movimiento, pose, recepción y texturas de LucIA.

### 1.3. Sistema de Avatares y Mejora Visual Forward+
- **`avatares/`:** `GestorAvatares.gd` (Autoload `Avatares`), `CatalogoAvatares.gd`, `AvatarJugador.gd`, `CarruselAvatares.gd`, `EditorAspecto.gd`, y 8 escenas base (`AVH1..4.tscn`, `AVMJ1..4.tscn`).
- **`avatares/MejoraVisualAvatar.gd`:** Mejora PBR Forward+ no destructiva aplicada automáticamente en `AvatarJugador.gd`:
  - **Piel:** *Subsurface Scattering* (`subsurf_scatter_skin_mode = true`) + *Rim* cálido.
  - **Ojos:** *Clearcoat* (`0.9`) y baja rugosidad.
  - **Cabello:** *Anisotropy* (`0.35`) + *Rim* (`0.25`).
  - **Vida y física secundaria nativa:** `SpringBoneSimulator3D` (pelo/ropa) y `LookAtModifier3D` (mirada natural con límites anatómicos).
- **`gdscrip/OptimizadorAvatares.gd` (Autoload):** Escalado de texturas, mipmaps, compresión VRAM (`PortableCompressedTexture2D`), LOD bias, HLOD y throttle de animaciones remotas.

### 1.4. Mundo 3D, Construcción, Red P2P y Shaders
- **Mundo y construcción (`gdscrip/`):** `ChunkManager.gd`, `TerrenoEditable.gd`, `VoxelSuave.gd`, `Construccion.gd`, `ConstructorPanel.gd`, `GizmoManipulador.gd`, `Prims.gd`, `TeleportManager.gd`.
- **Red P2P (`gdscrip/`):** `Red.gd`, `PlayerSync.gd`, `ServicioConexionModular.gd`, `Sonda.gd`, `ValidacionRed.gd`.
- **Shaders propios (`gdshader/`):** 10 shaders (`cielo_nubes`, `OCEANO`, `portal_energy`, `portal_ring`, `TERRENO_EDITABLE`, `hangar_panel`, `cupula_panel`, `grid_floor`, `registro_fondo`).
- **Addons en `addons/`:** `constructor_isla`, `limpiar_cache`, `ziva_agent` y **`phantom_camera`** (habilitado en `project.godot` junto a su autoload oficial `PhantomCameraManager`).

---

## 2. Qué queda pendiente / What Remains Pending

### 2.1. Hitos de Refactorización 3D (`M3` a `M6`)
- **`M3` (segunda mitad) — Soporte `.vrm` + MToon Shader:** instalar `godot-vrm` (+ MToon) en `res://addons/` e integrarlo en `CatalogoAvatares.gd` conviviendo con `AVH1..4`/`AVMJ1..4`.
- **`M4` — Animaciones Faciales de LucIA y Locomoción Fluida:**
  - Integrar **`Baked Lipsync` (Rhubarb)** con `VozLucIA.gd` y `LuciaBoca.gd`.
  - Evolucionar `AvatarJugador.gd` y `AnimacionesCompartidas.gd` a **`AnimationTree` + `BlendSpace2D` + Root Motion**.
  - Integrar **`EasyIK`** / `SkeletonModifier3D` para *Foot IK* en terreno irregular y gestos de LucIA sin *flip*.
- **`M5` — Reparto modular de `gdscrip/` + Documentación Bilingüe (`[ES]`/`[EN]`):** reorganizar los ~35 scripts planos de `gdscrip/` en 6 subcarpetas de dominio (`core`, `avatares`, `lucia`, `mundo`, `construccion`, `red`) preservando sus `.gd.uid`.
- **`M6` — Profiling, QA Multi-máquina y Release PCK:** validar ≥ 60 FPS en Forward+ con múltiples avatares y re-empaquetar el `.pck` para el visor C#.

### 2.2. Deuda Técnica Abierta (Issue #180)
- **`DT3D-01` (Media):** Retirar o excluir `addons/phantom_camera/examples/` en `export_presets.cfg`.
- **`DT3D-02` (Baja):** Regenerar UIDs inválidos preexistentes en `LucIAbsIA.tscn:4` y `userbaseh1.tscn:3`.
- **`DT3D-03` (Baja):** Limpiar `.dev/tmp/phantom_camera_repo/`.
- **`DT3D-04` (Media):** Extraer UI de diálogos y estaciones DAO de `OnboardingDAO.gd` (~1.620 líneas).
- **`DT3D-05` (Alta):** Verificación visual final en vivo (`F5`) tras el fix de `PhantomCameraManager` y actualización de PCK.

---

## 3. Reglas de Desarrollo y Validación

1. **Nunca empezar desde 0:** toda mejora se construye de forma incremental sobre los módulos existentes.
2. **Estándar Open-Source Bilingüe:** todo código GDScript 2.0 nuevo o modificado incluye docstrings `[ES]` / `[EN]` y tipado estático estricto.
3. **Validación obligatoria antes de cada commit:**
   ```powershell
   # Desde la raíz del repositorio (usando siempre el Python aislado de .dev)
   VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\venv\Scripts\python.exe VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\gestor_entorno.py escena-visor
   VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\venv\Scripts\python.exe VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\gestor_entorno.py validar-frontera
   ```

### Documentación relacionada
- [PLAN_REFACTORIZACION_3D_GODOT.md](../STM_DOC/Desarrollo/PLAN_REFACTORIZACION_3D_GODOT.md)
- [HOJA_DE_RUTA_REFACTORIZACION_3D_OS.md](../STM_DOC/Desarrollo/HOJA_DE_RUTA_REFACTORIZACION_3D_OS.md)
- Issue de deuda técnica: **#180** · Discusión de avances: **#181**
