# Plan de Refactorización 3D y Hoja de Ruta Incremental — Godot 4.7 (`WoldVirtualP2P3D`)

- **Proyecto 3D:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/WoldVirtualP2P3D`
- **Motor y Pipeline:** Godot `4.7.2` · Renderer `Forward Plus` (`d3d12` en Windows) · Física `Jolt Physics`
- **Escena principal fijada (inmutable):** `res://WoldVirtual3DP2P.tscn` (`uid://5bh8su08n101`)
- **Principio rector:** **Evolución incremental sobre lo ya desarrollado — bajo ningún concepto empezar desde 0 ni duplicar subsistemas existentes.**
- **Fecha:** 2026-12-01

---

## 1. Inventario Real de lo Ya Desarrollado (Línea Base)

Antes de tocar una sola línea de código, la refactorización reconoce y preserva todo el trabajo funcional ya existente en `MTBGT/WoldVirtualP2P3D`:

| Subsistema existente | Archivos reales en el repositorio | Qué hace hoy | Oportunidad de mejora (sin reescribir desde 0) |
| :--- | :--- | :--- | :--- |
| **Arranque** | `gdscrip/Boot.gd` (765 líneas) | Orquesta recepción DAO, alta, carrusel, espejo, portal, isla, flags C# y `Sonda`. | Sustituir los 6 `preload()` síncronos de la cabecera por carga asíncrona bajo demanda (`ResourceLoader.load_threaded_request`) para eliminar tirones al arrancar. |
| **Onboarding y Cinemática** | `lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd` (**62 KB**), `VozLucIA.gd`, `README_LIPSYNC.md` | Despacho de LucIA, recepción, cámara inicial, diálogos y lipsync. | Extraer módulos cohesivos dentro de la misma carpeta `ONBOARDING/` (cámara/cinemática, UI/diálogos, estado DAO) y pulir la secuencia de apertura con `Phantom Camera` / `Tween`. |
| **Sistema de Avatares** | `avatares/GestorAvatares.gd` (Autoload `Avatares`), `CatalogoAvatares.gd`, `AvatarJugador.gd` (8.7 KB), `CarruselAvatares.gd` (11.2 KB), `EditorAspecto.gd` (16 KB), `AVH1..4.tscn`, `AVMJ1..4.tscn` | Selección en carrusel, personalización, persistencia en `user://avatar_jugador.cfg` + `user://registro.cfg` e instanciación en el mundo. | Mantener intacta la API de `Avatares` y `CatalogoAvatares`, y añadir mejoras visuales en `AvatarJugador.gd` y `EditorAspecto.gd` (PBR SSS/Clearcoat/Anisotropy, `SpringBoneSimulator3D`, `LookAtModifier3D`, soporte VRM/MToon). |
| **Optimización 3D** | `gdscrip/OptimizadorAvatares.gd` (Autoload, 318 líneas) | Escalado de texturas, mipmaps, compresión VRAM (`PortableCompressedTexture2D`), LOD bias, HLOD y throttle de animaciones. | Conservar tal cual y extenderlo suavemente para regular la distancia de actualización de `SpringBoneSimulator3D` en avatares remotos. |
| **Shaders Propios** | `gdshader/` (10 shaders: `cielo_nubes`, `OCEANO`, `portal_energy`, `portal_ring`, `TERRENO_EDITABLE`, `hangar_panel`, `cupula_panel`, `grid_floor`, `registro_fondo`) | Identidad visual del cielo, océano, portal y hangar. | Preservar todos los shaders existentes y añadir únicamente shaders/presets complementarios para piel/ojos/cabello o MToon. |
| **Addons Instalados** | `addons/constructor_isla`, `addons/limpiar_cache`, `addons/ziva_agent` | Herramientas internas de construcción y caché. | Sumar únicamente addons curados que aporten salto real (`Phantom Camera` y `godot-vrm` + MToon) sin romper los actuales. |

