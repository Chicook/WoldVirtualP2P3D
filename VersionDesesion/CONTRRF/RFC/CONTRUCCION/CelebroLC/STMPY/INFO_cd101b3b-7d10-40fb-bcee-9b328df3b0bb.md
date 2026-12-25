# INFO_cd101b3b-7d10-40fb-bcee-9b328df3b0bb

- UUID: `cd101b3b-7d10-40fb-bcee-9b328df3b0bb`
- Fecha / Date: 2026-12-25T22:48:26.975548+00:00
- Huella del codigo / Code fingerprint (SHA-256): `299efca6e154362e778c390f959cb9cce6c03212fa52d48c019da1cda9d47721`
- Fuentes leidas / Sources read: 21

## Español

BKLC.py define la Blockchain Local: una cadena de bloques SHA-256
con un bloque por cada modulo de stm1 (BLK1STM1..BLK10STM1).
NeuronaPrincipal toma el estado del sistema como contexto, genera
pesos iniciales, los entrena con ejemplos del propio codigo, los
guarda en ejecucion (PSNRLS), calcula el resultado en GPU
(Intel Arc con PyTorch XPU) o en CPU y escribe este informe.
El entrenamiento reparte el trabajo 50/50 entre CPU y GPU.
Importa ademas stm2/BLK1STM2.py con la clase anidada Avisos y lo
usa como contexto y en el entrenamiento. Importa tambien
stm2/BLK2STM2.py con la clase anidada Filtros (filtros y
presentacion de avisos) y entrena con el en tiempo de ejecucion.

### Modulos y contenido

- `BKLC.py`: BKLC.py - Blockchain Local: blockchain principal del sistema.
  - clases: 5 | funciones: 14
- `stm1/BLK10STM1.py`: BLK10STM1 - Metaclass de clases abstractas (ABCMeta) y constructor BKPRCN.
  - clases: 4 | funciones: 10
- `stm1/BLK1STM1.py`: BLK1STM1 - Modulo de linea de ordenes (CLI) del sistema de defensa.
  - clases: 4 | funciones: 6
- `stm1/BLK2STM1.py`: BLK2STM1 - Modulo de linea de ordenes de integridad, cuarentena y control.
  - clases: 4 | funciones: 6
- `stm1/BLK3STM1.py`: BLK3STM1 - Modulo de linea de ordenes: lector y despachador de ordenes.
  - clases: 3 | funciones: 6
- `stm1/BLK4STM1.py`: BLK4STM1 - Modulo de compatibilidad de nombres Python 2 <-> Python 3.
  - clases: 4 | funciones: 6
- `stm1/BLK5STM1.py`: BLK5STM1 - Cargador de subsistemas opcionales de STM.
  - clases: 3 | funciones: 8
- `stm1/BLK6STM1.py`: BLK6STM1 - Detector de plataforma y dispositivo (iOS y sistemas generic).
  - clases: 3 | funciones: 6
- `stm1/BLK7STM1.py`: BLK7STM1 - Analizador de marcado SGML/HTML (declaraciones <!...>).
  - clases: 3 | funciones: 5
- `stm1/BLK8STM1.py`: BLK8STM1 - Metadatos de opcodes del bytecode de Python.
  - clases: 3 | funciones: 8
- `stm1/BLK9STM1.py`: BLK9STM1 - Soporte de compilacion para macOS (estilo _osx_support).
  - clases: 3 | funciones: 7
- `stm2/BLK10STM2.py`: BLK10STM2 - Configuracion portable de VS Code en .dev/.vscode.
  - clases: 1 | funciones: 1
- `stm2/BLK1STM2.py`: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
  - clases: 3 | funciones: 7
- `stm2/BLK2STM2.py`: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
  - clases: 3 | funciones: 8
- `stm2/BLK3STM2.py`: BLK3STM2 - Gestor de entrada y salida (E/S) de archivos del sistema STM.
  - clases: 3 | funciones: 7
- `stm2/BLK4STM2.py`: BLK4STM2 - Estado del servidor blockchain del sistema STM.
  - clases: 0 | funciones: 4
- `stm2/BLK5STM2.py`: MonitorBKSTM2 - Monitor del estado del servidor blockchain del sistema STM.
  - clases: 3 | funciones: 7
- `stm2/BLK6STM2.py`: BLK6STM2 - Verificador de requisitos del sistema (Zero Trust) del sistema STM.
  - clases: 1 | funciones: 4
