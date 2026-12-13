# INFO.md — `SBSTM`: sesión neuronal y conciencia operativa de LucIA

> **Ruta:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/SBSTM`
> **Documento:** INFO.md v1.0 · 2026-12-13
> **Alcance:** qué es, para qué sirve y cómo está construido por dentro.
> **Método:** lectura del código, ejecución de pruebas y recuentos el 2026-12-13. Registro en §13.
> **Este documento no cambia el código.** Describe lo que hay.

---

## Índice

1. [Resumen](#1-resumen)
2. [Objetivo principal](#2-objetivo-principal)
3. [Qué no es](#3-qué-no-es)
4. [Mapa del directorio](#4-mapa-del-directorio)
5. [Arquitectura](#5-arquitectura)
6. [Flujo de un turno](#6-flujo-de-un-turno)
7. [Datos y persistencia](#7-datos-y-persistencia)
8. [API pública y consumidores](#8-api-pública-y-consumidores)
9. [Pruebas](#9-pruebas)
10. [Estado verificado](#10-estado-verificado)
11. [Riesgos observados](#11-riesgos-observados)
12. [Reglas de uso](#12-reglas-de-uso)
13. [Cómo verificar](#13-cómo-verificar)
14. [Registro de verificación](#14-registro-de-verificación)
15. [Decisiones abiertas](#15-decisiones-abiertas)

---

## 1. Resumen

`SBSTM` significa **SubSistema de Sesión y Tránsito Neuronal**. Es la capa que convierte una conversación con LucIA en una sesión completa: elige el modelo, mantiene la memoria, ajusta las 50 sinapsis, registra cada turno en la blockchain local, habla con voz propia y deja los pesos guardados.

En una frase: **SBSTM es el sistema operativo de la conversación de LucIA.**

No es el modelo de lenguaje. No es el mundo 3D. No es el visor. Es la pieza que los une: recibe texto, pide la respuesta a Ollama o a OpenRouter, la pasa por el filtro lingüístico de LucIA, mueve los pesos neuronales, escribe el bloque y devuelve la respuesta con voz.

El paquete tiene **30 archivos Python, 7.042 líneas y 111 MB en disco**. Casi todo el peso es un modelo de voz Piper ONNX de 109 MB que no se versiona.

---

## 2. Objetivo principal

SBSTM cubre cinco funciones que ningún otro paquete del proyecto asume a la vez.

### 2.1 Orquestar una sesión

- Arranca el motor blockchain local (`BKSVCB`) en el puerto 8545.
- Carga el conversor neuronal (`PSNRCV`) y transforma el ledger en pesos.
- Elige un modelo de Ollama o de OpenRouter.
- Mantiene el bucle de conversación: pregunta → modelo → pesos → bloque.
- Mina un bloque cada tres turnos.
- Al cerrar, guarda checkpoint en PSNRL y publica pesos en IPFS.

### 2.2 Dar voz propia a LucIA

- RPLC (Reprocesador Lingüístico-Cognitivo) convierte la respuesta bruta del modelo en la voz de LucIA.
- Tres capas: vectorización, transformación sináptica y reformulación.
- Filtra marcadores de voz ajena («soy un asistente», «como modelo de lenguaje»).
- Calcula métricas de tono, valencia y coherencia.

### 2.3 Recordar

- `MemoriaSesion`: ventana de los últimos 20 turnos y un resumen comprimido.
- `PerfilUsuario`: aprende tono, valencia, temas y modelos usados.
- `Rubrica`: puntúa cada respuesta por diversidad léxica, longitud, tono, estructura y cierre.

### 2.4 Vigilarse y repararse

- `AutodiagnosticoLucIA`: inspecciona subsistemas, modelos, RAM, errores e integridad del código.
- `SubsistemaNeuralLucIA`: entrena las 50 neuronas en runtime, abre un socket TCP en 8766 y refactoriza código hacia `LCtrabajando`.
- `SubsistemaEvolutivoLucIA`: ciclo de cuatro fases de autopoiesis (agente, mapa, diagnóstico, reparación).
- `WatchdogSistema`: hilo que vigila RAM, latido neuronal y blockchain.

### 2.5 Presentar

- `STYLOS`: paleta, cajas, Markdown, tablas y streaming de terminal.
- `VoiceEngine`: voz oficial de LucIA, gTTS es-ES + DSP 1.16×, respaldo OneCore y control MCI.

---

## 3. Qué no es

- **No es un modelo.** No genera tokens. Llama a Ollama o a OpenRouter.
- **No es el mundo 3D.** Vive en `TLLDCD/src`; el mundo está en `MTBGT`.
- **No es una blockchain.** Usa `BKSVCB`, que vive en `STM_BKCH`.
- **No es la red neuronal completa.** Usa las 50 clases de `LC_STM` y el conversor de `STM_BKCH`.
- **No es una interfaz gráfica.** Su salida es la terminal; la voz y el avatar viven en otros módulos.
- **No es un paquete instalable.** Se importa desde `TLLDCD/src` y depende de la estructura del repositorio.

---

## 4. Mapa del directorio

### 4.1 Árbol

```
SBSTM/
├── __init__.py                 Reexporta SistemasLC y ajusta __path__
├── SistemasLC/
│   ├── __init__.py             Reexporta STM_SBTM_1 y ajusta __path__
│   ├── STM_SBTM_1/             Sesión, modelos gratis, diagnóstico y comandos
│   │   ├── __init__.py         463 líneas: estado global, sesión, hooks, telemetría
│   │   ├── IAFREE.py           Cliente OpenRouter con modelos :free
│   │   ├── accesores.py        Accesores a RPLC, voz, IAFREE, STYLOS, JSON y HRTS
│   │   ├── autodiagnostico.py  Introspección del sistema y de la RAM
│   │   ├── comandos.py         Registro extensible de comandos
│   │   ├── comandos_refactor.py Comandos de refactor y partición
│   │   ├── config_catalogo.py  Catálogo de configuración
│   │   ├── emocion.py          Modelo de emoción
│   │   ├── escucha.py          Entrada de voz
│   │   └── gestor_errores.py   Registro de errores en runtime
│   ├── STM_SBTM_2/             Modelos, lenguaje, memoria y sesión P2P
│   │   ├── IALOCAL.py          Descarga y uso de modelos GGUF 1-3B
│   │   ├── RPLC.py             Analizador, transformador y reformulador
│   │   ├── SNSBSTNPRB.py       Orquestador `SesionNeuronalP2P`
│   │   ├── memoria_sesion.py   Ventana de turnos y resumen
│   │   ├── perfil.py           Perfil persistente del usuario
│   │   ├── rubrica.py          Calidad creativa de respuestas
│   │   ├── selector_modelos.py Selector interactivo de modelos
│   │   ├── self_context.py     Autoconocimiento inyectado en el prompt
│   │   ├── snsbstnprb_utils.py Telemetría y estado de terminal
│   │   └── split_tool.py       Utilidad de partición
│   ├── STM_SBTM_3/             Presentación, voz, vigilancia y evolución
│   │   ├── STYLOS.py           Render de terminal y Markdown
│   │   ├── voice_engine.py     Motor de voz (2026.4.3)
│   │   ├── voice_helpers.py    Limpiador fonético, modulador y MCI
│   │   ├── watchdog.py         Vigilante de RAM, red y blockchain
│   │   ├── subsistema_neural.py Entrenador, socket 8766 y auto-refactor
│   │   └── subsistema_evolutivo.py Ciclo de 4 fases
│   └── tts_models/             Modelo Piper ONNX (109 MB, no versionado)
├── STM_CH/PSNRL/               Pesos y memorias de sesión (26 archivos)
└── tests/test_voces/           Último WAV oficial y registro de voz
```

### 4.2 Números reales

| Dato | Valor |
|---|---|
| Archivos Python | 30 |
| Líneas de código | 7.042 |
| Peso en disco | 111 MB |
| Archivos versionados | 44 |
| Secciones | 3 (`STM_SBTM_1`, `_2`, `_3`) |
| Módulos en `SistemasLC/` | 29 |
| Modelo de voz | 109 MB, no versionado |
| Pesos PSNRL | 26 archivos, 112 KB, 13 versionados |
| Socket neuronal | TCP 8766 |
| Blockchain de sesión | HTTP 8545 |
| Neuronas | 50 (5 capas × 10) |
| Límite de módulo | 450 líneas |

### 4.3 Reparto de líneas por sección

| Sección | Archivos | Líneas | Papel |
|---|---:|---:|---|
| `STM_SBTM_1` | 10 | 2.075 | Sesión, modelos gratis, diagnóstico, comandos |
| `STM_SBTM_2` | 11 | 2.033 | Modelos, RPLC, memoria, perfil y sesión P2P |
| `STM_SBTM_3` | 7 | 2.887 | Presentación, voz, watchdog, neural y evolutivo |
| Raíz y agregador | 2 | 47 | Reexportación y `__path__` |

---

## 5. Arquitectura

### 5.1 Paquete raíz: tres secciones con nombres históricos

`SBSTM/__init__.py` hace algo poco común: construye su propio `__path__` con las tres secciones.

```python
__path__ = [SistemasLC, SistemasLC/STM_SBTM_1,
            SistemasLC/STM_SBTM_2, SistemasLC/STM_SBTM_3]
