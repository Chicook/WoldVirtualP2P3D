"""CICLO_<uuid>.py - ciclo 2 generado por BKLC.NeuronaPrincipal.CicloInforme.



Que hace al ejecutarlo:

  1. Muestra en terminal lo que construye (panel de informacion).

  2. Crea ConsTructorBKPRCN/ctrmd en tiempo de ejecucion y escribe la

     construccion: construccion.json, pesos_neuronales.json y

     vector_entrada.json.

  2b. Crea la carpeta ActuaLizacion_<uuid> dentro de

     ConstruccionDeVersionLC/PRY/LCtrabajando y ejecuta LC_constructor.py

     (importado desde STM_RFC/STM_RFPRMN) para generar la estructura.

  3. Espera por teclado el comando `borrar` o el comando `aceptado`.

     - `borrar`: vacia ctrmd, actualiza el INFO_<uuid>.md con el cierre del

       ciclo (español e ingles), registra el codigo descartado (nombre,

       huella y fragmentos explicados) y borra este .py.

     - `aceptado`: vacia ctrmd, guarda este archivo en la carpeta

       STMGNLC_<uuid> con el nombre stmMDLC_<uuid>.py y lo importa en

       BKLC.py dentro de class NeuronaPrincipal como una clase concreta

       con sus funciones principales. La carpeta es la misma hasta llegar

       a 10 modulos aceptados; despues se abre otra carpeta.

     - `reinicio`: pone el contador de modulos aceptados a cero, borra las

       carpetas STMGNLC_<uuid> con sus archivos, borra la carpeta

       ActuaLizacion_<uuid> de esta sesion y borra tambien este .py y

       el INFO_<uuid>.md de la sesion.

     En los tres casos se cierra la sesion con codigo 0.

"""

import hashlib

import json

import os

import shutil

import stat

import textwrap

from datetime import datetime, timezone

from pathlib import Path



# Datos del informe convertidos en pesos neuronales (generados por BKLC).

DATOS = {'uuid': 'cd101b3b-7d10-40fb-bcee-9b328df3b0bb', 'informe': 'INFO_cd101b3b-7d10-40fb-bcee-9b328df3b0bb.md', 'semilla': 1198781362, 'vector': [0.2784313725490196, 0.45098039215686275, 0.9529411764705882, 0.6980392156862745, 0.7411764705882353, 0.050980392156862744, 0.0196078431372549, 0.2196078431372549, 0.47843137254901963, 0.5372549019607843, 0.023529411764705882, 0.6941176470588235, 0.10980392156862745, 0.6627450980392157, 0.00392156862745098, 0.12156862745098039], 'nombres': ['md_00', 'md_01', 'md_02', 'md_03', 'md_04', 'md_05', 'md_06', 'md_07', 'md_08', 'md_09', 'md_10', 'md_11', 'md_12', 'md_13', 'md_14', 'md_15'], 'ejemplos': 13, 'epocas': 100, 'perdida_inicial': 2.0072939104550955, 'perdida_final': 0.0006051500798601929, 'salida': 0.7353500013441301, 'dispositivo': 'xpu', 'pesos': {'semilla': 1198781362, 'n_entradas': 16, 'n_ocultas': 4, 'w_oculta': [[0.2176250879873833, 0.2677997719614818, 0.04068581574386745, -0.5799871483031883], [0.5672768491436678, -0.2610455268039607, 0.030158540346350196, -0.2242112132267844], [0.08480142868911379, 0.3140689091310954, -0.03517133605203353, -0.14671943995419537], [-0.23249337267860815, 0.2576289574597863, 0.15546088923912948, -0.11211115466255403], [-0.05806678609474946, -0.4822703502532578, 0.21974587581577604, -0.3571967012453194], [0.2989622889227982, 0.015065695686192888, -0.17848582201952004, -0.49030822417763537], [0.08849899354882662, 0.18954970834713414, 0.2741245153655632, -0.2880894434093314], [0.25249762890989746, 0.31643965527756784, 0.409757666295655, 0.05986521109515958], [-0.13911857553430734, -0.6102793664991154, 0.6061650790286801, 0.18502782676843013], [0.37649118229717987, -0.44183939507445136, 0.5136141987644913, -0.002491921510357419], [-0.32207420747543275, -0.44002648310584813, -0.16011111614686566, -0.21884118163557478], [0.015189388330176998, -0.039209401052550046, -0.007651368792320523, -0.049785813069967835], [0.3041967687123945, -0.5150724663068312, 0.5403883514599499, 0.24984346740670454], [-0.1824046246768084, -0.2234529095985659, -0.24887030910334887, -0.07440882589273407], [-0.0675084478765666, -0.47845617251328376, 0.0774159171847284, -0.11880991700223618], [0.5512868105174272, -0.06212000138257048, 0.4939574621894575, -0.2963267655262381]], 'b_oculta': [-0.23804417655885762, 0.17258145528794233, -0.23101205238454875, -0.33393819741817343], 'w_salida': [0.21068868327133858, -0.3097728675971016, 0.3927111473481646, -1.0029753233013103], 'b_salida': 0.6912309363956617}, 'variante': 1, 'archivo_anterior': '', 'huella_anterior': '', 'mejora_siguiente': 'Variante 2: verificar la lectura de los ficheros creados en ctrmd.'}



# Ruta de este archivo. Si se acepta, pasa a STMGNLC_<uuid>/ y la raiz

# sigue siendo E:/STMPY (la carpeta de BKLC.py).

PROPIO = Path(__file__).resolve()

RAIZ = PROPIO.parent.parent if PROPIO.parent.name.startswith("STMGNLC_") else PROPIO.parent

CTRMD = RAIZ / "ConsTructorBKPRCN" / "ctrmd"

# Carpeta de trabajo de LC (equivale a ConstruccionDeVersionLC/PRY/LCtrabajando).

LC_TRABAJANDO = RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD"
ACTUALIZACION = LC_TRABAJANDO

INFORME = RAIZ / DATOS["informe"]

MARCA = "## Cierre del ciclo 2 / Cycle 2 close"



# Variante del ciclo: cambia en cada generacion (BKLC usa la memoria del .md).

VARIANTE = DATOS["variante"]

# Resultado de ejecutar NeuronaConstructorLCcode (lo llena construir_ctrmd).

COPIA_SRC = {}

# Resultado de crear archivos vacios por lenguaje (lo llena construir_ctrmd).
ARCHIVOS_VACIOS = {}
# Resultado de espejar TLLDCD/src como archivos vacios (lo llena construir_ctrmd).
ESPEJO_TLLDCD = {}
# Resultado de copiar las primeras lineas de TLLDCD/src a ActuaLizacion.
ANALISIS_CODIGO = {}
# Resultado de refactorizar con RFPRMN ds ialocal (lo llena el comando).
REFACTORIZACION_LC = {}





