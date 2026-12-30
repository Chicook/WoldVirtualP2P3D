# INFO.md — `STM_CH/STM_herramientas`: rutas y ciclo de vida del runtime

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_CH/STM_herramientas`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** qué es, para qué sirve y cómo está construido por dentro.
> **Método:** lectura del código, ejecución de pruebas y validación de rutas el 2026-12-13. Registro en §13.
> **Este documento no cambia el código.** Describe lo que hay.

---

## Índice

1. [Resumen](#1-resumen)
2. [Objetivo principal](#2-objetivo-principal)
3. [Qué no es](#3-qué-no-es)
4. [Mapa del directorio](#4-mapa-del-directorio)
5. [Arquitectura](#5-arquitectura)
6. [Flujo de uso](#6-flujo-de-uso)
7. [Datos y contención](#7-datos-y-contención)
8. [API y consumidores](#8-api-y-consumidores)
9. [Pruebas](#9-pruebas)
10. [Estado verificado](#10-estado-verificado)
11. [Riesgos observados](#11-riesgos-observados)
12. [Reglas de uso](#12-reglas-de-uso)
13. [Cómo verificar](#13-cómo-verificar)
14. [Registro de verificación](#14-registro-de-verificación)
15. [Decisiones abiertas](#15-decisiones-abiertas)

---

## 1. Resumen

`STM_CH/STM_herramientas` es la **capa de rutas y limpieza del runtime** del taller. Tiene tres archivos y 296 líneas. No implementa lógica de negocio. Su trabajo es decir dónde viven los datos y qué se puede borrar sin destruir la sesión.

En una frase: **es el conserje del árbol**. Conoce las rutas, prepara las carpetas, limpia cachés y protege el ledger y los pesos.

La pieza importante es la contención **H1**: separar la limpieza segura de cachés del borrado destructivo de datos. Después de H1, `limpiar()` ya no borra el ledger ni los pesos. El borrado real exige una llamada explícita a `borrar_datos_sesion_confirmado(confirmado=True)`.

El directorio es pequeño, pero lo usan **13 archivos de código** de seis paquetes. Es una dependencia transversal.

---

## 2. Objetivo principal

### 2.1 Publicar las rutas canónicas

Reexporta las rutas que calcula `STM_HRTS/utils/add_utils/rutas.py`:

- raíces del repositorio (`SRC_DIR`, `TLLDCD_DIR`, `CONTRRF_DIR`);
- paquete `STM_CH` y su carpeta de datos `PSNRL`;
- ledger de la blockchain;
- caché de modelos gratuitos de OpenRouter;
- caché de Python y de Ruff.

Los consumidores importan siempre desde aquí:

```python
from STM_CH.STM_herramientas.rutas import PSNRL_DIR, LEDGER_PATH
```

Así el resto del sistema no reconstruye rutas con `Path(__file__).parent...`.

### 2.2 Preparar el runtime

`inicializar()` hace tres cosas:

1. Crea `STM_CH/PSNRL` si no existe.
2. Crea la carpeta de caché de bytecode.
3. Redirige `sys.pycache_prefix` y `RUFF_CACHE_DIR` a las carpetas centralizadas del taller.

Se llama al arrancar el sistema, desde `STMGNRL/SistemaGeneral/_imports.py`.

### 2.3 Limpiar sin destruir

`limpiar_solo_cache()` y su alias `limpiar()` borran:

- todos los `__pycache__` bajo `src/`;
- las cachés de Ruff que no sean la canónica;
- la caché de OpenRouter (`openrouter_free_cache.json`).

No tocan el ledger ni `PSNRL`. Ese es el criterio H1.

### 2.4 Permitir un borrado destructivo controlado

`borrar_datos_sesion_confirmado(confirmado=False)` es la única vía para borrar el ledger y el contenido de `PSNRL`. Sin `confirmado=True`, rechaza la operación y devuelve un error visible.

### 2.5 Validar el mapa de rutas

`rutas_json.py` carga `src/Rutas.json` y comprueba que las rutas declaradas existan. Es la validación que se puede ejecutar antes de publicar o mover el árbol.

---

## 3. Qué no es

- **No es el registro canónico.** El registro real es `STM_HRTS/utils/add_utils/rutas.py`. Este paquete reexporta sus valores.
- **No es un paquete de utilidades generales.** Solo rutas, inicialización, limpieza y validación del JSON.
- **No es una herramienta de borrado seguro.** Comprueba el flag `confirmado`, pero no verifica un backup. El llamador debe hacerlo.
- **No es una API de alto nivel.** No arranca la blockchain, no carga modelos y no habla con IPFS.
- **No tiene versión propia.** El mapa que valida (`Rutas.json`) declara la versión 2026.3.1.

---

## 4. Mapa del directorio

### 4.1 Árbol

```
STM_CH/
├── __init__.py                 Añade STM_herramientas a __path__ (8 líneas)
├── PSNRL/                      Datos de sesión (hoy vacío)
├── blockchain_ledger.json      Ledger local (23 KB)
└── STM_herramientas/
    ├── __init__.py             Vacío (0 bytes)
    ├── rutas.py                189 líneas: rutas, inicializar, limpiar, borrar
    └── rutas_json.py           107 líneas: cargar, resolver, validar Rutas.json
