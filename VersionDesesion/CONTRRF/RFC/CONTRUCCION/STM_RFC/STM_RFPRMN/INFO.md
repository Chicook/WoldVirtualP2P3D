# INFO.md — `STM_RFPRMN`: gestor del ciclo de vida del código

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/STM_RFC/STM_RFPRMN`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** qué es, para qué sirve, cómo está hoy, qué lo debilita y cómo reforzarlo.
> **Método:** datos comprobados con comandos el 2026-12-13. El registro está en §11.
> **Este documento no cambia el código.** Describe el estado y propone trabajo.

---

## Índice

1. [Objetivo](#1-objetivo)
2. [Principios e invariantes](#2-principios-e-invariantes)
3. [Mapa real del directorio](#3-mapa-real-del-directorio)
4. [Contrato del directorio](#4-contrato-del-directorio)
5. [Estado verificado](#5-estado-verificado)
6. [Riesgos y puntos débiles](#6-riesgos-y-puntos-débiles)
7. [Plan de robustez](#7-plan-de-robustez)
8. [Estructura objetivo](#8-estructura-objetivo)
9. [Reglas de mantenimiento](#9-reglas-de-mantenimiento)
10. [Verificación rápida](#10-verificación-rápida)
11. [Registro de verificación](#11-registro-de-verificación)
12. [Relación con otra documentación](#12-relación-con-otra-documentación)
13. [Decisiones abiertas](#13-decisiones-abiertas)

---

## 1. Objetivo

`STM_RFPRMN` es una **herramienta de gestión del ciclo de vida del código** del proyecto WoldVirtualP2P3D. Trabaja sobre los árboles de código, no sobre el producto que se publica.

La herramienta hace cuatro tareas:

1. **Mover código entre árboles.** Copia PRY → RFC (`refactorizar`), devuelve RFC → PRY (`actualizar`) y envía carpetas a `CONTRRF/RFC` (`enviar`). Cada operación usa copia temporal, verificación SHA-256 e intercambio con rollback.
2. **Transformar código con IA local.** Parte el archivo por unidades del árbol sintáctico (AST), pide el cambio a un modelo de Ollama y valida el resultado antes de escribirlo.
3. **Medir y documentar.** Calcula deuda técnica, crea informes `.md`, escribe docstrings y puntúa cada archivo de 0 a 100 con un diagnóstico estático. No ejecuta el código analizado.
4. **Aprender de lo que hace.** Puntúa cada candidato con una red neuronal de 31 entradas, guarda los refactors aceptados en una memoria seq2seq y puede publicar los pesos en IPFS al cerrar.

### 1.1 Por qué existe

El proyecto tiene dos copias de trabajo: `PRY` (la versión publicada de referencia) y `RFC` (el árbol donde se refactoriza). Sin una herramienta, pasar código de una a otra y comprobar el resultado es manual, repetitivo y fácil de romper.

`STM_RFPRMN` convierte ese trabajo en un ciclo con reglas:

```
diagnóstico → plan → cambio propuesto → validación → escritura → registro → aprendizaje
```

La misma herramienta añade después capacidades de LucIA: crear archivos desde una descripción (`crear codigo`), crear una función desde una petición (`crear logica`), documentar sin tocar el código (`comentar archivo`) y entrenar la red con código real (`lc entrenar`, `lc adjuntar`, `lc evolucion`).

### 1.2 Dónde encaja

```
CONTRUCCION/
├── .dev/            Taller: intérprete, dependencias, pruebas (ver su INFO.md)
├── TLLDCD/src/      Código del producto y de LucIA
├── STM_RFC/
│   ├── README.md    Documento del sistema (v2.24.0, 2026-11-09)
│   └── STM_RFPRMN/  ← este directorio
└── LCtrabajando/    Área de trabajo del sistema autónomo
```

La herramienta **no escribe** bajo `CONTRRF/RFC` ni bajo `SistemaPrincipal/PRY`. Los datos propios (pesos, configuración, registro) viven dentro de su propia carpeta para sobrevivir al vaciado de RFC. Esta regla está declarada en `stm_rutas.py` y comprobada por `tests/test_rutas.py`.

### 1.3 Lo que la herramienta no es

- No es un compilador ni un linter del proyecto. Para el lint usa `ruff` si existe.
- No ejecuta el código analizado. Es una decisión de seguridad explícita.
- No genera texto libre sin validación. Si el modelo falla, no escribe nada y conserva el original.
- No es un servicio. Es una CLI y una shell interactiva.
- No sustituye a la revisión humana: la pide cuando la calidad no alcanza el umbral.

---

## 2. Principios e invariantes

Estos principios explican las decisiones del código y deben guiar los cambios.

1. **Una sola fuente de rutas.** `stm_rutas.py` calcula las rutas. Los demás módulos las importan. El usuario puede cambiarlas con `--configurar-rutas` o con `RFPRMN_RFC_DIR` y `RFPRMN_PRY_DIR`.
2. **Nada que se escriba puede vivir bajo RFC o PRY.** Esos árboles se sincronizan y se vacían. El guardián lo impide.
3. **Validar antes de escribir.** Sintaxis, tope de líneas y fidelidad de definiciones. Si falla, no se escribe.
4. **Nunca truncar.** Un resultado que pasa el tope se rechaza o se parte en módulos. No se corta a media cadena.
5. **Una unidad completa por corte.** Los fragmentos y las particiones se cortan por clases y funciones del AST. Nunca a mitad de una definición.
6. **La IA redacta, LucIA decide.** El modelo propone; la calidad objetiva y la red puntúan; la escritura es de la herramienta.
7. **Todo se puede repetir sin red.** Las pruebas no usan red, Ollama ni tocan RFC/PRY.
8. **Tope de 450 líneas por módulo.** El presupuesto se comprueba con `--presupuesto` y con pruebas.

---

## 3. Mapa real del directorio

### 3.1 Árbol

```
STM_RFPRMN/
├── RFPRMN.py                 Fachada y CLI (393 líneas, __version__ 2.25.0)
├── LC_constructor.py         Comando "crear carpeta" del sistema autónomo (1027 líneas, v0.9.1)
├── iniciar_rfprmn.bat        Lanzador Windows: venv → .python
├── iniciar_rfprmn.ps1        El mismo lanzador en PowerShell
├── registro_refactor.md      Registro de intentos de refactor (594 líneas)
├── STM_RFPRMN_stmDL/         Paquete real (34 archivos .py)
│   ├── __init__.py           Registro por AST y carga perezosa (v2.24.0)
│   ├── stm_*.py              32 módulos de lógica (incluye stm_mn)
│   ├── test.py               Comando `test`: puntuación y deuda
│   └── sbstm_mdl/            Subfamilias nuevas (agente, flujo, partición)
├── tests/                    25 archivos test_*.py + conftest.py
├── .config/                  rutas.json, modelos_descartados.json
├── .modelos/                 lucia_rn_31x1.pkl, seq2seq.json, expedientes/
└── stm_registro_json/        Envíos en JSON (STM_RFC/envios.json)
```

### 3.2 Módulos activos (salida real de `--estado`)

36 módulos registrados. Ninguno supera 450 líneas.

| Grupo | Módulos | Líneas |
|---|---|---|
| Base y rutas | `stm_base` 214 · `stm_rutas` 408 · `stm_fs` 428 | 1050 |
| Flujo y gestión | `stm_gestion` 449 · `stm_flujo` 35 · `stm_shell` 203 · `stm_cli` 406 | 1093 |
| Análisis y calidad | `stm_fragmentos` 132 · `stm_analisis` 319 · `stm_calidad` 186 · `stm_lucia` 403 · `stm_corpus` 103 | 1143 |
| Modelos y red | `stm_modelos` 450 · `stm_descarga` 165 · `stm_descartes` 68 · `stm_openrouter` 193 · `stm_embeddings` 203 · `stm_seq2seq` 155 | 1234 |
| Transformación | `stm_refactor` 389 · `stm_particion` 269 · `stm_informe` 369 · `stm_entrenamiento` 133 | 1160 |
| Creación y documentación | `stm_creacion` 289 · `stm_logica` 245 · `stm_comentarios` 278 · `stm_adjuntar` 255 | 1067 |
| Agente e IPFS | `stm_agente` 38 · `stm_pesos_ipfs` 181 · `stm_registro` 193 · `stm_pesos` 137 · `stm_ipfs` 167 | 716 |
| Subfamilias | `sbstm_mdl.sbstm_agnt` 220 · `sbstm_mdl.sbstm_flj` 384 · `sbstm_mdl.sbstm_ptcn` 174 · `sbstm_mdl.sbrtstm.snrtstm_sbstm_agnt` 258 | 1036 |
| Pruebas internas | `test` 211 | 211 |

### 3.3 Comandos de la shell (20 entradas reales)

`crear carpeta`, `crear archivo`, `copiar codigo`, `refactorizar`, `actualizar`, `enviar`, `ia local`, `ds ialocal`, `crear codigo`, `crear logica`, `comentar archivo`, `informacion codigo`, `test`, `rutas`, `configurar rutas`, `lc entrenar`, `lc adjuntar`, `lc evolucion`, `cerrar`.

La CLI no interactiva expone `--ayuda`, `--version`, `--estado`, `--presupuesto`, `--rutas`, `--configurar-rutas`, `--lucia`, `--seq2seq`, `--sembrar-lucia`, `--lc-entrenar`, `--lc-adjuntar`, `--lc-evolucion` y `--comando`.

### 3.4 Datos propios

| Ruta | Contenido | Tamaño |
|---|---|---|
| `.config/rutas.json` | RFC y PRY elegidos, más la `actualizacion_*` activa | Pequeño |
| `.config/modelos_descartados.json` | Modelos retirados y el motivo | 3 entradas |
| `.modelos/lucia_rn_31x1.pkl` | Pesos de la red de evaluación | 633 B |
| `.modelos/seq2seq.json` | Memoria de refactors aceptados | 197.785 B |
| `.modelos/expedientes/` | README de los archivos analizados | 2 archivos |
| `registro_refactor.md` | Historial de intentos y motivos de rechazo | 594 líneas |
| `stm_registro_json/STM_RFC/envios.json` | Registro de envíos | No versionado |

El directorio completo pesa **1,9 MB**. El código no depende de binarios propios; IPFS se toma de `STMIPFS` o del PATH.

---

## 4. Contrato del directorio

### 4.1 Lo que debe estar

- La fachada y el paquete modular.
- Las pruebas propias y su `conftest.py`.
- La configuración de rutas y la política de modelos.
- Los datos aprendidos, si son pequeños y reproducibles.
- El registro de lo que la herramienta hizo.

### 4.2 Lo que no debe estar

- `__pycache__` (el proyecto centraliza el bytecode en `.dev/pycache`).
- Modelos GGUF descargados. Van a `.modelos/IAlocalDESCARGADA` y se borran al cerrar.
- Copias de código del producto. La herramienta transforma, no archiva.
- Credenciales o claves de OpenRouter. Se leen del entorno.
- Herramientas ajenas al ciclo de vida mezcladas en la raíz.

### 4.3 Regla de tamaño

- Un módulo no pasa de 450 líneas. Si va a pasar, se parte antes.
- Una prueba no necesita red ni modelos reales.
- Los datos versionados no crecen sin límite: el `seq2seq` y el registro necesitan política de retención.

---

## 5. Estado verificado

Comprobado el 2026-12-13.

| Elemento | Estado | Dato observado |
|---|---|---|
| Arranque de la CLI | OK | `RFPRMN v2.24.0 · 36 submódulos activos` |
| Versión en la fachada | **2.25.0** | `RFPRMN.py`, línea 26 |
| Versión en el núcleo | 2.24.0 | `stm_base.py` y `__init__.py` |
| Presupuesto de líneas | OK | «ningún módulo supera 450 líneas» |
| Módulos registrados | 36 | Todos en `OK` |
| Módulos del paquete | 34 archivos `.py` | 31 registrados + `__init__` + `stm_mn` + `test` |
| `LC_constructor.py` | 1027 líneas | Fuera del paquete y del presupuesto |
| Pruebas colectadas | 399 | Con `-c ../../.dev/pytest.ini` |
| Resultado de la suite | **398 pasan, 1 se omite** | 10,68 s, sin red |
| Pruebas con el comando del README | **Fallan** | 24 errores de colección: `No module named 'VersionDesesion'` |
| Archivos de prueba | 25 + `conftest.py` | El README describe 22 |
| Archivos versionados en `STM_RFC` | 78 | Incluye registro, pesos, config y 2 expedientes |
| Peso del directorio | 1,9 MB | `du -sh` |
| Workflow de CI | **No existe** | No hay en el directorio; la raíz no tiene `.github/workflows` |
| `except` amplios | 116 | `except OSError` o `except Exception` en el paquete |
| Estado de la shell | OK | 20 comandos en el menú |

---

## 6. Riesgos y puntos débiles

### R1 — Dos versiones distintas en el mismo programa

**Hecho.** `RFPRMN.py` declara `2.25.0`. `stm_base.py` y `__init__.py` declaran `2.24.0`. `--version` y `--ayuda` muestran 2.24.0.

**Por qué importa.** El usuario no sabe qué versión ejecuta. Un informe o un issue pueden citar la versión equivocada.

**Acción.** Una sola constante de versión en `stm_base.py`. La fachada la importa. `--version` la lee de ahí. Añadir una prueba que compare las tres.

### R2 — El README describe una versión que ya no existe

**Hecho.** `STM_RFC/README.md` es v2.24.0 del 2026-11-09. Dice «19 submódulos» y su tabla ya no coincide con el paquete; hoy hay 36. Dice «324 pruebas»; hay 399. Dice que existe `.github/workflows/rfprmn-tests.yml`; no existe. Da cifras de líneas que ya cambiaron (`stm_flujo` 450 → 35, `stm_agente` 378 → 38).

**Por qué importa.** Es el documento de referencia del sistema y engaña en datos básicos. El equipo pierde tiempo comprobando afirmaciones.

**Acción.** Re-basar el README contra `--estado`, `--presupuesto` y la suite. Quitar la sección de CI o crearla. Enlazar este INFO.md como inventario vivo.

### R3 — El comando de pruebas documentado no funciona

**Hecho.** El README dice `python -m pytest tests -q -p no:cacheprovider` desde `STM_RFPRMN`. Ese comando produce 24 errores de colección: `ModuleNotFoundError: No module named 'VersionDesesion'`. Las pruebas importan el paquete por su ruta completa y necesitan la raíz del repositorio en `sys.path`.

**Por qué importa.** La primera instrucción que sigue un colaborador falla. Parece que la suite está rota, no la configuración.

**Acción.** Añadir un `pytest.ini` en `STM_RFPRMN` con `pythonpath = ../../../../.. .` o corregir `conftest.py` para añadir la raíz. Actualizar el README con el comando que se haya probado.

### R4 — Un archivo de 1027 líneas incumple la regla del propio proyecto

**Hecho.** `LC_constructor.py` vive en la raíz, tiene 1027 líneas y su propia versión 0.9.1. El tope es 450 y `--presupuesto` no lo revisa porque solo mira el paquete.

**Por qué importa.** La regla se aplica a los demás y no a este archivo. El presupuesto da una falsa sensación de verde.

**Acción.** Moverlo a `herramientas/` o partirlo en módulos. Incluirlo en el presupuesto o excluirlo con un motivo escrito. Decidir si pertenece a esta herramienta o a `LCtrabajando`.

### R5 — Dos despachadores interactivos con comandos distintos

**Hecho.** `stm_shell.ShellInteractiva` tiene 20 comandos. `RFPRMN.ejecutar_interactiva` tiene 10 y no incluye `crear codigo`, `crear logica`, `comentar archivo`, `informacion codigo`, `test`, `lc adjuntar` ni `lc evolucion`. `main()` usa `stm_cli.EjecutorCLI`.

**Por qué importa.** Tres rutas de entrada con capacidades diferentes. Una corrección en una no llega a las otras.

**Acción.** Elegir `stm_shell` como única shell. Convertir `RFPRMN.ejecutar_interactiva` en un alias que delegue. Probar que el menú y la CLI ofrecen el mismo conjunto.

### R6 — El registro de módulos omite `stm_mn`

**Hecho.** `stm_mn.py` tiene 343 líneas, define la clase de compatibilidad `RFPRMN` y no figura en `_MODULOS`. Por eso `--estado` y `--presupuesto` no lo cuentan.

**Por qué importa.** Un módulo grande queda fuera del control de tamaño y del estado. Si se rompe, el diagnóstico no lo ve.

**Acción.** Añadirlo a `_MODULOS` o justificar por escrito por qué queda fuera. Si es solo compatibilidad, reducirlo a una fachada delgada.

### R7 — Rutas absolutas de una sola máquina

**Hecho.** `stm_rutas.py` define `RUTA_RFC_OFICIAL = E:\WoldVirtualP2P3D\...` y `RUTA_PRY_OFICIAL`. `.config/rutas.json` guarda `E:\...\actualizacion_c5074e3b`. Los lanzadores calculan rutas relativas, pero el respaldo y la configuración guardada son absolutos.

**Por qué importa.** En otro equipo o en otra letra de unidad, la herramienta arranca con rutas que no existen. La cadena de respaldo lo mitiga, pero la configuración guardada gana antes que el layout.

**Acción.** Resolver primero por layout relativo; usar las rutas oficiales solo como último recurso y marcarlas como legado. Guardar rutas relativas cuando sea posible. Probar el arranque desde otra ruta.

### R8 — Datos de aprendizaje dentro de git

**Hecho.** Se versionan `lucia_rn_31x1.pkl`, `seq2seq.json` (197 KB y crece con cada refactor), dos expedientes, `rutas.json` y `modelos_descartados.json`.

**Por qué importa.** Cada sesión cambia archivos binarios o de estado. Aparecen conflictos de merge sin contenido útil y el repositorio crece. Los pesos de una máquina no son la verdad de todas.

**Acción.** Versionar solo el formato y un ejemplo pequeño. Ignorar `.modelos/` y `.config/modelos_descartados.json`. Publicar los pesos por IPFS o por una release, no por git.

### R9 — El registro de refactor crece sin límite ni rotación

**Hecho.** `registro_refactor.md` tiene 594 líneas y está versionado. Casi todo son fallos del 2026-11-08 con el mismo modelo. No hay rotación ni resumen.

**Por qué importa.** El archivo pierde valor como historial y aumenta el ruido en cada diff. Los últimos eventos quedan enterrados.

**Acción.** Rotar por mes o por sesión (`registro_refactor/2026-12.md`), conservar un resumen y no versionar los detalles. Añadir marca de tiempo y resultado en una línea por intento.

### R10 — No hay CI y la calidad depende de una máquina

**Hecho.** No existe `.github/workflows` en `STM_RFPRMN` ni en la raíz del repositorio. Las pruebas solo se ejecutan a mano, con el intérprete de `.dev`.

**Por qué importa.** Un cambio que rompe la suite no se detecta hasta que alguien lo ejecuta. El README afirma que hay CI, lo que agrava la confusión.

**Acción.** Crear el workflow real: Python 3.11/3.12, instalar `pytest` y `numpy`, ejecutar la suite con el `pythonpath` correcto. Si la CI no se va a activar, decirlo en el README y quitar la promesa.

### R11 — Dependencias y empaquetado no declarados

**Hecho.** No hay `pyproject.toml` ni `requirements.txt` dentro de `STM_RFPRMN`. El código necesita `numpy`, Ollama y, para algunas funciones, `ruff`. Las pruebas pasan solo con el intérprete de `.dev` y su `pytest.ini`.

**Por qué importa.** La herramienta no se puede instalar ni probar fuera del taller. La versión mínima de cada dependencia es desconocida.

**Acción.** Añadir `pyproject.toml` con dependencias y entrada `rfprmn = ...:main`. Declarar `numpy` como obligatoria y Ollama como opcional. Probar la instalación en un venv limpio.

### R12 — Módulos al límite y errores silenciosos

**Hecho.** `stm_modelos` tiene 450 líneas y `stm_gestion` 449. Hay 116 bloques `except OSError` o `except Exception`.

**Por qué importa.** El siguiente cambio obliga a partir el módulo. Un `except` amplio puede ocultar un fallo real de escritura o de red.

**Acción.** Partir los dos módulos antes de tocarlos. Revisar los `except` de las rutas de escritura y registrar el error antes de continuar.

---

## 7. Plan de robustez

### Fase 0 — Coherencia (1 semana)

1. Unificar la versión en `stm_base.py` y hacer que la fachada la importe. (R1)
2. Añadir `pytest.ini` dentro de `STM_RFPRMN` con el `pythonpath` correcto. (R3)
3. Escribir en el README el comando de pruebas que funciona y el resultado esperado (399 pruebas, 1 omisión). (R2, R3)
4. Re-basar las cifras del README con `--estado` y `--presupuesto`. (R2)
5. Decidir el destino de `LC_constructor.py` y documentarlo. (R4)
6. Convertir `RFPRMN.ejecutar_interactiva` en alias de `stm_shell`. (R5)

**Criterio de aceptación:** `python -m pytest tests -q` funciona tal como está escrito, sin opciones extra, y `--version` coincide con la fachada.

### Fase 1 — Datos y control (2 a 4 semanas)

1. Ignorar `.modelos/` y `modelos_descartados.json`; versionar un ejemplo y el formato. (R8)
2. Rotar `registro_refactor.md` por mes y guardar un resumen. (R9)
3. Añadir `stm_mn` al registro o justificar la excepción. (R6)
4. Crear el workflow de CI con la suite y `--presupuesto`. (R10)
5. Sustituir los respaldos con rutas `E:` por layout relativo; guardar rutas relativas en `rutas.json`. (R7)
6. Declarar dependencias en `pyproject.toml`. (R11)

**Criterio de aceptación:** un clon limpio ejecuta las pruebas en CI en menos de 2 minutos, sin Ollama y sin tocar RFC/PRY.

### Fase 2 — Escala (1 a 2 meses)

1. Partir `stm_modelos` y `stm_gestion`. (R12)
2. Revisar los `except` de escritura y endurecerlos. (R12)
3. Unificar la política de modelos en un archivo de configuración con límites de tamaño y RAM.
4. Medir la calidad de los refactors aceptados y publicar un resumen mensual.
5. Empaquetar la herramienta (`pip install -e .`) y probar la entrada `rfprmn`.

### Resumen de prioridad

| Fase | Riesgos | Esfuerzo | Impacto |
|---|---|---|---|
| 0 | R1, R2, R3, R4, R5 | Bajo | Alto |
| 1 | R6, R7, R8, R9, R10, R11 | Medio | Alto |
| 2 | R12 y escala | Medio | Medio |

---

## 8. Estructura objetivo

Propuesta. No existe todavía.

```
STM_RFPRMN/
├── RFPRMN.py              Fachada fina y CLI
├── pyproject.toml         Paquete, dependencias y entrada `rfprmn`      [nuevo]
├── pytest.ini             pythonpath y patrones de prueba               [nuevo]
├── README.md              Guía de la herramienta                        [nuevo]
├── INFO.md                Este documento
├── STM_RFPRMN_stmDL/      Paquete modular (≤450 líneas por archivo)
├── herramientas/          LC_constructor y utilidades sueltas           [nuevo]
├── tests/                 25 archivos + conftest
├── .config/               rutas.json (relativas) y opciones.json
├── .modelos/              Pesos y memoria (ignorados en git)
├── registro_refactor/     Un archivo por mes                            [nuevo]
├── stm_registro_json/     Envíos en JSON
└── .github/workflows/     CI de la herramienta                          [nuevo]
```

---

## 9. Reglas de mantenimiento

### 9.1 Añadir un comando

1. Escribir la función en el módulo que le corresponde. Si el módulo queda por encima de 400 líneas, crear uno nuevo.
2. Registrarla en `_MODULOS` de `__init__.py` y comprobar `--estado`.
3. Añadir la entrada al menú de `stm_shell` y a `_COMANDOS_AYUDA`.
4. Añadir el flag a la CLI si tiene sentido no interactivo.
5. Escribir al menos una prueba que no use red.
6. Ejecutar `--presupuesto` y la suite.
7. Documentar el comando en el README y en este INFO.md.

### 9.2 Cambiar un módulo

1. Comprobar líneas con `--estado`.
2. Si está a 400 o más, partirlo primero.
3. No cambiar la firma pública sin actualizar la fachada, el registro y las pruebas.
4. Ejecutar la suite. Si falla una prueba de rutas, el cambio rompe una invariante: no continuar.

### 9.3 Política de datos

- Los pesos y la memoria se guardan en `.modelos/`. No se versionan.
- El registro se rota por mes. El resumen se conserva.
- Un modelo que no pasa los filtros se retira y se anota. Un timeout no retira nada.
- Los informes generados van a `PSNRL/DatosDeEntrenamiento/`, no a esta carpeta.

### 9.4 Prohibiciones

- No escribir bajo `CONTRRF/RFC` ni bajo `SistemaPrincipal/PRY`.
- No escribir un resultado sin validarlo.
- No truncar un fragmento para que quepa.
- No ampliar un módulo por encima de 450 líneas.
- No versionar pesos, modelos GGUF ni estado de una máquina.
- No presentar una versión distinta de la que se ejecuta.

---

## 10. Verificación rápida

Ejecutar desde `STM_RFPRMN` con el intérprete del taller:

```bash
# Versión, módulos y presupuesto
../../.dev/.python/python.exe RFPRMN.py --version
../../.dev/.python/python.exe RFPRMN.py --estado
../../.dev/.python/python.exe RFPRMN.py --presupuesto