def panel(lineas, ancho=78):

    """Dibuja un recuadro ASCII con las lineas indicadas."""

    interior = ancho - 4

    envueltas = []

    for linea in lineas:

        if not linea:

            envueltas.append("")

        else:

            envueltas.extend(textwrap.wrap(linea, width=interior) or [""])

    borde = "+" + "-" * (ancho - 2) + "+"

    filas = [borde]

    for linea in envueltas:

        filas.append("| " + linea.ljust(interior) + " |")

    filas.append(borde)

    return "\n".join(filas)





def ruta_propia():

    """Devuelve la ruta de este archivo, tambien despues de aceptarlo."""

    return PROPIO if PROPIO.exists() else Path(__file__).resolve()





def fragmento(nombre, n=14):

    """Devuelve las primeras `n` lineas de la funcion `nombre` de este archivo."""

    try:

        lineas = ruta_propia().read_text(encoding="utf-8").splitlines()

    except OSError:

        return f"# sin codigo: {nombre}"

    recorte, dentro = [], False

    for linea in lineas:

        if linea.startswith(f"def {nombre}("):

            dentro = True

        if dentro:

            recorte.append(linea)

            if len(recorte) >= n:

                break

    return "\n".join(recorte) or f"# funcion {nombre} no encontrada"





def bloque_codigo(nombre, explicacion, n=14):

    """Devuelve un fragmento de codigo con su explicacion para el .md."""

    cuerpo = textwrap.indent(fragmento(nombre, n), "    ")

    return f"**`{nombre}()`** - {explicacion}\n\n```python\n{cuerpo}\n```\n"





def borrar_carpeta(ruta):

    """Borra una carpeta completa, tambien si tiene ficheros de solo lectura."""

    ruta = Path(ruta)

    if not ruta.is_dir():

        return False



    def _quitar_solo_lectura(funcion, camino, _excinfo):

        try:

            os.chmod(camino, stat.S_IWRITE | stat.S_IREAD)

            funcion(camino)

        except OSError:

            pass



    try:

        shutil.rmtree(ruta, onexc=_quitar_solo_lectura)

    except OSError:

        pass

    return not ruta.exists()





class NeuronaConstructorLCcode:

    """Importa y ejecuta LC_constructor.py (desde STM_RFC/STM_RFPRMN).



    En lugar de copiar TLLDCD/src completo, crea solo la estructura de

    carpetas dentro de ActuaLizacion (carpeta unica, dentro de LCtrabajando),

    mucho mas rapido.

    """



    LC_CONSTRUCTOR = RAIZ.parents[1] / "STM_RFC" / "STM_RFPRMN" / "LC_constructor.py"



    @classmethod

    def cargar(cls):

        """Importa LC_constructor.py como modulo y lo devuelve."""

        ruta = cls.LC_CONSTRUCTOR

        if not ruta.is_file():

            raise FileNotFoundError(ruta)

        import importlib.util as _iu

        especificacion = _iu.spec_from_file_location("LC_constructor", ruta)

        if especificacion is None or especificacion.loader is None:

            raise ImportError(ruta.name)

        modulo = _iu.module_from_spec(especificacion)

        especificacion.loader.exec_module(modulo)

        return modulo



    @classmethod

    def ejecutar(cls):

        """Crea ActuaLizacion_<uuid> y ejecuta LC_constructor dentro de ella."""

        import os as _os

        ACTUALIZACION.mkdir(parents=True, exist_ok=True)

        try:

            LC = cls.cargar()

        except Exception as error:

            return {"ok": False, "error": f"{type(error).__name__}: {error}",

                    "carpeta": str(ACTUALIZACION), "jerarquia": 0}

        setattr(LC, "RUTA_EJECUCION", ACTUALIZACION)

        setattr(LC, "RUTA_PREDETERMINADA", str(ACTUALIZACION))

        try:

            LC.activar_ruta_ejecucion()

        except Exception:

            try:

                _os.chdir(ACTUALIZACION)

            except OSError:

                pass

            ACTUALIZACION.mkdir(parents=True, exist_ok=True)

        try:

            resultado = LC.crear_archivo()

        except Exception as error:

            return {"ok": False, "error": f"{type(error).__name__}: {error}",

                    "carpeta": str(ACTUALIZACION), "jerarquia": 0}

        return {"ok": bool(resultado.get("ok", False)),

                "carpeta": str(ACTUALIZACION),

                "jerarquia": resultado.get("total", 0),

                "error": resultado.get("error", "")}





class NeuronaArchivosVaciosLC:

    """Crea archivos vacios por lenguaje en todas las carpetas de ActuaLizacion.



    Importa RFPRMN.py (desde STM_RFC/STM_RFPRMN) y usa su comando

    'crear archivo' (crear_archivo) para crear, en cada carpeta de la

    estructura generada por LC_constructor, un archivo vacio por cada

    lenguaje de programacion registrado (python, csharp, html, ...).

    Los archivos se crean vacios (sin codigo).

    """



    RFPRMN_MOD = RAIZ.parents[1] / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py"



    @classmethod

    def cargar(cls):

        ruta = cls.RFPRMN_MOD

        if not ruta.is_file():

            raise FileNotFoundError(ruta)

        import importlib.util as _iu

        especificacion = _iu.spec_from_file_location("RFPRMN", ruta)

        if especificacion is None or especificacion.loader is None:

            raise ImportError(ruta.name)

        modulo = _iu.module_from_spec(especificacion)

        especificacion.loader.exec_module(modulo)

        return modulo



    @classmethod

    def lenguajes_registrados(cls):

        try:

            rf = cls.cargar()

            exts = getattr(rf, "EXTENSIONES_POR_LENGUAJE", None)

            if exts is None:

                exts = getattr(rf, "EXTENSIONES_POR_LENGUAJE", None)

            if not exts:

                return ["python", "csharp", "html"]

            vistos = set()

            langs = []

            for nombre, ext in exts.items():

                if ext in vistos:

                    continue

                vistos.add(ext)

                langs.append(nombre)

            return langs or ["python", "csharp", "html"]

        except Exception:

            return ["python", "csharp", "html"]



    @classmethod

    def ejecutar(cls, carpeta_raiz=None):

        if carpeta_raiz is None:

            carpeta_raiz = ACTUALIZACION

        carpeta_raiz = Path(carpeta_raiz)

        carpeta_raiz.mkdir(parents=True, exist_ok=True)

        try:

            rf = cls.cargar()

        except Exception as error:

            return {"ok": False, "error": f"{type(error).__name__}: {error}",

                    "creados": 0, "carpetas": 0}

        try:

            instancia = rf.RFPRMN()

        except Exception:

            instancia = None

        crear_fn = None

        if instancia is not None and hasattr(instancia, "crear_archivo"):

            crear_fn = instancia.crear_archivo

        else:

            try:

                crear_fn = rf.crear_archivo

            except Exception:

                crear_fn = None

        if crear_fn is None:

            return {"ok": False, "error": "crear_archivo no disponible",

                    "creados": 0, "carpetas": 0}

        langs = cls.lenguajes_registrados()

        creados = 0

        carpetas = 0

        for dirpath, dirnames, filenames in os.walk(carpeta_raiz):

            carpetas += 1

            for lang in langs:

                try:

                    crear_fn(str(dirpath), "modulo", lang)

                    creados += 1

                except Exception:

                    pass

        return {"ok": True, "creados": creados, "carpetas": carpetas,

                "lenguajes": langs}