```

### 4.2 Números reales

| Dato | Valor |
|---|---|
| Archivos Python | 3 |
| Líneas de código | 296 |
| Peso en disco | 16 KB |
| Archivos versionados | 3 |
| Archivos sin seguimiento | 0 antes de este INFO |
| Funciones públicas | 9 |
| Consumidores de código | 13 archivos |
| Archivos que mencionan el paquete | 47 |
| Rutas revisadas por `rutas_json.validar()` | 98 |
| Rutas validadas por el validador oficial | 111 |
| Último commit del directorio | `4b061f9a`, 2026-11-15 |

### 4.3 Reparto de líneas

| Archivo | Líneas | Papel |
|---|---:|---|
| `rutas.py` | 189 | Constantes, inicialización, limpieza y borrado |
| `rutas_json.py` | 107 | Carga, resolución y validación del JSON |
| `__init__.py` | 0 | Marcador de paquete; sin API propia |

---

## 5. Arquitectura

### 5.1 Tres capas para una sola ruta

```
src/Rutas.json
      │  declara rutas relativas
      ▼
STM_HRTS/utils/add_utils/rutas.py
      │  calcula raíces y aplica el JSON
      ▼
STM_CH/STM_herramientas/rutas.py
      │  reexporta y añade el ciclo de vida
      ▼
