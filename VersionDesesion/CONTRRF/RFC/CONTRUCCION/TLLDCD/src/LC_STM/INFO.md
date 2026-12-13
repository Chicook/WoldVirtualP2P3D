# INFO.md — `LC_STM`: red neuronal de LucIA

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/LC_STM`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** qué contiene el directorio, cuál es su objetivo y cómo se usa.
> **Método:** lectura del código y ejecución de comprobaciones el 2026-12-13. Registro en §10.
> **Este documento no cambia el código.** Describe lo que hay.

---

## Índice

1. [Qué es](#1-qué-es)
2. [Objetivo principal](#2-objetivo-principal)
3. [Mapa del directorio](#3-mapa-del-directorio)
4. [Las cinco familias](#4-las-cinco-familias)
5. [El subsistema seq2seq](#5-el-subsistema-seq2seq)
6. [Dependencias y consumidores](#6-dependencias-y-consumidores)
7. [Estado verificado](#7-estado-verificado)
8. [Problemas observados](#8-problemas-observados)
9. [Reglas de uso](#9-reglas-de-uso)
10. [Verificación rápida](#10-verificación-rápida)
11. [Registro de verificación](#11-registro-de-verificación)
12. [Decisiones abiertas](#12-decisiones-abiertas)

---

## 1. Qué es

`LC_STM` es la **red neuronal de LucIA escrita en Python y numpy**. No es un modelo entrenado que se carga desde disco: es una biblioteca de algoritmos neuronales con una interfaz común, pensada para ejecutarse en local, sin GPU y sin dependencias externas.

El directorio tiene dos partes:

1. **`red_neuronal/`** — cinco familias de neuronas. Cada familia agrupa diez variantes de un mismo tipo de aprendizaje. En total, 50 clases principales.
2. **`seq2seq/`** — un codificador-decodificador basado en memoria. Recupera respuestas ya aceptadas en lugar de generar texto libre.

El número 50 no es casual: el proyecto lo usa como «50 neuronas» (5 capas × 10) en el conversor de pesos, en la consola de LucIA y en el servidor 3D. Este directorio es el origen de esas clases.

---

## 2. Objetivo principal

El objetivo es dar a LucIA un **sustrato neuronal propio y reproducible** para tres tareas:

1. **Evaluar.** Dada una entrada (un código, una respuesta, un vector de 31 o 50 dimensiones), producir una puntuación o una activación.
2. **Optimizar.** Ajustar pesos con diez familias de algoritmos: inicialización, refuerzo, aprendizaje supervisado y optimizadores de gradiente.
3. **Reutilizar decisiones.** Con `seq2seq`, devolver un refactor que ya se aprobó para una petición equivalente.

### 2.1 Flujo típico

El consumidor principal, `ConversorRespuestaPesos` de `STM_BKCH`, sigue este camino:

```
texto → SimpleEncoder (hash → 50 dimensiones)
      → 50 pesos (5 capas × 10 neuronas)
      → activación y deriva acumulada
      → pesos persistidos en PSNRL
```

En `STM_RFPRMN` el flujo es otro:

```
expediente + candidato (31 dimensiones)
      → NeuralNetworkOptimizer (RF_SL1_4)
      → nota de calidad
      → decisión de aplicar o no el refactor
```

Y en `seq2seq`:

```
petición → codificador (feature hashing) → memoria de pares
      → decodificador (coseno) → respuesta aceptada o negativa