def crear_archivos_vacios():
    """Crea archivos vacios por lenguaje en ActuaLizacion y devuelve el resultado."""
    global ARCHIVOS_VACIOS
    # Flujo anterior (archivos vacios por lenguaje) desactivado: ahora lo cubre
    # LC_constructor.py (crear_archivo) dentro de NeuronaConstructorLCcode.
    # ARCHIVOS_VACIOS = NeuronaArchivosVaciosLC.ejecutar()
    ARCHIVOS_VACIOS = {}
    return ARCHIVOS_VACIOS


class NeuronaEspejoTLLDCD:
    """Espeja TLLDCD/src en ActuaLizacion con archivos vacios (sin codigo).

    Recorre la jerarquia de TLLDCD/src y crea, en ActuaLizacion, un
    archivo vacio por cada archivo de codigo encontrado, conservando la
    misma ruta relativa. No borra ni modifica los archivos existentes
    (los otros se conservan). Solo se crean archivos con extensiones de
    codigo; el resto se omite.
    """

    TLLDCD_SRC = RAIZ.parents[1] / "TLLDCD" / "src"
    CODIGO_EXTS = {
        ".py", ".cs", ".gd", ".gdshader", ".html", ".css", ".js", ".ts",
        ".jsx", ".tsx", ".xaml", ".bat", ".ps1", ".sh", ".cpp", ".c", ".h",
        ".hpp", ".java", ".php", ".rb", ".go", ".rs", ".sql", ".xml", ".json",
        ".config", ".props", ".targets", ".csproj", ".sln", ".razor", ".vb",
    }
    EXCLUIR_CARPETAS = {".pytest_cache", "bin", "obj", "__pycache__", ".git",
                        "node_modules", "venv", ".venv"}

    @classmethod
    def ejecutar(cls, origen=None, destino=None):
        if origen is None:
            origen = cls.TLLDCD_SRC
        if destino is None:
            destino = ACTUALIZACION
        origen = Path(origen)
        destino = Path(destino)
        if not origen.is_dir():
            return {"ok": False, "error": f"origen no existe: {origen}",
                    "creados": 0, "carpetas": 0, "omitidos": 0}
        destino.mkdir(parents=True, exist_ok=True)
        creados = 0
        carpetas = 0
        omitidos = 0
        for dirpath, dirnames, filenames in os.walk(origen):
            dirnames[:] = [d for d in dirnames
                           if d not in cls.EXCLUIR_CARPETAS]
            try:
                rel = Path(dirpath).relative_to(origen)
            except ValueError:
                continue
            target_dir = destino / rel
            target_dir.mkdir(parents=True, exist_ok=True)
            carpetas += 1
            for nombre in filenames:
                ext = Path(nombre).suffix.lower()
                if ext not in cls.CODIGO_EXTS:
                    omitidos += 1
                    continue
                target_file = target_dir / nombre
                if not target_file.exists():
                    try:
                        target_file.touch()
                        creados += 1
                    except OSError:
                        pass
        return {"ok": True, "creados": creados, "carpetas": carpetas,
                "omitidos": omitidos}


def espejo_tlldcd():
    """Espeja TLLDCD/src en ActuaLizacion con archivos vacios y devuelve el resultado."""
    global ESPEJO_TLLDCD
    ESPEJO_TLLDCD = NeuronaEspejoTLLDCD.ejecutar()
    return ESPEJO_TLLDCD


class NeuronaAnalisisCodigoLC:
    """Analiza el codigo de TLLDCD/src y copia las primeras lineas a ActuaLizacion.

    Para cada archivo de codigo de TLLDCD/src, lee desde la linea 1 hasta
    MAX_LINEAS (por defecto 300) y escribe ese fragmento en el archivo
    espejo correspondiente de ActuaLizacion (misma ruta relativa). Crea las
    carpetas necesarias y no borra los archivos existentes: solo escribe el
    fragmento en su lugar.
    """

    TLLDCD_SRC = RAIZ.parents[1] / "TLLDCD" / "src"
    MAX_LINEAS = 300
    CODIGO_EXTS = NeuronaEspejoTLLDCD.CODIGO_EXTS
    EXCLUIR_CARPETAS = NeuronaEspejoTLLDCD.EXCLUIR_CARPETAS

    @classmethod
    def ejecutar(cls, origen=None, destino=None, max_lineas=None):
        if origen is None:
            origen = cls.TLLDCD_SRC
        if destino is None:
            destino = ACTUALIZACION
        if max_lineas is None:
            max_lineas = cls.MAX_LINEAS
        origen = Path(origen)
        destino = Path(destino)
        if not origen.is_dir():
            return {"ok": False, "error": f"origen no existe: {origen}",
                    "creados": 0, "carpetas": 0, "lineas": 0}
        destino.mkdir(parents=True, exist_ok=True)
        creados = 0
        carpetas = 0
        total_lineas = 0
        for dirpath, dirnames, filenames in os.walk(origen):
            dirnames[:] = [d for d in dirnames
                           if d not in cls.EXCLUIR_CARPETAS]
            try:
                rel = Path(dirpath).relative_to(origen)
            except ValueError:
                continue
            target_dir = destino / rel
            target_dir.mkdir(parents=True, exist_ok=True)
            carpetas += 1
            for nombre in filenames:
                ext = Path(nombre).suffix.lower()
                if ext not in cls.CODIGO_EXTS:
                    continue
                src_file = Path(dirpath) / nombre
                target_file = target_dir / nombre
                try:
                    lineas = src_file.read_text(encoding="utf-8", errors="replace").splitlines()
                except OSError:
                    continue
                fragmento = lineas[:max_lineas]
                try:
                    target_file.write_text("\n".join(fragmento) + ("\n" if fragmento else ""),
                                           encoding="utf-8")
                    creados += 1
                    total_lineas += len(fragmento)
                except OSError:
                    pass
        return {"ok": True, "creados": creados, "carpetas": carpetas,
                "lineas": total_lineas, "max_lineas": max_lineas}


def analizar_tlldcd(max_lineas=300):
    """Analiza TLLDCD/src y copia las primeras lineas a ActuaLizacion."""
    global ANALISIS_CODIGO
    ANALISIS_CODIGO = NeuronaAnalisisCodigoLC.ejecutar(max_lineas=max_lineas)
    return ANALISIS_CODIGO