consumidores (SBSTM, STM_BKCH, STMGNRL, STM_IA, STM_JSON, tests)
```

**Capa 1 — `Rutas.json`.** Archivo de 187 líneas con raíces, subsistemas, archivos, runtime y `pythonpath`. Todas las rutas son relativas a la carpeta del JSON (`src/`).

**Capa 2 — `STM_HRTS.rutas`.** Calcula las raíces subiendo directorios desde su propio archivo. Después intenta sobrescribir los valores con `Rutas.json`. Si el JSON falla, conserva los valores calculados. Publica `RAICES`, `RUTAS_CLAVE` y funciones de verificación.

**Capa 3 — `STM_CH.rutas`.** Importa nueve nombres de la capa 2 y los reexporta. Añade `inicializar`, `limpiar`, `limpiar_solo_cache` y `borrar_datos_sesion_confirmado`.

**Consecuencia:** una ruta puede llegar por dos caminos: el cálculo desde `__file__` o el valor del JSON. El JSON tiene prioridad cuando existe y la clave es válida.

### 5.2 `rutas.py`: API y comportamiento

Constantes reexportadas:

| Nombre | Valor actual |
|---|---|
| `SRC_DIR` | `.../TLLDCD/src` |
| `TLLDCD_DIR` | `.../TLLDCD` |
| `CONTRRF_DIR` | `.../CONTRRF` |
| `STM_CH_DIR` | `.../src/STM_CH` |
| `PYCACHE_DIR` | `.../CONTRUCCION/.dev/pycache` |
| `PSNRL_DIR` | `.../src/STM_CH/PSNRL` |
| `LEDGER_PATH` | `.../src/STM_CH/blockchain_ledger.json` |
| `CACHE_IAFREE` | `.../src/STM_CH/openrouter_free_cache.json` |
| `RUFF_CACHE_CANON` | `.../CONTRUCCION/.dev/.ruff_cache` |

Funciones:

| Función | Efecto | Destructiva |
|---|---|---|
| `inicializar()` | Crea PSNRL y pycache; fija variables de entorno | No |
| `limpiar_solo_cache()` | Borra `__pycache__`, Ruff y caché IAFREE | No toca datos |
| `limpiar()` | Alias de `limpiar_solo_cache()` | No toca datos |
| `borrar_datos_sesion_confirmado()` | Borra ledger y contenido de PSNRL | Sí, con `confirmado=True` |

**`inicializar()`** tiene efectos globales: cambia `sys.pycache_prefix` y `RUFF_CACHE_DIR` para todo el proceso. Si `CONTRUCCION/.dev` no existe, `PYCACHE_DIR` cae a `src/STM_CH/pycache`.

**`limpiar_solo_cache()`** recorre el árbol de `src/` y borra cada `__pycache__`. También borra `.ruff_cache` en `CONTRRF`, `TLLDCD` y `src`, salvo la canónica de `.dev`. Devuelve `{"borrados": n, "errores": []}`.

**`borrar_datos_sesion_confirmado()`**:

- con `confirmado=False`: devuelve `ok=False`, `rechazado=True`, `borrados=0`;
- con `confirmado=True`: borra el archivo del ledger y **todo el contenido** de `PSNRL`, sin borrar la carpeta.

No comprueba que exista un backup. El docstring dice que el llamador debe verificar CID, pin y descarga de prueba, pero el código solo mira el flag.

### 5.3 `rutas_json.py`: cargar, resolver, validar

| Función | Qué hace |
|---|---|
| `cargar(forzar=False)` | Lee `Rutas.json` y lo cachea en memoria |
| `resolver(valor, base=None)` | Convierte una ruta relativa en absoluta |
| `obtener(clave)` | Resuelve una clave con puntos, por ejemplo `archivos.mainLCSTM` |
| `validar(incluir_runtime=False)` | Comprueba que existan las rutas de código |
| `main()` | Ejecuta la validación y devuelve 0 o 1 |

**Carga:** `RUTAS_JSON = Path(__file__).resolve().parents[2] / "Rutas.json"`. Desde `STM_CH/STM_herramientas`, `parents[2]` es `src`. El archivo existe.

**Resolución:** si la ruta es absoluta, la devuelve tal cual. Si es relativa, la une a la carpeta del JSON. El campo `"base"` del JSON no se lee.

**Validación:** recorre raíces, subsistemas, archivos y `pythonpath`. Omite dos claves opcionales: `subsistemas.SBSTM.secciones.tts_models` y `subsistemas.STM_CH.secciones.pycache`.

**Límite comprobado:** `incluir_runtime=True` no cambia nada. El recorrido solo acepta cadenas cuyo prefijo empiece por `raices`, `subsistemas`, `archivos` o `pythonpath`. Las claves `runtime.*` nunca se recorren. La validación revisa 98 rutas con y sin el flag, y ninguna es de runtime.

### 5.4 El alias de `STM_CH`

`STM_CH/__init__.py` antepone `STM_herramientas` a `__path__`. Eso permite que funcionen las dos formas históricas:

```python
from STM_CH.STM_herramientas.rutas import PSNRL_DIR
from STM_CH.rutas import PSNRL_DIR
```

Es el mismo patrón que usan `SBSTM` y `SistemasLC`. La carpeta `STM_herramientas` conserva el nombre de la sección oficial, pero `STM_CH.rutas` sigue siendo válido.

El `__init__.py` de `STM_herramientas` está vacío. El paquete no publica nada por sí mismo; hay que importar el submódulo.

### 5.5 Diagrama de dependencias

```
             ┌───────────────────────────┐
             │  src/Rutas.json (v2026.3.1)│
             └─────────────┬─────────────┘
                           │ opcional
             ┌─────────────▼─────────────┐
             │ STM_HRTS/utils/add_utils/ │
             │ rutas.py                  │
             └─────────────┬─────────────┘
                           │ reexporta
             ┌─────────────▼─────────────┐
             │ STM_CH/STM_herramientas/  │
             │ rutas.py · rutas_json.py  │
             └──┬──────┬──────┬──────┬───┘
                │      │      │      │
          SBSTM  STM_BKCH  STMGNRL  STM_IA / STM_JSON