```

Así funcionan a la vez las rutas nuevas y las antiguas:

- `SBSTM.SistemasLC.STM_SBTM_2.RPLC`
- `SBSTM.RPLC`
- `SBSTM.accesores`

`SistemasLC/__init__.py` repite el truco para sus tres secciones y reexporta `STM_SBTM_1`. El resultado es un paquete con **cinco entradas en `__path__`**.

**Motivo:** conservar imports históricos sin mover archivos. **Coste:** el paquete no se empaqueta con `pyproject.toml` y las herramientas de análisis pueden confundirse con nombres duplicados.

### 5.2 Sección 1 — sesión y control

`STM_SBTM_1/__init__.py` (463 líneas) es el núcleo de estado:

- `_SBSTM_STATE`: sesión activa, instancia, sesiones lanzadas, turnos, último checkpoint, último bloque, último CID.
- `_HOOKS_SESION`: callbacks que se ejecutan al cerrar cada turno.
- `crear_sesion_neuronal()`: instancia `SesionNeuronalP2P` y actualiza el estado.
- `SBSTMSessionContext`: context manager para pruebas y lotes.
- `verificar_integridad_sbstm()`: comprueba orquestador, conversor, blockchain, IPFS y ledger.
- `consultar_modelos_disponibles()`: pregunta a Ollama qué modelos hay.
- `recopilar_estadisticas_sesion()`: estado + telemetría + integridad.
- `verificar_cadena_bloques_activa()`: comprueba `/status` en 8545.

**IAFREE** (`IAFREE.py`, 433 líneas) es el respaldo de inferencia gratuita:

- Catálogo de modelos `:free` de OpenRouter, con contexto y categoría.
- Sincronización con `https://openrouter.ai/api/v1/models`.
- Rotación ante HTTP 429 o 404.
- Clave leída de `OPENROUTER_API_KEY` en el entorno o en `.env`.
- Inyecta el contexto de las 50 neuronas y audita el coste (0,00 $).

