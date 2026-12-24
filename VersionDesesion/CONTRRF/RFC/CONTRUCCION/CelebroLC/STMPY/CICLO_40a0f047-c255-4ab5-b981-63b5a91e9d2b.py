"""CICLO_<uuid>.py - ciclo 2 generado por BKLC.NeuronaPrincipal.CicloInforme.

Que hace al ejecutarlo:
  1. Muestra en terminal lo que construye (panel de informacion).
  2. Crea ConsTructorBKPRCN/ctrmd en tiempo de ejecucion y escribe la
     construccion: construccion.json, pesos_neuronales.json y
     vector_entrada.json.
  2b. Crea la carpeta local de refactorizacion
     ConstruccionDeVersionLC/RFC/RefacTorizacion_<uuid>/src y copia dentro
     el contenido de E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src.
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
       RefacTorizacion_<uuid> de esta sesion y borra tambien este .py y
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
DATOS = {'uuid': '40a0f047-c255-4ab5-b981-63b5a91e9d2b', 'informe': 'INFO_40a0f047-c255-4ab5-b981-63b5a91e9d2b.md', 'semilla': 3655453844, 'vector': [0.8509803921568627, 0.8823529411764706, 0.8, 0.5803921568627451, 0.403921568627451, 0.4549019607843137, 0.4392156862745098, 0.7176470588235294, 0.984313725490196, 0.44313725490196076, 0.33725490196078434, 0.803921568627451, 0.7490196078431373, 0.6274509803921569, 0.10196078431372549], 'nombres': ['md_00', 'md_01', 'md_02', 'md_03', 'md_04', 'md_05', 'md_06', 'md_07', 'md_08', 'md_09', 'md_10', 'md_11', 'md_12', 'md_13', 'md_14'], 'ejemplos': 13, 'epocas': 100, 'perdida_inicial': 0.9640874283054186, 'perdida_final': 0.0006625818215668431, 'salida': 0.7541783759204825, 'dispositivo': 'xpu', 'pesos': {'semilla': 3655453844, 'n_entradas': 15, 'n_ocultas': 4, 'w_oculta': [[-0.3289775742772249, -0.5083014460881347, 0.059635758631585406, 0.14776003234726226], [-0.2617141040482094, -0.41569447622809785, -0.4127035076296021, -0.11740161057684913], [-0.20237319767477213, 0.20172551217294518, 0.12484832421750798, 0.12011889269453539], [0.27159827210829146, -0.4985521661293354, 0.05424409978477411, -0.3257628899810348], [-0.21977563341328454, 0.16296198723261868, -0.4156895444129459, -0.14852030223073873], [-0.22567309075042508, -0.3965518754890326, -0.14624787027747835, 0.36985180684062763], [-0.3808005139289776, -0.360558422449853, 0.3119709827422528, -0.2255957859820907], [0.15510679055077375, -0.3871019157852746, 0.2053318081491764, -0.155186595192683], [0.20163370953711462, -0.22405527920988277, 0.3273080455182056, -0.28927108148248754], [0.1264773316968766, -0.5718099798991318, 0.181003740059403, -0.36685772135363764], [0.20144152916163116, -0.07502342404030345, -0.15304334440036405, -0.12891904854882272], [0.18833533342549186, 0.258972896035134, -0.29154653084946175, -0.2478285180076935], [0.2531403909786601, 0.05101585554790241, 0.45767453300810507, -0.22525370117590102], [0.014577520526253537, -0.28171222935301815, 0.37725005781254006, 0.038578656004893935], [-0.5133982960827317, 0.16182306323717865, 0.2939757758183509, -0.4501788974724905]], 'b_oculta': [0.11615006782675841, 0.07419315998748764, 0.1385443793622386, 0.0968953608900087], 'w_salida': [-0.046028237562882185, -0.6165711105536835, 0.24218448599385223, -0.29659028763211553], 'b_salida': 1.3328134463481727}, 'variante': 1, 'archivo_anterior': '', 'huella_anterior': '', 'mejora_siguiente': 'Variante 2: verificar la lectura de los ficheros creados en ctrmd.'}

# Ruta de este archivo. Si se acepta, pasa a STMGNLC_<uuid>/ y la raiz
# sigue siendo E:/STMPY (la carpeta de BKLC.py).
PROPIO = Path(__file__).resolve()
RAIZ = PROPIO.parent.parent if PROPIO.parent.name.startswith("STMGNLC_") else PROPIO.parent
CTRMD = RAIZ / "ConsTructorBKPRCN" / "ctrmd"
# Carpeta local de esta refactorizacion (equivale a la carpeta concreta
# E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src).
RFC = RAIZ / "ConstruccionDeVersionLC" / "RFC"
REFACTOR = RFC / f"RefacTorizacion_{DATOS['uuid']}"
SRC = REFACTOR / "src"
DESTINO_WOLDVIRTUAL = r"E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src"
INFORME = RAIZ / DATOS["informe"]
MARCA = "## Cierre del ciclo 2 / Cycle 2 close"

# Variante del ciclo: cambia en cada generacion (BKLC usa la memoria del .md).
VARIANTE = DATOS["variante"]
# Resultado de copiar DESTINO_WOLDVIRTUAL dentro de SRC (lo llena construir_ctrmd).
COPIA_SRC = {}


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


def copiar_src():
    """Copia el contenido de DESTINO_WOLDVIRTUAL dentro de SRC."""
    borrar_carpeta(SRC)
    SRC.mkdir(parents=True, exist_ok=True)
    origen = Path(DESTINO_WOLDVIRTUAL)
    if not origen.is_dir():
        return {"origen": DESTINO_WOLDVIRTUAL, "copiado": False,
                "ficheros": 0, "error": "la carpeta de origen no existe"}
    try:
        shutil.copytree(origen, SRC, dirs_exist_ok=True)
    except (OSError, shutil.Error) as error:
        return {"origen": DESTINO_WOLDVIRTUAL, "copiado": False,
                "ficheros": 0, "error": f"{type(error).__name__}: {error}"}
    total = sum(1 for ruta in SRC.rglob("*") if ruta.is_file())
    return {"origen": DESTINO_WOLDVIRTUAL, "copiado": True,
            "ficheros": total, "error": ""}


def construir_ctrmd():
    """Crea ctrmd y RefacTorizacion_<uuid>/src, copia el src y escribe la construccion."""
    global COPIA_SRC
    REFACTOR.mkdir(parents=True, exist_ok=True)
    SRC.mkdir(parents=True, exist_ok=True)
    COPIA_SRC = copiar_src()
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
        "refactorizacion": str(REFACTOR),
        "src": str(SRC),
        "destino_woldvirtual": DESTINO_WOLDVIRTUAL,
        "src_copiado": COPIA_SRC,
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
    """Pone el contador a cero y borra las carpetas STMGNLC_<uuid>.

    Quita las clases aceptadas del bloque de BKLC.py y borra del disco las
    carpetas con los archivos aceptados y la carpeta RefacTorizacion_<uuid>
    de esta sesion. Devuelve los datos del reinicio.
    """
    aceptados, carpeta, cuenta = leer_registro()
    carpetas = []
    for hijo in sorted(RAIZ.glob("STMGNLC_*")):
        if borrar_carpeta(hijo):
            carpetas.append(hijo.name)
    # Borra la carpeta RefacTorizacion_<uuid> de esta sesion.
    if borrar_carpeta(REFACTOR):
        carpetas.append(REFACTOR.name)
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
        )
        extra_en = (
            f"- ACCEPTED code: `{aceptado['relativa']}` (folder `{aceptado['carpeta']}`).\n"
            f"- Class imported into BKLC.py inside NeuronaPrincipal: `{aceptado['clase']}`.\n"
            "- Functions of that class: ruta, cargar, datos, huella, resumen and ejecutar.\n"
            f"- Accepted modules in BKLC.py: {', '.join(aceptado['aceptados'])}.\n"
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
        f"Carpeta refactorizacion: {REFACTOR}",
        f"Carpeta src: {SRC}",
        (f"Copia en src: {COPIA_SRC.get('ficheros', 0)} ficheros copiados"
         if COPIA_SRC.get("copiado") else
         f"Copia en src fallida: {COPIA_SRC.get('error', 'sin datos')}"),
        "Ficheros creados: " + ", ".join(f.name for f in ficheros),

        "",
        "__ESTADO_CARPETA__",
        "Escribe el comando: borrar   (descarta el codigo y cierra la sesion)",
        "Escribe el comando: aceptado (guarda en la carpeta STMGNLC, importa en BKLC.py y cierra)",
        "Escribe el comando: reinicio (contador a cero, borra las carpetas STMGNLC, RefacTorizacion, este .py y el .md)",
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
        if orden in ("ayuda", "help"):
            print("Comandos: borrar (vacia ctrmd, borra este .py, registra el codigo descartado en el .md y cierra la sesion)")
            print("          aceptado (vacia ctrmd, guarda el .py en STMGNLC_<uuid>/stmMDLC_<uuid>.py, lo importa en BKLC.py dentro de NeuronaPrincipal y cierra)")
            print("          reinicio (pone el contador de modulos aceptados a cero, borra las carpetas STMGNLC_<uuid>, borra la carpeta RefacTorizacion_<uuid>, borra este .py y el .md de la sesion, y cierra)")
        else:
            print("Comando no reconocido. Escribe: borrar, aceptado o reinicio")


if __name__ == "__main__":
    raise SystemExit(main())