class NeuronaRefactorLC:
    """Instancia RFPRMN.py y ejecuta el comando 'ds ialocal' sobre un archivo.

    En lugar de pedir el archivo por teclado, el sistema escoge el archivo
    a refactorizar (preferentemente el modulo aceptado STMGNLC_*, o el
    primer archivo de codigo de ActuaLizacion). Llama a RFPRMN.comando_ds_ialocal
    alimentando la ruta automaticamente.
    """

    RFPRMN_MOD = RAIZ.parents[1] / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py"

    @classmethod
    def cargar(cls):
        ruta = cls.RFPRMN_MOD
        if not ruta.is_file():
            raise FileNotFoundError(ruta)
        import importlib.util as _iu
        especificacion = _iu.spec_from_file_location("RFPRMN", ruta)
        if especificacion is None or especificacion.loader is None:
            raise ImportError(ruta.name)
        modulo = _iu.module_from_spec(especificacion)
        especificacion.loader.exec_module(modulo)
        return modulo

    @classmethod
    def archivo_objetivo(cls):
        stmpy = RAIZ
        for d in sorted(stmpy.glob("STMGNLC_*")):
            for f in sorted(d.glob("stmMDLC_*.py")):
                return f
        for p in sorted(ACTUALIZACION.rglob("*")):
            if p.is_file() and p.suffix.lower() in NeuronaEspejoTLLDCD.CODIGO_EXTS:
                return p
        return None

    @classmethod
    def ejecutar(cls):
        global REFACTORIZACION_LC
        objetivo = cls.archivo_objetivo()
        if objetivo is None:
            REFACTORIZACION_LC = {"ok": False, "error": "sin archivo objetivo"}
            return REFACTORIZACION_LC
        try:
            rf = cls.cargar()
        except Exception as error:
            REFACTORIZACION_LC = {"ok": False, "error": f"{type(error).__name__}: {error}"}
            return REFACTORIZACION_LC
        # Respuestas automaticas: primero la ruta, luego 's' a las confirmaciones.
        respuestas = iter([str(objetivo)] + ["s"] * 50)
        import builtins as _b
        original_input = _b.input
        def _input_automatico(prompt=""):
            try:
                return next(respuestas)
            except StopIteration:
                return "s"
        _b.input = _input_automatico
        try:
            ok = rf.comando_ds_ialocal()
        except Exception as error:
            ok = False
            error_txt = f"{type(error).__name__}: {error}"
        else:
            error_txt = ""
        finally:
            _b.input = original_input
        REFACTORIZACION_LC = {"ok": bool(ok), "archivo": str(objetivo),
                              "error": error_txt}
        return REFACTORIZACION_LC


def refactorizar_lc():
    """Ejecuta el refactor con RFPRMN ds ialocal sobre el archivo elegido."""
    global REFACTORIZACION_LC
    REFACTORIZACION_LC = NeuronaRefactorLC.ejecutar()
    return REFACTORIZACION_LC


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

                CTRMD / "vector_entrada.json"]

    construccion = {

        "ciclo": 2,

        "uuid": DATOS["uuid"],

        "informe": DATOS["informe"],

        "fecha": fecha,

        "semilla": DATOS["semilla"],

        "salida": DATOS["salida"],

        "perdida_inicial": DATOS["perdida_inicial"],

        "perdida_final": DATOS["perdida_final"],

        "dispositivo": DATOS["dispositivo"],

        "ejemplos": DATOS["ejemplos"],

        "epocas": DATOS["epocas"],

        "ficheros": [f.name for f in ficheros],

        "refactorizacion": str(ACTUALIZACION),

        "src": str(ACTUALIZACION),

        "lc_constructor": str(NeuronaConstructorLCcode.LC_CONSTRUCTOR),

                "src_copiado": COPIA_SRC,
        "archivos_vacios": ARCHIVOS_VACIOS,
        # "espejo_tlldcd": ESPEJO_TLLDCD,
        # "analisis_codigo": ANALISIS_CODIGO,
    }

    ficheros[0].write_text(json.dumps(construccion, indent=2, ensure_ascii=False), encoding="utf-8")

    ficheros[1].write_text(json.dumps(DATOS["pesos"], indent=2, ensure_ascii=False), encoding="utf-8")

    vector = {"nombres": DATOS["nombres"], "vector": DATOS["vector"]}

    ficheros[2].write_text(json.dumps(vector, indent=2, ensure_ascii=False), encoding="utf-8")

    return ficheros





def borrar_ctrmd():

    """Borra el contenido de ctrmd dejando la carpeta vacia."""

    borrados = []

    if CTRMD.is_dir():

        for hijo in list(CTRMD.iterdir()):

            if hijo.is_dir():

                borrar_carpeta(hijo)

            else:

                try:

                    hijo.unlink()

                    borrados.append(hijo.name)

                except OSError:

                    pass

    return borrados



# Marcas del bloque de modulos aceptados en BKLC.py. Se arman por partes

# para que este mismo archivo no coincida con ellas al buscarlas.

MARCA_INICIO = "# @@STMGNLC" + "_INICIO@@"

MARCA_FIN = "# @@STMGNLC" + "_FIN@@"

# Modulos aceptados que caben en una carpeta. Al llegar a este numero, el

# siguiente modulo aceptado abre una carpeta nueva con su propio uuid.

LIMITE_CARPETA = 10





def clase_aceptada(uuid, variante, relativa, informe):

    """Devuelve el codigo de la clase que se importa en NeuronaPrincipal.



    La clase se llama STMGNLC_<uuid> (los guiones pasan a rayas bajas para

    que el nombre sea valido en Python). Sus funciones principales leen el

    archivo aceptado: ruta, cargar, datos, huella, resumen y ejecutar.

    """

    ident = "STMGNLC_" + uuid.replace("-", "_")

    lineas = [

        "",

        "# ------------------------------------------------ modulo aceptado",

        f"class {ident}:",

        f'    """Modulo aceptado con el comando aceptado (variante {variante}).',

        "",

        f"    Archivo: {relativa}",

        "    Lee ese archivo y devuelve sus datos del ciclo.",

        '    """',

        "",

        "    UUID = " + repr(uuid),

        f"    VARIANTE = {variante}",

        "    RUTA = " + repr(relativa),

        "    INFORME = " + repr(informe),

        "",

        "    @classmethod",

        "    def ruta(cls) -> Path:",

        '        """Devuelve la ruta del archivo aceptado."""',

        "        return Path(__file__).resolve().parent / cls.RUTA",

        "",

        "    @classmethod",

        "    def cargar(cls):",

        '        """Carga el archivo aceptado como modulo y lo devuelve."""',

        "        ruta = cls.ruta()",

        "        if not ruta.is_file():",

        "            raise FileNotFoundError(ruta)",

        '        especificacion = importlib.util.spec_from_file_location(f"stmMDLC_{cls.UUID}", ruta)',

        "        if especificacion is None or especificacion.loader is None:",

        "            raise ImportError(ruta.name)",

        "        modulo = importlib.util.module_from_spec(especificacion)",

        "        especificacion.loader.exec_module(modulo)",

        "        return modulo",

        "",

        "    @classmethod",

        "    def datos(cls) -> dict:",

        '        """Devuelve los datos del ciclo del archivo aceptado."""',

        "        try:",

        "            datos = dict(cls.cargar().DATOS)",

        "        except Exception:",

        "            return {}",

        "        claves = ('uuid', 'informe', 'variante', 'salida', 'epocas', 'perdida_final')",

        "        return {clave: datos.get(clave) for clave in claves}",

        "",

        "    @classmethod",

        "    def huella(cls) -> str:",

        '        """Devuelve el SHA-256 del archivo aceptado (vacio si falta)."""',

        "        try:",

        "            return hashlib.sha256(cls.ruta().read_bytes()).hexdigest()",

        "        except OSError:",

        '            return ""',

        "",

        "    @classmethod",

        "    def resumen(cls) -> dict:",

        '        """Devuelve clase, uuid, variante, ruta, informe y datos."""',

        "        return {",

        '            "clase": cls.__name__,',

        '            "uuid": cls.UUID,',

        '            "variante": cls.VARIANTE,',

        '            "ruta": cls.RUTA,',

        '            "informe": cls.INFORME,',

        '            "huella": cls.huella(),',

        '            "datos": cls.datos(),',

        "        }",

        "",

        "    @classmethod",

        "    def ejecutar(cls) -> dict:",

        '        """Devuelve el resumen y confirma que el modulo se carga."""',

        "        resumen = cls.resumen()",

        '        resumen["cargado"] = bool(resumen["datos"])',

        "        return resumen",

    ]

    return "\n".join("    " + linea if linea else "" for linea in lineas)