- `stm2/BLK7STM2.py`: BLK7STM2 - Informe de dependencias y centralizacion de .dev del sistema STM.
  - clases: 1 | funciones: 6
- `stm2/BLK8STM2.py`: BLK8STM2 - Entorno Python aislado de .dev para el sistema STM.
  - clases: 1 | funciones: 4
- `stm2/BLK9STM2.py`: BLK9STM2 - Centralizacion de configuracion (.github y .trae) en .dev.
  - clases: 1 | funciones: 2

Total: 56 clases, 132 funciones.

### Resultado de la neurona

- Salida: 0.754657565308849
- Dispositivo: xpu
- Perdida final: 0.0002038614373894877
- Reparto de entrenamiento: CPU 50.0% / GPU 50.0% (7 ejemplos CPU, 7 ejemplos GPU)

### Modulo importado tras procesar los pesos: stm2/BLK1STM2.py

Tras el procesamiento de los pesos neuronales, la neurona define
aqui el modulo de avisos importado por `NeuronaPrincipal.Avisos`:
- Descripcion: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
- Clases: 3 (GestorAvisos con Aviso y Contexto anidadas)
- Bloque de informacion (SHA-256): 61336dc14897be651a6bfbf43d4d2b70a4b898dc671e1d9e9f7e3d0e65062500
- Uso: define avisos con filtros, captura y registro en ctrmd; la
  neurona entrena tambien con su bloque de informacion.

### Modulo importado tras procesar los pesos: stm2/BLK2STM2.py

En tiempo de ejecucion la neurona importa tambien el modulo de
filtros y presentacion de avisos con `NeuronaPrincipal.Filtros` y
entrena con el (contexto y ejemplos):
- Descripcion: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
- Clase principal: GestorFiltros (con Aviso anidada); 3 clases
- Funciones anidadas: compilar, formatear_aviso, mostrar_aviso,
  filterwarnings, simplefilter
- Decoradores anidados: en_cache, valida_filtro, auditado
- Bloque de informacion (SHA-256): e02c123c3fd80f88ff51bb285af66ce1a735ff457b935beb1d3658874fac4f33
- Uso: valida y añade filtros, formatea y muestra avisos, y registra
  cada filtro o aviso en ctrmd; al cerrar la sesion se entrena la
  neurona y se vacia ctrmd.
- Flujo: contexto -> entrenamiento 50/50 CPU/GPU -> pesos ->
  resultado -> informe (este .md).

### Descripcion amplia de stm2/BLK2STM2.py: que hace y como se construye

BLK2STM2 completa el sistema de avisos del proyecto. Su clase principal es GestorFiltros. Dentro de la clase hay funciones anidadas que unifican las funciones del modulo warnings original: compilar() compila y cachea los patrones de texto de los filtros; formatear_aviso() y mostrar_aviso() sustituyen a los hooks de formato y presentacion (si el usuario cambia el hook, se llama al nuevo); filterwarnings() valida y añade un filtro (accion, mensaje, categoria, modulo, linea y append) y simplefilter() es el atajo sin mensaje ni modulo. Los decoradores anidados evitan repetir codigo: en_cache guarda en self._cache el resultado de compilar para no recompilar; valida_filtro comprueba tipos y acciones antes de ejecutar (mismos errores que el modulo original); auditado escribe en ConsTructorBKPRCN/ctrmd el resultado de cada filtro añadido o aviso mostrado, creando la carpeta solo en tiempo de ejecucion. Al cerrar la sesion (atexit) se entrena primero la neurona principal de BKLC y despues se vacia ctrmd. El modulo incluye ademas su bloque blockchain con hash SHA-256, el panel de informacion y la terminal con las ordenes info y filtrar, y se puede importar sin ejecutar nada.

### Descripcion amplia de stm2/BLK3STM2.py: que hace y como se construye

BLK3STM2 unifica las operaciones de entrada y salida de archivos en la clase GestorIO. Sus metodos leer, escribir, anexar, copiar, mover, eliminar, listar, crear_carpeta, existe y tamaño devuelven un resumen con la ruta del registro guardado en ConsTructorBKPRCN/ctrmd. El decorador anidado auditado escribe ese registro sin romper la operacion. Al cerrar la sesion se entrena NeuronaPrincipal y se vacia ctrmd. Incluye bloque blockchain SHA-256, panel de informacion y terminal.