**Autodiagnóstico** (`autodiagnostico.py`, 422 líneas) responde a preguntas como «¿cómo estás?». Reúne:

- subsistemas activos (blockchain, transductor, red, IPFS);
- modelos locales y remotos;
- integridad del código (tope de 450 líneas e imports circulares);
- errores capturados;
- RAM real del proceso en Windows (`GetProcessMemoryInfo`).

**Comandos** (`comandos.py` y `comandos_refactor.py`): registro extensible `nombre → función`, con ayuda y alias. Los comandos de refactor llaman al subsistema neural y escriben en `LCtrabajando`.

Otros módulos: `accesores.py` (puentes tolerantes a fallos), `config_catalogo.py`, `emocion.py`, `escucha.py` y `gestor_errores.py`.

### 5.3 Sección 2 — lenguaje, memoria y sesión

**RPLC** (`RPLC.py`, 413 líneas) es el filtro de identidad verbal. Constantes:

| Constante | Valor |
|---|---|
| Neuronas | 50 |
| Tasa de aprendizaje | 0,07 |
| Umbral de activación | 0,42 |
| Decaimiento sináptico | 0,96 |
| Versión | 2026.4.0 |

Clases: `AnalizadorTextualNeuronal` (texto → vector de 50), `TransformadorCognitivoRPLC`, `ReformuladorLinguisticoLucia`, `ProcesadorRPLC`, `CacheMemoriaCognitiva` y `AnalizadorEstructuraParrafos`.

**Sesión P2P** (`SNSBSTNPRB.py`, 409 líneas) es el orquestador principal. `SesionNeuronalP2P` arranca en cinco pasos:

1. Motor blockchain `BKSVCB` y hashes de bloques.
2. Conversor `PSNRCV` con 50 neuronas.
3. Transducción del ledger a pesos.
4. Actualizador neuronal continuo (latido cada 12 s).
5. Servidor HTTP REST en `127.0.0.1:8545` (`/status`, `/blocks`, `/mine`, `/transform`).

Después conecta con Ollama. Si no hay Ollama, activa el «modo reflejo neuronal autónomo». En el bucle:

- envía el prompt con contexto de memoria, perfil y telemetría;
- recibe la respuesta en streaming;
- la reprocesa con RPLC;
- actualiza pesos y telemetría (`GSNR`, deriva Muon, entropía de Shannon);
- registra una transacción;
- mina cada 3 turnos;
- al cerrar, checkpoint PSNRL + IPFS.

**Memoria y perfil**:

- `MemoriaSesion`: ventana de 20 turnos, resumen cada 10, persistencia `memoria_<sesion>.json`.
- `PerfilUsuario`: contadores de tono, valencia, modelos y temas; `perfil_usuario.json`.
- `Rubrica`: cinco métricas ponderadas; la global es la media.
- `self_context`: bloque de autoconocimiento con telemetría real y caché de 15 s.

**IALOCAL** (`IALOCAL.py`, 296 líneas) prepara modelos pequeños para 8 GB de VRAM y 8 GB de RAM:

- Qwen2.5-Coder 1.5B (principal), Qwen2.5-Coder 3B (apoyo), SmolLM2 1.7B (CPU).
- Descarga GGUF Q4 desde Hugging Face.
- Crea una rama `construccion` con todos los `.py` de `LC/`.
- Refactoriza con barra de progreso y, al cerrar, borra los modelos.

### 5.4 Sección 3 — presentación, voz y evolución

**STYLOS** (439 líneas): paleta ANSI, cajas Unicode, Markdown con tablas y código, streaming con cursor.

**Voz** (`voice_engine.py`, 442 líneas + `voice_helpers.py`, 313):

- Voz oficial `LucIA-18anos-esES-vocal`, versión 2026.4.3.
- Síntesis principal: gTTS es-ES + DSP 1.16×.
- Respaldo: SAPI OneCore (Laura/Helena) y System.Speech.
- Cancelación con `winmm.dll` (MCI).
- Modulador expresivo juvenil, limpiador fonético y reproducción asíncrona.
- Si existe `SLRN/procesador_voz_neuronal`, lo intenta primero.

**Watchdog** (189 líneas): hilo daemon cada 60 s. Alerta si la RAM supera 150 MB, si falla el latido de la red o si la cadena no valida. API: `arrancar_watchdog`, `detener_watchdog`, `estado_watchdog`.

**Subsistema neural** (`subsistema_neural.py`, 906 líneas) tiene tres clases:

| Clase | Papel |
|---|---|
| `CanalSocketLucIA` | Servidor TCP en 8766; recibe JSON y responde JSON |
| `EntrenadorPesosRuntime` | Vector de 50 dimensiones; entrena ENRN, RF_EN, RF_SL, RNP y SLRN |
| `MotorAutoRefactorLucIA` | Refactoriza Python, C#, GDScript y escenas; parte archivos > 450 |
| `SubsistemaNeuralLucIA` | Fachada: socket, entrenamiento, refactor y partición |

Acciones del socket: `ping`, `estado`, `entrenar_vector`, `refactorizar_infra`, `refactorizar_metaverso`, `partir_modulo`. Todo artefacto se escribe en `CONTRRF/RFC/CONTRUCCION/LCtrabajando`.

**Subsistema evolutivo** (`subsistema_evolutivo.py`, 594 líneas) implementa cuatro fases:

1. **Agente ciego:** ejecuta comandos aislados. Estado: superada.
2. **Mapa propioceptivo:** recorre el ecosistema y cuenta archivos y líneas. Estado: consolidada.
3. **Auto-diagnóstico:** detecta discrepancias por severidad. Estado: activa.
4. **Auto-reparación:** aplica un plan y deja los artefactos en `LCtrabajando`. Estado: objetivo vivo.

`SubsistemaEvolutivoLucIA.ejecutar_ciclo_completo()` devuelve un diccionario con las cuatro fases y un informe de texto.

### 5.5 Diagrama de dependencias