```

### 2.2 Qué no es

- No es un servicio ni un proceso. Es una biblioteca que se importa.
- No entrena un transformer. Con numpy y sin corpus masivo, el proyecto eligió optimizadores y memoria.
- No guarda estado por sí sola. Los pesos los persisten los llamadores (PSNRL, `.modelos/`, JSON).
- No sustituye a Ollama. Los modelos de lenguaje generan texto; esta red evalúa y ajusta.
- No es la copia única: hay copias en `Refactorizacion/` y en `lucia3D/` (§8, P2).

---

## 3. Mapa del directorio

```
LC_STM/
├── __init__.py                 Solo un docstring (2 líneas)
├── red_neuronal/               Sin __init__.py (paquete de espacio de nombres)
│   ├── ENRN/                   Neuronas de entrada (11 archivos)
│   ├── RF_EN/                  Neuronas de refuerzo (12 archivos)
│   ├── RF_SL/                  Sin __init__.py
│   │   └── RFSL1/              Neuronas de aprendizaje supervisado (12)
│   ├── RNP/                    Optimizadores de pesos (12)
│   └── SLRN/                   Optimizadores supervisados + voz (13)
└── seq2seq/                    Codificador-decodificador de memoria (9)
```

| Dato | Valor |
|---|---|
| Archivos `.py` | 70 (69 módulos + el `__init__.py` raíz) |
| Líneas de código | 23.343 |
| Peso en disco | 1,3 MB |
| Familias de neuronas | 5 |
| Clases principales | 50 (10 por familia) |
| Archivos versionados | 70 |
| README previo | No existe |

La mayoría de los módulos de `red_neuronal/` tiene entre 350 y 450 líneas. El mayor es `SLRN/procesador_voz_neuronal.py`, con 450.

---

## 4. Las cinco familias

Cada familia sigue el mismo patrón: una base común, diez clases numeradas y un módulo `__init__.py` que las reúne. La base define `inicializar_pesos`, `forward` y, según la familia, `backward` o `train_step`.

| Familia | Papel | Algoritmos | Versión |
|---|---|---|---|
| `ENRN` | Neuronas de entrada | 10 tipos de inicialización y activación | 1.1.0 |
| `RF_EN` | Aprendizaje por refuerzo | Q-Learning, Policy Gradient, Actor-Critic, DQN, A3C, PPO, SAC, TD3, Rainbow DQN, IMPALA | Sin declarar |
| `RF_SL/RFSL1` | Aprendizaje supervisado | Gradient Boosting, SVM, Random Forest, red neuronal, árbol, Naive Bayes, KNN, regresión logística, regresión lineal, integrado | Sin declarar |
| `RNP` | Optimización de pesos | AdamW, RAdam, Lookahead, NAdam, LAMB, AdaBelief, Lion, SAM/ASAM, SWATS+Muon, integrado | 0.9.1 |
| `SLRN` | Optimizadores supervisados y voz | Backprop, SGD, RMSprop, AdaGrad, AdaDelta, AdamW, Adamax, AMSGrad, AdaBound, integrado | 2026.1.0 |

### 4.1 ENRN — entrada

Diez tipos de neurona: básica, Xavier, LeCun, normalizada, regularizada, dropout, batch norm, ReLU, tanh y sigmoid. El paquete expone `crear_neurona`, `normalizar_datos`, `forward_en_cascada`, `guardar_red`, `clip_global` y `salud`.

**Aviso importante:** el archivo `ENRN/__init__.py` define estas funciones **dos veces**. La segunda definición es un bloque de plantillas vacías al final del archivo. Por eso las funciones públicas devuelven `None`. Está detallado en §8, P1.

### 4.2 RF_EN — refuerzo

Diez neuronas de aprendizaje por refuerzo. Importan `numpy`, `math`, `hashlib`, `pickle` y `deque`. La base `NeuronaRefuerzoBase` guarda pesos, sesgo, historial de activaciones y gradientes. El paquete ofrece diez clases y utilidades como recompensa descontada, GAE y normalización de recompensas.

Consumidor directo: `SBSTM/SistemasLC/STM_SBTM_3/subsistema_neural.py` instancia `NeuronaRefuerzoQLearning`; `STM_BKCH` instancia otra para el conversor de pesos.

### 4.3 RF_SL/RFSL1 — supervisado clásico

Diez «neuronas» que en realidad son **optimizadores de modelos supervisados**. Cada clase envuelve un algoritmo: boosting, SVM, bosque, red neuronal, árbol, Naive Bayes, KNN y tres regresiones.

`RFSL1` importa las diez clases y define `NeuronaMemoriaBase` y `ModelRegistry`. `RF_SL` no tiene `__init__.py`; solo existe el subpaquete `RFSL1`.

Consumidor directo: `STM_RFPRMN` usa `RF_SL1_4.NeuralNetworkOptimizer` para puntuar candidatos de refactor.

### 4.4 RNP — optimizadores de pesos

Paquete con registro y carga perezosa. Cada optimizador se puede crear por alias (`adamw`, `radam`, `lookahead`, `nadam`, `lamb`, `adabelief`, `lion`, `sam`, `swats`, `integrated`). Expone `RNPRegistry`, `RNPFactory` y `RNPBenchmark`, y métodos `list_all`, `probe_all` y `list_keys`.

Es la familia con mejor documentación interna: el `__init__.py` describe cada algoritmo en el encabezado.

### 4.5 SLRN — optimizadores y voz

Dos piezas en un mismo paquete:

1. **Diez optimizadores** (de backprop a AdamBound, más un meta-ensamble). Versión `2026.1.0`.
2. **`procesador_voz_neuronal.py`**: procesador de voz de 450 líneas. Descarga voces Piper ONNX desde Hugging Face, adapta el texto a un registro oral y sintetiza. Lo usa `SBSTM/SistemasLC/STM_SBTM_3/voice_engine.py`.

La parte de voz **necesita red y modelos locales** la primera vez. El resto del paquete funciona sin red.

### 4.6 Cómo se relacionan las familias

No forman una red conectada en serie. Son bibliotecas independientes que el llamador combina. El nombre «50 neuronas» describe el modelo que usa el conversor de pesos (5 capas × 10), no una red con 50 instancias vivas.

En `ConversorRespuestaPesos`, por ejemplo, hay 50 entradas con **un peso escalar** cada una, y solo se instancian dos clases reales (una de `RF_EN` y una de `RF_SL`). Los demás pesos son un vector de estado. Es una decisión de diseño, no un fallo, pero conviene saberlo antes de leer el código.

---

## 5. El subsistema seq2seq

Ocho módulos, 1.0.0, solo numpy:

| Módulo | Papel |
|---|---|
| `tokenizador.py` | Tokens de código y lenguaje con expresiones regulares |
| `vectorizador.py` | Feature hashing de tokens y similitud por coseno |
| `codificador.py` | Petición → vector normalizado |
| `decodificador.py` | Vector → vecino más cercano en la memoria |
| `memoria.py` | Pares petición→respuesta con persistencia JSON |
| `generador.py` | Fachada: `aprender`, `generar`, `guardar`, `estado` |
| `puente_rn.py` | `NeuronaSeq2Seq`, mismo protocolo que las demás familias |
| `_base.py` | Configuración, error y resultado |

**Cómo genera:** no inventa. Codifica la petición, busca el par más parecido y devuelve su respuesta si supera el umbral. Si no, se niega. Es recuperación guiada por similitud.

Valores por defecto comprobados: 256 dimensiones, umbral 0,86. La memoria arranca con 0 pares si el archivo no existe.

---

## 6. Dependencias y consumidores

### 6.1 Dependencias

- **Obligatoria:** `numpy`.
- **Opcional:** modelos de voz Piper ONNX y red para descargarlos (solo `procesador_voz_neuronal`).
- No usa `torch`, `scipy` ni frameworks de aprendizaje.
- Todo el código compila con el Python 3.15.2 del taller.

### 6.2 Quién lo usa

| Consumidor | Qué importa | Para qué |
|---|---|---|
| `STM_BKCH/stm_bkch1/compat_local.py` | `RF_EN.RFEN1_RN_1`, `RF_SL.RFSL1.RF_SL1_1` | Conversor de 50 pesos y deriva |
| `SBSTM/SistemasLC/STM_SBTM_3/subsistema_neural.py` | ENRN, RF_EN, RF_SL | Entrenador de pesos en runtime |
| `SBSTM/SistemasLC/STM_SBTM_3/voice_engine.py` | `SLRN.procesador_voz_neuronal` | Voz neuronal local |
| `STM_RFC/STM_RFPRMN` | `RFSL1.RF_SL1_4`, `LC_STM.seq2seq` | Calidad de refactors y memoria |
| `STMGNRL/mainLCSTM.py` | Nombres y descripciones | Consola de LucIA |
| `lucia3D/.../red_neuronal3D/red_neuronal` | Copia propia | Servidor 3D |

Los imports usan `from LC_STM.red_neuronal...`, así que `TLLDCD/src` debe estar en `sys.path`. El taller lo añade en `pytest.ini` y en los lanzadores.

---

## 7. Estado verificado

Comprobado el 2026-12-13.

| Elemento | Estado | Dato |
|---|---|---|
| Sintaxis de todo el paquete | OK | `compileall LC_STM` termina bien |
| Import de `ENRN` | Parcial | Importa, pero `salud()`, `info_paquete()` y `listar_tipos()` devuelven `None` |
| Import de `RF_EN` | OK | 11 clases `NeuronaRefuerzo*`; sin `__version__` |
| Import de `RFSL1` | OK | 10 clases `*Optimizer`; sin `__version__` |
| Import de `RNP` | OK | Registro y API de fábrica disponibles |
| Import de `SLRN` | OK | Versión 2026.1.0, 10 optimizadores |
| `seq2seq` | OK | `health_check` responde `ok: True`, 256 dims, 0 pares |
| Pruebas del árbol que citan `LC_STM` | 2 archivos | `test_regresion.py` y `test_voz_lucia.py` |
| `test_regresion.py` | 10 pasan, 1 falla | El fallo es ajeno: BOM en un archivo dentro de `VSC#/.../v2.9.7.exe/` |
| `test_voz_lucia.py` | 0 pruebas | No colecciona ninguna prueba |