## English

BKLC.py defines the Local Blockchain: a SHA-256 block chain with
one block per stm1 module (BLK1STM1..BLK10STM1). NeuronaPrincipal
uses the system state as context, creates initial weights, trains
them with examples from its own code, saves them at runtime in
PSNRLS, computes the result on the GPU (Intel Arc with PyTorch
XPU) when available or on CPU and writes this report. Training
splits the work 50/50 between CPU and GPU. It also imports
stm2/BLK1STM2.py with the nested class Avisos and uses it as
context and in training. It also imports stm2/BLK2STM2.py with
the nested class Filtros (filters and warning display) and
trains with it at runtime.

### Modules and content

- `BKLC.py`: BKLC.py - Blockchain Local: blockchain principal del sistema.
  - classes: 5 | functions: 14
- `stm1/BLK10STM1.py`: BLK10STM1 - Metaclass de clases abstractas (ABCMeta) y constructor BKPRCN.
  - classes: 4 | functions: 10
- `stm1/BLK1STM1.py`: BLK1STM1 - Modulo de linea de ordenes (CLI) del sistema de defensa.
  - classes: 4 | functions: 6
- `stm1/BLK2STM1.py`: BLK2STM1 - Modulo de linea de ordenes de integridad, cuarentena y control.
  - classes: 4 | functions: 6
- `stm1/BLK3STM1.py`: BLK3STM1 - Modulo de linea de ordenes: lector y despachador de ordenes.
  - classes: 3 | functions: 6
- `stm1/BLK4STM1.py`: BLK4STM1 - Modulo de compatibilidad de nombres Python 2 <-> Python 3.
  - classes: 4 | functions: 6
- `stm1/BLK5STM1.py`: BLK5STM1 - Cargador de subsistemas opcionales de STM.
  - classes: 3 | functions: 8
- `stm1/BLK6STM1.py`: BLK6STM1 - Detector de plataforma y dispositivo (iOS y sistemas generic).
  - classes: 3 | functions: 6
- `stm1/BLK7STM1.py`: BLK7STM1 - Analizador de marcado SGML/HTML (declaraciones <!...>).
  - classes: 3 | functions: 5
- `stm1/BLK8STM1.py`: BLK8STM1 - Metadatos de opcodes del bytecode de Python.
  - classes: 3 | functions: 8
- `stm1/BLK9STM1.py`: BLK9STM1 - Soporte de compilacion para macOS (estilo _osx_support).
  - classes: 3 | functions: 7
- `stm2/BLK10STM2.py`: BLK10STM2 - Configuracion portable de VS Code en .dev/.vscode.
  - classes: 1 | functions: 1
- `stm2/BLK1STM2.py`: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
  - classes: 3 | functions: 7
- `stm2/BLK2STM2.py`: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
  - classes: 3 | functions: 8
- `stm2/BLK3STM2.py`: BLK3STM2 - Gestor de entrada y salida (E/S) de archivos del sistema STM.
  - classes: 3 | functions: 7
- `stm2/BLK4STM2.py`: BLK4STM2 - Estado del servidor blockchain del sistema STM.
  - classes: 0 | functions: 4
- `stm2/BLK5STM2.py`: MonitorBKSTM2 - Monitor del estado del servidor blockchain del sistema STM.
  - classes: 3 | functions: 7
- `stm2/BLK6STM2.py`: BLK6STM2 - Verificador de requisitos del sistema (Zero Trust) del sistema STM.
  - classes: 1 | functions: 4
- `stm2/BLK7STM2.py`: BLK7STM2 - Informe de dependencias y centralizacion de .dev del sistema STM.
  - classes: 1 | functions: 6
- `stm2/BLK8STM2.py`: BLK8STM2 - Entorno Python aislado de .dev para el sistema STM.
  - classes: 1 | functions: 4
- `stm2/BLK9STM2.py`: BLK9STM2 - Centralizacion de configuracion (.github y .trae) en .dev.
  - classes: 1 | functions: 2

Total: 56 classes, 132 functions.

### Neuron result

- Output: 0.754657565308849
- Device: xpu
- Final loss: 0.0002038614373894877
- Training split: CPU 50.0% / GPU 50.0% (7 CPU examples, 7 GPU examples)

