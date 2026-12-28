# INFO.md — `.dev`: directorio de dependencias y herramientas

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** qué es este directorio, qué contiene hoy, para qué sirve, qué lo debilita y cómo reforzarlo.
> **Método:** los datos de este documento se comprobaron con comandos el 2026-12-13. El registro está en §12.
> **Este documento no cambia nada.** Describe el estado y propone trabajo.

---

## Índice

1. [Propósito del directorio](#1-propósito-del-directorio)
2. [Por qué es importante](#2-por-qué-es-importante)
3. [Principios de diseño](#3-principios-de-diseño)
4. [Mapa real del directorio](#4-mapa-real-del-directorio)
5. [Contrato del directorio](#5-contrato-del-directorio)
6. [Estado verificado](#6-estado-verificado)
7. [Riesgos y puntos débiles](#7-riesgos-y-puntos-débiles)
8. [Plan de robustez](#8-plan-de-robustez)
9. [Estructura objetivo](#9-estructura-objetivo)
10. [Reglas de mantenimiento](#10-reglas-de-mantenimiento)
11. [Verificación rápida](#11-verificación-rápida)
12. [Registro de verificación](#12-registro-de-verificación)
13. [Relación con otra documentación](#13-relación-con-otra-documentación)
14. [Decisiones abiertas](#14-decisiones-abiertas)

---

## 1. Propósito del directorio

`.dev` es el **taller de desarrollo aislado** de WoldVirtualP2P3D. No es parte del producto que recibe el usuario final. Existe para que todo el equipo use el mismo intérprete, las mismas librerías y las mismas herramientas.

El directorio cumple dos objetivos:

1. **Dependencias:** guardar y fijar el runtime y las librerías del taller.
2. **Herramientas:** guardar los scripts que arrancan, comprueban y compilan el proyecto.

Todo lo demás que hay dentro hoy es historia, copia o residuo. Ese es el problema principal de este documento y el eje del plan de §8.

### 1.1 Qué contiene, en una frase

Un Python 3.15.2 privado y portátil, un venv del mismo runtime, un gestor de rutas y servicios (`gestor_entorno.py`), la configuración de pytest, VS Code y GitHub Actions, y una mezcla de artefactos de construcción y copias antiguas.

### 1.2 Por qué no se usa el Python del sistema

El registro PEP 514 de Windows está roto en la máquina de desarrollo: `py`, `python` y `python3` no resuelven el intérprete correcto. El intérprete privado `.dev/.python/python.exe` es la única vía fiable. Por eso el aislamiento no es una preferencia de estilo: es un requisito de funcionamiento.

---

## 2. Por qué es importante

`.dev` es importante porque hoy concentra cinco funciones que nadie más cubre:

| Función | Dónde vive | Consecuencia si falla |
|---|---|---|
| Runtime canónico | `.dev/.python` | Ningún script del proyecto arranca |
| Lista de dependencias | `requirements.txt`, `dependencias.json` | El entorno deja de ser reproducible |
| Fuente de rutas | `modulos/rutas.py` | Se rompen servicios, tests y compilación |
| Frontera de seguridad | `modulos/seguridad_entorno.py` | Procesos y rutas pueden salir del repositorio |
| Puerta de calidad | `pytest.ini`, `verificar.ps1`, `tests/` | Los fallos llegan a la rama sin aviso |

También es el punto donde se declara la cadena de herramientas externa: .NET 8, Godot 4.7.2, Ollama, Blender e IPFS. Si esa declaración se separa de la realidad, el equipo pierde tiempo en cada incorporación.

### 2.1 Cómo ganar importancia

Un directorio de dependencias y herramientas gana valor cuando cumple cinco condiciones. Son también los objetivos del plan de §8.

1. **Es el único punto de entrada.** Una persona nueva ejecuta un comando y entiende el estado del taller.
2. **Es verificable.** Un comando responde «sí» o «no» con código de salida. No hace falta leer documentación para saber si el entorno está sano.
3. **Es reproducible.** La misma lista produce el mismo entorno en otra máquina. Las versiones están fijadas y comprobadas.
4. **Es pequeño y ordenado.** Contiene herramientas y dependencias. No contiene copias de seguridad, builds ni instaladores.
5. **Es portable.** No depende de la letra `E:` ni de una ruta absoluta concreta.

Hoy cumple la primera condición a medias y la segunda de forma parcial. Las demás están pendientes.

---

## 3. Principios de diseño

Estos principios deben guiar cualquier cambio en el directorio.

1. **Un solo intérprete.** Todo el código Python se ejecuta con `.dev/.python/python.exe`. Nunca con `python`, `py` o `python3` del PATH.
2. **Una sola lista de dependencias.** Un paquete se declara una vez, con versión y, cuando sea posible, con hash.
3. **Una sola entrada.** `gestor.bat` y `gestor_entorno.py` son la puerta. Los demás scripts son atajos que llaman a la puerta.
4. **Nada sale del repositorio.** Toda ruta se resuelve y se valida dentro de `E:\WoldVirtualP2P3D` o de la raíz real del checkout. La raíz se deriva de la ubicación del archivo, no de una constante.
5. **Dependencias separadas de artefactos.** `requirements.txt` describe el entorno. Un build, una copia o un `.zip` no son dependencias.
6. **Todo lo temporal caduca.** Las carpetas `_tmp_*` se crean con el gestor y se borran con el gestor.
7. **La documentación se comprueba.** Una ruta o una versión que aparece en un documento debe poder verificarse con un comando.

---

## 4. Mapa real del directorio

### 4.1 Árbol resumido

```
.dev/
├── .python/                 Intérprete Python 3.15.2 privado (no versionado)
├── venv/                    Entorno virtual del mismo 3.15.2 (no versionado)
├── modulos/                 Código del gestor (10 módulos .py)
├── tests/                   Pruebas del propio taller (9 archivos test_*.py)
├── docs/                    Documentación interna (5 documentos + imágenes)
├── .vscode/                 Configuración de VS Code (generada por el gestor)
├── .github/workflows/       3 workflows (ci, stm_def, stm_qa)
├── gestor_entorno.py        Gestor de rutas, servicios y compilación
├── gestor.bat               Lanzador del gestor en Windows
├── requirements.txt         8 paquetes fijados con `==`
├── dependencias.json        Declaración de .NET, Python, DLL nativas y Godot
├── DEPENDENCIAS.md          Informe de estado de dependencias
├── README.md                Guía principal (v2.0, 2026-11-16)
├── README_COLABORADORES.md  Guía corta de incorporación
├── pytest.ini               Configuración central de pruebas
├── verificar.ps1            Puerta de calidad: ruff + pytest + build WPF
├── run_pytest.bat/.ps1      Atajos de pruebas
├── reconstruir_visor.bat    Compila el visor WPF
├── resolver_conflictos_qoder.ps1
├── sincronizar_red_neuronal.py
├── pycache/                 Bytecode centralizado
├── .pytest_cache/ .ruff_cache/
├── _tmp_*/                  8 espacios temporales de trabajo
├── tmp/  build/  codex/     Artefactos de construcción y salidas
├── CS/                      Proyectos y scripts C# auxiliares (781 archivos versionados)
├── CopiaDeReferencia/       Copias de referencia (282 archivos versionados)
├── SubSistemaRTS/  rebuild287/
├── _backup_renombrado/      Copia comprimida de una reorganización anterior
└── logs y JSON de deuda     deuda_reporte_cs.json, discusión e issues de 2026-11-30
```

### 4.2 Componentes por función

| Componente | Función | Se versiona | Quién lo escribe |
|---|---|---|---|
| `.python/python.exe` | Intérprete canónico 3.15.2 | No | Instalación vendida |
| `venv/` | Respaldo del mismo runtime para `pip` | No | `gestor_entorno.py` o `python -m venv` |
| `modulos/rutas.py` | Fuente única de rutas (`GestorRutas`, `RUTAS`) | Sí | Equipo |
| `modulos/seguridad_entorno.py` | Frontera, venv seguro, auditoría | Sí | Equipo |
| `modulos/dependencias.py` | Comprueba .NET, DLL nativas, Python y Godot | Sí | Equipo |
| `modulos/temporales.py` | Crea y limpia `_tmp_*` | Sí | Equipo |
| `gestor_entorno.py` | Interfaz de todos los comandos | Sí | Equipo |
| `pytest.ini` | Rutas, patrones y `PYTHONPATH` de pruebas | Sí | Equipo |
| `requirements.txt` | Lista de paquetes pip | Sí | Equipo |
| `dependencias.json` | Declaración de la cadena de herramientas | Sí | Equipo |
| `tests/` | Pruebas del propio taller | Sí | Equipo |
| `.vscode/`, `.github/` | Configuración de IDE y CI | Sí | Gestor |
| `_tmp_*`, `pycache`, `build`, `tmp` | Trabajo temporal y salidas | No | Scripts |
| `CS/`, `CopiaDeReferencia/`, `rebuild287/` | Proyectos y copias auxiliares | Sí (1063 archivos) | Historia |

---

## 5. Contrato del directorio

### 5.1 Lo que debe estar

- El intérprete privado y su venv de respaldo.
- El código del gestor y sus pruebas.
- Las listas de dependencias y su justificación.
- La configuración de IDE, pruebas y CI.
- Las herramientas propias del taller, con nombre estable.

### 5.2 Lo que no debe estar

- Instaladores (`CursorUserSetup-x64-3.32.24.exe` sigue en la raíz).
- Copias de seguridad comprimidas (`_backup_renombrado/*.tar.gz`).
- Copias de otros repositorios o snapshots (`CopiaDeReferencia/`).
- Builds y salidas (`build/`, `tmp/`, `codex/`, `rebuild287/`).
- Credenciales, semillas o tokens.
- Documentos de campaña mezclados con la herramienta (`issue_*.md`, `discusion_*.md`).

### 5.3 Regla de tamaño

Propuesta de política, pendiente de aprobación:

- Ningún archivo versionado dentro de `.dev` supera 1 MB.
- Ningún binario versionado. Los binarios van a *releases* o a una ruta ignorada.
- El número de archivos versionados bajo `.dev` no crece sin una nota en `docs/`.

Hoy `.dev` tiene **7442 archivos versionados**, de los cuales 781 están en `CS/` y 282 en `CopiaDeReferencia/`. Ese volumen no corresponde a un directorio de dependencias y herramientas.

---

## 6. Estado verificado

Comprobado el 2026-12-13 en la máquina de desarrollo.

| Elemento | Estado | Dato observado |
|---|---|---|
| Intérprete canónico | OK | `Python 3.15.2` en `.dev/.python/python.exe` |
| venv de respaldo | OK | `Python 3.15.2` en `.dev/venv/Scripts/python.exe` |
| Paquetes instalados | 46 | Incluye `numpy 2.5.4`, `scipy 1.18.1`, `pedalboard 0.9.26`, `gTTS 2.5.4` |
| Paquetes pesados | No declarados | `torch 2.15.0`, `vosk 0.3.45`, `SpeechRecognition 3.17.0`, `sounddevice 0.5.6` |
| `requirements.txt` | 8 pins | 6 del proyecto + `coverage 7.18.0` + `pytest-cov 7.1.0` |
| Cobertura instalada | **No** | `pip show coverage pytest-cov` responde «not found» |
| `pytest` | OK | `9.2.0` |
| `ruff` | OK | `0.17.5` |
| Pruebas del taller | 9 archivos | `tests/test_*.py` |
| Workflows | 3 | `ci.yml`, `stm_def.yml`, `stm_qa.yml` dentro de `.dev` |
| CI remota | **Inactiva** | No existe `.github/workflows` en la raíz del repositorio |
| `global.json` | Fuera de `.dev` | Vive en `TLLDCD/src/global.json`, no en `.dev` |
| Estado de git | Limpio | `git status` de `.dev` sin cambios pendientes |

---

## 7. Riesgos y puntos débiles

Cada riesgo indica el hecho observado, por qué importa y qué acción lo corrige. La prioridad está en §8.

### R1 — Tres fuentes de verdad para las dependencias

**Hecho.** `requirements.txt` fija 8 paquetes. `dependencias.json` declara 3 módulos Python (`websockets`, `requests`, `pytest`). El intérprete tiene 46 paquetes instalados. Las tres listas no coinciden.

**Por qué importa.** Una instalación nueva produce un entorno distinto del que se probó. `dependencias.json` no sirve para instalar. `requirements.txt` no describe el entorno real.

**Acción.** Elegir `requirements.txt` como única fuente. Generar un `requirements.lock` con todas las versiones instaladas y sus dependencias. Reducir `dependencias.json` a lo que no es pip (compiladores, DLL, motor 3D).

### R2 — Paquetes pesados sin declarar

**Hecho.** `torch 2.15.0`, `vosk 0.3.45`, `SpeechRecognition 3.17.0`, `sounddevice 0.5.6`, `psutil`, `rich`, `srt` y `sympy` están instalados y no aparecen en `requirements.txt`.

**Por qué importa.** `torch` y `vosk` son cientos de MB. Nadie puede reconstruir el intérprete con la lista actual. El peso del runtime no está controlado ni justificado.

**Acción.** Clasificar en dos listas: `requirements.txt` (mínimo para el producto) y `requirements-local.txt` (voz, LLM local, herramientas de desarrollo). Documentar quién usa cada paquete.

### R3 — Pins que no están instalados

**Hecho.** `coverage==7.18.0` y `pytest-cov==7.1.0` están en `requirements.txt`. No están instalados. `verificar.ps1 -Cobertura` pasa `--cov --cov-fail-under=28`.

**Por qué importa.** La puerta de cobertura falla por un error de importación, no por falta de pruebas. Un fallo de herramienta se confunde con un fallo de calidad.

**Acción.** Instalar ambos en el intérprete canónico o retirarlos de la lista y del script. Después, ejecutar `verificar.ps1 -Cobertura` una vez y anotar el resultado.

### R4 — Sin huella de integridad del intérprete

**Hecho.** `.python` incluye el instalador `python-3.15.2-amd64.exe` y 46 paquetes. No hay archivo de hashes del runtime ni comprobación al arrancar.

**Por qué importa.** Una modificación del intérprete o de una librería no se detecta. El proyecto ya usa SHA-256 y HMAC en `SeguridadNeuronal`; el taller no aplica esa misma disciplina a sí mismo.

**Acción.** Crear `manifest/sha256sums.txt` con el hash de `python.exe` y de las DLL principales. Añadir un comando `verificar-entorno` al gestor que compare y devuelva código de salida distinto de cero si algo cambió.

### R5 — El directorio mezcla herramientas con copias y builds

**Hecho.** 7442 archivos versionados. `CS/` aporta 781, `CopiaDeReferencia/` aporta 282. Hay además 8 carpetas `_tmp_*`, un `.tar.gz` de backup, un instalador de Cursor y tres documentos de deuda.

**Por qué importa.** El directorio deja de ser predecible. Un colaborador nuevo no sabe qué es herramienta y qué es residuo. Cada copia duplica mantenimiento y revisión.

**Acción.** Mover copias y builds fuera de `.dev` o a rutas ignoradas. Dejar en la raíz solo el gestor, las listas, la configuración y las herramientas. Archivar los documentos de campaña en `docs/campanas/`.

### R6 — Cachés no ignoradas por git

**Hecho.** `.gitignore` cubre `.pytest_cache`, `.ruff_cache`, `_tmp_*`, `tmp`, `.python` y `venv`. No cubre `pycache/` ni `pytest-cache/`, dos nombres antiguos que siguen en disco.

**Por qué importa.** Un `git add .dev` puede arrastrar bytecode y cachés obsoletas. El bytecode centralizado es correcto; su exclusión no lo es.

**Acción.** Añadir `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/pycache/` y `.../.dev/pytest-cache/` a `.gitignore`. Borrar `pytest-cache/` si está vacía.

### R7 — Entradas duplicadas con intérpretes distintos

**Hecho.** `gestor.bat`, `run_pytest.bat` y `run_pytest.ps1` usan `.python` y caen a `venv`. `verificar.ps1` usa solo `venv/Scripts/python.exe`. El README dice «nunca uses otro intérprete».

**Por qué importa.** Dos intérpretes con paquetes distintos dan resultados distintos. Una prueba puede pasar en una entrada y fallar en otra.

**Acción.** Fijar un orden único y documentarlo. Preferible: `.python` primero, `venv` como respaldo, y un mensaje claro si falta el primero. Aplicarlo también en `verificar.ps1`.

### R8 — La CI no usa la lista del taller

**Hecho.** `ci.yml` crea su propio venv con `python -m venv` e instala `-e ".[dev]"` desde `TLLDCD/src/STM_HRTS/utils/add_utils`. No instala `.dev/requirements.txt`. Además, no existe `.github/workflows` en la raíz, así que los workflows de `.dev` no se ejecutan en GitHub.

**Por qué importa.** La reproducibilidad del taller no está probada en CI. Si los workflows se activan tal cual, el job instala otro conjunto de paquetes y puede fallar por una causa que no existe en local.

**Acción.** Decidir una de dos: (a) la CI instala `requirements.txt`, o (b) el taller deja de declarar paquetes que la CI no usa. Al activar la CI, mover o enlazar los workflows a `.github/workflows` de la raíz y probar un push.

### R9 — Documentación desalineada con el disco

**Hecho.** `README_COLABORADORES.md` sitúa `global.json` en `.dev`; está en `TLLDCD/src`. El README principal es v2.0 del 2026-11-16 y describe una estructura sin `_tmp_*`, sin `CS/` y sin `docs/`. Las rutas de ejemplo son absolutas con `E:`.

**Por qué importa.** Un documento que no coincide con el disco enseña mal. La confianza en el README baja con cada error.

**Acción.** Revisar README y README_COLABORADORES con la lista de §6. Sustituir rutas absolutas por rutas relativas al checkout. Enlazar este INFO.md como inventario vivo.

### R10 — Pruebas y temporales con supuestos de ubicación

**Hecho.** `pytest.ini` usa `testpaths` y `pythonpath` con rutas relativas (`../TLLDCD/src/tests`, `../../../../..`). Solo funcionan si pytest arranca desde `.dev`. Hay 8 carpetas `_tmp_*` acumuladas.

**Por qué importa.** Ejecutar pytest desde otra carpeta produce errores de colección que parecen fallos de código. Los temporales acumulados consumen espacio y confunden el inventario.

**Acción.** Documentar «pytest se ejecuta desde `.dev`» o calcular las rutas desde `pytest.ini` con `rootdir`. Ejecutar `gestor_entorno.py temporales limpiar` de forma periódica.

---

## 8. Plan de robustez

### Fase 0 — Cerrar grietas (1 semana)

Objetivo: que la lista de dependencias describa el entorno real.

1. Instalar o retirar `coverage` y `pytest-cov`. (R3)
2. Separar `requirements.txt` y `requirements-local.txt`; declarar `torch`, `vosk` y `SpeechRecognition`. (R2)
3. Generar `requirements.lock` con `pip freeze` y anotar la fecha. (R1)
4. Añadir `pycache/` y `pytest-cache/` a `.gitignore`. (R6)
5. Alinear `verificar.ps1` con el intérprete canónico. (R7)
6. Corregir `global.json` y las rutas absolutas en la documentación. (R9)
7. Vaciar `_tmp_*` y mover el instalador de Cursor fuera de `.dev`. (R5, R10)

**Criterio de aceptación:** `pip install --dry-run -r requirements.txt` no pide nada nuevo y `gestor_entorno.py dependencias` muestra todo en `[OK]`.

### Fase 1 — Hacer el entorno verificable (2 a 4 semanas)

Objetivo: un comando responde si el taller está sano.

1. `manifest/sha256sums.txt` con hashes del intérprete y las DLL. (R4)
2. Comando `gestor_entorno.py verificar-entorno`:
   - versión exacta `3.15.2`;
   - hashes del manifiesto;
   - paquetes del `lock` presentes y en su versión;
   - rutas dentro de la raíz;
   - espacio libre mínimo.
3. Salida legible y salida `--json` para CI. Código de salida 0 o 1.
4. Rotación del archivo `.auditoria_entorno.log` (por tamaño o por mes).
5. Prueba del propio gestor: un test que ejecute `verificar-entorno` sobre un manifiesto falso y espere fallo.

**Criterio de aceptación:** al borrar un paquete del `lock`, el comando falla con un mensaje que nombra el paquete.

### Fase 2 — Orden, peso y portabilidad (1 a 2 meses)

Objetivo: que `.dev` sea pequeño, claro y trasladable.

1. Crear `herramientas/` y mover allí los scripts propios: `verificar.ps1`, `run_pytest.*`, `reconstruir_visor.bat`, `resolver_conflictos_qoder.ps1`. Actualizar `rutas.py` y el README en el mismo cambio.
2. Sacar de `.dev` `CS/`, `CopiaDeReferencia/`, `rebuild287/`, `build/` y `_backup_renombrado/`. Mover a una ruta de archivo o a una release.
3. Crear `docs/campanas/` para issues, discusiones e informes de deuda.
4. Añadir un presupuesto de tamaño y una revisión trimestral (§10.3).
5. Instalación sin red: `pip download -r requirements.txt -d wheels/` y `pip install --no-index --find-links wheels/ -r requirements.txt`. Los `wheels` no se versionan.
6. Probar el taller en una ruta distinta (por ejemplo `D:\wvp`) para confirmar que no depende de `E:`.

**Criterio de aceptación:** `.dev` versiona menos de 2000 archivos y el taller arranca desde otra letra de unidad.

### Resumen de prioridad

| Fase | Riesgos que cierra | Esfuerzo | Impacto |
|---|---|---|---|
| 0 | R1, R2, R3, R6, R7, R9 | Bajo | Alto |
| 1 | R4, R8, R10 | Medio | Alto |
| 2 | R5, R8, portabilidad | Medio | Medio |

---

## 9. Estructura objetivo

Propuesta. Los nombres marcados «nuevo» no existen todavía. Mover una carpeta obliga a actualizar `modulos/rutas.py` y `gestor_entorno.py` en el mismo cambio.

```
.dev/
├── .python/                 Runtime privado (no versionado)
├── venv/                    Respaldo (no versionado)
├── wheels/                  Ruedas para instalar sin red (no versionado)   [nuevo]
├── manifest/                Hashes y versiones del taller                   [nuevo]
│   ├── sha256sums.txt
│   └── requirements.lock
├── modulos/                 Código del gestor
├── herramientas/            Scripts propios del taller                      [nuevo]
│   ├── verificar.ps1
│   ├── run_pytest.bat
│   └── reconstruir_visor.bat
├── docs/                    Documentación del taller
│   └── campanas/            Issues, discusiones e informes                  [nuevo]
├── tests/                   Pruebas del gestor
├── .vscode/  .github/       Configuración de IDE y CI
├── gestor_entorno.py        Entrada única
├── gestor.bat               Lanzador de Windows
├── requirements.txt         Dependencias mínimas
├── requirements-local.txt   Voz, LLM local y desarrollo                     [nuevo]
├── dependencias.json        Cadena externa: .NET, DLL, Godot
├── pytest.ini
└── INFO.md                  Este documento
```

Criterio para una carpeta nueva: debe tener un dueño, un propósito en una frase y una entrada en este documento.

---

## 10. Reglas de mantenimiento

### 10.1 Añadir una dependencia Python

1. Comprobar que no existe ya en el intérprete: `./.python/python.exe -m pip show <paquete>`.
2. Instalar con el intérprete canónico: `./.python/python.exe -m pip install <paquete>==<versión>`.
3. Añadir el pin a `requirements.txt` o a `requirements-local.txt`, nunca a los dos.
4. Regenerar el `lock` y anotar la fecha en la cabecera.
5. Ejecutar `pytest` desde `.dev`.
6. Actualizar `DEPENDENCIAS.md` con la versión y el motivo.
7. Registrar el cambio en el mensaje del commit.

Regla: si el paquete pesa más de 100 MB, va a `requirements-local.txt` y se explica quién lo necesita.

### 10.2 Añadir una herramienta

Una herramienta nueva cumple cinco condiciones:

1. Vive en `herramientas/` o en `modulos/`. No en la raíz.
2. Tiene `--help` o un mensaje de uso.
3. Devuelve 0 si todo va bien y distinto de cero si falla. No imprime «OK» sin comprobar.
4. No guarda credenciales ni escribe fuera de `.dev`.
5. Está documentada en este archivo o en el README, con una línea de uso.

### 10.3 Revisión trimestral

Cada trimestre, desde `.dev`:

```bash
./.python/python.exe -m pip list --outdated
git ls-files . | wc -l
du -sh .python venv modulos docs
./.python/python.exe gestor_entorno.py temporales listar
```

Revisar: paquetes sin dueño, archivos versionados fuera de las carpetas del §9, tamaño del runtime y temporales abiertos.

### 10.4 Prohibiciones

- No ejecutar `pip install` con el Python del sistema.
- No añadir paquetes sin pin.
- No versionar binarios, instaladores ni copias comprimidas.
- No mover carpetas sin actualizar `rutas.py` en el mismo commit.
- No guardar semillas, tokens ni contraseñas.
- No desactivar la frontera de seguridad para «probar algo rápido».

---

## 11. Verificación rápida

Ejecutar desde `.dev`:

```bash
# 1. El intérprete responde y es la versión correcta
./.python/python.exe --version

# 2. Informe completo de rutas, servicios y visor
./.python/python.exe gestor_entorno.py

# 3. Estado de la cadena de herramientas
./.python/python.exe gestor_entorno.py dependencias

# 4. Contención de rutas
./.python/python.exe gestor_entorno.py validar-frontera

# 5. Pruebas del taller
./.python/python.exe gestor_entorno.py pytest

# 6. Temporales abiertos
./.python/python.exe gestor_entorno.py temporales listar
```

Resultados esperados: `Python 3.15.2`, todas las rutas en `[OK]`, frontera íntegra y pruebas sin fallos.

Nota: medir el tamaño real con `du -sh .python venv` puede tardar varios minutos por el número de archivos de `torch` y `vosk`. No se midió en este informe.

---

## 12. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Versión del intérprete | `.python/python.exe --version` | `Python 3.15.2` |
| Versión del venv | `venv/Scripts/python.exe -V` | `Python 3.15.2` |
| Paquetes instalados | `pip list` | 46 paquetes |
| Cobertura | `pip show coverage pytest-cov` | No instalados |
| Archivos versionados en `.dev` | `git ls-files .dev \| wc -l` | 7442 |
| Archivos versionados en `CS/` | `git ls-files .dev/CS \| wc -l` | 781 |
| Archivos versionados en `CopiaDeReferencia/` | `git ls-files .../CopiaDeReferencia \| wc -l` | 282 |
| CI remota | `ls .github/workflows` en la raíz | No existe |
| Exclusión de `pycache` | `git check-ignore .dev/pycache` | Sin regla |
| Exclusión de `pytest-cache` | `git check-ignore .dev/pytest-cache` | Sin regla |
| Estado de git | `git status --porcelain .dev` | Limpio |

No se midió el tamaño en disco. No se ejecutó la suite de pruebas en esta revisión.

---

## 13. Relación con otra documentación

| Documento | Para qué sirve | Estado |
|---|---|---|
| [`README.md`](README.md) | Guía completa del taller, LucIA y seguridad | v2.0, 2026-11-16; desalineado en algunos puntos |
| [`README_COLABORADORES.md`](README_COLABORADORES.md) | Incorporación rápida | Correcto en lo esencial; cita `global.json` en `.dev` |
| [`DEPENDENCIAS.md`](DEPENDENCIAS.md) | Estado detallado de dependencias y política de ejecución | 2026-11-16; útil, pendiente de actualizar |
| `dependencias.json` | Declaración de .NET, Python, DLL y Godot | Parcial; no sirve para instalar |
| [`requirements.txt`](requirements.txt) | Lista instalable de pip | Incompleta respecto al intérprete real |
| [`pytest.ini`](pytest.ini) | Configuración de pruebas | Funciona solo desde `.dev` |
| [`verificar.ps1`](verificar.ps1) | Puerta de calidad local | Usa `venv`; cobertura sin instalar |
| `.github/workflows/*.yml` | Definición de CI | No se ejecutan: falta la raíz `.github` |
| **INFO.md** | Inventario, riesgos y plan de robustez | Este documento |

Regla de mantenimiento documental: cuando cambie una ruta, una versión o una entrada, se actualizan en el mismo cambio el código, este INFO.md y el README que corresponda.

---

## 14. Decisiones abiertas

Estas decisiones necesitan un responsable. Este documento no las toma.

1. **¿Se conserva el venv?** El intérprete privado ya tiene los paquetes. El venv duplica el runtime y añade una segunda ruta que mantener.
2. **¿`torch` y `vosk` son dependencias del producto o del desarrollo local?** Su tamaño cambia la política de instalación.
3. **¿`CS/` y `CopiaDeReferencia/` pertenecen a `.dev`?** Hoy suman 1063 archivos versionados.
4. **¿Se activa la CI remota?** Si sí, hay que decidir si instala `requirements.txt` o los extras de `STM_HRTS`.
5. **¿Se acepta la política de tamaño de §5.3?** Sin límite, el directorio vuelve a crecer.

---

*INFO.md v1.0 · 2026-12-13 · Basado en inspección directa del directorio. Los datos de §6 y §12 se pueden reproducir con los comandos indicados.*