```

La dependencia es bidireccional en un punto: `STM_HRTS.rutas` importa `STM_CH.rutas_json` para leer el JSON, y `STM_CH.rutas` importa `STM_HRTS.rutas`. Funciona porque el import del JSON está dentro de `try/except` y va directo al submódulo. Es un acoplamiento delicado.

---

## 6. Flujo de uso

1. `STMGNRL/SistemaGeneral/_imports.py` importa `inicializar`.
2. `inicializar()` crea `PSNRL` y la caché de bytecode.
3. Los módulos importan `PSNRL_DIR`, `LEDGER_PATH` o `CACHE_IAFREE`.
4. SBSTM y `STM_BKCH` escriben pesos, memorias y ledger en esas rutas.
5. Al cerrar la sesión, `_imports.py` llama a `limpiar()`.
6. `limpiar()` borra solo cachés. El ledger y `PSNRL` quedan intactos.
7. Si hace falta borrar datos, el llamador debe verificar un backup y llamar a `borrar_datos_sesion_confirmado(confirmado=True)`.

---

## 7. Datos y contención

### 7.1 Qué hay hoy

| Ruta | Estado | Tamaño |
|---|---|---|
| `src/STM_CH/PSNRL` | Vacío | 0 archivos |
| `src/STM_CH/blockchain_ledger.json` | Presente | 23 KB |
| `src/STM_CH/openrouter_free_cache.json` | Ausente | — |
| `src/STM_CH/pycache` | No usado | La caché va a `.dev/pycache` |

### 7.2 El caso H1

H1 es un criterio de contención de datos. Antes, `limpiar()` podía borrar el ledger y los pesos. Ahora:

- `limpiar()` es un alias seguro;
- el borrado real está en una función aparte;
- la función rechaza la llamada sin `confirmado=True`;
- las pruebas H1 comprueban que el cierre normal no borra el ledger ni `PSNRL`.

**Límite:** la función no verifica el backup. Si un llamador pasa `confirmado=True` sin haberlo comprobado, los datos se pierden.

### 7.3 Copia heredada de PSNRL

Hay una segunda carpeta `SBSTM/STM_CH/PSNRL` con 26 archivos y 112 KB. No aparece en `Rutas.json`: la ruta canónica es `src/STM_CH/PSNRL`, que hoy está vacía. Es una copia heredada de la etapa anterior. El sistema actual no la usa a través de estas rutas.

---

## 8. API y consumidores

### 8.1 API pública

```python
from STM_CH.STM_herramientas.rutas import (
    SRC_DIR, TLLDCD_DIR, CONTRRF_DIR, STM_CH_DIR,
    PYCACHE_DIR, PSNRL_DIR, LEDGER_PATH, CACHE_IAFREE,
    RUFF_CACHE_CANON,
    inicializar, limpiar, limpiar_solo_cache,
    borrar_datos_sesion_confirmado,
)
```

`rutas.__all__` declara esos 13 nombres.

```python
from STM_CH.STM_herramientas.rutas_json import cargar, resolver, obtener, validar
```

### 8.2 Consumidores de código

| Consumidor | Qué importa |
|---|---|
| `SBSTM/STM_SBTM_1/__init__.py` | `PSNRL_DIR`, `LEDGER_PATH` |
| `SBSTM/STM_SBTM_1/IAFREE.py` | `CACHE_IAFREE` |
| `SBSTM/STM_SBTM_1/autodiagnostico.py` | `PSNRL_DIR` |
| `SBSTM/STM_SBTM_2/memoria_sesion.py` | `PSNRL_DIR` |
| `SBSTM/STM_SBTM_2/perfil.py` | `PSNRL_DIR` |
| `SBSTM/STM_SBTM_2/SNSBSTNPRB.py` | `PSNRL_DIR` |
| `STM_BKCH/stm_bkch1/BKSVCB.py` | `PSNRL_DIR`, `LEDGER_PATH` |
| `STM_BKCH/stm_bkch1/compat_local.py` | `PSNRL_DIR` |
| `STM_BKCH/stm_bkch1/servidor_oficial.py` | `PSNRL_DIR`, `LEDGER_PATH` |
| `STMGNRL/SistemaGeneral/_imports.py` | `inicializar`, `limpiar` |
| `STM_IA/.../IALOCAL/gestor.py` | `STM_CH_DIR` |
| `STM_JSON/STM_LC/registro_json.py` | `STM_CH_DIR` |
| `STM_HRTS/utils/add_utils/rutas.py` | `rutas_json` |

Además, 5 archivos de pruebas y una copia archivada en `VSC#/.../VISTA_PREVIA_P2P_CADENA_v2.9.7_base/` mencionan el paquete. El recuento total de archivos que lo mencionan es 47.