```
                    ┌──────────────────────────────┐
                    │  STMGNRL/mainLCSTM.py        │
                    │  Orquestador de LucIA        │
                    └──────────────┬───────────────┘
                                   │ importa
                    ┌──────────────▼───────────────┐
                    │           SBSTM              │
                    │  sesión + RPLC + voz +       │
                    │  memoria + evolución         │
                    └───┬───────┬───────┬───────┬──┘
                        │       │       │       │
             ┌──────────▼─┐ ┌───▼────┐ ┌▼─────┐ ┌▼──────────┐
             │ LC_STM     │ │STM_BKCH│ │STM_CH│ │ Ollama /  │
             │ 50 neuronas│ │BKSVCB  │ │PSNRL │ │ OpenRouter│
             └────────────┘ └────────┘ └──────┘ └───────────┘
                        │
             ┌──────────▼─────────┐
             │ LCtrabajando       │
             │ artefactos y pesos │
             └────────────────────┘
```

Dependencias externas:

- `numpy` (solo en el subsistema neural).
- Ollama en `127.0.0.1:11434`.
- OpenRouter si se usa IAFREE.
- `gTTS`, `comtypes` y SAPI para la voz.
- Hugging Face para IALOCAL.

### 5.6 Arranque desde el sistema

`STMGNRL/SistemaGeneral/STMMDL/MDstm2.py` inicializa los subsistemas SBSTM como opcionales:

- `get_subsistema_neural()` → estado del entrenador y del socket.
- `get_subsistema_evolutivo()` → estado del ciclo de 4 fases.
- `estado_voz()` → estado del motor de voz.
- `despachar()` → comandos registrados.

Si un subsistema falla, el orquestador principal sigue. SBSTM es una capa opcional, no un requisito de arranque.

---

## 6. Flujo de un turno

1. El usuario escribe en la consola o llega una petición por el socket 8766.
2. `SesionNeuronalP2P` prepara el prompt con memoria, perfil y `self_context`.
3. Elige modelo: Ollama local o modelo `:free` de IAFREE.
4. Envía la petición y recibe la respuesta en streaming.
5. `ProcesadorRPLC` vectoriza la respuesta, la transforma y la reformula.
6. Se actualizan las 50 sinapsis y la telemetría.
7. Se registra una transacción en BKSVCB.
8. Cada 3 turnos se mina un bloque.
9. `Rubrica` puntúa la respuesta. `PerfilUsuario` aprende tono y temas.
10. `VoiceEngine` sintetiza y reproduce la voz si está activo.
11. `notificar_turno_completado()` dispara los hooks registrados.
12. Al cerrar: checkpoint en PSNRL, pesos a IPFS y `cerrar()` de la sesión.

---

## 7. Datos y persistencia

| Ruta | Contenido | Versionado |
|---|---|---|
| `STM_CH/PSNRL/pesos_runtime_lucia_*.npz` | Pesos de las 50 neuronas | Sí (13 archivos) |
| `STM_CH/PSNRL/pesos_runtime_lucia_*.json` | Metadatos del checkpoint | Sí |
| `STM_CH/PSNRL/memoria_<sesion>.json` | Ventana de turnos | Sí, si existe |
| `STM_CH/PSNRL/perfil_usuario.json` | Perfil agregado | Sí, si existe |
| `SistemasLC/tts_models/*.onnx` | Voz Piper (109 MB) | No |
| `tests/test_voces/ultima_voz_oficial.wav` | Última voz generada | Sí |
| `CONTRRF/RFC/CONTRUCCION/LCtrabajando` | Refactors, particiones y pesos nuevos | No |
| `.env` | `OPENROUTER_API_KEY` | No |

**Aviso:** los pesos y las memorias de sesión se guardan dentro del repositorio. Son estado de una máquina, no fuente. Crecen con cada sesión.

---

## 8. API pública y consumidores

### 8.1 Puntos de entrada

