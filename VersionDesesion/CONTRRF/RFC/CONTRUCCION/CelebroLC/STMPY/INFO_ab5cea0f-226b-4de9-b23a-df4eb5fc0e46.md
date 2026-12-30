# INFO_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46

- UUID: `ab5cea0f-226b-4de9-b23a-df4eb5fc0e46`
- Fecha / Date: 2026-12-24T22:21:30.984311+00:00
- Huella del codigo / Code fingerprint (SHA-256): `78fc982634f92f3bb25ddea641f15de53070a2182b49d301484f3c89555a499d`
- Fuentes leidas / Sources read: 14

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
- `stm2/BLK1STM2.py`: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
  - clases: 3 | funciones: 7
- `stm2/BLK2STM2.py`: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
  - clases: 3 | funciones: 8
- `stm2/BLK3STM2.py`: BLK3STM2 - Gestor de entrada y salida (E/S) de archivos del sistema STM.
  - clases: 3 | funciones: 7

Total: 48 clases, 104 funciones.

### Resultado de la neurona

- Salida: 0.7551479442659278
- Dispositivo: xpu
- Perdida final: 0.00022463299784030992
- Reparto de entrenamiento: CPU 50.0% / GPU 50.0% (7 ejemplos CPU, 7 ejemplos GPU)

### Modulo importado tras procesar los pesos: stm2/BLK1STM2.py

Tras el procesamiento de los pesos neuronales, la neurona define
aqui el modulo de avisos importado por `NeuronaPrincipal.Avisos`:
- Descripcion: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
- Clases: 3 (GestorAvisos con Aviso y Contexto anidadas)
- Bloque de informacion (SHA-256): c8cea554b5c41d8a7758c460b9a8d4a034b7a2960d9382a121aa0c3f7f2dfb69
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
- Bloque de informacion (SHA-256): fdf2e532341916e6fafa8cf636777cd11d41bb90c311b3ae61cb64d0560ad8a4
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
- `stm2/BLK1STM2.py`: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
  - classes: 3 | functions: 7
- `stm2/BLK2STM2.py`: BLK2STM2 - Filtros, formato y presentacion de avisos del sistema STM.
  - classes: 3 | functions: 8
- `stm2/BLK3STM2.py`: BLK3STM2 - Gestor de entrada y salida (E/S) de archivos del sistema STM.
  - classes: 3 | functions: 7

Total: 48 classes, 104 functions.

### Neuron result

- Output: 0.7551479442659278
- Device: xpu
- Final loss: 0.00022463299784030992
- Training split: CPU 50.0% / GPU 50.0% (7 CPU examples, 7 GPU examples)

### Imported module after weight processing: stm2/BLK1STM2.py

After processing the neural weights, the neuron defines here the
warnings module imported by `NeuronaPrincipal.Avisos`:
- Description: BLK1STM2 - Gestor de avisos (sistema de warnings) adaptado al sistema STM.
- Classes: 3 (GestorAvisos with nested Aviso and Contexto)
- Information block (SHA-256): c8cea554b5c41d8a7758c460b9a8d4a034b7a2960d9382a121aa0c3f7f2dfb69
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
- Information block (SHA-256): fdf2e532341916e6fafa8cf636777cd11d41bb90c311b3ae61cb64d0560ad8a4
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

- Informe convertido en pesos neuronales: `INFO_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.md` (UUID ab5cea0f-226b-4de9-b23a-df4eb5fc0e46).
- Archivo Python ejecutado: `stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py` (se elimino al cerrar).
- Que hizo el archivo:
  1. Mostro en terminal el panel con los datos calculados.
  2. Creo `ctrmd` en tiempo de ejecucion y escribio: construccion.json, pesos_neuronales.json, vector_entrada.json.
  3. Espero el comando `borrar` por teclado.
  4. Vacio `ctrmd` (construccion.json, pesos_neuronales.json, vector_entrada.json) y actualizo este .md el 2026-12-24T22:24:23.920452+00:00.
  5. Se cerro la sesion con codigo 0.