---

## 9. Pruebas

### 9.1 Resultado

Ejecuté dos archivos que cubren este módulo:

- `tests/STM_test1/test_h1_contencion.py`
- `tests/STM_test2/test_hrts_rutas.py`

Resultado: **25 pasan, 2 fallan**.

| Fallo | Causa | ¿Es del módulo? |
|---|---|---|
| `test_pytest_cache_vive_en_stm_hrts` | Existe `src/.pytest_cache` | No. Es un residuo de una ejecución anterior |
| `test_h1_fixtures_sinteticos_sin_secretos_reales` | `XPASS(strict)` | No. El test se marca `xfail` estricto y ahora pasa |

**Comprobación del primer fallo:** moví `src/.pytest_cache` a una carpeta temporal, ejecuté la prueba y pasó (`1 passed`). Después restauré la carpeta. El código de la prueba exige que no haya caché en `src/`; la caché aparece cuando se ejecuta pytest sin la configuración central.

**Comprobación del segundo fallo:** el test tiene dos decoradores `xfail`, uno estricto. El contenido ya no tiene secretos, así que pasa y el marcador estricto lo convierte en fallo. Es un defecto del test, no del módulo.

### 9.2 Pruebas H1 relevantes

- `test_h1_limpiar_no_toca_ledger`: crea un ledger y un peso temporales, llama a `limpiar()` y comprueba que siguen existiendo.
- `test_h1_borrar_datos_rechazado_sin_confirmado`: llama con `confirmado=False` y comprueba el rechazo.
- `test_stm_ch_delega_en_stm_hrts`: compara nueve constantes con las de `STM_HRTS`.

No ejecuté `borrar_datos_sesion_confirmado(confirmado=True)` porque borraría el ledger real y los datos de `PSNRL`.

### 9.3 Validación de rutas

| Comprobación | Resultado |
|---|---|
| `rutas_json.validar()` | 98 rutas revisadas, 0 faltan |
| `tests/validar_rutas_json.py` | 111 comprobaciones, 0 faltas obligatorias, 2 avisos |
| `STM_HRTS.rutas.verificar()` | 15 rutas clave, 0 faltan |