| Función o clase | Módulo | Uso |
|---|---|---|
| `crear_sesion_neuronal()` | `STM_SBTM_1/__init__` | Crear la sesión completa |
| `SBSTMSessionContext` | `STM_SBTM_1/__init__` | Sesión con `with` |
| `SesionNeuronalP2P` | `SNSBSTNPRB` | Orquestador de conversación |
| `get_procesador_rplc()` | `RPLC` | Reprocesar texto |
| `reprocesar_para_lucia()` | `RPLC` | Atajo de RPLC |
| `get_cliente_iafree()` | `IAFREE` | Modelos gratis |
| `consultar_lucia_gratis()` | `IAFREE` | Consulta con respaldo gratis |
| `ejecutar_diagnostico()` | `autodiagnostico` | Informe de estado |
| `speak()`, `estado_voz()` | `voice_engine` | Voz |
| `arrancar_watchdog()` | `watchdog` | Vigilancia |
| `get_subsistema_neural()` | `subsistema_neural` | Entrenamiento y socket |
| `get_subsistema_evolutivo()` | `subsistema_evolutivo` | Ciclo de 4 fases |
| `registrar_comando()`, `despachar()` | `comandos` | Comandos de consola |

### 8.2 Consumidores

| Consumidor | Qué usa |
|---|---|
| `STMGNRL/SistemaGeneral/MDstm2.py` | Subsistemas neural y evolutivo, voz, comandos |
| `STMGNRL/SistemaGeneral/_imports.py` | IAFREE, STYLOS, RPLC |
| `STM_BKCH/BKSVCB.py` | Sesión y pesos |
| `STM_IA/.../IALOCAL/gestor.py` | Modelos locales |
| `tests/STM_test1` y `STM_test2` | Comandos, emoción, memoria, perfil |
| `LC_STM/red_neuronal` | Neuronas que entrena el subsistema neural |

---

## 9. Pruebas

No hay una suite propia dentro de `SBSTM/tests`. Esa carpeta solo guarda el último WAV y un registro de voz.

Las pruebas reales viven en `TLLDCD/src/tests`. **Diez archivos citan SBSTM**:

- `STM_test1/`: `diag_voz.py`, `test_comandos.py`, `test_emocion.py`, `test_escucha.py`.
- `STM_test2/`: `test_memoria.py`, `test_perfil.py`, `test_regresion.py`, `test_sistema.py`.
- `STM_test3/`: `test_version_unica.py`, `test_voz_lucia.py`.

**Comprobado:** 25 pruebas pasan en 0,29 s al ejecutar comandos, emoción, memoria y perfil. La prueba de voz no colecciona ninguna prueba.

---

## 10. Estado verificado

Comprobado el 2026-12-13:

| Elemento | Estado | Dato |
|---|---|---|
| Import del paquete | OK | `SBSTM 2026.3.1 · Production / Optimized` |
| Entradas de `__path__` | 5 | Raíz + `SistemasLC` + tres secciones |
| Archivos Python | 30 | 7.042 líneas |
| Peso | 111 MB | 109 MB son el modelo de voz |
| Versionados | 44 archivos | Código, pesos y WAV |
| PSNRL | 26 archivos | 112 KB; 13 versionados |
| Modelo TTS | Presente | `es_AR-daniela-high.onnx` |
| Pruebas citadas | 10 archivos | 25 pruebas ejecutadas: todas pasan |
| Socket neural | 8766 | Documentado y en código |
| Blockchain | 8545 | `/status`, `/blocks`, `/mine`, `/transform` |
| Versiones | Dispersas | Paquete 2026.3.1; RPLC 2026.4.0; voz 2026.4.3 |

No se abrió una sesión interactiva, no se arrancó la blockchain y no se sintetizó voz en esta revisión.

---

## 11. Riesgos observados

### R1 — No hay README; solo docstrings

**Hecho.** SBSTM no tiene documentación propia. La información vive en cabeceras de módulos y en comentarios.

**Por qué importa.** Es la capa más acoplada al resto del sistema y la más difícil de entender sin leer 7.000 líneas.

**Acción.** Este INFO.md es el índice. Enlazarlo desde `TLLDCD/src/README.md`.

### R2 — Versiones dispersas

**Hecho.** Paquete y secciones: 2026.3.1. RPLC: 2026.4.0. Voz: 2026.4.3. `IALOCAL` no declara versión.

**Por qué importa.** No hay una versión única de SBSTM. Un informe puede citar la del paquete y no la del módulo que falla.

**Acción.** Una constante raíz y versiones por módulo derivadas. Mostrar ambas en el diagnóstico.

### R3 — El truco de `__path__` y los efectos globales