def leer_registro():

    """Lee en BKLC.py los modulos aceptados y la carpeta en uso.



    Devuelve (uuids, carpeta, cuenta): los uuid de todas las clases

    aceptadas, el uuid de la carpeta STMGNLC_<uuid> en uso y cuantos

    modulos hay dentro de esa carpeta.

    """

    texto = (RAIZ / "BKLC.py").read_text(encoding="utf-8")

    if MARCA_INICIO not in texto or MARCA_FIN not in texto:

        raise RuntimeError("BKLC.py no tiene el bloque de modulos aceptados")

    previo = texto.split(MARCA_INICIO, 1)[1].split(MARCA_FIN, 1)[0]

    uuids, carpeta, cuenta = [], "", 0

    for linea in previo.splitlines():

        resto = linea.strip()

        if resto.startswith("UUID = "):

            valor = resto[7:].strip().strip("'").strip('"')

            if valor and valor not in uuids:

                uuids.append(valor)

        elif resto.startswith("CARPETA_ACEPTADOS"):

            carpeta = resto.split("=", 1)[1].strip().strip("'").strip('"')

        elif resto.startswith("MODULOS_EN_CARPETA"):

            try:

                cuenta = int(resto.split("=", 1)[1].strip())

            except (IndexError, ValueError):

                cuenta = 0

    return uuids, carpeta, cuenta





def vaciar_en_bklc():

    """Deja vacio el bloque de modulos aceptados de BKLC.py.



    El contador de modulos añadidos queda a cero y no se conserva ninguna

    clase aceptada.

    """

    ruta_bklc = RAIZ / "BKLC.py"

    texto = ruta_bklc.read_text(encoding="utf-8")

    if MARCA_INICIO not in texto or MARCA_FIN not in texto:

        raise RuntimeError("BKLC.py no tiene el bloque de modulos aceptados")

    cabeza, resto = texto.split(MARCA_INICIO, 1)

    _, cola = resto.split(MARCA_FIN, 1)

    region = ("    " + MARCA_INICIO + "\n"

              "    MODULOS_ACEPTADOS: tuple[str, ...] = ()\n"

              "    CARPETA_ACEPTADOS: str = ''\n"

              "    MODULOS_EN_CARPETA: int = 0\n"

              "    " + MARCA_FIN)

    ruta_bklc.write_text(cabeza.rstrip(" ") + region + cola, encoding="utf-8")





def reiniciar_aceptados():

    """Pone el contador a cero y borra todo lo creado hasta ActuaLizacion.



    Quita las clases aceptadas del bloque de BKLC.py y borra del disco las

    carpetas con los archivos aceptados, la refactorizacion srcSTM_<uuid>,

    las sesiones EnTreNamientoLC_<uuid> y la carpeta ActuaLizacion. Devuelve

    los datos del reinicio.

    """

    import os as _os

    aceptados, carpeta, cuenta = leer_registro()

    carpetas = []

    # Volver a la raiz antes de borrar por si el proceso esta dentro de

    # ActuaLizacion (Windows no permite borrar la carpeta en uso).

    try:

        _os.chdir(RAIZ)

    except OSError:

        pass

    for patron in ("STMGNLC_*", "srcSTM_*"):

        for hijo in sorted(RAIZ.glob(patron)):

            if borrar_carpeta(hijo):

                carpetas.append(hijo.name)

    # Sesiones EnTreNamientoLC_<uuid> (incluida la inventariada) bajo CelebroLC.

    celebro = RAIZ.parent

    if celebro.is_dir():

        for hijo in sorted(celebro.glob("EnTreNamientoLC_*")):

            if borrar_carpeta(hijo):

                carpetas.append(hijo.name)

    # ActuaLizacion compartida: se borra completa para dejar limpio el reset.

    if borrar_carpeta(ACTUALIZACION):

        carpetas.append(ACTUALIZACION.name)

    vaciar_en_bklc()

    return {"carpetas": carpetas, "aceptados": aceptados,

            "carpeta": carpeta, "cuenta": cuenta}





def importar_en_bklc(uuid, variante, relativa, informe, grupo, cuenta):

    """Importa el archivo aceptado en BKLC.py dentro de NeuronaPrincipal.



    Reescribe solo el bloque entre las marcas de BKLC.py: conserva las

    clases aceptadas antes y añade la de este archivo. Guarda tambien la

    carpeta en uso (`grupo`) y cuantos modulos tiene (`cuenta`). Devuelve

    la lista de uuid aceptados.

    """

    ruta_bklc = RAIZ / "BKLC.py"

    texto = ruta_bklc.read_text(encoding="utf-8")

    if MARCA_INICIO not in texto or MARCA_FIN not in texto:

        raise RuntimeError("BKLC.py no tiene el bloque de modulos aceptados")

    cabeza, resto = texto.split(MARCA_INICIO, 1)

    previo, cola = resto.split(MARCA_FIN, 1)

    cabeza = cabeza.rstrip(" ")

    # uuid ya aceptados: se leen de las lineas `UUID = ...` de las clases.

    aceptados = []

    for linea in previo.splitlines():

        resto_linea = linea.strip()

        if resto_linea.startswith("UUID = "):

            valor = resto_linea[7:].strip().strip("'").strip('"')

            if valor and valor not in aceptados:

                aceptados.append(valor)

    if uuid not in aceptados:

        aceptados.append(uuid)

    # El codigo de las clases aceptadas antes se copia tal cual.

    lineas_previas = previo.splitlines(keepends=True)

    corte = 0

    for indice, linea in enumerate(lineas_previas):

        if "MODULOS_EN_CARPETA" in linea:

            corte = indice + 1

            break

    clases_previas = "".join(lineas_previas[corte:]).rstrip()

    registro = ("    MODULOS_ACEPTADOS: tuple[str, ...] = ("

                + ", ".join(repr(valor) for valor in aceptados)

                + ("," if len(aceptados) == 1 else "") + ")\n"

                "    CARPETA_ACEPTADOS: str = " + repr(grupo) + "\n"

                f"    MODULOS_EN_CARPETA: int = {int(cuenta)}")

    region = "    " + MARCA_INICIO + "\n" + registro + "\n"

    if clases_previas:

        region += clases_previas.rstrip() + "\n"

    region += clase_aceptada(uuid, variante, relativa, informe).rstrip() + "\n"

    region += "    " + MARCA_FIN

    ruta_bklc.write_text(cabeza + region + cola, encoding="utf-8")

    return aceptados