Los dos avisos son rutas de runtime que se generan al ejecutar:

- `../../CONTRUCCION/LCtrabajando`
- `STM_CH/openrouter_free_cache.json`

---

## 10. Estado verificado

| Elemento | Estado | Dato |
|---|---|---|
| Import del paquete | OK | `STM_CH.STM_herramientas.rutas` |
| Constantes | OK | Coinciden con `STM_HRTS.rutas` |
| `Rutas.json` | OK | Existe, versión 2026.3.1, 98 rutas válidas |
| `inicializar()` | No ejecutado | Evita crear carpetas reales en la revisión |
| `limpiar()` | Probado por test | No borra ledger ni PSNRL |
| Borrado destructivo | No ejecutado | Solo se probó el rechazo con `confirmado=False` |
| `PSNRL` canónico | Vacío | 0 archivos |
| Ledger | Presente | 23 KB |
| Copia `SBSTM/STM_CH/PSNRL` | Presente | 26 archivos, 112 KB, fuera del mapa |
| Pruebas | 25 pasan, 2 fallan | Un fallo es residuo; el otro es un `XPASS` estricto |
| Versionado | 3 archivos | Este INFO.md está sin commit |

No ejecuté el borrado real, no arranqué la blockchain y no llamé a `inicializar()`.

---

## 11. Riesgos observados

### R1 — El borrado destructivo no verifica el backup

**Hecho.** `borrar_datos_sesion_confirmado()` solo comprueba `confirmado=True`. El docstring exige un backup con CID real, pin confirmado y descarga de prueba, pero el código no lo comprueba.

**Por qué importa.** Un llamador puede pasar `True` por error y borrar el ledger y todo `PSNRL` sin posibilidad de restaurar.

**Acción.** Aceptar un objeto de backup verificado o una función de comprobación. Rechazar el borrado si no hay prueba de restauración. Hoy las pruebas solo cubren el rechazo.

### R2 — `validar(incluir_runtime=True)` no valida el runtime

**Hecho.** El recorrido ignora las claves `runtime.*`. El flag no cambia el número de rutas revisadas: 98 antes y después. `rutas_json.validar()` devuelve `ok=True` aunque falten `PSNRL`, `pycache` o la caché de IAFREE.

**Por qué importa.** Un informe en verde puede ocultar que el runtime no está preparado. El validador oficial sí revisa el runtime, pero solo como aviso.

**Acción.** Incluir `runtime` en `_iterar_rutas` y distinguir rutas obligatorias de rutas generadas.

### R3 — El campo `base` de `Rutas.json` no se usa

**Hecho.** El JSON declara `"base": "."`, pero `resolver()` siempre usa la carpeta del archivo. El parámetro `base` existe, pero nadie pasa el valor del JSON.

**Por qué importa.** Si alguien cambia `base` para mover el árbol, el cambio no tiene efecto y las rutas se resuelven contra otro sitio.

**Acción.** Leer y aplicar `base`, o eliminar el campo para no prometer algo que no se cumple.

### R4 — Dependencia circular entre `STM_CH` y `STM_HRTS`

**Hecho.** `STM_CH.rutas` importa `STM_HRTS.rutas`. `STM_HRTS.rutas` importa `STM_CH.rutas_json`. El segundo import está dentro de `try/except` y va directo al submódulo.

**Por qué importa.** Funciona hoy, pero un cambio en el orden de importación o un `import` nuevo puede crear un ciclo real. El fallback silencioso oculta el problema.

**Acción.** Mover `rutas_json` a un lugar neutral o cargar el JSON dentro de una función, no al importar.

### R5 — `__init__.py` vacío y alias implícito

**Hecho.** `STM_herramientas/__init__.py` tiene 0 bytes. `STM_CH/__init__.py` añade la carpeta a `__path__`, así que `STM_CH.rutas` y `STM_CH.STM_herramientas.rutas` son el mismo módulo.