### Imported module after weight processing: stm2/BLK1STM2.py

After processing the neural weights, the neuron defines here the
warnings module imported by `NeuronaPrincipal.Avisos`:
- Description: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
- Classes: 3 (GestorAvisos with nested Aviso and Contexto)
- Information block (SHA-256): 61336dc14897be651a6bfbf43d4d2b70a4b898dc671e1d9e9f7e3d0e65062500
- Use: defines warnings with filters, capture and ctrmd record; the
  neuron also trains with its information block.

### Imported module after weight processing: stm2/BLK2STM2.py

At runtime the neuron also imports the filters and warning display
module with `NeuronaPrincipal.Filtros` and trains with it (context
and examples):
- Description: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
- Main class: GestorFiltros (with nested Aviso); 3 classes
- Nested functions: compilar, formatear_aviso, mostrar_aviso,
  filterwarnings, simplefilter
- Nested decorators: en_cache, valida_filtro, auditado
- Information block (SHA-256): e02c123c3fd80f88ff51bb285af66ce1a735ff457b935beb1d3658874fac4f33
- Use: validates and adds filters, formats and shows warnings, and
  records each filter or warning in ctrmd; at session close the neuron
  is trained and ctrmd is emptied.
- Flow: context -> 50/50 CPU/GPU training -> weights -> result ->
  report (this .md).

### Detailed description of stm2/BLK2STM2.py: what it does and how it is built

BLK2STM2 completes the project warning system. Its main class is GestorFiltros. Inside the class, nested functions unify the functions of the original warnings module: compilar() compiles and caches the filter text patterns; formatear_aviso() and mostrar_aviso() replace the format and display hooks (if the user changes the hook, the new one is called); filterwarnings() validates and adds a filter (action, message, category, module, line and append) and simplefilter() is the shortcut without message or module. Nested decorators avoid repeated code: en_cache stores the compile result in self._cache to avoid recompiling; valida_filtro checks types and actions before running (same errors as the original module); auditado writes into ConsTructorBKPRCN/ctrmd the result of each added filter or shown warning, creating the folder only at runtime. At session close (atexit) the main BKLC neuron is trained first and then ctrmd is emptied. The module also includes its SHA-256 blockchain block, the information panel and the terminal with the info and filtrar commands, and it can be imported without running anything.

### Detailed description of stm2/BLK3STM2.py: what it does and how it is built

BLK3STM2 unifies file input and output operations in the GestorIO class. Its methods leer, escribir, anexar, copiar, mover, eliminar, listar, crear_carpeta, existe and tamaño return a summary with the path of the record saved in ConsTructorBKPRCN/ctrmd. The nested auditado decorator writes that record without breaking the operation. At session close, NeuronaPrincipal is trained and ctrmd is emptied. Includes SHA-256 blockchain block, information panel and terminal.

## Cierre del ciclo 2 / Cycle 2 close

### Español

- Informe convertido en pesos neuronales: `INFO_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.md` (UUID cd101b3b-7d10-40fb-bcee-9b328df3b0bb).
- Archivo Python ejecutado: `stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py` (se elimino al cerrar).
- Que hizo el archivo:
  1. Mostro en terminal el panel con los datos calculados.
  2. Creo `ctrmd` en tiempo de ejecucion y escribio: construccion.json, pesos_neuronales.json, vector_entrada.json.
  3. Espero el comando `borrar` por teclado.
  4. Vacio `ctrmd` (construccion.json, pesos_neuronales.json, vector_entrada.json) y actualizo este .md el 2026-12-25T22:49:05.223604+00:00.
  5. Se cerro la sesion con codigo 0.
- Codigo ACEPTADO: `STMGNLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb/stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py` (carpeta `STMGNLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb`).
- Clase importada en BKLC.py dentro de NeuronaPrincipal: `STMGNLC_cd101b3b_7d10_40fb_bcee_9b328df3b0bb`.
- Funciones de esa clase: ruta, cargar, datos, huella, resumen y ejecutar.
- Modulos aceptados en BKLC.py: cd101b3b-7d10-40fb-bcee-9b328df3b0bb.
- Carpeta ActuaLizacion: E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\CelebroLC\STMPY\ConstruccionDeVersionLC\RFC\TLLDCD.
- Constructor LC: 886 carpetas creadas.
- Variante del ciclo: 1
- Huella del codigo: `94c00af5236da56ebf968bece8edac91f7348303053cf8f3af39cf46f9f4993b`
- Archivo descartado: `stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py`
- Codigo descartado (estructura y explicacion):

