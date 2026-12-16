# Hoja de Ruta General de Refactorización 3D y Estándar Open-Source (`WoldVirtualP2P3D`)

- **Ámbito:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/WoldVirtualP2P3D`
- **Motor:** Godot `4.7.2` · `Forward Plus` · `Jolt Physics`
- **Escena raíz fijada:** `res://WoldVirtual3DP2P.tscn` (`uid://5bh8su08n101`)
- **Principio rector:** Evolución incremental sobre lo ya desarrollado (**cero reescrituras desde 0**), máxima modularidad y documentación bilingüe **Español / Inglés (`[ES]` / `[EN]`)** para colaboración open-source desde el inicio.
- **Fecha:** 2026-12-01

---

## 1. Estándar Open-Source de Código Limpio GDScript 2.0 (`[ES]` / `[EN]`)

Todo script nuevo o refactorizado en `MTBGT/WoldVirtualP2P3D` seguirá esta plantilla oficial:

```gdscript
class_name NombreModulo
extends Node3D
## [ES] Descripción breve del propósito del módulo y su responsabilidad única.
## [EN] Brief description of the module's purpose and single responsibility.

## [ES] Señal emitida al completar la operación principal.
## [EN] Signal emitted when the main operation completes.
signal operacion_completada(id: String)

## [ES] Parámetro configurable desde el Inspector.
## [EN] Parameter configurable from the Inspector.
@export var parametro_ejemplo: float = 1.0


## [ES] Ejecuta la acción principal de forma segura y tipada.
## [EN] Runs the main action safely with strict static typing.
func ejecutar(objetivo: Node3D) -> bool:
	if objetivo == null:
		return false
	operacion_completada.emit(objetivo.name)
	return true
```

### Reglas de Calidad Obligatorias
1. **Tipado estático estricto:** todas las variables, parámetros, retornos y señales con tipo explícito.
2. **Responsabilidad única y tamaño controlado:** objetivo `< 250` líneas por script; ningún archivo nuevo > 400 líneas.
3. **Documentación bilingüe (`[ES]` / `[EN]`):** obligatoria en cabecera de clase, señales, `@export` y métodos públicos.
4. **Cero rutas relativas frágiles (`get_node("../../...")`):** usar `@export`, referencias inyectadas o señales.
5. **Respeto a UIDs de Godot:** mover scripts siempre preservando `.gd.uid` y validando `gestor_entorno.py escena-visor` tras cada lote.

---

## 2. Mapa de Reparto Modular de `gdscrip/` (Sobre el Código Existente)

Actualmente `gdscrip/` concentra ~35 scripts en un único nivel plano. El reparto incremental por dominios permite localizar, mantener y testear cada subsistema sin romper dependencias:

| Dominio objetivo | Scripts existentes en `gdscrip/` a agrupar | Integración con módulos vecinos |
| :--- | :--- | :--- |
| **`gdscrip/core/`** | `Boot.gd`, `DAOBasePackLoader.gd`, `Identidad.gd`, `Turnos.gd`, `userbase.gd` | Orquestación de arranque no bloqueante (Fase 1 completada) y sesión local. |
| **`gdscrip/avatares/`** | `AnimacionesCompartidas.gd`, `ApplyMaterial.gd`, `AvatarFirma.gd`, `OptimizadorAvatares.gd`, `Personalizacion.gd`, `ShapeKeys.gd`, `SLAV.gd` | Se coordina con `avatares/` (`AvatarJugador.gd`, `MejoraVisualAvatar.gd`, `GestorAvatares.gd`, `CatalogoAvatares.gd`, `CarruselAvatares.gd`, `EditorAspecto.gd`). |
| **`gdscrip/lucia/`** | `LuciaBoca.gd`, `LuciaIdle.gd`, `LuciaMovimiento.gd`, `LuciaPose.gd`, `LuciaRecepcion.gd`, `LuciaTexturas.gd` | Se coordina con `lucia3D/IslaUnicaLucIA/ONBOARDING/` (`OnboardingDAO.gd`, `CamaraOnboarding.gd`, `VozLucIA.gd`). |
| **`gdscrip/mundo/`** | `ChunkManager.gd`, `EcoMundo.gd`, `TerrenoEditable.gd`, `VoxelSuave.gd`, `TeleportManager.gd`, `TeleportPanel.gd` | Terreno editable, chunks e islas 3D (`ISLA3D/`). |
| **`gdscrip/construccion/`** | `Construccion.gd`, `ConstructorPanel.gd`, `GizmoManipulador.gd`, `PrimGeometria.gd`, `Prims.gd` + subcarpeta `construccion/` | Herramientas de construcción modular de islas y prims. |
| **`gdscrip/red/`** | `Red.gd`, `PlayerSync.gd`, `ServicioConexionModular.gd`, `Sonda.gd`, `ValidacionRed.gd` | Capa de red P2P WebSocket, replicación de avatares y validación. |