def aceptar_codigo():

    """Guarda este .py en STMGNLC_<uuid> y lo importa en BKLC.py.



    La carpeta es la misma hasta llegar a LIMITE_CARPETA (10) modulos

    aceptados. Al pasar de 10 se abre una carpeta nueva con el uuid de este

    modulo. Devuelve los datos de la aceptacion para el cierre del .md.

    """

    global PROPIO

    uuid = DATOS["uuid"]

    aceptados, carpeta_uuid, cuenta = leer_registro()

    if uuid in aceptados and carpeta_uuid:

        # Este uuid ya estaba aceptado: se queda en su carpeta.

        grupo = carpeta_uuid

        cuenta_nueva = cuenta

    elif carpeta_uuid and cuenta < LIMITE_CARPETA:

        # Misma carpeta mientras no llegue a 10 modulos.

        grupo = carpeta_uuid

        cuenta_nueva = cuenta + 1

    else:

        # Carpeta nueva: este modulo estrena grupo y contador.

        grupo = uuid

        cuenta_nueva = 1

    carpeta = RAIZ / f"STMGNLC_{grupo}"

    carpeta.mkdir(parents=True, exist_ok=True)

    destino = carpeta / f"stmMDLC_{uuid}.py"

    origen = ruta_propia()

    if origen.resolve() != destino.resolve():

        shutil.move(str(origen), str(destino))

    PROPIO = destino.resolve()

    relativa = f"{carpeta.name}/{destino.name}"

    aceptados = importar_en_bklc(uuid, VARIANTE, relativa, DATOS["informe"],

                                 grupo, cuenta_nueva)

    return {

        "carpeta": carpeta.name,

        "relativa": relativa,

        "clase": "STMGNLC_" + uuid.replace("-", "_"),

        "huella": hashlib.sha256(destino.read_bytes()).hexdigest(),

        "aceptados": aceptados,

        "cuenta": cuenta_nueva,

        "limite": LIMITE_CARPETA,

    }



# Mejoras de esta variante: BKLC inserta aqui el codigo nuevo de la generacion.







def sin_memoria(texto):

    """Quita la seccion de memoria del ciclo anterior (si existe)."""

    marca = "## Memoria del ciclo / Cycle memory"

    marca_fin = "\n---\n\nFin del informe / End of report"

    if marca in texto:

        cabeza, resto = texto.split(marca, 1)

        if marca_fin in resto:

            texto = cabeza.rstrip() + marca_fin + resto.split(marca_fin, 1)[1]

        else:

            texto = cabeza.rstrip() + "\n"

    return texto





def actualizar_memoria(nombre_py, huella):

    """Escribe la memoria del ciclo (variante, huella y archivo) en el .md."""

    texto = sin_memoria(INFORME.read_text(encoding="utf-8"))

    marca = "## Memoria del ciclo / Cycle memory"

    marca_fin = "\n---\n\nFin del informe / End of report"

    bloque = (

        marca + "\n\n"

        f"- Variante del ciclo: {VARIANTE}\n"

        f"- Huella del codigo: `{huella}`\n"

        f"- Archivo descartado: `{nombre_py}`\n"

    )

    if marca_fin in texto:

        cabeza, cola = texto.split(marca_fin, 1)

        texto = cabeza.rstrip() + "\n\n" + bloque + marca_fin + cola

    else:

        texto = texto.rstrip() + "\n\n" + bloque

    INFORME.write_text(texto, encoding="utf-8")