**Por qué importa.** El paquete no declara su API. Las herramientas de análisis ven dos rutas para el mismo archivo. Un `from STM_CH import rutas` funciona por el alias, no por un export explícito.

**Acción.** Documentar el alias y añadir un `__all__` mínimo en `__init__.py`, o eliminar el alias cuando no queden consumidores.

### R6 — La limpieza tiene una rama muerta

**Hecho.** `limpiar_solo_cache()` hace `continue` si el objetivo es `PSNRL_DIR` y, justo después, comprueba `if objetivo in (PSNRL_DIR, PYCACHE_DIR)`. La segunda comprobación nunca puede ser cierta para `PSNRL`. `PYCACHE_DIR` tampoco está en la lista de objetivos.

**Por qué importa.** El código sugiere una protección especial que no se ejecuta. El resumen cuenta carpetas borradas, no archivos.

**Acción.** Quitar la rama muerta y contar archivos y carpetas por separado.

### R7 — El test de la caché depende del entorno

**Hecho.** `test_pytest_cache_vive_en_stm_hrts` falla si existe `src/.pytest_cache`. La carpeta aparece al ejecutar pytest sin la configuración central. Al moverla, la prueba pasa.

**Por qué importa.** La suite no es hermética: el resultado depende de residuos de ejecuciones anteriores.

**Acción.** Añadir `src/.pytest_cache` a `.gitignore` y borrarlo en la preparación de la suite. Ejecutar siempre con `-c .dev/pytest.ini` y `-p no:cacheprovider`.

### R8 — El test de fixtures tiene un `xfail` que ya no corresponde

**Hecho.** `test_h1_fixtures_sinteticos_sin_secretos_reales` tiene dos decoradores `xfail`, uno con `strict=True`. El test pasa, así que se reporta como `XPASS(strict)` y la suite falla.

**Por qué importa.** Una prueba que ya funciona sigue contando como fallo. Oculta el estado real de la suite.

**Acción.** Quitar el `xfail` estricto o convertir la prueba en una comprobación normal.

### R9 — Hay dos `PSNRL`

**Hecho.** La ruta canónica `src/STM_CH/PSNRL` está vacía. `SBSTM/STM_CH/PSNRL` tiene 26 archivos y 112 KB. Esa segunda carpeta no está en `Rutas.json`.

**Por qué importa.** Un lector puede creer que los pesos están en la ruta canónica. Una limpieza o un backup puede mirar la carpeta equivocada.

**Acción.** Decidir cuál es la buena. Migrar los datos o archivarlos. Eliminar la copia heredada.

### R10 — El mapa de rutas crece sin versión propia

**Hecho.** `Rutas.json` declara 98 rutas y el validador oficial hace 111 comprobaciones. No hay una versión del paquete `STM_herramientas`; solo la del JSON.

**Por qué importa.** Un cambio de ruta no tiene número de versión ni registro de compatibilidad.

**Acción.** Añadir una versión al paquete y registrar los cambios del mapa en un historial.

### R11 — La suite no es hermética en general

**Hecho.** Las pruebas H1 usan `tmp_path` y `monkeypatch`, pero otras pruebas del árbol escriben en `src/`. La caché de pytest es un ejemplo. La prueba de fixtures busca datos en una carpeta que puede no existir.

**Por qué importa.** El mismo commit puede pasar o fallar según lo que haya en disco.

**Acción.** Revisar las rutas de las pruebas y usar solo directorios temporales para el estado.

---

## 12. Reglas de uso

1. **Importa las rutas desde `STM_CH.STM_herramientas.rutas`.** No reconstruyas rutas con `Path(__file__)`.
2. **Llama a `inicializar()` una sola vez, al arrancar.** Cambia variables globales del proceso.
3. **Usa `limpiar()` al cerrar.** No borra datos.
4. **No llames a `borrar_datos_sesion_confirmado()` sin un backup probado.** El flag no es una prueba.
5. **No añadas rutas nuevas al código.** Decláralas en `Rutas.json` y valida con `tests/validar_rutas_json.py`.
6. **Mantén `Rutas.json` relativo a `src/`.** El campo `base` no se aplica.
7. **No ejecutes la suite sin `-c .dev/pytest.ini`.** Evitas cachés en `src/`.
8. **No versiones datos de sesión.** `PSNRL` y el ledger son estado local.