**`panel()`** - dibuja el recuadro del panel en la terminal.

```python
    def panel(lineas, ancho=78):

        """Dibuja un recuadro ASCII con las lineas indicadas."""

        interior = ancho - 4

        envueltas = []

        for linea in lineas:

```

**`construir_ctrmd()`** - crea ctrmd y escribe los tres JSON de la construccion.

```python
    def construir_ctrmd():
        """Crea ctrmd y ActuaLizacion (carpeta unica), ejecuta LC_constructor y escribe la construccion."""
        global COPIA_SRC, ARCHIVOS_VACIOS, ESPEJO_TLLDCD, ANALISIS_CODIGO
        ACTUALIZACION.mkdir(parents=True, exist_ok=True)
        COPIA_SRC = NeuronaConstructorLCcode.ejecutar()
        # Flujo anterior (archivos vacios por lenguaje) desactivado: ahora lo cubre
        # LC_constructor.py (crear_archivo) dentro de NeuronaConstructorLCcode.
        # ARCHIVOS_VACIOS = NeuronaArchivosVaciosLC.ejecutar()
        ARCHIVOS_VACIOS = {}
        # ESPEJO_TLLDCD = NeuronaEspejoTLLDCD.ejecutar()  # desactivado para evitar flujo duplicado
        # ANALISIS_CODIGO = NeuronaAnalisisCodigoLC.ejecutar()  # desactivado para evitar flujo duplicado
        CTRMD.mkdir(parents=True, exist_ok=True)

        fecha = datetime.now(timezone.utc).isoformat()

        ficheros = [CTRMD / "construccion.json", CTRMD / "pesos_neuronales.json",
```

**`borrar_ctrmd()`** - vacia ctrmd y devuelve los nombres borrados.

```python
    def borrar_ctrmd():

        """Borra el contenido de ctrmd dejando la carpeta vacia."""

        borrados = []

        if CTRMD.is_dir():

            for hijo in list(CTRMD.iterdir()):

                if hijo.is_dir():

```

**`actualizar_informe()`** - escribe este cierre y la memoria del ciclo en el .md.

```python
    def actualizar_informe(ficheros, borrados, fecha, aceptado=None, huella=None):

        """Escribe el cierre, el codigo descartado y la memoria en el .md.



        Si llega `aceptado`, el cierre dice tambien donde quedo el archivo y

        que clase se importo en BKLC.py.

        """

```

**`main()`** - muestra el panel, espera el comando borrar y cierra la sesion.

```python
    def main():

        ficheros = construir_ctrmd()

        lineas = [

            "CICLO 2 - CONSTRUCCION EN CTRMD (TIEMPO DE EJECUCION)",

            "",

            f"Informe convertido en pesos: {DATOS['informe']} (UUID {DATOS['uuid']})",

            f"Salida de la neurona: {DATOS['salida']}",

            f"Perdida inicial: {DATOS['perdida_inicial']} | final: {DATOS['perdida_final']}",

            f"Dispositivo: {DATOS['dispositivo']} | Ejemplos: {DATOS['ejemplos']} | Epocas: {DATOS['epocas']}",

            f"Vector de entrada: {len(DATOS['vector'])} valores | Semilla: {DATOS['semilla']}",

```
- Mejora para la proxima generacion: Variante 2: verificar la lectura de los ficheros creados en ctrmd.
- Sesion cerrada.

### English

- Report converted into neural weights: `INFO_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.md` (UUID cd101b3b-7d10-40fb-bcee-9b328df3b0bb).
- Python file that ran: `stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py` (deleted on close).
- What the file did:
  1. Printed the panel in the terminal.
  2. Created `ctrmd` at runtime and wrote: construccion.json, pesos_neuronales.json, vector_entrada.json.
  3. Waited for the `borrar` command.
  4. Emptied `ctrmd` (construccion.json, pesos_neuronales.json, vector_entrada.json) and updated this .md on 2026-12-25T22:49:05.223604+00:00.
  5. Closed the session with code 0.
