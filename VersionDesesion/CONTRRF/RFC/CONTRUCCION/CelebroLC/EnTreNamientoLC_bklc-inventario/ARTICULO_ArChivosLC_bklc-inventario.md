# ArChivosLC - Inventario y Analisis del Codigo del Proyecto

**UUID de sesion:** `bklc-inventario`
**Generado (UTC):** 2026-12-24T21:36:55.032715+00:00
**Raiz analizada:** `WoldVirtualP2P3D`
**Total de archivos de codigo:** 12363

## Resumen por lenguaje

| Lenguaje | Archivos |
|----------|----------|
| python | 11088 |
| csharp | 591 |
| gdscript | 648 |
| gdshader | 36 |

## Carpetas excluidas

.git, .godot, .venv, ConsTructorBKPRCN, __pycache__, bin, node_modules, obj, venv

## Analisis por directorio

### .dev
_Ruta: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`_

Entorno de desarrollo y copias de trabajo. Contiene variantes del sistema (fix-ipc, stm_bkch) usadas para pruebas de integracion de procesos (IPC).

- Archivos de codigo: 5605
  - python: 5291
  - gdscript: 166
  - csharp: 139
  - gdshader: 9

### CelebroLC
_Ruta: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/CelebroLC`_

Nucleo del sistema neuronal. Contiene BKLC.py (blockchain local, neurona principal, subsistemas), stm1 (10 bloques iniciales), stm2 (bloques auxiliares) y la carpeta de sesion EnTreNamientoLC.

- Archivos de codigo: 78
  - python: 78

### Refactorizacion
_Ruta: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/Refactorizacion`_

Version refactorizada del sistema. Contiene src/LC_STM (red neuronal RF_SL, RFSL), src/STM_DOC (documentacion modular), src/VSC# (visor 3D).

- Archivos de codigo: 150
  - python: 147
  - gdscript: 2
  - csharp: 1

### STM_RFC
_Ruta: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/STM_RFC`_

Sistema de gestion de archivos y modelos. Contiene STM_RFPRMN (gestion, descarga, fragmentos, analisis, modelos, pesos, calidad, comentarios).

- Archivos de codigo: 68
  - python: 68

### TLLDCD
_Ruta: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD`_

Visor 3D de escritorio (C# / WPF). Contiene el visor 3D, herramientas, chat, tuneles SSH, actualizador, tests.

- Archivos de codigo: 931
  - python: 358
  - gdscript: 212
  - csharp: 352
  - gdshader: 9

### SistemaPrincipal/PRY/Archivo
_Ruta: `VersionDesesion/SistemaPrincipal/PRY/Archivo`_

Archivo principal del proyecto. Contiene Comunidad, DocPrincipal, y copias de seguridad (WoldVirtualP2P3D).

- Archivos de codigo: 4070
  - csharp: 99
  - gdscript: 268
  - python: 3685
  - gdshader: 18

## Descripcion del sistema BKLC

BKLC (Blockchain Local) es el nucleo del sistema. Define:

- **CadenaBlockchain**: cadena de bloques SHA-256 enlazados por hash, con bloque genesis.
- **BlockchainSTM**: cadena principal que carga los 10 modulos de stm1 (BLK1STM1..BLK10STM1), cada uno con su descripcion, uso y hash propio.
- **NeuronaPrincipal**: neurona artificial con vector de entrada, pesos, entrenamiento 50/50 CPU/GPU, y subsistemas.
- **ArChivosLC**: inventario de archivos de codigo del proyecto (este documento).
- **CicloInforme**: convierte INFO_<uuid>.md en pesos neuronales y genera CICLO_<uuid>.py.
- **Documentacion**: genera INFO_<uuid>.md con la definicion del codigo en espanol e ingles.

## Subsistemas de NeuronaPrincipal

1. **Neurona principal**: vector, pesos, entrenamiento, salida.
2. **PesosNeuronalesSTMLC**: envio de pesos a la cadena.
3. **CicloInforme**: conversion de .md a pesos y generacion de CICLO_<uuid>.py.
4. **Documentacion**: generacion de INFO_<uuid>.md.
5. **ArChivosLC**: inventario de archivos de codigo (este).

## Registro en blockchain

- Bloque creado: indice 14
- Hash del bloque: `b64e152b9e728190241704d4e2609bd86340943933b2ae52534ab6f2ac52f22c`
- Hash previo: `257aa9015ec1f1c005b3db63f5a2aa582cad97c05932af5343db9b845d8bf77e`
- Cadena guardada en: `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\CelebroLC\EnTreNamientoLC_bklc-inventario\cadena_ArChivosLC.json`
- Validez de la cadena: True

## Archivos de codigo registrados (muestra)

Primeros 20 archivos del inventario:

- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/__init__.py` (python, 287 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/BKSVCB.py` (python, 36909 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/__init__.py` (python, 16786 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/bksvcb_net.py` (python, 9737 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/compat_local.py` (python, 16825 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/demo_cuentas.py` (python, 2323 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/demo_servidor.py` (python, 5362 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_BKCH/stm_bkch1/servidor_oficial.py` (python, 3202 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_CH/STM_herramientas/__init__.py` (python, 0 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_CH/STM_herramientas/rutas.py` (python, 6668 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_CH/STM_herramientas/rutas_json.py` (python, 3888 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/STM_CH/__init__.py` (python, 300 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/fix-ipc/webnodo/fallback.py` (python, 11336 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/__init__.py` (python, 287 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/BKSVCB.py` (python, 36909 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/__init__.py` (python, 16786 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/bksvcb_net.py` (python, 9737 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/compat_local.py` (python, 16825 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/demo_cuentas.py` (python, 2323 bytes)
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/release210/STM_BKCH/stm_bkch1/demo_servidor.py` (python, 5362 bytes)

---

Fin del articulo / End of article