---

## 3. Hoja de Ruta General (Hitos M1 a M6)

| Hito | Foco principal | Addons / Tecnología | Entregables clave | Estado |
| :-: | :--- | :--- | :--- | :-: |
| **M1** | **Arranque no bloqueante y cámara cinematográfica base** | Nativo Godot 4.7 (`ResourceLoader.load_threaded_request`, `Tween` cúbico, damping exponencial) | `Boot.gd` sin `preload()` bloqueantes + `CamaraOnboarding.gd` extraído de `OnboardingDAO.gd`. | **Completado** (`084cd73a`, `aa6f915b`) |
| **M2** | **Salto visual PBR en avatares existentes** | Nativo Godot 4.7 Forward+ (SSS piel, Clearcoat ojos, Anisotropy/Rim pelo) + `SpringBoneSimulator3D` + `LookAtModifier3D` | `MejoraVisualAvatar.gd` integrado en `AvatarJugador.gd` (PBR + `SpringBoneSimulator3D` + `LookAtModifier3D`) y docs `[ES]`/`[EN]` completas. | **Completado** (`a73fd327`) |
| **M3** | **Integración de Addons de Aspecto y Cámara** | **`Phantom Camera`** (instalado) · **`godot-vrm` + MToon Shader** (pendiente) | `addons/phantom_camera` instalado, `PhantomCameraManager` registrado en `project.godot`, `PhantomCameraHost` conectado en `CamaraOnboarding.gd` con guarda defensiva. Falta integrar `godot-vrm` + MToon en `CatalogoAvatares.gd`. | **En curso** (`df234fc0` + fix local) |
| **M4** | **Animaciones Faciales de LucIA y Locomoción Fluida** | **`Baked Lipsync` (Rhubarb)** · **`AnimationTree` + `BlendSpace2D` + Root Motion** · **`EasyIK`** · **Mixamo/RPG GLB** | Lip-sync por visemas conectado a `VozLucIA.gd`/`LuciaBoca.gd`; `BlendSpace2D` en `AvatarJugador.gd`/`AnimacionesCompartidas.gd`; *Foot IK* y gestos de LucIA sin *flip*. | Pendiente |
| **M5** | **Reparto modular de `gdscrip/` + Documentación Bilingüe (`[ES]`/`[EN]`)** | GDScript 2.0 estricto + UIDs de Godot | Mover scripts de `gdscrip/` a las 6 subcarpetas de dominio (`core`, `avatares`, `lucia`, `mundo`, `construccion`, `red`), actualizar referencias y documentar API pública en `[ES]`/`[EN]`. | **En curso** (2026-12-16): primer lote en `gdscrip/mundo/` (`IslandGrid`, `IslandNodeFactory`) y tipado/desacoplo de `ChunkManager` y `TeleportManager`; falta mover el resto de `gdscrip/`. |
| **M6** | **Profiling, QA Multi-máquina y Release PCK** | `OptimizadorAvatares.gd` + `gestor_entorno.py` | ≥ 60 FPS en Forward+ con múltiples avatares, `escena-visor` y `validar-frontera` en `[OK]`, `Visor3DTests` en verde y PCK actualizado. | Pendiente |