def actualizar_informe(ficheros, borrados, fecha, aceptado=None, huella=None):

    """Escribe el cierre, el codigo descartado y la memoria en el .md.



    Si llega `aceptado`, el cierre dice tambien donde quedo el archivo y

    que clase se importo en BKLC.py.

    """

    # La memoria anterior se quita antes: el cierre va antes que la memoria

    # nueva y no se pierde al reescribirla.

    texto = sin_memoria(INFORME.read_text(encoding="utf-8"))

    marca_fin = "\n---\n\nFin del informe / End of report"

    nombre_py = ruta_propia().name

    if huella is None:

        try:

            huella = hashlib.sha256(ruta_propia().read_bytes()).hexdigest()

        except OSError:

            huella = ""

    extra_es = extra_en = ""

    if aceptado:

        extra_es = (

            f"- Codigo ACEPTADO: `{aceptado['relativa']}` (carpeta `{aceptado['carpeta']}`).\n"

            f"- Clase importada en BKLC.py dentro de NeuronaPrincipal: `{aceptado['clase']}`.\n"

            "- Funciones de esa clase: ruta, cargar, datos, huella, resumen y ejecutar.\n"

            f"- Modulos aceptados en BKLC.py: {', '.join(aceptado['aceptados'])}.\n"

            f"- Carpeta ActuaLizacion: {ACTUALIZACION}.\n"

            f"- Constructor LC: {COPIA_SRC.get('jerarquia', 0)} carpetas creadas.\n"

        )

        extra_en = (

            f"- ACCEPTED code: `{aceptado['relativa']}` (folder `{aceptado['carpeta']}`).\n"

            f"- Class imported into BKLC.py inside NeuronaPrincipal: `{aceptado['clase']}`.\n"

            "- Functions of that class: ruta, cargar, datos, huella, resumen and ejecutar.\n"

            f"- Accepted modules in BKLC.py: {', '.join(aceptado['aceptados'])}.\n"

            f"- ActuaLizacion folder: {ACTUALIZACION}.\n"

            f"- LC constructor: {COPIA_SRC.get('jerarquia', 0)} folders created.\n"

        )

    else:

        extra_es = (

            f"- Codigo BORRADO (descartado): se vacio ctrmd y se elimino el archivo.\n"

            f"- Carpeta ActuaLizacion: {ACTUALIZACION}.\n"

            f"- Constructor LC: {COPIA_SRC.get('jerarquia', 0)} carpetas creadas.\n"

        )

        extra_en = (

            f"- DELETED code (discarded): ctrmd was emptied and the file was removed.\n"

            f"- ActuaLizacion folder: {ACTUALIZACION}.\n"

            f"- LC constructor: {COPIA_SRC.get('jerarquia', 0)} folders created.\n"

        )

    # Fragmentos del propio codigo, con una explicacion de cada parte.

    codigo = "\n".join([

        bloque_codigo("panel", "dibuja el recuadro del panel en la terminal.", 10),

        bloque_codigo("construir_ctrmd", "crea ctrmd y escribe los tres JSON de la construccion.", 16),

        bloque_codigo("borrar_ctrmd", "vacia ctrmd y devuelve los nombres borrados.", 12),

        bloque_codigo("actualizar_informe", "escribe este cierre y la memoria del ciclo en el .md.", 12),

        bloque_codigo("main", "muestra el panel, espera el comando borrar y cierra la sesion.", 20),

    ])

    bloque = (

        MARCA + "\n\n"

        "### Español\n\n"

        f"- Informe convertido en pesos neuronales: `{DATOS['informe']}` (UUID {DATOS['uuid']}).\n"

        f"- Archivo Python ejecutado: `{nombre_py}` (se elimino al cerrar).\n"

        f"- Que hizo el archivo:\n"

        "  1. Mostro en terminal el panel con los datos calculados.\n"

        f"  2. Creo `ctrmd` en tiempo de ejecucion y escribio: {', '.join(f.name for f in ficheros)}.\n"

        "  3. Espero el comando `borrar` por teclado.\n"

        f"  4. Vacio `ctrmd` ({', '.join(borrados) or 'sin ficheros'}) y actualizo este .md el {fecha}.\n"

        "  5. Se cerro la sesion con codigo 0.\n"

        f"{extra_es}"

        f"- Variante del ciclo: {VARIANTE}\n"

        f"- Huella del codigo: `{huella}`\n"

        f"- Archivo descartado: `{nombre_py}`\n"

        "- Codigo descartado (estructura y explicacion):\n\n"

        f"{codigo}"

        f"- Mejora para la proxima generacion: {DATOS['mejora_siguiente']}\n"

        "- Sesion cerrada.\n\n"

        "### English\n\n"

        f"- Report converted into neural weights: `{DATOS['informe']}` (UUID {DATOS['uuid']}).\n"

        f"- Python file that ran: `{nombre_py}` (deleted on close).\n"

        "- What the file did:\n"

        "  1. Printed the panel in the terminal.\n"

        f"  2. Created `ctrmd` at runtime and wrote: {', '.join(f.name for f in ficheros)}.\n"

        "  3. Waited for the `borrar` command.\n"

        f"  4. Emptied `ctrmd` ({', '.join(borrados) or 'no files'}) and updated this .md on {fecha}.\n"

        "  5. Closed the session with code 0.\n"

        f"{extra_en}"

        f"- Cycle variant: {VARIANTE}\n"

        f"- Code fingerprint: `{huella}`\n"

        f"- Discarded file: `{nombre_py}`\n"

        "- Discarded code (structure and explanation; code comments stay in Spanish):\n\n"

        f"{codigo}"

        f"- Improvement for the next generation: {DATOS['mejora_siguiente']}\n"

        "- Session closed.\n"

    )

    # Si ya habia un cierre del ciclo 2, se quita para no duplicarlo.

    if MARCA in texto:

        cabeza, resto = texto.split(MARCA, 1)

        if marca_fin in resto:

            texto = cabeza.rstrip() + marca_fin + resto.split(marca_fin, 1)[1]

        else:

            texto = cabeza.rstrip() + "\n"

    if marca_fin in texto:

        cabeza, cola = texto.split(marca_fin, 1)

        texto = cabeza.rstrip() + "\n\n" + bloque + marca_fin + cola

    else:

        texto = texto.rstrip() + "\n\n" + bloque

    INFORME.write_text(texto, encoding="utf-8")

    actualizar_memoria(aceptado["relativa"] if aceptado else nombre_py, huella)

    return INFORME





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

        f"Variante: {VARIANTE} | Mejora anterior: {DATOS['archivo_anterior'] or 'ninguna'}",

        f"Carpeta construida: {CTRMD}",

        f"Carpeta TLLDCD: {LC_TRABAJANDO}",

        f"Carpeta ActuaLizacion: {ACTUALIZACION}",

        (f"Constructor LC: OK ({COPIA_SRC.get('jerarquia', 0)} carpetas)"

         if COPIA_SRC.get("ok") else

         f"Constructor LC: FALLO {COPIA_SRC.get('error', 'sin datos')}"),

                # Flujo anterior (archivos vacios por lenguaje) desactivado.
                # (f"Archivos vacios: ..."),
        (f"Espejo TLLDCD: {ESPEJO_TLLDCD.get('creados', 0)} creados en "
         f"{ESPEJO_TLLDCD.get('carpetas', 0)} carpetas"
         if ESPEJO_TLLDCD.get("ok") else
         f"Espejo TLLDCD: FALLO {ESPEJO_TLLDCD.get('error', 'sin datos')}"),
        (f"Analisis codigo: {ANALISIS_CODIGO.get('creados', 0)} archivos, "
         f"{ANALISIS_CODIGO.get('lineas', 0)} lineas (max {ANALISIS_CODIGO.get('max_lineas', 300)})"
         if ANALISIS_CODIGO.get("ok") else
         f"Analisis codigo: FALLO {ANALISIS_CODIGO.get('error', 'sin datos')}"),
        "Ficheros creados: " + ", ".join(f.name for f in ficheros),



        "",

        "__ESTADO_CARPETA__",

        "Escribe el comando: borrar   (descarta el codigo y cierra la sesion)",

        "Escribe el comando: aceptado (guarda en la carpeta STMGNLC, importa en BKLC.py y cierra)",

        "Escribe el comando: reinicio (contador a cero, borra las carpetas STMGNLC, ActuaLizacion, este .py y el .md)",

    ]

    # Estado del grupo: la carpeta de aceptados se reutiliza hasta 10 modulos.

    try:

        _aceptados, _grupo, _cuenta = leer_registro()

        estado_carpeta = (f"Carpeta de aceptados: STMGNLC_{_grupo} | modulos dentro: "

                          f"{_cuenta}/{LIMITE_CARPETA}") if _grupo else (

                          "Carpeta de aceptados: ninguna (la crea el primer aceptado)")

    except Exception as error:

        estado_carpeta = f"Carpeta de aceptados: sin datos ({type(error).__name__})"

    lineas = [estado_carpeta if linea == "__ESTADO_CARPETA__" else linea

              for linea in lineas]

    print(panel(lineas))

    while True:

        try:

            orden = input("> ").strip().lower()

        except (EOFError, KeyboardInterrupt):

            print("\nSin comando: ctrmd queda construida y la sesion no se cierra.")

            return 1

        if orden == "aceptado":

            # Comando nuevo: se queda con el codigo y lo importa en BKLC.py.

            fecha = datetime.now(timezone.utc).isoformat()

            borrados = borrar_ctrmd()

            try:

                aceptado = aceptar_codigo()

            except Exception as error:

                print(f"No se pudo aceptar el codigo: {type(error).__name__}: {error}")

                continue

            ruta_md = actualizar_informe(ficheros, borrados, fecha,

                                         aceptado=aceptado, huella=aceptado["huella"])

            print(panel([

                "CICLO 2 ACEPTADO",

                f"ctrmd vaciada ({len(borrados)} ficheros): {CTRMD}",

                f"Carpeta usada: {aceptado['carpeta']}",

                f"Archivo renombrado: {aceptado['relativa']}",

                f"Modulos en esta carpeta: {aceptado['cuenta']}/{aceptado['limite']}",

                f"Importado en BKLC.py: class NeuronaPrincipal.{aceptado['clase']}",

                f"Modulos aceptados: {', '.join(aceptado['aceptados'])}",

                f"Informe actualizado: {ruta_md.name}",

                f"Fecha: {fecha}",

                "Sesion cerrada.",

            ]))

            return 0

        if orden == "borrar":

            fecha = datetime.now(timezone.utc).isoformat()

            borrados = borrar_ctrmd()

            ruta_md = actualizar_informe(ficheros, borrados, fecha)

            # El propio archivo Python tambien se borra al cerrar la sesion.

            propio = ruta_propia()

            nombre_py = propio.name

            try:

                propio.unlink()

                borrado_py = True

            except OSError:

                borrado_py = False

            print(panel([

                "CICLO 2 CERRADO",

                f"ctrmd vaciada ({len(borrados)} ficheros): {CTRMD}",

                f"Informe actualizado: {ruta_md.name}",

                f"Codigo descartado registrado en el .md (variante {VARIANTE}).",

                f"Archivo Python eliminado: {nombre_py}" if borrado_py else f"No se pudo eliminar: {nombre_py}",

                f"Fecha: {fecha}",

                "Sesion cerrada.",

            ]))

            return 0

        if orden == "reinicio":

            # Comando de reinicio total: el contador vuelve a cero, se borran

            # las carpetas STMGNLC_<uuid> y tambien este .py y el .md.

            fecha = datetime.now(timezone.utc).isoformat()

            try:

                reinicio = reiniciar_aceptados()

            except Exception as error:

                print(f"No se pudo reiniciar: {type(error).__name__}: {error}")

                continue

            borrados = borrar_ctrmd()

            # Este .py se elimina: el reinicio no deja codigo ejecutable.

            nombre_py = ruta_propia().name

            try:

                ruta_propia().unlink()

                borrado_py = True

            except OSError:

                borrado_py = False

            # El INFO_<uuid>.md de la sesion tambien se borra.

            try:

                INFORME.unlink()

                borrado_md = True

            except OSError:

                borrado_md = False

            print(panel([

                "CICLO 2 REINICIADO",

                f"ctrmd vaciada ({len(borrados)} ficheros): {CTRMD}",

                "Contador de modulos aceptados: 0",

                "Carpetas borradas: " + (", ".join(reinicio["carpetas"]) or "ninguna"),

                f"Modulos aceptados que habia: {len(reinicio['aceptados'])}",

                f"Archivo Python eliminado: {nombre_py}" if borrado_py else f"No se pudo eliminar: {nombre_py}",

                f"Informe eliminado: {INFORME.name}" if borrado_md else f"No se pudo eliminar: {INFORME.name}",

                f"Fecha: {fecha}",

                "Sesion cerrada.",

            ]))

            return 0

        if orden in ("espejo tlldcd", "espejo_tlldcd", "mirror tlldcd"):
            resultado = espejo_tlldcd()
            print(panel([
                "ESPEJO TLLDCD",
                f"Creados: {resultado.get('creados', 0)}",
                f"Carpetas: {resultado.get('carpetas', 0)}",
                f"Omitidos: {resultado.get('omitidos', 0)}",
                ("OK" if resultado.get("ok") else f"FALLO {resultado.get('error', '')}"),
            ]))
            continue
        if orden in ("analizar tlldcd", "analizar_tlldcd", "copiar lineas"):
            resultado = analizar_tlldcd()
            print(panel([
                "ANALISIS CODIGO",
                f"Creados: {resultado.get('creados', 0)}",
                f"Carpetas: {resultado.get('carpetas', 0)}",
                f"Lineas: {resultado.get('lineas', 0)} (max {resultado.get('max_lineas', 300)})",
                ("OK" if resultado.get("ok") else f"FALLO {resultado.get('error', '')}"),
            ]))
            continue
        if orden in ("refactorizar lc", "refactorizar_lc", "refactor lc"):
            resultado = refactorizar_lc()
            print(panel([
                "REFACTORIZACION LC",
                f"Archivo: {resultado.get('archivo', '')}",
                ("OK" if resultado.get("ok") else f"FALLO {resultado.get('error', '')}"),
            ]))
            continue
        if orden in ("archivos vacios", "archivos_vacios", "crear archivos"):

            resultado = crear_archivos_vacios()

            print(panel([

                "ARCHIVOS VACIOS",

                f"Creados: {resultado.get('creados', 0)}",

                f"Carpetas: {resultado.get('carpetas', 0)}",

                "Lenguajes: " + ", ".join(resultado.get('lenguajes', [])),

                ("OK" if resultado.get("ok") else f"FALLO {resultado.get('error', '')}"),

            ]))

            continue

        if orden in ("ayuda", "help"):

            print("Comandos: borrar (vacia ctrmd, borra este .py, registra el codigo descartado en el .md y cierra la sesion)")

            print("          archivos vacios (crea un archivo vacio por lenguaje en cada carpeta de ActuaLizacion)")
            print("          espejo tlldcd (crea archivos vacios con la jerarquia de TLLDCD/src en ActuaLizacion)")
            print("          analizar tlldcd (copia las primeras 300 lineas de TLLDCD/src a ActuaLizacion)")
            print("          refactorizar lc (ejecuta RFPRMN ds ialocal sobre el archivo elegido)")

            print("          aceptado (vacia ctrmd, guarda el .py en STMGNLC_<uuid>/stmMDLC_<uuid>.py, lo importa en BKLC.py dentro de NeuronaPrincipal y cierra)")

            print("          reinicio (pone el contador de modulos aceptados a cero, borra las carpetas STMGNLC_<uuid>, srcSTM_<uuid>, EnTreNamientoLC_<uuid> y ActuaLizacion, borra este .py y el .md de la sesion, y cierra)")

        else:

            print("Comando no reconocido. Escribe: borrar, aceptado o reinicio")





if __name__ == "__main__":

    raise SystemExit(main())