**Hecho.** El paquete reescribe `__path__` para que convivan rutas nuevas y antiguas. `SNSBSTNPRB` pone todos los loggers en `CRITICAL` y reconfigura `stdout`/`stderr` al importarse.

**Por qué importa.** Importar un módulo cambia el logging de todo el proceso. El paquete no se puede instalar ni analizar con herramientas estándar sin ruido.

**Acción.** Mover la configuración de logging a una función explícita. Evitar `logging.CRITICAL` global en la importación.

### R4 — El LEEME de `tts_models` no coincide con el disco

**Hecho.** `tts_models/LEEME.md` dice «Vacío: sin modelos Piper descargados» (2026-11-16). Hoy hay un `es_AR-daniela-high.onnx` de 109 MB.

**Por qué importa.** El documento y el disco se contradicen. El modelo no está versionado, así que un clon nuevo no lo tendrá.

**Acción.** Actualizar el LEEME con el modelo presente y la fecha de descarga. Mantener la política de no versionar modelos.

### R5 — Pesos y memorias de sesión dentro del repositorio

**Hecho.** 13 archivos de `PSNRL` están versionados: pesos `.npz`, metadatos `.json` y memorias. La carpeta tiene 26 archivos.

**Por qué importa.** Cada sesión añade estado binario. Los diffs no se pueden revisar y el repositorio crece.

**Acción.** Versionar un ejemplo pequeño y el formato. Ignorar los checkpoints reales.

### R6 — Las pruebas de SBSTM son indirectas y no están en CI

**Hecho.** No hay suite en `SBSTM/tests`. Diez archivos de `src/tests` citan SBSTM; solo cuatro se ejecutaron aquí (25 pruebas). La prueba de voz no colecciona nada. No hay workflow que las ejecute.

**Por qué importa.** Los cambios en RPLC, memoria o voz pueden romper la sesión sin aviso.

**Acción.** Añadir pruebas propias de RPLC, memoria, perfil y rúbrica. Incluirlas en la CI existente.

### R7 — Descargas y `pip install` en tiempo de ejecución

**Hecho.** `IALOCAL.py` descarga modelos GGUF de Hugging Face y, si falta `huggingface_hub`, ejecuta `pip install` desde el propio proceso. IAFREE usa OpenRouter y lee la clave de `.env`.

**Por qué importa.** Una herramienta que instala paquetes durante la ejecución no es reproducible ni segura en un entorno cerrado. Sin red, la función falla.

**Acción.** Declarar `huggingface_hub` como dependencia opcional y no instalarla en runtime. Documentar el modo sin red.

### R8 — Acoplamiento a rutas y paquetes hermanos

**Hecho.** Importa `STM_CH.STM_herramientas.rutas`, `STM_BKCH.stm_bkch1`, `LC_STM.red_neuronal`, `STMGNRL.SistemaGeneral` y `MTBGT`. `self_context` sube cinco niveles. El comentario del subsistema evolutivo usa `E:\WoldVirtualP2P3D`.

**Por qué importa.** Mover el árbol o cambiar un paquete rompe SBSTM en varios puntos, no en uno.

**Acción.** Resolver rutas desde `Path(__file__)` y centralizar las importaciones opcionales en `accesores.py`.

### R9 — Tres implementaciones de voz

**Hecho.** Hay voz en `SBSTM/voice_engine.py`, en `LC_STM/SLRN/procesador_voz_neuronal.py` y en `MTBGT/lucia3D/.../sub_sistemas/voice_engine.py`.

**Por qué importa.** Tres motores con el mismo objetivo, distinta versión y distinto respaldo. Un arreglo en uno no llega a los otros.

**Acción.** Declarar uno como canónico y convertir los otros en adaptadores.

### R10 — Caché de bytecode dentro del árbol

**Hecho.** Hay carpetas `__pycache__` en las tres secciones. Están ignoradas por git, pero existen en disco.

**Por qué importa.** El proyecto centraliza el bytecode en `.dev/pycache`. Aquí se duplica.

**Acción.** Borrarlas y ejecutar con `PYTHONPYCACHEPREFIX` como hace el taller.

### R11 — El catálogo de modelos gratuitos cambia fuera del repositorio

**Hecho.** IAFREE trae una lista de modelos `:free` y se sincroniza con OpenRouter. La lista y los límites cambian sin aviso.

**Por qué importa.** Un modelo que hoy es gratis puede desaparecer o limitarse. El «coste 0,00 $» depende de un tercero.