No se ejecutaron entrenamientos largos ni descargas de modelos de voz.

---

## 8. Problemas observados

Son hechos comprobados, no una lista de deseos. La corrección queda fuera de este documento.

### P1 — `ENRN/__init__.py` tiene las funciones duplicadas y la segunda copia está vacía

**Hecho.** Siete funciones (`crear_neurona`, `normalizar_datos`, `listar_tipos`, `salud`, `info_paquete`, `guardar_red`, `benchmark_neurona`) están definidas dos veces. La segunda copia, al final del archivo (desde la línea 336), son plantillas con `pass`. Además aparecen `class NeuronaEntradaTanh: pass` y `class NeuronaEntradaSigmoid: pass`.

**Comprobado al ejecutar:** `ENRN.salud()` devuelve `None`, `info_paquete()` devuelve `None`, `listar_tipos()` devuelve `None` y `crear_neurona` acepta un solo argumento.

**Efecto.** El diagnóstico del paquete no funciona. Las clases `EN1..EN10` sí se cargan al final, así que las neuronas reales siguen disponibles. El último commit que tocó el archivo es `cbe83bf4`.

**Acción sugerida.** Borrar el bloque de plantillas del final y dejar una sola definición de cada función. Añadir una prueba que llame a `salud()` y espere un diccionario.