- Codigo ACEPTADO: `STMGNLC_2b104472-a4e9-48ec-9828-ee804080c9c7/stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py` (carpeta `STMGNLC_2b104472-a4e9-48ec-9828-ee804080c9c7`).
- Clase importada en BKLC.py dentro de NeuronaPrincipal: `STMGNLC_ab5cea0f_226b_4de9_b23a_df4eb5fc0e46`.
- Funciones de esa clase: ruta, cargar, datos, huella, resumen y ejecutar.
- Modulos aceptados en BKLC.py: 2b104472-a4e9-48ec-9828-ee804080c9c7, ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.
- Carpeta ActuaLizacion: E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\CelebroLC\STMPY\ConstruccionDeVersionLC\PRY\LCtrabajando\ActuaLizacion.
- Constructor LC: 886 carpetas creadas.
- Variante del ciclo: 2
- Huella del codigo: `ec121bb3fbb8e9110c6fe499d2ec4a4b8ae6b42d9a5e05978cfc4c1abf6d936a`
- Archivo descartado: `stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py`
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
        ARCHIVOS_VACIOS = NeuronaArchivosVaciosLC.ejecutar()
        ESPEJO_TLLDCD = NeuronaEspejoTLLDCD.ejecutar()
        ANALISIS_CODIGO = NeuronaAnalisisCodigoLC.ejecutar()
        CTRMD.mkdir(parents=True, exist_ok=True)

        fecha = datetime.now(timezone.utc).isoformat()

        ficheros = [CTRMD / "construccion.json", CTRMD / "pesos_neuronales.json",

                    CTRMD / "vector_entrada.json"]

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
- Mejora para la proxima generacion: Variante 3: medir el tamano total escrito en ctrmd.
- Sesion cerrada.

### English

- Report converted into neural weights: `INFO_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.md` (UUID ab5cea0f-226b-4de9-b23a-df4eb5fc0e46).
- Python file that ran: `stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py` (deleted on close).
- What the file did:
  1. Printed the panel in the terminal.
  2. Created `ctrmd` at runtime and wrote: construccion.json, pesos_neuronales.json, vector_entrada.json.
  3. Waited for the `borrar` command.
  4. Emptied `ctrmd` (construccion.json, pesos_neuronales.json, vector_entrada.json) and updated this .md on 2026-12-24T22:24:23.920452+00:00.
  5. Closed the session with code 0.
- ACCEPTED code: `STMGNLC_2b104472-a4e9-48ec-9828-ee804080c9c7/stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py` (folder `STMGNLC_2b104472-a4e9-48ec-9828-ee804080c9c7`).
- Class imported into BKLC.py inside NeuronaPrincipal: `STMGNLC_ab5cea0f_226b_4de9_b23a_df4eb5fc0e46`.
- Functions of that class: ruta, cargar, datos, huella, resumen and ejecutar.
- Accepted modules in BKLC.py: 2b104472-a4e9-48ec-9828-ee804080c9c7, ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.
- ActuaLizacion folder: E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\CelebroLC\STMPY\ConstruccionDeVersionLC\PRY\LCtrabajando\ActuaLizacion.
- LC constructor: 886 folders created.
- Cycle variant: 2
- Code fingerprint: `ec121bb3fbb8e9110c6fe499d2ec4a4b8ae6b42d9a5e05978cfc4c1abf6d936a`
- Discarded file: `stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py`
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
        ARCHIVOS_VACIOS = NeuronaArchivosVaciosLC.ejecutar()
        ESPEJO_TLLDCD = NeuronaEspejoTLLDCD.ejecutar()
        ANALISIS_CODIGO = NeuronaAnalisisCodigoLC.ejecutar()
        CTRMD.mkdir(parents=True, exist_ok=True)

        fecha = datetime.now(timezone.utc).isoformat()

        ficheros = [CTRMD / "construccion.json", CTRMD / "pesos_neuronales.json",

                    CTRMD / "vector_entrada.json"]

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
- Improvement for the next generation: Variante 3: medir el tamano total escrito en ctrmd.
- Session closed.

## Memoria del ciclo / Cycle memory

- Variante del ciclo: 2
- Huella del codigo: `ec121bb3fbb8e9110c6fe499d2ec4a4b8ae6b42d9a5e05978cfc4c1abf6d936a`
- Archivo descartado: `STMGNLC_2b104472-a4e9-48ec-9828-ee804080c9c7/stmMDLC_ab5cea0f-226b-4de9-b23a-df4eb5fc0e46.py`

---

Fin del informe / End of report