---

## 2. Reglas de Refactorización Incremental (Anti-Reescritura)

1. **Cero sistemas paralelos:** No se crean autoloads que dupliquen `Avatares` (`GestorAvatares.gd`) ni `OptimizadorAvatares`.
2. **Refactorización en sitio (*in-place*):**
   - `OnboardingDAO.gd` se modulariza en submódulos dentro de `lucia3D/IslaUnicaLucIA/ONBOARDING/` sin romper `OnboardingDAO.tscn`.
   - `AvatarJugador.gd` y `EditorAspecto.gd` se extienden en `avatares/` conservando `AVH1..4.tscn` y `AVMJ1..4.tscn`.
3. **Compatibilidad total con C# y `gestor_entorno.py`:**
   - `res://WoldVirtual3DP2P.tscn` (`uid://5bh8su08n101`) permanece fijada (`gestor_entorno.py escena-visor` → `[OK] FIJADA`).
   - Se respetan los flags de comunicación con el visor C# (`reset_flag.txt`, `abrir_recepcion.flag`, `user://registro.cfg`, `user://cuenta.json`).
4. **Código limpio GDScript 2.0 en cada archivo tocado:**
   - Tipado estático explícito en nuevas funciones/variables, señales tipadas y descomposición de archivos gigantes (> 400 líneas) en helpers cohesivos.

---

## 3. Addons y Nodos Nativos Godot 4.7 para Elevar el Aspecto del Avatar y la Cinemática

| Recurso | Integración sobre lo ya existente | Impacto visual / técnico |
| :--- | :--- | :--- |
| **`godot-vrm` + MToon Shader** (`AzPepoze/godot-vrm`) | Se integra como formato adicional en `CatalogoAvatares.gd` y `AvatarJugador.gd`, conviviendo con `AVH1..4.tscn` / `AVMJ1..4.tscn`. | Avatares `.vrm` estándar VRoid con *rim lighting*, *matcaps*, contornos y expresiones faciales. |
| **`SpringBoneSimulator3D`** (nativo Godot 4.4+) | Se adjunta al `Skeleton3D` dentro de `AvatarJugador.gd` (y se regula por distancia en `OptimizadorAvatares.gd`). | Física secundaria real de cabello, ropa y accesorios. |
| **`LookAtModifier3D`** (nativo Godot 4.3+) | Se conecta en `AvatarJugador.gd` y `OnboardingDAO.gd` (LucIA y avatar del jugador). | Mirada viva hacia la cámara en `EditorAspecto.gd` y hacia LucIA en la recepción. |
| **Materiales PBR Forward+ (SSS + Clearcoat + Anisotropy)** | Se aplica como mejora de materiales en `ApplyMaterial.gd` / `EditorAspecto.gd` sobre las mallas actuales. | Salto inmediato de realismo en piel, ojos y cabello sin rehacer los modelos 3D. |
| **`Phantom Camera`** (`ramokz/phantom-camera`) | Se integra dentro de `OnboardingDAO.gd`, `CarruselAvatares.gd` y `EditorAspecto.gd`. | Transiciones cinematográficas suaves de apertura, espejo y seguimiento en tercera persona. |
| **`SkeletonIK3D`** (nativo Godot 4) | Se añade como componente opcional en `AvatarJugador.gd` sobre el terreno de `TerrenoEditable.gd`. | Pisada realista en pendientes y terreno esculpido. |

### 3.1. Addons Específicos para Animaciones Faciales de LucIA y Movimiento de Avatares