### P2 — Hay tres copias de la red y no son iguales

**Hecho.** `diff -rq` encuentra diferencias en `ENRN/EN1..EN10` entre esta carpeta y `Refactorizacion/src/LC_STM/RedNeuronal`, y una diferencia en `procesador_voz_neuronal.py` con `lucia3D/.../red_neuronal3D/red_neuronal`. La copia de `Refactorizacion` pesa 2,8 MB y añade `CELEBRO`; la de `lucia3D` pesa 1,2 MB.

**Efecto.** Un cambio en la copia equivocada no llega al producto. Los imports resuelven a `TLLDCD/src`, que es la copia que usa `SBSTM`.

**Acción sugerida.** Declarar `TLLDCD/src/LC_STM` como única fuente. Marcar las otras como instantáneas históricas o eliminarlas.

### P3 — Faltan `__init__.py` en dos paquetes

**Hecho.** `red_neuronal/` y `RF_SL/` no tienen `__init__.py`. Funcionan como paquetes de espacio de nombres (PEP 420).

**Efecto.** Los imports funcionan, pero el empaquetado, algunas herramientas y los `import *` se comportan de forma distinta. `RF_SL/__init__.py` no existe, aunque la documentación habla de «la familia RF_SL».

**Acción sugerida.** Añadir `__init__.py` vacíos o con la documentación de cada familia.

