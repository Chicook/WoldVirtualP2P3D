# INFO.md — `VersionDesesion`: mapa, estado real y deuda técnica del sistema

> **Ruta:** `E:\WoldVirtualP2P3D\VersionDesesion`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** todo el árbol `VersionDesesion`, sus directorios y subdirectorios.
> **Método:** inventario del sistema de archivos, estado de Git, lectura de código y documentos, y resultados de las revisiones por directorio.
> **Este documento no cambia el código.** Describe lo que hay.

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Objetivo principal](#2-objetivo-principal)
3. [Qué es y qué no es](#3-qué-es-y-qué-no-es)
4. [Mapa completo del árbol](#4-mapa-completo-del-árbol)
5. [Arquitectura del sistema](#5-arquitectura-del-sistema)
6. [Estado verificado](#6-estado-verificado)
7. [Versiones y contradicciones](#7-versiones-y-contradicciones)
8. [Pruebas y calidad](#8-pruebas-y-calidad)
9. [Deuda técnica general](#9-deuda-técnica-general)
10. [Seguridad y datos](#10-seguridad-y-datos)
11. [Lo que no se verificó](#11-lo-que-no-se-verificó)
12. [Reglas de operación](#12-reglas-de-operación)
13. [Cómo verificar](#13-cómo-verificar)
14. [Registro de verificación](#14-registro-de-verificación)
15. [Decisiones abiertas](#15-decisiones-abiertas)
16. [Conclusión honesta](#16-conclusión-honesta)

---

## 1. Resumen ejecutivo

`VersionDesesion` es el contenedor de versiones del proyecto **WoldVirtualP2P3D**. No es una aplicación que se ejecute desde su raíz. Dentro viven tres cosas distintas:

1. **El producto**: un visor C#/WPF que embebe un mundo Godot 4.7.2 y una red P2P por WebSocket.
2. **LucIA**: un subsistema cognitivo en Python con red neuronal, ledger local, voz, memoria y orquestador.
3. **El taller**: un entorno de construcción y refactorización con Python embebido, herramientas, pruebas, snapshots y artefactos.

La ruta viva del producto es:

```
VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
```

Las otras rutas grandes son archivo, respaldo o taller:

- `CONTRRF/RFC/CONTRUCCION/.dev`: entorno y artefactos de construcción.
- `CONTRRF/RFC/CONTRUCCION/Refactorizacion`: copia de trabajo para refactor.
- `CONTRRF/RFC/CONTRUCCION/STM_RFC/STM_RFPRMN`: herramienta de refactor.
- `SistemaPrincipal/PRY/Archivo`: snapshots, documentos y propuestas de comunidad.

**Cifras medidas:** 99.387 archivos, 118,11 GB en disco, 9.738 archivos versionados en todo el repositorio y 7,8 GB de historial Git. El árbol contiene 17.574 DLL, 12.489 PYC, 1.480 NPZ y 336 EXE. La mayor parte no es código fuente.

**Conclusión corta:** el sistema tiene mucho código y muchas capacidades implementadas, pero **no es reproducible desde un clon limpio**. El árbol mezcla fuente, compilados, respaldos, snapshots, datos de sesión y artefactos de construcción. La documentación raíz no coincide con el estado medido. La deuda principal no es de funciones: es de higiene, versión, empaquetado y verificación.

---

## 2. Objetivo principal

### 2.1 Objetivo del sistema

WoldVirtualP2P3D quiere ser un **metaverso 3D descentralizado**. El producto declarado tiene estas piezas:

- **Visor autónomo C#/WPF (.NET 8)** para Windows x64. Embebe Godot 4.7.2 y un paquete del mundo.
- **Mundo Godot** con avatares, isla, construcción, chat y red multiusuario.
- **Red P2P por WebSocket** con un anfitrión con autoridad.
- **Portal WebNodo** y túneles efímeros para invitar usuarios.
- **Identidad local** con huella de hardware, PBKDF2 y semilla BIP-39.
- **Actualizador OTA** con SHA-256.
- **LucIA**, un subsistema cognitivo en Python con red neuronal, ledger local, IPFS, voz y auto-diagnóstico.

### 2.2 Objetivo de `VersionDesesion`

`VersionDesesion` cumple tres funciones:

1. **Guardar la versión del producto** en una ruta estable.
2. **Construir y comparar versiones** con la herramienta RFPRMN y los snapshots.
3. **Archivar** entregas, documentos, respaldos y propuestas de la comunidad.

No hay un `README.md` en `VersionDesesion`. La descripción raíz está en `E:\WoldVirtualP2P3D\README.md`, fuera de esta carpeta.

### 2.3 Entradas principales

| Punto de entrada | Ruta | Papel |
|---|---|---|
| Visor WPF | `TLLDCD/src/VSC#/Visor3D.sln` | Solución principal C# |
| Visor de desarrollo | `TLLDCD/src/VSC#/Visor3Ddesarrollo/Visor3D.sln` | Solución WPF + Linux |
| Mundo Godot | `TLLDCD/src/MTBGT/WoldVirtualP2P3D/project.godot` | Proyecto Godot 4.7.2 |
| LucIA | `TLLDCD/src/STMGNRL/SistemaGeneral/mainLCSTM.py` | Orquestador Python |
| Rutas | `TLLDCD/src/Rutas.json` | Mapa de rutas del taller |
| Taller | `CONTRRF/RFC/CONTRUCCION/.dev/gestor_entorno.py` | Gestor de entorno |
| Refactor | `CONTRRF/RFC/CONTRUCCION/STM_RFC/STM_RFPRMN/RFPRMN.py` | Generador de snapshots |

---

## 3. Qué es y qué no es

### 3.1 Qué es

- Un **árbol de versiones** con el producto, el taller y el archivo.
- Un **monorepo de prototipo avanzado**: visor, mundo, IA, blockchain local, herramientas y pruebas en el mismo árbol.
- Un **laboratorio de construcción** con Python 3.15 embebido, pytest, Ruff, scripts y snapshots.
- Un **archivo histórico** de versiones y propuestas.

### 3.2 Qué no es

- **No es un producto instalable.** No hay un `setup.py` raíz ni un paquete único.
- **No es un clon limpio y reproducible.** Depende de rutas locales, binarios y datos que no están versionados.
- **No es una sola aplicación.** Son varios productos y herramientas con ciclos de vida distintos.
- **No es un repositorio ligero.** El historial pesa 7,8 GB y el árbol 118 GB.
- **No es un estado de release.** La versión declarada cambia según el archivo que se mire.

---

## 4. Mapa completo del árbol

### 4.1 Vista de nivel superior

```
VersionDesesion/                          99.387 archivos · 118,11 GB
├── CONTRRF/                              86.316 archivos · 114,60 GB
│   └── RFC/
│       └── CONTRUCCION/
│           ├── .dev/                     75.199 archivos · entorno y builds
│           ├── LCtrabajando/             0 archivos · vacío
│           ├── Refactorizacion/          457 archivos · 147 .py
│           ├── STM_RFC/                  106 archivos · 68 .py
│           └── TLLDCD/
│               ├── CopiaDeSeguridad/     1 archivo · src.zip de 17,63 GB
│               └── src/                  10.553 archivos · 25,50 GB
└── SistemaPrincipal/                     13.071 archivos · 3,51 GB
    └── PRY/
        └── Archivo/
            ├── Comunidad/                28 archivos
            ├── DocPrincipal/             20 archivos
            └── VersionesDeRefuerzo/      13.023 archivos · 4 snapshots
```

### 4.2 `CONTRRF/RFC/CONTRUCCION`

Es el taller real. Aquí se construye, se prueba y se refactoriza.

| Subdirectorio | Archivos | Tamaño | Papel |
|---|---:|---:|---|
| `.dev` | 75.199 | ~64 GB en sus carpetas mayores | Entorno, Python, builds, cachés, snapshots temporales |
| `LCtrabajando` | 0 | 0 | Destino de artefactos de refactor; hoy vacío |
| `Refactorizacion` | 457 | 0,01 GB | Copia de trabajo para refactor |
| `STM_RFC` | 106 | <0,01 GB | Herramienta RFPRMN y registro de envíos |
| `TLLDCD/src` | 10.553 | 25,50 GB | Árbol vivo del producto |
| `TLLDCD/CopiaDeSeguridad` | 1 | 17,63 GB | Respaldo local `src.zip` |

#### `.dev` en detalle

`.dev` es el directorio más grande en número de archivos y el más importante para reproducir el entorno.

| Subdirectorio | Archivos | Tamaño | Papel |
|---|---:|---:|---|
| `.dev/build` | 17.838 | 23,17 GB | Builds, runtimes portátiles y paquetes |
| `.dev/rebuild287` | 13.091 | 30,44 GB | Árbol de reconstrucción/entrega |
| `.dev/codex` | 2.508 | 6,16 GB | Material de trabajo de agentes |
| `.dev/.python` | — | 1,52 GB | Python 3.15.2 embebido |
| `.dev/CS` | 3.015 | 1,30 GB | Builds y perfiles del visor C# |
| `.dev/CopiaDeReferencia` | 907 | 1,18 GB | Copia de referencia |
| `.dev/pycache` | 2.645 | 0,06 GB | Bytecode centralizado |
| `.dev/venv` | 1.026 | 0,01 GB | Entorno de respaldo |
| `.dev/modulos` | 39 | — | Módulos del gestor |
| `.dev/tests` | 20 | — | Pruebas del taller |

**Dato clave:** `.dev` contiene 75.199 archivos, el 75,7 % de todo `VersionDesesion`. No es código del producto: es entorno, caché, builds y material temporal.

**Dato clave:** `rebuild287` está en `.gitignore` (línea 345), pero **5.429 archivos suyos están versionados**. Entre ellos hay 236 archivos `.cache` de Godot. Ignorar una carpeta no elimina lo que ya está en el índice de Git.

#### `TLLDCD/src`

Es el árbol que usan `Rutas.json`, las pruebas, SBSTM y el taller. Tiene 10.553 archivos y 25,50 GB. Solo 1.848 están versionados. El resto es, en su mayoría, salida de compilación y binarios.

| Subdirectorio | Archivos | Papel |
|---|---:|---|
| `VSC#` | 7.739 | Visor C#/WPF, visor Linux, WebNodo, OTA |
| `MTBGT` | 2.268 | Mundo Godot 4.7.2 |
| `STM_HRTS` | 183 | Herramientas, rutas, QA y CI anidado |
| `STM_DOC` | 116 | Documentación e imágenes |
| `LC_STM` | 71 | Red neuronal de LucIA |
| `STMIPFS` | 45 | Nodo y lanzador IPFS |
| `tests` | 42 | Pruebas Python y Godot |
| `SBSTM` | 36 | Sesión, voz, memoria y evolución de LucIA |
| `STM_IA` | 11 | Conocimiento y modelos locales |
| `STM_BKCH` | 9 | Ledger local y API |
| `STMGNRL` | 9 | Orquestador de LucIA |
| `STM_CH` | 7 | Rutas, runtime y ledger |
| `STM_JSON` | 4 | Registro JSON |
| `STM_SGR` | 3 | Vault de OpenRouter |
| Raíz | 6 | `README.md`, `Rutas.json`, `VERSION.json`, `global.json`, `.coveragerc`, `pytest.ini` |

**Composición de `VSC#`:** 7.739 archivos totales, pero solo 603 están fuera de `bin/` y `obj/`. Hay 6.339 archivos bajo `bin/` y 845 bajo `obj/`. Es decir, **el 92 % de `VSC#` es salida de compilación**.

**Composición de `MTBGT`:** 2.268 archivos, de los cuales 905 están bajo `.godot/`. El mundo tiene 214 scripts `.gd` en el árbol activo y 179 texturas `.ctex`.

**Peso:** `TLLDCD/src` ocupa 25,50 GB, aunque el código versionado es pequeño. La diferencia son DLL, EXE, PCK y cachés de Godot.

### 4.3 `SistemaPrincipal`

No es el sistema principal en ejecución. Es un **archivo**. Contiene 13.071 archivos y 3,51 GB, pero solo 34 están versionados.

| Subdirectorio | Archivos | Papel |
|---|---:|---|
| `PRY/Archivo/Comunidad` | 28 | Propuestas y borradores de la comunidad |
| `PRY/Archivo/DocPrincipal` | 20 | Documentos de debate y fusión |
| `PRY/Archivo/VersionesDeRefuerzo` | 13.023 | Cuatro snapshots completos del producto |

Snapshots:

| Snapshot | Archivos | Python | GDScript |
|---|---:|---:|---:|
| `actualizacion_4e0f1cf6` | 96 | 11 | 33 |
| `actualizacion_91883d55` | 17 | 0 | 0 |
| `actualizacion_bfef2dea` | 1.086 | 269 | 108 |
| `actualizacion_c5074e3b` | 11.824 | 3.407 | 123 |

`actualizacion_c5074e3b` es el mayor: contiene una copia completa del árbol, con 3.407 archivos Python y 27 DLL. Es un snapshot histórico, no la raíz de desarrollo.

**Problema:** el `README.md` raíz declara que el código activo vive en `SistemaPrincipal/.../actualizacion_bfef2dea/src`, pero el taller actual, `Rutas.json` y las pruebas apuntan a `CONTRRF/.../TLLDCD/src`. Hay dos "raíces" documentadas y una sola es la viva.

### 4.4 `Refactorizacion` y `STM_RFC`

- `Refactorizacion` tiene 457 archivos y 147 `.py`. Es una copia de trabajo para el plan de refactor, no la raíz de producción.
- `STM_RFC` tiene 106 archivos y 68 `.py`. Incluye `STM_RFPRMN`, la herramienta que genera snapshots, y su registro de envíos.
- `RFPRMN` tiene 25 archivos de prueba y 398 funciones de prueba declaradas. En la revisión de su directorio, 398 pasaron y 1 se omitió.
- `LCtrabajando` está vacío. Es el destino previsto para los artefactos de refactor.

---

## 5. Arquitectura del sistema

### 5.1 Vista general

```
                    ┌─────────────────────────────────────┐
                    │ Visor C#/WPF (.NET 8)               │
                    │ identidad · WebNodo · túneles · OTA │
                    └───────────────┬─────────────────────┘
                                    │ embebe PCK + Godot
                    ┌───────────────▼─────────────────────┐
                    │ Mundo Godot 4.7.2                   │
                    │ isla · avatares · construcción      │
                    │ WebSocket 8911 · beacon 8912        │
                    └───────────────┬─────────────────────┘
                                    │ sesión P2P
                    ┌───────────────▼─────────────────────┐
                    │ LucIA (Python)                      │
                    │ LC_STM · SBSTM · STMGNRL            │
                    │ ledger 8545 · socket neural 8766    │
                    └───────────────┬─────────────────────┘
                                    │
                    ┌───────────────▼─────────────────────┐
                    │ Taller y archivo                    │
                    │ .dev · RFPRMN · snapshots · docs    │
                    └─────────────────────────────────────┘
```

### 5.2 Producto: visor y mundo

- **Visor WPF**: solución `VSC#/Visor3D.sln`. Contiene identidad local, HUD, host de Godot, WebNodo, túneles, OTA y chat.
- **Visor Linux**: proyecto Avalonia dentro de `VSC#/Visor3Ddesarrollo/VisorLinux`.
- **Mundo Godot**: `MTBGT/WoldVirtualP2P3D`, motor 4.7.2. La red usa WebSocket en 8911 y beacon UDP en 8912. El portal usa el rango 3030–3040.
- **Paquete del mundo**: `VERSION.json` declara un PCK de 508.086.360 bytes y SHA-256 `5d1ddef9…e1417`.
- **Red**: no es P2P pura. Hay un anfitrión con autoridad y clientes que se conectan a él. El `README` raíz lo reconoce.

### 5.3 LucIA

LucIA es un sistema Python separado del visor, aunque el árbol actual ya tiene referencias cruzadas:

- `LC_STM`: red neuronal de cinco familias (ENRN, RF_EN, RF_SL, RNP, SLRN).
- `SBSTM`: sesión, RPLC, memoria, perfil, voz, watchdog, evolución y socket neural.
- `STMGNRL`: orquestador `mainLCSTM.py`.
- `STM_BKCH`: ledger local PoNL y API HTTP en 8545.
- `STMIPFS`: lanzador y respaldo IPFS.
- `STM_CH`: rutas canónicas, PSNRL y ledger.
- `STM_HRTS`: herramientas, rutas, QA y CI anidado.

**Integración real:** 37 archivos C# de `VSC#` mencionan LucIA o `lucia3D`; 11 mencionan SBSTM o LC_STM. La afirmación del `README` raíz de "cero referencias cruzadas" ya no es exacta. No se verificó si esa integración es funcional o solo declarativa.

### 5.4 Taller de construcción

- `.dev/gestor_entorno.py` es el punto de entrada del entorno.
- `.dev/.python/python.exe` es Python 3.15.2 embebido.
- `.dev/modulos/` contiene los módulos del gestor.
- `STM_HRTS/utils/add_utils/rutas.py` es el registro canónico de rutas.
- `Rutas.json` declara 98 rutas de código y runtime.
- `RFPRMN` genera snapshots `actualizacion_<id>/src/` para aislar envíos.
- `tests/` y `.dev/tests/` contienen las pruebas Python.

### 5.5 Flujo de trabajo previsto

1. Se trabaja en `TLLDCD/src`.
2. `Rutas.json` resuelve las rutas.
3. `.dev/gestor_entorno.py` prepara Python y dependencias.
4. Se ejecutan pruebas con `.dev/pytest.ini`.
5. `RFPRMN` genera un snapshot en `SistemaPrincipal` o en el registro.
6. Se compila el visor y se empaqueta el mundo.
7. Se publica una release con su PCK y su SHA-256.

**Estado real:** los pasos 1–4 tienen evidencia. Los pasos 5–7 no se ejecutaron en esta revisión. El `README` raíz declara releases publicadas, pero no se comprobó el estado remoto.

---

## 6. Estado verificado

### 6.1 Cifras del árbol

| Dato | Valor medido |
|---|---:|
| Archivos totales | 99.387 |
| Tamaño total | 118,11 GB |
| Tamaño de `.git` | 7,8 GB |
| Archivos versionados en el repo | 9.738 |
| Archivos versionados bajo `VersionDesesion` | 9.660 |
| Archivos Python | 28.445 |
| Archivos DLL | 17.574 |
| Archivos PYC | 12.489 |
| Archivos NPZ | 1.480 |
| Archivos EXE | 336 |
| Archivos PCK | 53 |
| Archivos ZIP | 41 |
| Modelos ONNX | 1 |
| Archivos WAV | 171 |
| Ramas locales/remotas | 20 referencias |
| Tags | hasta `v2.9.12.1` |

### 6.2 Distribución de lo versionado

| Zona | Archivos versionados | Comentario |
|---|---:|---|
| `.dev/rebuild287` | 5.429 | Build/caché dentro de `.gitignore` |
| `TLLDCD/src` | 1.848 | Código vivo; 1.458 eran PSNRL |
| `.dev/CS` | 708 | Builds y perfiles |
| `.dev/codex` | 586 | Material de agentes |
| `Refactorizacion/src` | 360 | Copia de refactor |
| `.dev/CopiaDeReferencia` | 282 | Copia de referencia |
| `.dev/tmp` | 185 | Temporales |
| `STM_RFC/STM_RFPRMN` | 78 | Herramienta |
| `SistemaPrincipal` | 34 | Documentos y comunidad |

**Lectura:** de 9.660 archivos versionados bajo `VersionDesesion`, solo 1.848 están en el árbol vivo. `.dev` aporta 7.338 (76 %) y `rebuild287` 5.429 (56 %). La mayor parte del repositorio versionado es taller, build o archivo.

### 6.3 Git

| Dato | Valor |
|---|---|
| Rama actual | `DevDAO` |
| Remoto | `https://github.com/Chicook/WoldVirtualP2P3D.git` |
| Estado | Limpio en `cfc68a63`; edición de INFO pendiente |
| Borrados | 1.458 en `PSNRL`; limpieza del usuario, registrada |
| Últimos commits | `cfc68a63 adev`, `6349409e addev` |
| `git describe` | `v2.9.11-22-gcfc68a63` (al medir) |
| Último tag por fecha | `v2.9.12.1` |

El commit `6349409e` registra la limpieza: 1.461 archivos cambiados, 1.843 inserciones y **43.580 borrados**. Añade los tres `INFO.md`. Después, `cfc68a63` ajusta este INFO. El árbol quedó limpio en ese commit; esta edición de `INFO.md` es el único cambio posterior. Los pesos ya no están en el working tree; siguen en el historial.

### 6.4 Versiones

| Fuente | Versión |
|---|---|
| `README.md` raíz | v2.9.6 |
| `TLLDCD/src/VERSION.json` | 2.9.11 |
| `git describe` | v2.9.11-22 (al medir) |
| Último tag | v2.9.12.1 |
| `pyproject.toml` | 2026.5.0 |
| `Rutas.json` | 2026.3.1 |
| SBSTM | 2026.3.1 |
| RPLC | 2026.4.0 |
| Motor de voz | 2026.4.3 |
| Godot | 4.7.2 |

No hay una versión única. Un informe puede citar cualquiera de estas cifras y todas ser "correctas" en su archivo.

### 6.5 Pruebas declaradas

| Zona | Archivos de prueba | Funciones `test_` |
|---|---:|---:|
| `TLLDCD/src/tests` | 31 | 288 |
| `STM_RFPRMN/tests` | 25 | 398 |
| `.dev/tests` | 9 | 66 |
| **Total Python** | **65** | **752** |
| C# | 35 archivos de prueba | — |
| Godot | 0 `.gd` bajo `tests/` | — |

**Resultados previos, no de esta revisión:**

- `STM_RFPRMN`: 399 pruebas, 398 pasan, 1 se omite.
- `STM_CH` y rutas: 27 pruebas, 25 pasan, 2 fallan. Un fallo es un residuo de `src/.pytest_cache`; el otro es un `XPASS` estricto de un test que ya funciona.

No se ejecutó la suite completa. Los 752 tests no equivalen a 752 tests en verde.

---

## 7. Versiones y contradicciones

El `README.md` raíz tiene 941 líneas y mucha información histórica. Estas son las contradicciones comprobadas:

| Afirmación del README | Medición |
|---|---|
| "480 archivos versionados, ≈12 MiB" | 9.738 archivos versionados; 118,11 GB de árbol |
| "Release vigente v2.9.6" | `VERSION.json` 2.9.11; tag `v2.9.12.1` |
| "Rama DevChatGPTIA" | Rama actual `DevDAO` |
| "LucIA no tiene referencias cruzadas con el visor" | 37 archivos C# mencionan LucIA; 11 mencionan SBSTM/LC_STM |
| "El código activo está en `SistemaPrincipal/.../actualizacion_bfef2dea`" | El taller y `Rutas.json` usan `TLLDCD/src` |
| "Repositorio ligero, sin binarios" | 17.574 DLL, 336 EXE, 53 PCK, 118 GB de árbol |

No todo el README es falso: describe bien la visión, la arquitectura y varias capacidades. El problema es que **se lee como estado actual** y mezcla épocas. La fuente de verdad debe ser el código y los archivos de versión, no el README.

---

## 8. Pruebas y calidad

### 8.1 Lo que existe

- 65 archivos de prueba Python y 752 funciones `test_`.
- 35 archivos de prueba C#.
- Un `pytest.ini` central en `.dev` y otro duplicado en `STM_HRTS/utils/add_utils`.
- Un validador de rutas: `tests/validar_rutas_json.py`.
- Un gate de QA: `STM_HRTS/STM_QA`.
- Workflows de CI dentro de `.dev/.github/workflows`: `ci.yml`, `stm_def.yml`, `stm_qa.yml`.

### 8.2 Lo que no existe

- **No hay `.github/workflows` en la raíz del repositorio.** GitHub Actions solo descubre workflows en `/.github/workflows`. El `MAPA_LINEA_BASE_DEVCHATGPTIA.md` lo dice de forma explícita: la automatización remota permanece inactiva.
- **No hay una suite única verificada.** Cada zona tiene su configuración.
- **No hay cobertura instalada.** `coverage` y `pytest-cov` no están en el entorno, según la revisión de `.dev`.
- **No hay pruebas propias de SBSTM.** Su carpeta `tests` solo guarda un WAV y un registro de voz.
- **No hay prueba de dos máquinas.** El propio README reconoce que el chat y la construcción no se probaron entre equipos distintos.
- **No hay prueba de restauración de datos.** El borrado destructivo no verifica un backup.

### 8.3 Fallos de prueba observados

- `test_pytest_cache_vive_en_stm_hrts` falla si existe `src/.pytest_cache`. Al moverla, pasa. La suite no es hermética.
- `test_h1_fixtures_sinteticos_sin_secretos_reales` tiene dos `xfail`, uno estricto. Ahora pasa y se reporta como `XPASS(strict)`, que cuenta como fallo.
- El comando del README de `STM_RFPRMN` falla con 24 errores `No module named 'VersionDesesion'`; la forma correcta usa `-c ../../.dev/pytest.ini`.

### 8.4 Lo que sí se verificó en los INFO por directorio

| Directorio | Verificación |
|---|---|
| `.dev` | 46 paquetes, 8 pins, `coverage` ausente |
| `STM_RFPRMN` | 398 pasan, 1 omite; versión 2.25.0 vs 2.24.0 |
| `LC_STM` | 70 `.py`, 23.343 líneas; imports OK |
| `MTBGT` | 170 `.gd`, 41.067 líneas, 109 escenas; no se ejecutó Godot |
| `SBSTM` | import 2026.3.1; 25 pruebas pasan |
| `STM_CH/STM_herramientas` | 98 rutas válidas; 25 pasan, 2 fallan |

Estos datos son la base de este documento. No sustituyen una suite completa.

---

## 9. Deuda técnica general

Esta sección es deliberadamente directa. La deuda no es teórica: se midió en disco, en Git y en las pruebas.

### 9.1 Prioridad P0 — bloquea reproducibilidad o integridad

| # | Deuda | Evidencia | Impacto | Acción |
|---|---|---|---|---|
| P0-1 | **Datos de sesión versionados y eliminados en bloque** | Commit `6349409e`: 1.458 archivos PSNRL, 43.580 líneas; 3 INFO añadidos | No hay checkpoint actual; el historial conserva datos de sesión | Decidir retención; backup probado; no volver a versionar PSNRL |
| P0-2 | **Repositorio y árbol gigantes** | 118,11 GB de árbol; `.git` 7,8 GB; 99.387 archivos | Clonar, copiar o respaldar es lento y frágil | Separar fuente, build y datos; limpiar historial con LFS o nuevo repo |
| P0-3 | **Build dentro de Git** | `rebuild287`: 5.429 archivos versionados y 236 `.cache`, pese a `.gitignore` línea 345 | El repo versiona basura de Godot | `git rm --cached` de la carpeta; añadir regla efectiva y verificar |
| P0-4 | **CI inactiva** | Workflows en `.dev/.github`, no en `/.github` | Ninguna prueba se ejecuta en GitHub | Mover o enlazar workflows a la raíz; activar el primer job |
| P0-5 | **Varias raíces de código** | `TLLDCD/src`, `Refactorizacion/src`, 4 snapshots, `src.zip` de 17,63 GB | Riesgo alto de editar la copia equivocada | Declarar una raíz; marcar el resto como archivo de solo lectura |
| P0-6 | **Datos de sesión y túneles en el árbol** | 5 `p2p_session.json`; 4 `tunel_lucia_url.json`, 2 versionados | Fuga de URLs, invitaciones o estado de red | Rotar los túneles; borrar del índice; añadir escaneo previo a commit |

### 9.2 Prioridad P1 — calidad, mantenimiento y coste

| # | Deuda | Evidencia | Impacto | Acción |
|---|---|---|---|---|
| P1-1 | **Documentación raíz desactualizada** | README 941 líneas; 480 archivos/12 MiB vs 9.738/118 GB | Decisiones basadas en datos falsos | Reescribir con cifras medidas y fecha; separar historia |
| P1-2 | **Versiones contradictorias** | v2.9.6, 2.9.11, v2.9.12.1, 2026.5.0, 2026.3.1 | No se sabe qué versión se prueba | Una fuente de versión; el resto la lee |
| P1-3 | **Duplicación masiva** | 4 snapshots con 13.023 archivos; copia de 457; `src.zip` 17,63 GB | Espacio, confusión y errores de parche | Archivar fuera del repo; conservar solo un snapshot por release |
| P1-4 | **Entorno no reproducible** | Python 3.15 embebido, 1,52 GB; `pyproject` solo declara numpy y cryptography | Un clon limpio no arranca igual | Lockfile, Python estándar o contenedor, dependencias completas |
| P1-5 | **Pruebas no herméticas** | Falla por `src/.pytest_cache`; `XPASS` estricto; comandos de README rotos | Resultados verdes o rojos según el disco | Aislar `tmp_path`; quitar `xfail` obsoleto; un solo `pytest.ini` |
| P1-6 | **Validador de rutas incompleto** | `validar(incluir_runtime=True)` no revisa runtime; 98 vs 98 | Un informe verde oculta runtime ausente | Incluir `runtime` y distinguir obligatorio de generado |
| P1-7 | **Borrado sin verificación de backup** | `borrar_datos_sesion_confirmado()` solo mira `confirmado=True` | Pérdida de datos si el llamador se equivoca | Exigir prueba de restauración, no un booleano |
| P1-8 | **Implementaciones duplicadas** | 3 motores de voz; copias de red; dos orquestadores | Arreglar una copia no arregla las otras | Elegir canónica y convertir el resto en adaptadores |
| P1-9 | **Higiene de Git** | Commits `adev`; 20 ramas; commit `6349409e` con 1.458 borrados | Historia difícil de auditar | Mensajes útiles; política de ramas; commits pequeños |
| P1-10 | **Respaldo opaco** | `src.zip` de 17,63 GB, ignorado y sin manifiesto | No se sabe qué contiene ni si restaura | Hash, manifiesto y prueba de restauración |
| P1-11 | **Build fuera de control** | `TLLDCD/src` 25,50 GB; `VSC#` 7.739 archivos, 92 % `bin/obj` | Consumo de disco y copias lentas | Build dir fuera de `src`; limpiar `bin/obj` |
| P1-12 | **Dependencia de rutas locales** | `Rutas.json`, `.dev`, `E:\` y `Path.parents[...]` | El árbol no se mueve sin editar código | Resolver todo desde `Rutas.json`; probar en otra ruta |

### 9.3 Prioridad P2 — mejora y limpieza

| # | Deuda | Evidencia | Acción |
|---|---|---|---|
| P2-1 | **Godot pesado** | 905 archivos `.godot`; 511 MB de caché; `ziva_agent` desactivado | Reimportar limpio; decidir el addon |
| P2-2 | **PCK y binarios viejos** | 53 PCK, 336 EXE, 41 ZIP | Inventariar; borrar lo que no sea release |
| P2-3 | **Comunidad desordenada** | Nombres como `Csharp C#`, `PrecenceArea.cs`, `.gd` y `.py` sueltos | Aplicar la convención del propio README |
| P2-4 | **Documentación duplicada** | 52 README/LEEME/INFO; docs históricos | Marcar vigente/archivado; un índice |
| P2-5 | **Seguridad de binarios** | EXE sin firmar; IPFS shim con CID falso y `ok=False` | Firmar o declarar; no presentar el shim como IPFS real |
| P2-6 | **Dependencia de terceros** | OpenRouter, Ollama, Hugging Face, túneles | Modo offline explícito; límites y respaldo local |
| P2-7 | **Datos runtime acumulados** | 1.480 NPZ, 171 WAV | Política de retención y limpieza verificada |

### 9.4 La deuda en una frase

El proyecto tiene **más infraestructura acumulada que producto verificable**. La lógica y las capacidades existen, pero el entorno, los binarios y las copias pesan más que el código y no hay una puerta automática que demuestre que algo funciona.

---

## 10. Seguridad y datos

### 10.1 Lo que se encontró

- **5 archivos `p2p_session.json`**: uno en el árbol vivo y cuatro en builds/perfiles. Están ignorados por Git, pero existen en disco.
- **4 archivos `tunel_lucia_url.json`**: dos están versionados dentro de `.dev/CS`. Pueden contener URLs de túneles reales.
- **72 archivos con nombres sensibles**: la mayoría son certificados `.pem` de la librería estándar de Python. No son secretos del proyecto.
- **Ningún `.env` real**: sólo hay `.env.example`. La clave `OPENROUTER_API_KEY` se lee del entorno o de `.env`, pero no se encontró un `.env` con valor.
- **Binarios sin firmar**: el README lo declara para las releases. No se verificó la firma de los EXE locales.
- **IPFS simulado**: `compat_local.py` devuelve CID `QmLocal…` y `ok=False`. No hay daemon real. No se debe presentar como respaldo IPFS efectivo.

### 10.2 Riesgos

1. **Fuga por copia**: los builds y respaldos contienen perfiles, invitaciones y URLs. Copiar `VersionDesesion` a otro equipo copia esos datos.
2. **Rutas reales en Git**: los dos `tunel_lucia_url.json` versionados deben revisarse y, si tienen URL activa, rotarse.
3. **Borrado destructivo**: la función existe y no verifica backup. Un `True` accidental borra ledger y PSNRL.
4. **Dependencia de red**: sin Ollama/OpenRouter, la sesión cae al modo reflejo. No se probó ese modo.
5. **Sin CI**: un secreto puede entrar en un commit sin que ningún job lo detecte.

---

## 11. Lo que no se verificó

No ejecuté ni comprobé:

- El visor WPF ni el visor Linux.
- Godot, el PCK ni el mundo 3D.
- La red WebSocket, el beacon, los túneles ni el portal.
- La voz, el micrófono o la webcam.
- La blockchain, el ledger o IPFS real.
- La suite completa de pruebas.
- La compilación C# ni el empaquetado de release.
- La restauración desde `src.zip` o desde los snapshots.
- El estado remoto de GitHub, las releases o los assets.

Por tanto, **no puedo afirmar que el sistema funcione de extremo a extremo**. Solo puedo afirmar lo que medí: estructura, tamaños, Git, versiones, imports y resultados parciales de pruebas.

---

## 12. Reglas de operación

1. **Trabaja en `TLLDCD/src`.** Es la raíz que usan `Rutas.json` y las pruebas.
2. **No edites snapshots ni `SistemaPrincipal`.** Son archivo.
3. **No versiones PSNRL, ledger, PCK, modelos, WAV ni perfiles.** Son datos de ejecución.
4. **No uses `src.zip` como fuente.** Es un respaldo opaco.
5. **Ejecuta pruebas con `-c .dev/pytest.ini` y `-p no:cacheprovider`.**
6. **No llames a `borrar_datos_sesion_confirmado()` sin backup probado.**
7. **No muevas el árbol sin probar `tests/validar_rutas_json.py`.**
8. **No confíes en el README raíz para el estado.** Lee `VERSION.json`, `Rutas.json` y el código.
9. **Antes de un commit, revisa `git status` y `git diff --stat`.**
10. **Mantén los binarios y builds fuera de Git.** Si ya están dentro, sácalos del índice.

---

## 13. Cómo verificar

Desde `VersionDesesion`:

```bash
# 1. Tamaño y archivos
powershell.exe -NoProfile -Command '$b="E:\WoldVirtualP2P3D\VersionDesesion"; (Get-ChildItem -LiteralPath $b -Recurse -File -Force | Measure-Object Length -Sum).Sum/1GB'

# 2. Git
cd /e/WoldVirtualP2P3D
git status --short
git count-objects -vH
git ls-files | wc -l
git describe --tags --always

# 3. Versión del producto
cat VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VERSION.json

# 4. Rutas
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
../../.dev/.python/python.exe tests/validar_rutas_json.py

# 5. Pruebas parciales
../../.dev/.python/python.exe -m pytest tests/STM_test1/test_h1_contencion.py tests/STM_test2/test_hrts_rutas.py -q -c ../../.dev/pytest.ini -p no:cacheprovider
```

Advertencia: las pruebas pueden escribir en `src/` o en `PSNRL`. Ejecútalas en una copia o con las rutas aisladas.

---

## 14. Registro de verificación

Comandos y datos medidos el 2026-12-13/14.

| Comprobación | Resultado |
|---|---|
| `find VersionDesesion -type f` | 99.387 archivos |
| Tamaño total (PowerShell) | 118,11 GB |
| `CONTRRF` | 114,60 GB |
| `SistemaPrincipal` | 3,51 GB |
| `.dev` | 75.199 archivos; seis carpetas mayores suman 63,8 GB |
| `TLLDCD/src` | 10.553 archivos; 25,50 GB |
| `CopiaDeSeguridad/src.zip` | 17,63 GB |
| `.git` | 7,8 GB; 29.774 objetos; pack de 7,56 GiB |
| Archivos versionados | 9.738 total; 9.660 bajo `VersionDesesion` |
| `.dev/rebuild287` versionado | 5.429 archivos; 236 `.cache` |
| Git status | Limpio en el commit; INFO.md pendiente |
| Ramas | 20 referencias; rama actual `DevDAO` |
| Tags | hasta `v2.9.12.1`; HEAD `v2.9.11-22-gcfc68a63` (al medir) |
| `VERSION.json` | 2.9.11; PCK 508.086.360 B |
| Pruebas Python declaradas | 752 funciones en 65 archivos |
| Pruebas C# | 35 archivos |
| `p2p_session.json` | 5 archivos |
| `tunel_lucia_url.json` | 4 archivos; 2 versionados |
| `.env` reales | 0 |

No se ejecutó el producto ni la suite completa.

---

## 15. Decisiones abiertas

1. **¿Cuál es la raíz única?** Hoy compiten `TLLDCD/src` y `SistemaPrincipal/.../actualizacion_bfef2dea/src`.
2. **¿Se recupera algún checkpoint de PSNRL o se cierra la limpieza?** El commit `6349409e` ya está hecho.
3. **¿Se reescribe el historial Git?** 7,8 GB para 9.738 archivos es desproporcionado.
4. **¿Se adopta Git LFS?** Los binarios históricos son la causa del peso.
5. **¿Se mueve `.dev/rebuild287` fuera del índice?** Está en `.gitignore`, pero sigue versionado.
6. **¿Se activa CI en la raíz?** Sin eso, ninguna prueba es obligatoria.
7. **¿Se firma el visor?** Hoy se distribuye sin firma.
8. **¿Se separa el producto del taller?** Un repo de producto y otro de herramientas reduciría el ruido.
9. **¿Se publica un `VERSION` único?** Hoy hay seis cifras distintas.
10. **¿Se conserva `src.zip`?** 17,63 GB sin manifiesto no es un respaldo confiable.

---

## 16. Conclusión honesta

`VersionDesesion` no es un desastre vacío. Tiene mucho trabajo real: un visor C#, un mundo Godot, una red, un sistema cognitivo, pruebas y herramientas. También tiene una ambición clara y documentación abundante.

Pero el estado actual no es el de un producto reproducible:

- El 75 % de los archivos vive en `.dev`, no en el producto.
- El árbol pesa 118 GB y el historial 7,8 GB.
- El 92 % de `VSC#` es salida de compilación.
- Hay cinco copias o snapshots del código.
- La CI existe, pero está en una ruta que GitHub no lee.
- El README raíz describe otra versión y otro tamaño.
- Las pruebas existen, pero no hay una suite completa en verde.
- Los datos de sesión y los builds están mezclados con la fuente.

La deuda más urgente no es añadir funciones. Es **congelar una versión, limpiar el árbol, sacar los binarios del índice, activar CI y declarar una sola raíz**. Sin eso, cada mejora nueva aumenta la confusión.

La segunda deuda es **medir antes de creer**. El README, los tags y los informes se contradicen. La regla debe ser: si no está en el código y no lo demuestra una prueba, no se afirma.

---

*INFO.md v1.0 · 2026-12-13 · Basado en inventario del sistema de archivos, estado de Git, lectura de código y resultados de los INFO por directorio. Los datos de §6 y §14 se reproducen con los comandos de §13.*