- ACCEPTED code: `STMGNLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb/stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py` (folder `STMGNLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb`).
- Class imported into BKLC.py inside NeuronaPrincipal: `STMGNLC_cd101b3b_7d10_40fb_bcee_9b328df3b0bb`.
- Functions of that class: ruta, cargar, datos, huella, resumen and ejecutar.
- Accepted modules in BKLC.py: cd101b3b-7d10-40fb-bcee-9b328df3b0bb.
- ActuaLizacion folder: E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\CelebroLC\STMPY\ConstruccionDeVersionLC\RFC\TLLDCD.
- LC constructor: 886 folders created.
- Cycle variant: 1
- Code fingerprint: `94c00af5236da56ebf968bece8edac91f7348303053cf8f3af39cf46f9f4993b`
- Discarded file: `stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py`
- Discarded code (structure and explanation; code comments stay in Spanish):

**`panel()`** - dibuja el recuadro del panel en la terminal.

```python
    def panel(lineas, ancho=78):

        """Dibuja un recuadro ASCII con las lineas indicadas."""

        interior = ancho - 4

        envueltas = []

        for linea in lineas:

```

**`construir_ctrmd()`** - crea ctrmd y escribe los tres JSON de la construccion.

```python
    def construir_ctrmd():
        """Crea ctrmd y ActuaLizacion (carpeta unica), ejecuta LC_constructor y escribe la construccion."""
        global COPIA_SRC, ARCHIVOS_VACIOS, ESPEJO_TLLDCD, ANALISIS_CODIGO
        ACTUALIZACION.mkdir(parents=True, exist_ok=True)
        COPIA_SRC = NeuronaConstructorLCcode.ejecutar()
        # Flujo anterior (archivos vacios por lenguaje) desactivado: ahora lo cubre
        # LC_constructor.py (crear_archivo) dentro de NeuronaConstructorLCcode.
        # ARCHIVOS_VACIOS = NeuronaArchivosVaciosLC.ejecutar()
        ARCHIVOS_VACIOS = {}
        # ESPEJO_TLLDCD = NeuronaEspejoTLLDCD.ejecutar()  # desactivado para evitar flujo duplicado
        # ANALISIS_CODIGO = NeuronaAnalisisCodigoLC.ejecutar()  # desactivado para evitar flujo duplicado
        CTRMD.mkdir(parents=True, exist_ok=True)

        fecha = datetime.now(timezone.utc).isoformat()

        ficheros = [CTRMD / "construccion.json", CTRMD / "pesos_neuronales.json",
```

**`borrar_ctrmd()`** - vacia ctrmd y devuelve los nombres borrados.

```python
    def borrar_ctrmd():

        """Borra el contenido de ctrmd dejando la carpeta vacia."""

        borrados = []

        if CTRMD.is_dir():

            for hijo in list(CTRMD.iterdir()):

                if hijo.is_dir():

```

**`actualizar_informe()`** - escribe este cierre y la memoria del ciclo en el .md.

```python
    def actualizar_informe(ficheros, borrados, fecha, aceptado=None, huella=None):

        """Escribe el cierre, el codigo descartado y la memoria en el .md.



        Si llega `aceptado`, el cierre dice tambien donde quedo el archivo y

        que clase se importo en BKLC.py.

        """

```

**`main()`** - muestra el panel, espera el comando borrar y cierra la sesion.

```python
    def main():

        ficheros = construir_ctrmd()

        lineas = [

            "CICLO 2 - CONSTRUCCION EN CTRMD (TIEMPO DE EJECUCION)",

            "",

            f"Informe convertido en pesos: {DATOS['informe']} (UUID {DATOS['uuid']})",

            f"Salida de la neurona: {DATOS['salida']}",

            f"Perdida inicial: {DATOS['perdida_inicial']} | final: {DATOS['perdida_final']}",

            f"Dispositivo: {DATOS['dispositivo']} | Ejemplos: {DATOS['ejemplos']} | Epocas: {DATOS['epocas']}",

            f"Vector de entrada: {len(DATOS['vector'])} valores | Semilla: {DATOS['semilla']}",

```
- Improvement for the next generation: Variante 2: verificar la lectura de los ficheros creados en ctrmd.
- Session closed.

## Memoria del ciclo / Cycle memory

- Variante del ciclo: 1
- Huella del codigo: `94c00af5236da56ebf968bece8edac91f7348303053cf8f3af39cf46f9f4993b`
- Archivo descartado: `STMGNLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb/stmMDLC_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.py`

---

Fin del informe / End of report