### P4 — Versiones dispersas y a veces ausentes

**Hecho.** ENRN 1.1.0, RNP 0.9.1, SLRN 2026.1.0, seq2seq 1.0.0. `RF_EN` y `RFSL1` no declaran versión. `LC_STM/__init__.py` no declara nada.

**Efecto.** No se puede decir qué versión de la red se está usando ni comparar dos copias.

**Acción sugerida.** Una versión por familia y un `__version__` agregado en `LC_STM`.

### P5 — Familias que se solapan

**Hecho.** `RF_SL` y `SLRN` son dos paquetes de aprendizaje supervisado. `RF_SL1_4` y `SLRN` incluyen ambos un `NeuralNetworkOptimizer`/red. `RNP` y `SLRN` incluyen ambos un `AdamWOptimizer`.

**Efecto.** Quien empieza no sabe cuál usar para un caso nuevo. El código repite concepts con nombres iguales en paquetes distintos.

**Acción sugerida.** Documentar en una tabla qué familia se usa para qué. No hace falta fusionarlas.

### P6 — Las pruebas apenas tocan la red

**Hecho.** Solo dos archivos de prueba citan `LC_STM`. `test_regresion.py` comprueba que las familias importan y que `SLRN` no tiene imports rotos; se ejecutó y dio **10 pasan, 1 falla**. El fallo no es de `LC_STM`: un archivo dentro de `VSC#/.../DAOLCDMWoldVirtualP2P3Dv2.9.7.exe/fuentes_devdao/` empieza con BOM. `test_voz_lucia.py` no colecciona ninguna prueba.

**Efecto.** Nadie comprueba la matemática de las 50 clases ni el diagnóstico de ENRN. La suite da una falsa cobertura.

**Acción sugerida.** Añadir pruebas de `forward`, `backward` y `salud` por familia, sin red. Excluir del test de sintaxis las carpetas de `.exe` extraídos.

### P7 — El procesador de voz depende de red y de una ruta relativa

**Hecho.** `procesador_voz_neuronal.py` calcula `parents[3]` para llegar a `src` y descarga voces ONNX de Hugging Face. No hay documento que explique la política de modelos ni el respaldo sin red.

**Efecto.** La primera ejecución sin Internet falla. Si la carpeta se mueve, la ruta de modelos deja de resolver.

**Acción sugerida.** Leer la ruta de una variable de entorno, con respaldo al layout, y documentar el modo sin red.

### P8 — Sin declaración de dependencias ni empaquetado

**Hecho.** No hay `pyproject.toml` ni `requirements.txt` dentro de `LC_STM`. `numpy` se importa sin declarar versión mínima.

**Efecto.** La red no se puede instalar ni probar fuera del taller.

**Acción sugerida.** Añadir un `pyproject.toml` mínimo con `numpy` y la entrada del paquete.

---

## 9. Reglas de uso