| Categoría | Addon / Herramienta Godot 4 | Integración sobre lo ya existente | Impacto directo |
| :--- | :--- | :--- | :--- |
| **Faciales / Lip-Sync de LucIA** | **`Baked Lipsync`** (Rhubarb Lip Sync, `AudioStreamPlayerLipsync3D`) | Se conecta junto a `VozLucIA.gd` y `LuciaBoca.gd` en `ONBOARDING/`. | Convierte diálogos `.wav` de LucIA en pistas de visemas sincronizadas con los *blendshapes* faciales sin IA pesada en tiempo real. |
| **Faciales / Lip-Sync (Editor)** | **`Rhubarb Lip Sync TPI`** / **`Godot Character Creation Suite (GCCS)`** | Complemento de editor para mapear los 52 *blendshapes* ARKit/VRM en LucIA y avatares. | Expresiones faciales ricas (sonrisa, cejas, parpadeo, vocales) sin escribir curvas a mano. |
| **Movimiento / Locomotion** | **`AnimationTree` + `BlendSpace2D` + Root Motion** (nativo Godot 4.7) | Evolución directa de `AvatarJugador.gd` y `AnimacionesCompartidas.gd` (reemplazando cortes bruscos de `AnimationPlayer`). | Transiciones fluidas 360° entre *idle*, caminar, correr, *strafe* y giro sin deslizamiento de pies (*foot-sliding*). |
| **IK de Extremidades y Mirada** | **`EasyIK`** (Godot Asset Library) + **`SkeletonModifier3D`** nativo (FABRIK / TwoBoneIK / CCDIK) | Se adjunta al `Skeleton3D` de `AvatarJugador.gd` y de LucIA (`LuciaPose.gd`). | Brazos, manos y pies naturales con restricciones angulares sin *flip* en escaleras, rampas y gestos de LucIA. |
| **Librerías de Movimiento** | **Mixamo / RPG Animations GLB** + **Skeleton Retargeting nativo de Godot 4** | Importación directa hacia `AnimacionesCompartidas.gd` para compartir entre los 24 avatares y LucIA. | Repertorio amplio de gestos sociales (saludo, señalar, sentarse, baile, idle natural) sin animar desde cero. |

---

## 4. Hoja de Ruta Incremental (5 Fases sobre el Código Actual)

| Fase | Objetivo sobre código existente | Archivos que se mejoran | Criterio de verificación |
| :-: | :--- | :--- | :--- |
| **Fase 1** | **Arranque no bloqueante en `Boot.gd`** | `gdscrip/Boot.gd` | Reemplazar los 6 `preload()` síncronos por `ResourceLoader.load_threaded_request()` manteniendo el flujo exacto actual; `escena-visor` en `[OK]`. |
| **Fase 2** | **Modularización de `OnboardingDAO.gd` (62 KB) + Cinemática de Inicio** | `lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd` (+ submódulos locales de cámara/cinemática y UI) | Reducir `OnboardingDAO.gd` extrayendo la secuencia de cámara de apertura (con transición suave y *skip*) sin romper `OnboardingDAO.tscn` ni `VozLucIA.gd`. |
| **Fase 3** | **Salto Visual del Avatar sobre `avatares/`** | `avatares/AvatarJugador.gd`, `avatares/EditorAspecto.gd`, `gdscrip/ApplyMaterial.gd`, `gdscrip/OptimizadorAvatares.gd` | Añadir presets PBR (SSS/Clearcoat/Anisotropy), `SpringBoneSimulator3D` y `LookAtModifier3D` sobre los avatares existentes. |
| **Fase 4** | **Integración de Addons (`Phantom Camera` + `godot-vrm`/MToon)** | `addons/`, `project.godot`, `avatares/CatalogoAvatares.gd` | Habilitar soporte `.vrm` junto a `AVH1..4`/`AVMJ1..4` y cámaras virtuales cinematográficas en recepción/espejo. |
| **Fase 5** | **Higiene de `gdscrip/` y QA de rendimiento Forward+** | `gdscrip/` (tipado estricto y helpers limpios), `OptimizadorAvatares.gd` | ≥ 60 FPS con múltiples avatares, `validar-frontera` y `escena-visor` en `[OK]`, PCK listo para el visor C#. |