---

## 4. Deuda Técnica Generada / Detectada en la Parte 3D

| ID | Componente / Archivo | Descripción de la deuda técnica | Severidad | Acción recomendada |
| :-: | :--- | :--- | :-: | :--- |
| **DT3D-01** | `addons/phantom_camera/examples/` | La instalación del addon oficial incluyó su carpeta `examples/` (escenas de ejemplo 2D/3D) que no se usan en producción y añaden peso al repositorio y al PCK si no se filtran. | Media | Retirar `addons/phantom_camera/examples/` o excluirlo en `export_presets.cfg`. |
| **DT3D-02** | `LucIAbsIA.tscn:4` y `userbaseh1.tscn:3` | Warnings preexistentes de UIDs inválidos (`uid://mrindbvrqm7u` y `uid://wtu4b26xpfqi`); Godot recurre a la ruta de texto en cada carga. | Baja | Re-guardar ambas escenas desde el editor de Godot 4.7 para regenerar sus UIDs. |
| **DT3D-03** | `.dev/tmp/phantom_camera_repo/` | Carpeta temporal del clonado de `Phantom Camera` que quedó bloqueada por un handle de Windows al intentar borrarla. | Baja | Eliminar en cuanto el proceso libere el handle (`gestor_entorno.py temporales limpiar`). |
| **DT3D-04** | `ONBOARDING/OnboardingDAO.gd` (~1.620 líneas) | Ya se extrajo `CamaraOnboarding.gd`, pero `OnboardingDAO.gd` sigue concentrando UI de diálogos, minado de bloques de estaciones y gestión de miembros DAO. | Media | Extraer submódulos locales (`DialogoOnboarding.gd`, `EstacionesDAO.gd`) sin romper `OnboardingDAO.tscn`. |
| **DT3D-05** | `project.godot` / `CamaraOnboarding.gd` / `Turnos.gd` | Fix local aplicado (`PhantomCameraManager` autoload + guarda defensiva + `INTEGER_DIVISION` en `Turnos.gd`) pendiente de validación visual final en `F5` y commit en `DevAntigravityIDEIA`. | Alta | Confirmar arranque limpio en Godot 4.7 (`F5`) y publicar commit. |

---

## 5. Lo que Queda Pendiente (Próximos Pasos)

1. **Cerrar `DT3D-05` y `DT3D-01`:** validar en vivo en Godot (`F5`), retirar `addons/phantom_camera/examples/` y commitear en `DevAntigravityIDEIA`.
2. **Completar `M3`:** integrar **`godot-vrm` + MToon Shader** en `res://addons/` y habilitar carga de `.vrm` en `CatalogoAvatares.gd` junto a `AVH1..4`/`AVMJ1..4`.
3. **Ejecutar `M4`:** integrar **`Baked Lipsync` (Rhubarb)** para LucIA, **`AnimationTree` + `BlendSpace2D`** para locomoción fluida y **`EasyIK`** para gestos y *Foot IK*.
4. **Ejecutar `M5` y `M6`:** repartir `gdscrip/` en los 6 dominios con documentación bilingüe `[ES]`/`[EN]`, perfilar rendimiento Forward+ y generar el PCK actualizado.

---

## 6. Criterios de Control en Cada Hito (Puerta de Calidad)

Antes de cerrar cualquier hito `M2–M6` en `DevAntigravityIDEIA`:
1. `gestor_entorno.py escena-visor` → **`[OK] FIJADA`** (`res://WoldVirtual3DP2P.tscn`, `uid://5bh8su08n101`).
2. `gestor_entorno.py validar-frontera` → **`[OK] Aislamiento íntegro`**.
3. `gestor_entorno.py desperdigados` → **0 elementos dispersos fuera de `.dev`**.
4. Todo archivo GDScript nuevo o modificado cumple documentación bilingüe `[ES]`/`[EN]` y tipado estático estricto.