1. **Importa desde `TLLDCD/src`.** El paquete no se instala. Añade `src` a `sys.path` o usa el `pytest.ini` del taller.
2. **Usa `numpy`.** No añadas `torch`, `scipy` ni frameworks nuevos. La red se diseñó sin ellos.
3. **No cambies la firma de `forward`.** Los consumidores llaman `forward(entrada)` y esperan un `numpy.ndarray`.
4. **No persistas estado dentro de `LC_STM`.** Los pesos van a `PSNRL` o a `.modelos/`. El paquete no crea carpetas.
5. **Trata esta copia como la canónica.** No edites `Refactorizacion/` ni `red_neuronal3D/` para arreglar un fallo de la red.
6. **No ejecutes la voz en pruebas automáticas.** Descarga modelos y necesita red.

---

## 10. Verificación rápida

Desde `TLLDCD/src`:

```bash
export PYTHONPYCACHEPREFIX=/tmp/wvp_pycache

# 1. Sintaxis de todo el paquete
../../.dev/.python/python.exe -m compileall -q LC_STM

# 2. Import de las cinco familias
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); import importlib; [importlib.import_module(f'LC_STM.red_neuronal.{f}') for f in ('ENRN','RF_EN','RF_SL.RFSL1','RNP','SLRN')]; print('familias OK')"

# 3. Salud de seq2seq
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); import LC_STM.seq2seq as s; print(s.health_check())"

# 4. Prueba de regresión del árbol (11 pruebas)
../../.dev/.python/python.exe -m pytest tests/STM_test2/test_regresion.py -q -c ../../.dev/pytest.ini -p no:cacheprovider
```

Resultado esperado: compila, las familias importan, `health_check` da `ok: True` y la regresión da **10 pasan, 1 fallo ajeno** (BOM dentro de un `.exe` extraído) hasta que se corrija el filtro de esa prueba.

**No** uses `LC_STM.red_neuronal.ENRN.salud()` como señal de salud: hoy devuelve `None` por P1.

---

## 11. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Recuento | `find -name '*.py'` | 70 archivos, 23.343 líneas, 1,3 MB |
| Versionados | `git ls-files LC_STM` | 70 archivos |
| Sintaxis | `python -m compileall -q LC_STM` | Compila sin errores |
| ENRN | `salud()`, `info_paquete()`, `listar_tipos()` | Los tres devuelven `None` |
| Firmas ENRN | `crear_neurona.__code__.co_argcount` | 1 (la plantilla sustituye a la real) |
| RF_EN | import + recuento | 11 clases, sin `__version__` |
| RFSL1 | import + recuento | 10 optimizadores, sin `__version__` |
| RNP | `RNPRegistry` | API presente |
| SLRN | import | 2026.1.0, 10 optimizadores |
| seq2seq | `health_check()` | `ok: True`, 256 dims, 0 pares, umbral 0,86 |
| Regresión | `pytest tests/STM_test2/test_regresion.py` | 10 pasan, 1 falla (BOM ajeno) |
| Voz | `pytest tests/STM_test3/test_voz_lucia.py --collect-only` | 0 pruebas |
| Copias | `diff -rq` | Diferencias en `ENRN` y en el procesador de voz |

Se limpiaron los `__pycache__` creados durante la comprobación. No se modificó ningún archivo de código.

---

## 12. Decisiones abiertas

1. **¿Se arregla ENRN o se reescribe el `__init__.py`?** El bloque de plantillas ocupa unas 90 líneas y rompe la API pública.
2. **¿Se eliminan las copias de `Refactorizacion` y `lucia3D`?** Hoy divergen y confunden.
3. **¿`RF_SL` y `SLRN` se mantienen separados?** Tienen funciones solapadas.
4. **¿La voz neuronal es parte de la red o del motor de voz?** Hoy vive en `SLRN`, pero depende de `SBSTM` y de modelos externos.
5. **¿Se empaqueta `LC_STM` con `pyproject.toml`?** Es la vía para usarlo fuera del taller.

---

*INFO.md v1.0 · 2026-12-13 · Basado en lectura del código y ejecución de comprobaciones. Los datos se reproducen con los comandos de §10.*