# Rutas y datos aprendidos
../../.dev/.python/python.exe RFPRMN.py --rutas
../../.dev/.python/python.exe RFPRMN.py --lucia
../../.dev/.python/python.exe RFPRMN.py --seq2seq

# Suite completa (necesita la raíz del repositorio en PYTHONPATH)
../../.dev/.python/python.exe -m pytest tests -q -p no:cacheprovider -c ../../.dev/pytest.ini
```

Resultado esperado: versión coherente, 36 módulos en `OK`, presupuesto en verde y **398 pruebas pasan, 1 se omite** en unos 11 segundos.

Si el comando de pruebas se ejecuta sin `-c`, la colección falla con `No module named 'VersionDesesion'`. No es un fallo del código; es una ruta que falta. Ver R3.

---

## 11. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Versión | `RFPRMN.py --version` | `RFPRMN v2.24.0 · 36 submódulos activos` |
| Ayuda | `RFPRMN.py --ayuda` | Cabecera `Ayuda v2.24.0` |
| Estado | `RFPRMN.py --estado` | 36 módulos `OK`, máximo 450 líneas |
| Presupuesto | `RFPRMN.py --presupuesto` | «ningún módulo supera 450 líneas» |
| Colecta de pruebas | `pytest tests --collect-only -c ../../.dev/pytest.ini` | 399 pruebas |
| Suite | `pytest tests -q -c ../../.dev/pytest.ini` | 398 pasan, 1 se omite, 10,68 s |
| Colecta sin `-c` | `pytest tests --collect-only` | 24 errores, `No module named 'VersionDesesion'` |
| Versiones del código | `grep __version__` | 2.25.0 en fachada, 2.24.0 en núcleo |
| Archivos `.py` del paquete | `ls STM_RFPRMN_stmDL` | 34 archivos |
| Archivos de prueba | `ls tests` | 25 `test_*.py` + `conftest.py` |
| Peso | `du -sh .` | 1,9 MB |
| Versionados | `git ls-files STM_RFC` | 78 archivos |
| CI | `ls .github` en el directorio | No existe; la raíz no tiene `.github/workflows` |

No se ejecutaron comandos que usen Ollama, modelos locales o IPFS. No se modificó ningún archivo de código.

---

## 12. Relación con otra documentación

| Documento | Para qué sirve | Estado |
|---|---|---|
| [`../README.md`](../README.md) | Documento del sistema RFPRMN (v2.24.0) | Detallado; desalineado en módulos, pruebas, CI y líneas |
| [`registro_refactor.md`](registro_refactor.md) | Historial de intentos | 594 líneas; sin rotación |
| `tests/conftest.py` | Temporales accesibles en Windows | Correcto; falta la raíz del repo |
| `STM_RFPRMN_stmDL/__init__.py` | Registro por AST y versión | Fuente del registro, salvo `stm_mn` |
| [`../../.dev/INFO.md`](../../.dev/INFO.md) | Inventario del taller | Referencia para intérprete y dependencias |
| **INFO.md** | Inventario, riesgos y plan de esta herramienta | Este documento |

---

## 13. Decisiones abiertas

Estas decisiones necesitan un responsable. Este documento no las toma.

1. **¿`LC_constructor.py` pertenece a esta herramienta?** Hoy vive en la raíz y duplica responsabilidades con `crear carpeta`.
2. **¿Se versionan los pesos y la memoria?** La recomendación es no. Si se decide que sí, hace falta un formato estable y un límite de tamaño.
3. **¿Se mantiene `stm_mn.py`?** Es una fachada de compatibilidad de 343 líneas. Si nadie la importa, sobra.
4. **¿Se activa la CI?** El README la promete y no existe.
5. **¿Qué modelo mínimo se exige?** La política actual descarga el más ligero que quepa y retira el que falla. Falta un mínimo declarado de RAM y de calidad.
6. **¿Se empaqueta con `pyproject.toml`?** Es la vía para instalar y probar fuera de `CONTRUCCION`.

---

*INFO.md v1.0 · 2026-12-13 · Basado en inspección directa y ejecución de la CLI y la suite. Los datos de §5 y §11 se reproducen con los comandos de §10.*