**Acción.** Tratar la lista como caché con fecha. Probar un modelo de respaldo local antes de depender de IAFREE.

---

## 12. Reglas de uso

1. **Importa desde `TLLDCD/src`.** El paquete no se instala.
2. **No crees una sesión en pruebas unitarias.** Usa las funciones puras (RPLC, memoria, perfil, rúbrica) o `SBSTMSessionContext` con dobles.
3. **No dejes claves en el código.** `OPENROUTER_API_KEY` va en `.env` o en el entorno.
4. **No añadas estado al repositorio.** Los pesos van a `PSNRL` y se versiona solo un ejemplo.
5. **Todo artefacto de refactor va a `LCtrabajando`.** No se escribe bajo `RFC` ni `PRY`.
6. **Respeta el tope de 450 líneas.** Varios módulos ya están cerca.
7. **No importes `SNSBSTNPRB` solo para consultar una constante.** Arranca loggers y rutas.

---

## 13. Cómo verificar

Desde `TLLDCD/src`:

```bash
export PYTHONPYCACHEPREFIX=/tmp/wvp_pycache

# 1. Paquete y versión
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); import SBSTM; print(SBSTM.__version__, SBSTM.__status__)"

# 2. Rutas históricas
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); from SBSTM.SistemasLC.STM_SBTM_2.RPLC import get_procesador_rplc; print(get_procesador_rplc())"

# 3. Diagnóstico
../../.dev/.python/python.exe -c "import sys; sys.path.insert(0,'.'); from SBSTM.SistemasLC.STM_SBTM_1.autodiagnostico import ejecutar_diagnostico; print(ejecutar_diagnostico())"

# 4. Pruebas que cubren SBSTM
../../.dev/.python/python.exe -m pytest tests/STM_test1/test_comandos.py tests/STM_test1/test_emocion.py tests/STM_test2/test_memoria.py tests/STM_test2/test_perfil.py -q -c ../../.dev/pytest.ini -p no:cacheprovider
```

Resultado esperado: `SBSTM 2026.3.1 Production / Optimized` y **25 pruebas pasan** en menos de un segundo.

---

## 14. Registro de verificación

Comandos ejecutados el 2026-12-13 en `E:\WoldVirtualP2P3D`.

| Comprobación | Comando | Resultado |
|---|---|---|
| Import | `import SBSTM` | 2026.3.1, Production / Optimized |
| `__path__` | `len(SBSTM.__path__)` | 5 entradas |
| Archivos | `find -name '*.py'` | 30 archivos, 7.042 líneas |
| Peso | `du -sh` | 111 MB |
| Versionados | `git ls-files SBSTM` | 44 archivos |
| PSNRL | `ls STM_CH/PSNRL` | 26 archivos, 112 KB |
| Modelo TTS | `ls tts_models` | ONNX de 109 MB + LEEME |
| Pruebas | `pytest` de 4 archivos | 25 pasan, 0,29 s |
| Referencias en tests | `grep SBSTM tests` | 10 archivos |
| Socket | `grep DEFAULT_PORT` | 8766 |
| Versiones | `grep __version__` | 2026.3.1 / 2026.4.0 / 2026.4.3 |
| Caché | `git check-ignore __pycache__` | Ignorada |

No se abrió una sesión interactiva, no se arrancó la blockchain, no se descargaron modelos y no se sintetizó voz.

---

## 15. Decisiones abiertas

1. **¿Se unifica la voz?** Hay tres motores. Elegir uno canónico y adaptar los otros.
2. **¿Se empaqueta SBSTM?** El truco de `__path__` impide un `pyproject.toml` limpio.
3. **¿Se versionan los pesos?** La recomendación es no. Hoy hay 13 archivos de estado en git.
4. **¿Se mueve `PSNRL` fuera de `SBSTM`?** Los pesos son datos de sesión, no código.
5. **¿Se permite `pip install` en runtime?** Hoy IALOCAL lo hace.
6. **¿Se separa la configuración de logging del import?** Hoy importar cambia el proceso entero.
7. **¿Se actualiza el LEEME de `tts_models`?** Dice vacío y hay 109 MB de modelo.

---

*INFO.md v1.0 · 2026-12-13 · Basado en lectura del código y ejecución de pruebas. Los datos de §10 y §14 se reproducen con los comandos de §13.*
