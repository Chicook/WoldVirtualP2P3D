# INFO.md — `MTBGT`: el mundo 3D de WoldVirtualP2P3D

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** arquitectura completa y objetivo principal del proyecto Godot.
> **Método:** lectura del proyecto, recuento de archivos y comprobación de datos el 2026-12-13. Registro en §12.
> **Este documento no cambia el proyecto.** Describe lo que hay.

---

## Índice

1. [Resumen](#1-resumen)
2. [Objetivo principal](#2-objetivo-principal)
3. [Qué no es](#3-qué-no-es)
4. [Mapa del directorio](#4-mapa-del-directorio)
5. [Arquitectura](#5-arquitectura)
6. [Flujo completo de una sesión](#6-flujo-completo-de-una-sesión)
7. [Datos y persistencia](#7-datos-y-persistencia)
8. [Pruebas y herramientas](#8-pruebas-y-herramientas)
9. [Estado verificado](#9-estado-verificado)
10. [Riesgos observados](#10-riesgos-observados)
11. [Reglas de desarrollo](#11-reglas-de-desarrollo)
12. [Cómo ejecutar y verificar](#12-cómo-ejecutar-y-verificar)
13. [Registro de verificación](#13-registro-de-verificación)
14. [Decisiones abiertas](#14-decisiones-abiertas)

---

## 1. Resumen

`MTBGT` es la carpeta que aloja el **mundo 3D jugable** de WoldVirtualP2P3D. Contiene un único proyecto Godot 4.7.2 llamado `WoldVirtualP2P3D`, con su escena principal, sus scripts GDScript, sus escenas, sus avatares, sus shaders y el personaje LucIA 3D.

En una frase: **es el metaverso de demostración donde cada ciudadano entra por la recepción de LucIA, elige avatar, recibe una isla propia, construye en ella y se conecta con otros jugadores por WebSocket.**

El proyecto no se ejecuta solo. El visor C# / WPF lo empaqueta como `.pck` y lo embebe en su ventana. Godot aporta el mundo; el visor aporta la ventana, el actualizador OTA y los túneles públicos.

El nombre `MTBGT` no está explicado en la documentación del proyecto. Se usa como carpeta contenedora del proyecto Godot.

---

## 2. Objetivo principal

El objetivo es demostrar un **metaverso pequeño, local y descentralizado en el transporte**, con tres capacidades que funcionan juntas:

### 2.1 Un mundo habitable

- Una isla 3D con terreno, océano, cielo, iluminación y portal.
- Un avatar por jugador, con movimiento, cámara, animaciones compartidas y personalización.
- Construcción dentro de la isla propia: terreno esculpible y prims editables.
- Cada jugador recibe **su isla**. El anfitrión reparte índices y conserva el registro.

### 2.2 Una entrada con identidad

- Recepción en la oficina de LucIA.
- Alta de cuenta local: un bloque = un hash. No hay contraseña, semilla ni validación de túnel.
- Carrusel de avatares con 24 plazas en 3 turnos de 8.
- Editor de aspecto: proporciones, colores y expresiones.
- Portal de registro y llegada a la isla propia.
- Identidad estable por UUID, guardada en `user://registro.cfg`.

### 2.3 LucIA dentro del mundo

- LucIA es un personaje 3D con rig Mixamo de 65 huesos y morph de boca.
- Recibe al jugador, habla, gesticula, mira y sincroniza los labios.
- Su cerebro vive en Python, dentro del mismo proyecto Godot: un servidor TCP en `127.0.0.1:8765` conecta el mundo con Ollama y con el núcleo de 50 neuronas.
- El chat aparece en un holograma 3D, no en un panel grande.

### 2.4 Para qué se usa hoy

- Demostración local de conexión P2P entre dos personas.
- Base del producto que el visor C# publica como `.pck`.
- Escenario de pruebas visuales de LucIA, avatares, construcción y cámara.

---

## 3. Qué no es

- **No es un MMO.** No hay servidores dedicados ni mundo único global. Cada sesión tiene un anfitrión con autoridad.
- **No es una blockchain pública.** El alta local crea un hash y un registro; no hay consenso distribuido ni token en este proyecto.
- **No es persistente en la red.** Los túneles son efímeros. Las islas se reconstruyen al reconectar; lo que se guarda es local (`user://`).
- **No es un paquete autónomo.** El `.pck` lo carga el visor. El proyecto no incluye el motor ni el actualizador.
- **No es la única copia de la red neuronal.** `lucia3D` incluye su propia copia de familias neuronales (§10, R5).

---

## 4. Mapa del directorio

### 4.1 Árbol

```
MTBGT/
├── README_DESARROLLO.md          Guía de desarrollo del mundo 3D
└── WoldVirtualP2P3D/             Proyecto Godot (todo el contenido real)
    ├── project.godot             Configuración: escena, autoloads, plugins, física
    ├── export_presets.cfg        Exportación Windows Desktop
    ├── WoldVirtual3DP2P.tscn     Escena principal (uid://5bh8su08n101)
    ├── MNCNT.tscn                Escena mínima de entorno (sin script)
    ├── VistaPreviaRecepcion.tscn/.gd  Vista previa de la recepción
    ├── p2p_session.json          Estado de red de la última sesión (no versionado)
    ├── RUTAS_CORREGIDAS.md       Auditoría de referencias res://
    ├── gdscrip/                  34 scripts del mundo, la red y la construcción
    ├── avatares/                 8 avatares, catálogo, carrusel y editor
    ├── ESCENAS/sceneOPTM/        Registro, portal, isla y escenas heredadas
    ├── ISLA3D/                   Isla base
    ├── SLCAV/                    Carrusel antiguo (heredado)
    ├── avtrnCRS/                 Escenas de construcción (heredado)
    ├── gltfimport/               Terreno y modelos de avatar (246 MB)
    ├── gdshader/                 10 shaders propios
    ├── lucia3D/                  Personaje, isla, oficina y cerebro Python (154 MB)
    ├── addons/                   constructor_isla, limpiar_cache, phantom_camera, ziva_agent
    ├── tests/                    35 escenas y scripts de prueba
    ├── tools/                    13 herramientas de diagnóstico y E2E
    ├── .godot/                   Caché de importación (511 MB, no versionada)
    └── _herramientas/            Utilidades varias
```

### 4.2 Números reales

| Dato | Valor |
|---|---|
| Peso total | 1,6 GB |
| Caché `.godot` | 511 MB |
| `avatares/AVATARES` | 711 MB |
| `gltfimport` | 246 MB |
| `lucia3D` | 154 MB |
| Scripts GDScript | 170 archivos · 41.067 líneas |
| Scripts en `gdscrip/` | 34 archivos · 13.159 líneas |
| Escenas `.tscn` | 109 |
| Recursos `.tres` | 42 |
| Modelos `.gltf` / `.glb` | 17 / 4 |
| Texturas `.png` | 219 |
| Scripts Python en `lucia3D` | 101 |
| Archivos versionados en `MTBGT` | 884 |

El peso en disco no es igual al peso en git: `avatares/AVATARES` tiene 28 archivos versionados y el resto son fuentes e importaciones locales. Aun así, hay blobs grandes versionados, como un PNG de 26,7 MB y un normal map de 20,8 MB.

---

## 5. Arquitectura

### 5.1 Motor y configuración

`project.godot` define:

| Ajuste | Valor |
|---|---|
| Nombre | `WoldVirtualP2P3D` |
| Escena principal | `uid://5bh8su08n101` → `WoldVirtual3DP2P.tscn` |
| Versión de features | `4.7`, `Forward Plus` |
| Física 3D | Jolt Physics |
| Driver en Windows | `d3d12` |
| Estirado de ventana | `canvas_items` con aspecto `expand` |

La escena principal está fijada y se considera inmutable en la documentación.

### 5.2 Autoloads y plugins

| Autoload | Script | Papel |
|---|---|---|
| `Avatares` | `avatares/GestorAvatares.gd` | Guarda y recupera el avatar elegido |
| `OptimizadorAvatares` | `gdscrip/OptimizadorAvatares.gd` | Escala texturas, LOD y limita animaciones remotas |
| `PhantomCameraManager` | `addons/phantom_camera/...` | Cámaras cinematográficas |

Plugins del editor activos:

- `constructor_isla`: guarda la escena editada y la envía a la isla del visor.
- `phantom_camera`: cámara con amortiguación y planos.

Plugins presentes pero no activos:

- `limpiar_cache`: borra importaciones huérfanas al parar.
- `ziva_agent`: **desactivado** porque su extensión nativa hace crashear a Godot 4.7.2 (§10, R3).

### 5.3 Escena principal

`WoldVirtual3DP2P.tscn` es pequeña y delega todo en scripts:

```
WoldVirtual3DP2P (Node3D)  ← Boot.gd
├── WorldEnvironment       ← cielo de isla (Environment .tres)
├── DirectionalLight3D     ← sol con sombras
└── IslaUnicaLucIA         ← instancia de lucia3D/IslaUnicaLucIA/ESCENAS/IslaUnicaLucIA.tscn
```

El nodo raíz ejecuta `Boot.gd`. Ese script decide qué escena mostrar y en qué orden.

### 5.4 Arranque por fases

`gdscrip/Boot.gd` (839 líneas) es el orquestador de entrada. Fases:

1. **Recepción en la DAO.** LucIA recibe en su despacho. Se crea la cuenta (un bloque = un hash) o se saluda al usuario que ya existe en este PC.
2. **Alta en la DAO** (solo primera vez). El ciudadano recorre el despacho, la plaza de registro, el carrusel, el espejo del avatar y el portal.
3. **Carga del mundo.** Ventana de carga hasta que aparece la isla propia, ya registrada.
4. **Mundo jugable.** Se cierra la carga y queda la isla con el avatar.

Si ya existen `user://cuenta.json` y `user://registro.cfg`, el arranque salta la recepción y el alta y entra directo a la isla. `Boot.gd` también lee banderas del visor C# (`reset_flag.txt`, `abrir_recepcion.flag`) y admite una vista previa forzada de la recepción.

**Reparto de responsabilidades:** `Boot.gd` **no** decide el rol de red. Solo registra los argumentos. El rol lo resuelve `ChunkManager.gd`, que lee los mismos argumentos. Esta regla está escrita en el propio script.

### 5.5 Mundo, islas y autoridad

`gdscrip/ChunkManager.gd` (1.355 líneas) es el núcleo del mundo:

- Carga la plantilla `gltfimport/terrenoblok/ISLA3DCHUNK.gltf` y el océano.
- Reparte índices de isla. Cada jugador recibe una.
- Mantiene `island_nodes`, `island_owners`, `owner_names`, `active_islands` y el registro `user://islas_registro.cfg` (solo lo escribe el anfitrión).
- La **Isla Única de LucIA** está fija en el origen, fuera del reparto. Nunca se duplica ni se retira.
- El tamaño de chunk es 199,5 unidades. El radio de construcción es 95.
- El anfitrión tiene autoridad: valida propiedad y difunde cambios.
- La identidad del jugador es un UUID estable (`Identidad.gd`), no el id de peer, que cambia en cada conexión.

El terreno se genera por chunks. `ChunkManager` coloca el avatar local en la isla que le toca y emite `mi_isla_lista` para que `Boot` cierre la pantalla de carga.

### 5.6 Construcción

`gdscrip/Construccion.gd` (2.216 líneas) implementa el sistema de construcción:

- **Terreno editable:** esculpido con pincel, paso 0,05 y límite 0,1 por tick.
- **Prims:** cubo, esfera, cilindro, cono y toro, con geometría propia (`PrimGeometria.gd`).
- **Nueve herramientas:** selección, subir, bajar, suavizar, aplanar, mover, playa, rugosidad y revertir.
- **Historial** de deshacer y rehacer, inventario y contorno de isla.
- **Persistencia local:** `user://construccion` e `user://inventario`.
- **Sincronización:** todo viaja por el mismo WebSocket del mundo. No se abre ningún canal nuevo.

Solo el dueño puede editar su isla. El anfitrión comprueba la propiedad antes de difundir.

### 5.7 Red P2P

`gdscrip/Red.gd` (298 líneas) centraliza puertos y resolución del destino. `Sonda.gd` valida el transporte y descubre anfitriones en LAN. `PlayerSync.gd` replica avatares. `ValidacionRed.gd` comprueba el estado.

| Elemento | Valor |
|---|---|
| WebSocket del mundo | TCP 8911 |
| Beacon LAN | UDP 8912 |
| API P2P del visor | 7890 |
| Portal del visor | 3030–3040 |
| Transporte | `WebSocketMultiplayerPeer` (TCP) |

**Por qué WebSocket y no ENet:** los túneles efímeros del visor (cloudflared, serveo, localhost.run) transportan HTTP, no UDP. ENet (UDP 8910) quedaría fuera y ningún cliente remoto conectaría. La decisión está documentada en `ChunkManager.gd`.

**Invitación:** el proxy del anfitrión exige una credencial en el handshake (`?invitacion=`). Sin ella no se entra al mundo. La invitación vive en memoria del proceso y en `p2p_session.json` durante la sesión; no se publica.

**Multi-instancia:** la variable `WVP_INSTANCE_ID` desplaza el puerto +20 por instancia, para probar dos clientes en un mismo PC.

### 5.8 Avatares

El módulo `avatares/` sustituyó al carrusel antiguo de `SLCAV/` y a las escenas `AV*Ch3D.tscn`.

| Pieza | Papel |
|---|---|
| `CatalogoAvatares.gd` | Lista única de 8 modelos, ids, nombres, género y rutas |
| `AvatarJugador.gd` | Normaliza altura, crea cápsula y cámara, mueve y anima |
| `CarruselAvatares.tscn/.gd` | Selector 3D con ratón, rueda, flechas, clic y ENTER |
| `GestorAvatares.gd` | Autoload `Avatares`: guarda la elección |
| `EditorAspecto.gd` | Proporciones, colores y expresiones |
| `AVH1..4.tscn`, `AVMJ1..4.tscn` | Ocho escenas mínimas: script + glTF |
| `MejoraVisualAvatar.gd` | Piel con subsurface scattering, ojos con clearcoat, pelo anisotrópico, spring bones y mirada |

**Plazas:** 24, en 3 turnos de 8. Las plazas se reservan por género y se reciclan cuando el turno se llena. Un avatar es único dentro del metaverso. Con 24 ocupadas se reutilizan modelos en el turno 4.

**Personalización:** cinco partes del cuerpo (piel, pelo, camiseta, pantalón, zapatillas), siete proporciones (altura, ancho, cabeza, hombros, torso, brazos, piernas), cuatro rasgos de rostro (nariz, labios, orejas, ojos) y siete expresiones (sonrisa, enfado, tristeza, sorpresa, parpadeo y otras). Los avatares no traen morph targets: las expresiones se aplican deformando vértices en reposo (`ShapeKeys.gd`).

**Rendimiento:** `OptimizadorAvatares.gd` escala texturas, activa mipmaps, comprime en VRAM, ajusta LOD y limita la frecuencia de animaciones remotas.

### 5.9 LucIA 3D

`lucia3D/` es un subsistema completo dentro del proyecto Godot. Pesa 154 MB.

**Escenas y personaje:**

- `IslaUnicaLucIA/`: isla, oficina, interior, escenas y capturas.
- `ONBOARDING/`: `OnboardingDAO.gd`, `VozLucIA.gd`, `CamaraOnboarding.gd` y voces pregrabadas.
- `GLTF_lucIA/`: rig, animaciones, holograma y cerebro.
- Rig Mixamo de 65 huesos, skin con pesos y morph `BOCA`.
- Animación procedural: respiración, balanceo, gestos, parpadeo y lipsync en un solo script.
- Puesto de trabajo con silla y escritorio.

**Cerebro Python (101 archivos):**

```
lucia3D/GLTF_lucIA/celebro_3D/
├── puente_3D/servidor_lucia.py   Servidor TCP 127.0.0.1:8765, NDJSON
├── nucleo/orquestador_lucia.py   PSN de 50 neuronas, RPLC, memoria, rúbrica
├── red_neuronal3D/               Copia de las familias neuronales
├── sub_sistemas/                 Piezas auxiliares
├── STM_CH/PSNRL/                 Pesos persistentes (NPZ)
├── STM_BKCH/                     Piezas de registro
└── IA_local_de_referencia/       Conocimiento y modelos locales
```

**Flujo de un turno de LucIA:**

1. Godot envía `{"tipo":"consulta","texto":"..."}` por TCP.
2. El servidor responde `estado: pensando`.
3. El núcleo vectoriza la consulta, actualiza las 50 sinapsis y guarda el checkpoint.
4. El prompt a Ollama incluye el estado neuronal y la memoria de la sesión.
5. La respuesta se reformula con RPLC y se envía por tokens.
6. Se sintetiza la voz (gTTS es-ES + DSP 1.16×, respaldo OneCore).
7. La boca del personaje se anima mientras habla.

**Voz:** `VozLucIA.gd` reproduce WAV pregrabados y, si falta una frase, sintetiza en segundo plano con `voz_lucia.py` y la deja en caché (`user://voz_lucia`).

**Honestidad del diseño:** el texto lo genera Ollama (`qwen2.5`). La red neuronal condiciona el prompt, ajusta pesos y reformula; no genera tokens por sí sola. Está escrito así en `lucia3D/README.md`.

### 5.10 Escenas heredadas y recursos

- `ESCENAS/sceneOPTM/constructor/`: escenas de registro (`registro.tscn`), portal (`entornodeprueba.tscn`), isla (`ISLA3Dblock.tscn`), avatares de usuario y el constructor.
- `ISLA3D/isla.tscn`: isla base.
- `SLCAV/AVATARESCONANIMACION`: carrusel antiguo.
- `avtrnCRS/SCNCNSTR`: escenas de construcción antiguas.
- `gdshader/`: cielo con nubes, océano, portal, anillo, terreno editable, paneles, rejilla, fondo de registro.
- `gltfimport/`: terreno y modelos de avatar; 246 MB.

La jerarquía de `ESCENAS/sceneOPTM` es muy profunda (`constructor/UA/UserAnimados/Import_UserAnimados/ctr_tscn_userBS/scenesconstr/...`). Es una de las razones por las que el módulo nuevo de avatares se hizo aparte.

### 5.11 Relación con el visor C#

- `export_presets.cfg` define **solo** `WindowsDesktop`.
- `embed_pck = false`: el `.pck` se genera aparte.
- `encrypt_pck = false`: el paquete no va cifrado.
- `include_filter` incluye `*.gltf, *.glb, *.bin, *.json, *.cfg`.
- El visor C# extrae el PCK y lo ejecuta embebido. Le pasa argumentos de rol (servidor/cliente), IP, puerto e invitación.
- El visor también escribe `p2p_session.json` y las banderas de reinicio/recepción.

Godot no conoce el visor; solo lee argumentos y archivos.

---

## 6. Flujo completo de una sesión

1. El visor arranca Godot con el PCK y sus argumentos.
2. `Boot.gd` lee los argumentos, las banderas y `user://cuenta.json`.
3. Si no hay cuenta, muestra la recepción de LucIA (`OnboardingDAO`).
4. LucIA saluda, habla y crea la cuenta local (bloque = hash).
5. El ciudadano recorre el despacho, la plaza de registro y el portal.
6. `Boot` abre el carrusel (`CarruselAvatares`): 24 plazas, 8 modelos, 3 turnos.
7. Se elige avatar y nick. `Avatares.guardar()` escribe `user://avatar_jugador.cfg` y `registro.cfg`.
8. Se abre el editor de aspecto. Se guardan proporciones, colores y expresiones.
9. `Boot` muestra la carga y espera a `ChunkManager.mi_isla_lista`.
10. `ChunkManager` resuelve el rol de red, conecta el WebSocket y reparte la isla.
11. El avatar aparece en la isla propia. El jugador se mueve, construye y ve a los demás.
12. Al cerrar, el estado local queda en `user://` y la sesión de red termina.

---

## 7. Datos y persistencia

| Ruta | Qué guarda | Versionado |
|---|---|---|
| `user://cuenta.json` | Cuenta local (hash del bloque) | No |
| `user://registro.cfg` | UUID, nick, avatar, isla, posición | No |
| `user://avatar_jugador.cfg` | Avatar elegido | No |
| `user://islas_registro.cfg` | Registro de islas del anfitrión | No |
| `user://construccion/` | Terreno y prims por isla | No |
| `user://inventario/` | Inventario de construcción | No |
| `user://voz_lucia/` | Caché de voz sintetizada | No |
| `p2p_session.json` | Última sesión: URL del túnel, invitación, puertos | **No** (ignorado por git) |
| `.godot/` | Caché de importación (511 MB) | No (ignorado) |

`user://` en Windows apunta a `%APPDATA%\Godot\app_userdata\WoldVirtualP2P3D`.

**Aviso de seguridad:** `p2p_session.json` contiene una URL de túnel y una invitación reales de la última sesión. Está fuera de git, pero no debe copiarse a issues, capturas ni documentos.

---

## 8. Pruebas y herramientas

### 8.1 Pruebas

Hay **35 archivos `.gd` en `tests/`**. Son escenas y scripts headless, no una suite de pytest.

Cubren, entre otros:

- avatares (`test_avatares.gd`, `test_avatares_nuevo.gd`, `test_editor_aspecto.gd`);
- construcción y prims (`test_construccion_forma.gd`, `test_prim_geometria.gd`, `test_gizmo.gd`);
- LucIA (`test_lucia_chat.gd`, `test_lucia_labios.gd`, `test_lucia_audio.gd`, `test_lucia_dos.gd`);
- integración (`integracion_boot.gd`, `test_zip.gd`).

Además hay capturas automáticas: `captura_carrusel.gd`, `captura_mundo.gd`, `captura_recepcion.gd`, `captura_editor_aspecto.gd`.

**Ejecución típica:**

```bash
Godot_v4.7.2-stable_win64.exe --headless --path <proyecto> res://tests/test_avatares_nuevo.tscn
```

### 8.2 Herramientas

**13 archivos en `tools/`**, entre ellos:

- `e2e_demo.gd` (242 líneas): recorrido de extremo a extremo.
- `e2e_carrusel.gd`, `e2e_existente.gd`: flujos de entrada.
- `reconstruir_uid_cache.gd`: regenera la caché de UIDs.
- `capturar_recepcion.gd`, `probar_avatares_recuperados.gd`, `test_avatar_firma.gd`.

### 8.3 Estado de la automatización

No hay CI para estas pruebas. La validación es manual y visual. El README de desarrollo exige ejecutar el gestor de escena y `validar-frontera` antes de cada commit, pero no ejecuta los `.gd`.

---

## 9. Estado verificado

Comprobado el 2026-12-13:

| Elemento | Estado | Dato |
|---|---|---|
| Proyecto Godot | Presente | `project.godot` con escena principal y autoloads |
| Escena principal | Correcta | 4 nodos; `Boot.gd` en la raíz |
| GDScript | 170 archivos | 41.067 líneas |
| `gdscrip/` | 34 archivos | 13.159 líneas; el mayor es `Construccion.gd` (2.216) |
| Escenas | 109 `.tscn` | Incluye 19 en `tests/` y 30 en `addons/` |
| Avatares | 8 modelos | 28 archivos versionados en `avatares/AVATARES` |
| Shaders | 10 | Cielo, océano, portal, terreno, paneles, rejilla |
| LucIA 3D | Presente | Rig, onboarding, voz y cerebro Python |
| Python en `lucia3D` | 101 archivos | Puente TCP 8765 y núcleo de 50 neuronas |
| Red | WebSocket 8911 | Beacon 8912; API P2P 7890; portal 3030–3040 |
| Exportación | Solo Windows | `embed_pck=false`, `encrypt_pck=false` |
| Caché `.godot` | 511 MB | Ignorada por git |
| `p2p_session.json` | No versionado | Contiene túnel e invitación de la última sesión |
| Ziva | Desactivado | Extensión renombrada a `.disabled` |

No se ejecutó Godot en esta revisión. No se abrió el mundo ni se probó una sesión de red. Los datos anteriores provienen de archivos, recuentos y documentación del proyecto.

---

## 10. Riesgos observados

### R1 — Peso del proyecto y del repositorio

**Hecho.** 1,6 GB en disco; 511 MB son caché `.godot`. Hay blobs versionados de 26,7 MB (PNG de terreno), 20,8 MB (normal map) y 14,4 MB (difuso). `avatares/AVATARES` ocupa 711 MB y `gltfimport` 246 MB.

**Por qué importa.** Clonar el repositorio es lento. El PCK pesa más de 100 MB. Los archivos grandes no se pueden revisar en un diff.

**Acción.** Mantener las cachés fuera de git (ya se hace). Mover fuentes `.blend` y texturas 4K a una release o a un almacenamiento externo. Exportar el PCK con texturas 1K o 2K, como ya se hizo en la 2.7.2.

### R2 — `gdscrip/` es una carpeta plana con 34 scripts

**Hecho.** `Construccion.gd` 2.216 líneas, `ChunkManager.gd` 1.355, `LuciaRecepcion.gd` 1.076, `Personalizacion.gd` 1.054, `Boot.gd` 839.

**Por qué importa.** El propio plan M5 propone repartirlos en seis dominios (`core`, `avatares`, `lucia`, `mundo`, `construccion`, `red`). Hoy cuesta encontrar un script y hay dependencias cruzadas.

**Acción.** Ejecutar M5 preservando los `.gd.uid`. Empezar por los archivos de más de 1.000 líneas.

### R3 — `ziva_agent` está desactivado por un crash del motor

**Hecho.** `ziva_agent.gdextension` está renombrado a `.disabled`. La build oficial usa godot-cpp 4.2 y provoca `0xC0000005` al cargar en Godot 4.7.2. Se probaron 30 releases y todas son para 4.2. En un proyecto vacío sí carga.

**Por qué importa.** Falta una capacidad anunciada (agente externo) y el addon ocupa espacio. El proyecto abre bien sin él.

**Acción.** No reactivarlo hasta que exista una build para 4.7. Documentar el estado en el README y valorar retirar el addon del PCK.

### R4 — Escenas heredadas conviven con el módulo nuevo

**Hecho.** El módulo `avatares/` sustituye a `SLCAV/` y a `AV*Ch3D.tscn`, pero las carpetas antiguas siguen en disco. `ESCENAS/sceneOPTM` mantiene una jerarquía muy profunda para registro, portal e isla.

**Por qué importa.** Dos rutas para lo mismo confunden y duplican mantenimiento. El `Boot` todavía carga `ESCENAS/.../registro.tscn` y `entornodeprueba.tscn`.

**Acción.** Marcar lo heredado como obsoleto o moverlo a un archivo. Actualizar `Boot` a las escenas nuevas cuando existan.

### R5 — Dos cerebros Python y una copia de la red neuronal

**Hecho.** `lucia3D/GLTF_lucIA/celebro_3D/red_neuronal3D/red_neuronal/` es una copia de las familias de `TLLDCD/src/LC_STM`, y su `procesador_voz_neuronal.py` difiere. Dentro de `lucia3D` hay además 101 archivos `.py` con su propio puente, núcleo y pesos.

**Por qué importa.** Un cambio en la red de `LC_STM` no llega a LucIA 3D. Los pesos y el comportamiento pueden divergir.

**Acción.** Declarar una sola fuente para la red. Si `lucia3D` debe ser independiente, fijar la versión de la copia y documentarla.

### R6 — Las pruebas no están en CI

**Hecho.** 35 archivos de prueba en GDScript; no hay workflow que los ejecute. Muchas pruebas son capturas o escenarios manuales.

**Por qué importa.** Un cambio en una escena o en un script puede romper el arranque sin aviso. El PCK se publica con validación visual.

**Acción.** Añadir un job headless que ejecute al menos `integracion_boot.gd`, `test_avatares_nuevo.gd` y `test_flujo_editor.gd`.

### R7 — La sesión P2P deja credenciales en disco

**Hecho.** `p2p_session.json` contiene una URL de serveo, una invitación de 32 caracteres, puertos y rol. Está ignorado por git, pero existe en el árbol de trabajo.

**Por qué importa.** Una captura o un `zip` del proyecto puede filtrar la invitación. El túnel es efímero, pero la credencial sirve mientras dure.

**Acción.** Borrar el archivo al cerrar la sesión o al publicar. Añadirlo a la lista de archivos que no se comparten.

### R8 — Exportación solo para Windows y sin cifrar

**Hecho.** `export_presets.cfg` tiene un único preset Windows, `embed_pck=false`, `encrypt_pck=false`, y el filtro incluye todos los recursos. El plan DT3D-01 pide excluir `addons/phantom_camera/examples/`.

**Por qué importa.** El PCK incluye escenas de ejemplo del addon. El paquete no está cifrado y se puede extraer.

**Acción.** Aplicar el filtro de exclusión y decidir si el PCK debe ir cifrado. Mantener el visor como responsable de la firma.

### R9 — Documentación repartida y sin README raíz

**Hecho.** `MTBGT/README_DESARROLLO.md` explica el mundo. `lucia3D/README.md` explica el personaje. `RUTAS_CORREGIDAS.md` explica las rutas. No hay README en la raíz del proyecto Godot ni un índice único.

**Por qué importa.** Un colaborador nuevo no sabe por dónde empezar ni qué documento manda.

**Acción.** Usar este INFO.md como índice. Enlazarlo desde `README_DESARROLLO.md`.

### R10 — Restos de caché en carpetas del proyecto

**Hecho.** Hay `__pycache__` en `lucia3D/IslaUnicaLucIA/CelebroInternoLucia/` y en `sub_sistemas/`. Están ignorados por git, pero ocupan y confunden.

**Por qué importa.** El bytecode de Python no pertenece al proyecto Godot. Se regenera solo.

**Acción.** Borrarlos y delegar el bytecode en `.dev/pycache`, como hace el resto del proyecto.

---

## 11. Reglas de desarrollo

Tomadas del `README_DESARROLLO.md` y del código:

1. **Nunca empezar desde cero.** Toda mejora se construye sobre los módulos existentes.
2. **La escena principal es inmutable.** `res://WoldVirtual3DP2P.tscn` y su UID no cambian.
3. **GDScript 2.0 con tipado estático.** Los cambios nuevos llevan docstring `[ES]` / `[EN]`.
4. **Validar antes del commit:**

```powershell
VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\venv\Scripts\python.exe VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\gestor_entorno.py escena-visor
VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\venv\Scripts\python.exe VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\gestor_entorno.py validar-frontera
```

5. **No abrir canales de red nuevos.** Todo pasa por el WebSocket 8911.
6. **No romper la autoridad del anfitrión.** El cliente no escribe la isla de otro.
7. **No añadir dependencias nativas sin probar el import completo.** El caso de `ziva_agent` es la prueba.
8. **Respetar los `.gd.uid`.** Al mover un script, conservar su UID para no romper referencias.

---

## 12. Cómo ejecutar y verificar

### 12.1 Abrir el proyecto

Requisitos: Godot 4.7.2 (build mono en Windows) y D3D12.

```bash
Godot_v4.7.2-stable_win64.exe --path VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/WoldVirtualP2P3D
```

Si falta la caché, Godot reimporta los assets. La primera importación puede tardar varios minutos por los 1,6 GB.

### 12.2 Ejecutar LucIA 3D (cerebro)

```bash
cd lucia3D/GLTF_lucIA/celebro_3D/puente_3D
python servidor_lucia.py
```

Necesita Ollama en `127.0.0.1:11434` y un modelo de chat. Sin Ollama, el servidor no puede responder.

### 12.3 Comprobaciones de estructura

```bash
# Scripts y escenas
find gdscrip -name '*.gd' | wc -l
find . -name '*.tscn' -not -path './.godot/*' | wc -l

# Proyecto y escena principal
grep -n 'run/main_scene' project.godot
grep -n '^\[node' WoldVirtual3DP2P.tscn

# Estado de red de la última sesión (no compartir)
cat p2p_session.json
```

No hay un comando de validación GDScript equivalente a `pytest`. La verificación real es abrir el proyecto y ejecutar la escena.

---

## 13. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Configuración del proyecto | lectura de `project.godot` | Escena, 3 autoloads, 2 plugins, Jolt, D3D12 |
| Escena principal | `grep '^\[node'` | 4 nodos; `Boot.gd` en la raíz |
| Scripts GDScript | `find -name '*.gd'` | 170 archivos, 41.067 líneas |
| `gdscrip` | `wc -l gdscrip/*.gd` | 34 archivos, 13.159 líneas |
| Escenas | `find -name '*.tscn'` | 109 |
| Modelos y texturas | `find -name '*.gltf'` | 17 glTF, 4 GLB, 219 PNG |
| Peso | `du -sh` | 1,6 GB total; 511 MB `.godot` |
| Avatares | `find avatares/AVATARES` | 8 modelos, 711 MB |
| Python de LucIA | `find lucia3D -name '*.py'` | 101 archivos |
| Pruebas | `find tests -name '*.gd'` | 35 archivos |
| Herramientas | `find tools -name '*.gd'` | 13 archivos |
| Puerto del mundo | lectura de `Red.gd` | WebSocket 8911, beacon 8912 |
| Sesión P2P | lectura de `p2p_session.json` | URL de serveo e invitación presentes |
| Git | `git ls-files MTBGT` | 884 archivos versionados |
| Caché `.godot` | `git check-ignore` | Ignorada |
| `p2p_session.json` | `git check-ignore` | Ignorado |

No se ejecutó el motor Godot, no se abrió el mundo y no se probó una conexión de red. Los datos de arquitectura proceden de los archivos y de la documentación interna.

---

## 14. Decisiones abiertas

1. **¿Se ejecuta M5?** Repartir `gdscrip/` en seis dominios y actualizar `Boot`.
2. **¿Se retiran `SLCAV/`, `avtrnCRS/` e `ISLA3D/`?** Son restos del sistema anterior de avatares y escenas.
3. **¿Se mueven las fuentes 4K fuera del repositorio?** Hoy hay blobs de más de 20 MB.
4. **¿Se activa CI headless para las pruebas `.gd`?** Sin ella, la calidad depende de una máquina.
5. **¿Se cifra el PCK?** Hoy es extraíble con las herramientas de Godot.
6. **¿Se unifica la copia de la red neuronal de `lucia3D` con `LC_STM`?** Hoy son dos verdades.
7. **¿Qué pasa con `ziva_agent`?** Está desactivado y no hay build compatible.

---

*INFO.md v1.0 · 2026-12-13 · Basado en lectura del proyecto, recuentos y documentación interna. Los datos de §9 y §13 se reproducen con los comandos de §12.*