---

## 13. Cómo verificar

Desde `TLLDCD/src`:

```bash
export PYTHONPYCACHEPREFIX=/tmp/wvp_pycache

# 1. Importar y ver las rutas
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); from STM_CH.STM_herramientas.rutas import PSNRL_DIR, LEDGER_PATH; print(PSNRL_DIR); print(LEDGER_PATH)"

# 2. Validar Rutas.json
../../.dev/.python/python.exe tests/validar_rutas_json.py

# 3. Validar desde el módulo
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); from STM_CH.STM_herramientas.rutas_json import validar; print(validar())"

# 4. Rutas clave de STM_HRTS
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); from STM_HRTS.utils.add_utils import rutas; print(rutas.faltantes(rutas.verificar()))"

# 5. Pruebas H1 y de rutas
../../.dev/.python/python.exe -m pytest tests/STM_test1/test_h1_contencion.py tests/STM_test2/test_hrts_rutas.py -q -c ../../.dev/pytest.ini -p no:cacheprovider
```

Resultado esperado: 98 rutas válidas, 0 faltantes, 111 comprobaciones sin faltas obligatorias y 25 pruebas que pasan. Los dos fallos descritos en §9 dependen del entorno y del `xfail`.

---

## 14. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Archivos | `find . -type f` | 3 archivos, 296 líneas |
| Peso | `du -sh` | 16 KB |
| Versionados | `git ls-files .` | 3 archivos; INFO.md sin commit |
| Import | `from STM_CH.STM_herramientas import rutas` | OK |
| Constantes | Comparación con `STM_HRTS.rutas` | Coinciden |
| JSON | `rutas_json.validar()` | 98 revisadas, 0 faltan |
| Validador oficial | `tests/validar_rutas_json.py` | 111 comprobaciones, 0 faltas, 2 avisos |
| Rutas clave | `rutas.verificar()` | 15 revisadas, 0 faltan |
| Runtime | `incluir_runtime=True` | Sin efecto: 98 y 98, 0 claves runtime |
| Pruebas | `pytest` de dos archivos | 25 pasan, 2 fallan |
| Caché | Mover `src/.pytest_cache` y repetir | 1 pasa |
| Datos | `ls PSNRL`, `ls -lh ledger` | PSNRL vacío; ledger 23 KB |
| Copia heredada | `ls SBSTM/STM_CH/PSNRL` | 26 archivos, 112 KB |
| Commit | `git log -1` | `4b061f9a`, 2026-11-15 |

No llamé a `inicializar()`, no borré datos y no ejecuté el camino destructivo.

---

## 15. Decisiones abiertas

1. **¿Se verifica el backup dentro de la función destructiva?** Hoy solo se comprueba el flag.
2. **¿Se corrige `validar(incluir_runtime=True)`?** Hoy el runtime no se revisa.
3. **¿Se elimina el campo `base`?** Hoy se declara y no se usa.
4. **¿Se unifican los dos `PSNRL`?** La copia de `SBSTM` no está en el mapa.
5. **¿Se conserva el alias `STM_CH.rutas`?** Es cómodo, pero añade magia al import.
6. **¿Se mueve `rutas_json` fuera de `STM_CH`?** Rompería la dependencia circular.
7. **¿Se arregla el `xfail` estricto?** La suite cuenta un éxito como fallo.
8. **¿Se añade `src/.pytest_cache` a `.gitignore`?** La prueba de caché depende de que no exista.

---

*INFO.md v1.0 · 2026-12-13 · Basado en lectura del código, validación de rutas y ejecución de pruebas. Los datos de §10 y §14 se reproducen con los comandos de §13.*
