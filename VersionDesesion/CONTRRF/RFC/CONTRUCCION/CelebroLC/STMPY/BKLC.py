"""

BKLC.py - Blockchain Local: blockchain principal del sistema.



Que hace:

  - Define la cadena de bloques principal: `CadenaBlockchain`. Cada bloque

    tiene indice, marca de tiempo, datos, hash del bloque anterior y su

    propio hash SHA-256 (todo cambio en un campo cambia el hash).

  - La clase `BlockchainSTM` crea la cadena inicial con los bloques de los

    modulos de la carpeta `stm1`: BLK1STM1 a BLK10STM1. De cada modulo toma

    su bloque de informacion (descripcion, uso y hash SHA-256 propios) y lo

    enlaza como un bloque mas de la cadena principal.

  - Permite validar la cadena, guardarla en un fichero JSON y cargarla de

    nuevo (la carga recalcula para detectar si alguien la altero).

  - Incluye un panel de informacion con el hash SHA-256 del bloque de BKLC.



Decoradores:

  - `cacheado`: guarda en `self._cache` el resultado de un metodo para no

    repetir importaciones ni lecturas.

  - `resiliente`: si falla la carga de un modulo, lo anota en `errores` y

    devuelve un valor por defecto en vez de romper la cadena.



Uso en terminal:

    python BKLC.py                 -> panel y los 10 bloques iniciales de stm1

    python BKLC.py cadena          -> construye y muestra la cadena inicial

    python BKLC.py cadena --json   -> igual, en JSON

    python BKLC.py cadena --guardar cadena.json

    python BKLC.py validar --fichero cadena.json

    python BKLC.py info            -> panel con el hash SHA-256 de BKLC



Se puede importar sin ejecutar nada: solo define clases y funciones.

"""



# ---------------------------------------------------------- entorno virtual

# Entorno del proyecto: Python 3.15 en E:\CelebroLC\python\3.15 y el venv en

# E:\CelebroLC\lucIA (entorno virtual con acceso a los paquetes del sistema).

# Al iniciar BKLC.py se activa lucIA: si el proceso no usa ese Python, se

# relanza con el.

# ----------------------------------------------------------

# ---------------------------------------------------------- entorno virtual
# El activador vive en el modulo independiente stm4/BLK1STM4.py.
# Importacion refactorizada desde el modulo independiente stm4/BLK9STM4.py.
import argparse, ast, atexit, functools, hashlib, importlib.util, json, math, os, random, re, shutil, sys, textwrap, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

_RAIZ_PROYECTO = Path(__file__).resolve().parent
_LCSTMBLK = _RAIZ_PROYECTO / "LCstmblk"
for _p in (str(_LCSTMBLK), str(_RAIZ_PROYECTO)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from LCstmblk.stm4.BLK9STM4 import NeuronaPrincipal as _NeuronaPrincipalBase

_atexit, _shutil, _sys, _Path = atexit, shutil, sys, Path
_entorno_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK1STM4", _LCSTMBLK / "stm4" / "BLK1STM4.py")
_archivos_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK3STM4", _LCSTMBLK / "stm4" / "BLK3STM4.py")
_refactor_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK4STM4", _LCSTMBLK / "stm4" / "BLK4STM4.py")
_pesos_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK5STM4", _LCSTMBLK / "stm4" / "BLK5STM4.py")
_archivos6_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK6STM4", _LCSTMBLK / "stm4" / "BLK6STM4.py")
_contexto_modulo = _NeuronaPrincipalBase.importar_modulo("stm4.BLK7STM4", _LCSTMBLK / "stm4" / "BLK7STM4.py")
ActivadorEntornoVenv = _entorno_modulo.ActivadorEntornoVenv
_activar_entorno = _entorno_modulo.activar_entorno
if __name__ == "__main__":
    _activar_entorno()

_raiz_celebro = _NeuronaPrincipalBase.raiz_celebro
def _raiz_sistema() -> Path:
    root = _raiz_celebro()
    return root if (root / "STMPY").is_dir() and (root / ".dev").is_dir() else root.parent
def _tll_src() -> Path:
    base = _raiz_sistema()
    for c in (base / "TLLDCD" / "src", base / "STMPY" / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"):
        if c.is_dir():
            return c
    return base / "TLLDCD" / "src"

class NeuronaPrincipal(_NeuronaPrincipalBase):
    """NeuronaPrincipal extendida sobre stm4.BLK9STM4.NeuronaPrincipal."""
    from LCstmblk.stm4.BLK2STM4 import Avisos, Filtros, Archivos, EntradaSalida, IO, ES
    ArChivosLC = _archivos6_modulo.ArChivosLC
    NeuronaDeRefactorizacion = _refactor_modulo.NeuronaDeRefactorizacion
    PesosNeuronalesSTMLC = _pesos_modulo.PesosNeuronalesSTMLC
    PesosNeuronalesSTM4 = _pesos_modulo.PesosNeuronalesSTM4
    Contexto = _contexto_modulo.Contexto

    # -------------------------------------------------------------- subsistema 2

    # subsistema 2: importado desde el modulo independiente stm4/BLK10STM4.py.
    from LCstmblk.stm4.BLK10STM4 import Pesos, SubrutinaMemoriaMD



    # -------------------------------------------------------------- subsistema 3

    class Activacion:

        """Subsistema de activacion: funciones matematicas de la neurona."""



        @staticmethod

        def tanh(valor: float) -> float:

            """Activa el valor y lo lleva al rango (-1, 1)."""

            return math.tanh(valor)



    # -------------------------------------------------------------- subsistema 4

    class Datos:

        """Subsistema de datos: ejemplos de entrenamiento del propio sistema.



        `construir()` devuelve pares (vector, objetivo) donde el objetivo es

        +1.0 si la cadena es valida (o el modulo del ejemplo lo es) y -1.0

        si no. Los ejemplos salen del contexto del propio codigo: el estado

        de la cadena, el hash de cada bloque BLK1..BLK10 y los bloques de

        los modulos importados stm2/BLK1STM2.py y stm2/BLK2STM2.py.

        """



        def __init__(self, contexto: Any) -> None:
    
            self.contexto = contexto



        def construir(self) -> list[tuple[list[float], float]]:

            """Devuelve la lista de ejemplos (vector de entradas, objetivo)."""

            ejemplos: list[tuple[list[float], float]] = []

            vector, _ = self.contexto.construir()

            bk = BlockchainSTM()

            # Ejemplo base: toda la cadena vale o no vale.

            ejemplos.append((vector, 1.0 if bk.validar() else -1.0))

            # Un ejemplo por modulo: se deja solo su caracteristica activa.

            total_modulos = len(self.contexto.modulos)

            for i, nombre in enumerate(self.contexto.modulos):

                bloque = bk.bloque_de_modulo(nombre)

                datos = bloque.datos if bloque is not None and isinstance(bloque.datos, dict) else {}

                valido = bool(datos.get("cadena_modulo_valida"))

                v = list(vector)

                for k in range(3, 3 + total_modulos):

                    if k - 3 != i:

                        v[k] = 0.0

                ejemplos.append((v, 1.0 if valido else -1.0))

            # Un ejemplo por cada modulo importado de stm2 (BLK1STM2 y

            # BLK2STM2): se apagan los modulos BLK1..BLK10 y las demas

            # caracteristicas de stm2; queda activa solo la del ejemplo.

            # El objetivo es +1.0 si su cadena de informacion es valida.

            cargadores = {

                "BLK1STM2": NeuronaPrincipal.Avisos,

                "BLK2STM2": NeuronaPrincipal.Filtros,

                "BLK3STM2": NeuronaPrincipal.Archivos,

            }

            base_stm2 = 3 + total_modulos

            for i, nombre_stm2 in enumerate(self.contexto.modulos_stm2):

                valido_stm2 = False

                try:

                    modulo_stm2 = cargadores[nombre_stm2].cargar()

                    valido_stm2 = bool(modulo_stm2.cadena_de_informacion().es_valida())

                except Exception:

                    valido_stm2 = False

                v = list(vector)

                for k in range(3, base_stm2):

                    v[k] = 0.0  # apaga los modulos BLK1..BLK10

                for j in range(len(self.contexto.modulos_stm2)):

                    if j != i:

                        v[base_stm2 + j] = 0.0  # apaga los otros stm2

                ejemplos.append((v, 1.0 if valido_stm2 else -1.0))

            return ejemplos



    # -------------------------------------------------------------- subsistema 5

    class Acelerador:

        """Subsistema de GPU: calcula y entrena en la tarjeta grafica.



        Usa PyTorch (import opcional) con soporte para Intel Arc mediante

        `torch.xpu` (rueda XPU: pip install torch --index-url

        https://download.pytorch.org/whl/xpu). `dispositivo()` prueba en

        este orden: xpu (Intel Arc), cuda (NVIDIA), mps (Apple) y cpu.

        - `ejecutar()`: pasada completa (capa oculta y salida) en GPU.

        - `entrenar()`: reparte el trabajo 50/50; la mitad de los ejemplos

          se procesa en CPU y la otra mitad en la GPU (o CPU si no hay

          GPU). Los gradientes de las dos mitades se suman para actualizar

          los pesos, asi la neurona usa CPU y tarjeta grafica por igual.

        Si algo falla en la GPU, cae a CPU con el mismo calculo en Python.

        """



        @staticmethod

        def preparar_entorno() -> None:

            """Añade al proceso las DLL de Intel (XPU/oneAPI) antes de torch.



            En Windows las ruedas de Intel (intel-sycl-rt, onemkl, dpcpp)

            instalan sus DLL en `<prefijo>/Library/bin`. Si esa carpeta no

            esta en PATH, `import torch` falla con 'DLL load failed'. Aqui

            se añaden las carpetas posibles (Python del sistema, prefijo de

            uv y site-packages del usuario).

            """

            try:

                import site

                candidatas = [

                    Path(sys.base_prefix) / "Library" / "bin",

                    Path(sys.prefix) / "Library" / "bin",

                ]

                try:

                    usuario = site.getusersitepackages()

                    if isinstance(usuario, str):

                        candidatas.append(Path(usuario).parent.parent / "Library" / "bin")

                except Exception:

                    pass

                for carpeta in candidatas:

                    if carpeta.is_dir():

                        texto = str(carpeta)

                        if texto not in os.environ.get("PATH", ""):

                            os.environ["PATH"] = texto + os.pathsep + os.environ.get("PATH", "")

                        try:

                            os.add_dll_directory(texto)

                        except (AttributeError, OSError):

                            pass

            except Exception:

                pass



        @staticmethod

        def dispositivo() -> tuple[str, Any]:

            """Devuelve (nombre del dispositivo, modulo torch o None)."""

            try:

                NeuronaPrincipal.Acelerador.preparar_entorno()

                import torch  # import opcional: solo si esta instalado  # type: ignore

                xpu = getattr(torch, "xpu", None)

                if xpu is not None and xpu.is_available():

                    return "xpu", torch  # Intel Arc (u otra GPU Intel)

                if torch.cuda.is_available():

                    return "cuda", torch

                mps = getattr(torch.backends, "mps", None)

                if mps is not None and mps.is_available():

                    return "mps", torch

                return "cpu", torch

            except Exception:

                return "cpu", None



        @staticmethod

        def nombre_dispositivo(nombre: str, torch_mod: Any) -> str:

            """Devuelve un texto legible del dispositivo (p. ej. Intel Arc A750)."""

            if torch_mod is None or nombre == "cpu":

                return "CPU"

            try:

                if nombre == "xpu":

                    return f"xpu: {torch_mod.xpu.get_device_name(0)}"

                if nombre == "cuda":

                    return f"cuda: {torch_mod.cuda.get_device_name(0)}"

                return nombre

            except Exception:

                return nombre



        @classmethod

        def ejecutar(cls, vector: list[float], pesos: "NeuronaPrincipal.Pesos") -> tuple[float, str]:

            """Calcula la salida de la neurona y dice donde se calculo."""

            nombre, torch = cls.dispositivo()

            if torch is not None and nombre != "cpu":

                try:

                    # float32 en GPU: la Intel Arc no admite float64 en XPU.

                    v = torch.tensor(vector, dtype=torch.float32, device=nombre)

                    w_oculta = torch.tensor(pesos.w_oculta, dtype=torch.float32, device=nombre)

                    b_oculta = torch.tensor(pesos.b_oculta, dtype=torch.float32, device=nombre)

                    w_salida = torch.tensor(pesos.w_salida, dtype=torch.float32, device=nombre)

                    b_salida = torch.tensor(pesos.b_salida, dtype=torch.float32, device=nombre)

                    oculta = torch.tanh(v @ w_oculta + b_oculta)

                    salida = torch.tanh((oculta * w_salida).sum() + b_salida)

                    return float(salida.item()), nombre

                except Exception:

                    pass  # si la GPU falla, se calcula en CPU

            # Calculo en CPU con Python puro (mismo resultado).

            oculta = []

            for j in range(pesos.n_ocultas):

                suma = pesos.b_oculta[j]

                for i in range(len(vector)):

                    suma += vector[i] * pesos.w_oculta[i][j]

                oculta.append(math.tanh(suma))

            total = pesos.b_salida

            for j in range(len(oculta)):

                total += oculta[j] * pesos.w_salida[j]

            return math.tanh(total), "cpu"



        @staticmethod

        def _ceros(pesos: "NeuronaPrincipal.Pesos") -> tuple[Any, ...]:

            """Devuelve gradientes a cero con la forma de los pesos."""

            return (

                [[0.0] * pesos.n_ocultas for _ in range(pesos.n_entradas)],

                [0.0] * pesos.n_ocultas,

                [0.0] * pesos.n_ocultas,

                0.0,

                0.0,

                0,

            )



        @staticmethod

        def gradientes_cpu(pesos: "NeuronaPrincipal.Pesos",

                           datos: list[tuple[list[float], float]]) -> tuple[Any, ...]:

            """Suma los gradientes de `datos` en CPU con Python puro.



            Devuelve (g_w_oculta, g_b_oculta, g_w_salida, g_b_salida,

            perdida_sumada, numero_de_ejemplos).

            """

            g_w_oculta = [[0.0] * pesos.n_ocultas for _ in range(pesos.n_entradas)]

            g_b_oculta = [0.0] * pesos.n_ocultas

            g_w_salida = [0.0] * pesos.n_ocultas

            g_b_salida = 0.0

            perdida = 0.0

            for vector, objetivo in datos:

                # Pasada hacia delante.

                oculta = []

                for j in range(pesos.n_ocultas):

                    suma = pesos.b_oculta[j]

                    for i in range(len(vector)):

                        suma += vector[i] * pesos.w_oculta[i][j]

                    oculta.append(math.tanh(suma))

                total = pesos.b_salida

                for j in range(pesos.n_ocultas):

                    total += oculta[j] * pesos.w_salida[j]

                salida = math.tanh(total)

                perdida += (salida - objetivo) ** 2

                # Pasada hacia atras (gradiente de la perdida).

                delta_salida = (salida - objetivo) * (1.0 - salida ** 2)

                for j in range(pesos.n_ocultas):

                    g_w_salida[j] += delta_salida * oculta[j]

                g_b_salida += delta_salida

                for j in range(pesos.n_ocultas):

                    delta_oculta = delta_salida * pesos.w_salida[j] * (1.0 - oculta[j] ** 2)

                    for i in range(len(vector)):

                        g_w_oculta[i][j] += delta_oculta * vector[i]

                    g_b_oculta[j] += delta_oculta

            return g_w_oculta, g_b_oculta, g_w_salida, g_b_salida, perdida, len(datos)



        @staticmethod

        def gradientes_gpu(torch_mod: Any, nombre: str,

                           pesos: "NeuronaPrincipal.Pesos",

                           datos: list[tuple[list[float], float]]) -> tuple[Any, ...]:

            """Suma los gradientes de `datos` en la GPU con tensores float32.



            La Intel Arc no soporta float64 en XPU; los tensores van en

            float32 y el resultado se convierte a float de Python (doble

            precision) al volver a CPU. La mitad CPU usa doble precision.

            """

            x = torch_mod.tensor([v for v, _ in datos], dtype=torch_mod.float32, device=nombre)

            t = torch_mod.tensor([o for _, o in datos], dtype=torch_mod.float32, device=nombre)

            w1 = torch_mod.tensor(pesos.w_oculta, dtype=torch_mod.float32, device=nombre)

            b1 = torch_mod.tensor(pesos.b_oculta, dtype=torch_mod.float32, device=nombre)

            w2 = torch_mod.tensor(pesos.w_salida, dtype=torch_mod.float32, device=nombre)

            b2 = torch_mod.tensor(pesos.b_salida, dtype=torch_mod.float32, device=nombre)

            h = torch_mod.tanh(x @ w1 + b1)             # capa oculta (n, ocultas)

            o = torch_mod.tanh(h @ w2 + b2)             # salida (n,)

            error = o - t

            perdida = float((error ** 2).sum().item())

            delta_o = error * (1.0 - o ** 2)            # (n,)

            g_w2 = (h * delta_o.unsqueeze(1)).sum(dim=0)  # (ocultas,)

            g_b2 = delta_o.sum()

            delta_h = (delta_o.unsqueeze(1) * w2.unsqueeze(0)) * (1.0 - h ** 2)  # (n, ocultas)

            g_w1 = x.T @ delta_h                         # (entradas, ocultas)

            g_b1 = delta_h.sum(dim=0)

            return (

                g_w1.cpu().tolist(),

                g_b1.cpu().tolist(),

                g_w2.cpu().tolist(),

                float(g_b2.item()),

                perdida,

                len(datos),

            )



        @classmethod

        def entrenar(cls, pesos: "NeuronaPrincipal.Pesos",

                     datos: list[tuple[list[float], float]],

                     epocas: int = 300, tasa: float = 0.05) -> dict[str, Any]:

            """Entrena los pesos repartiendo el trabajo 50/50 entre CPU y GPU.



            En cada epoca los ejemplos pares (0, 2, 4...) van a CPU y los

            impares (1, 3, 5...) a la GPU; con 12 ejemplos son 6 y 6. Las dos

            mitades calculan sus gradientes y la neurona suma ambos para

            actualizar los pesos una vez por epoca. Si no hay GPU, las dos

            mitades se calculan en CPU (reparto 100/0) y se avisa en el

            resultado.

            """

            nombre, torch_mod = cls.dispositivo()

            hay_gpu = torch_mod is not None and nombre != "cpu"

            descripcion = cls.nombre_dispositivo(nombre, torch_mod)

            datos_cpu = list(datos[0::2])

            datos_gpu = list(datos[1::2])

            perdida_inicial: float | None = None

            perdida = 0.0

            for _ in range(max(1, epocas)):

                # Mitad CPU (Python puro).

                g_cpu = cls.gradientes_cpu(pesos, datos_cpu)

                # Mitad GPU (tensores en xpu/cuda/mps) o CPU si no hay GPU.

                if datos_gpu and hay_gpu:

                    try:

                        g_gpu = cls.gradientes_gpu(torch_mod, nombre, pesos, datos_gpu)

                    except Exception:

                        hay_gpu = False  # si falla la GPU, se sigue en CPU

                        g_gpu = cls.gradientes_cpu(pesos, datos_gpu)

                elif datos_gpu:

                    g_gpu = cls.gradientes_cpu(pesos, datos_gpu)

                else:

                    g_gpu = cls._ceros(pesos)

                # Sumar los gradientes de las dos mitades y actualizar pesos.

                gw1c, gb1c, gw2c, gb2c, pc, nc = g_cpu

                gw1g, gb1g, gw2g, gb2g, pg, ng = g_gpu

                for i in range(pesos.n_entradas):

                    for j in range(pesos.n_ocultas):

                        pesos.w_oculta[i][j] -= tasa * (gw1c[i][j] + gw1g[i][j])

                for j in range(pesos.n_ocultas):

                    pesos.b_oculta[j] -= tasa * (gb1c[j] + gb1g[j])

                    pesos.w_salida[j] -= tasa * (gw2c[j] + gw2g[j])

                pesos.b_salida -= tasa * (gb2c + gb2g)

                perdida = (pc + pg) / max(nc + ng, 1)

                if perdida_inicial is None:

                    perdida_inicial = perdida

            return {

                "perdida_inicial": perdida_inicial,

                "perdida_final": perdida,

                "dispositivo_entrenamiento": nombre if hay_gpu else "cpu",

                "descripcion": descripcion if hay_gpu else "CPU (sin GPU usable)",

                "reparto": {

                    "cpu": 50.0 if hay_gpu else 100.0,

                    "gpu": 50.0 if hay_gpu else 0.0,

                    "ejemplos_cpu": len(datos_cpu),

                    "ejemplos_gpu": len(datos_gpu) if hay_gpu else 0,

                },

            }



    # -------------------------------------------------------------- subsistema 6

    class Documentacion:

        """Subsistema de informe: crea INFO_<uuid>.md en la raiz del proyecto.



        Lee con `ast` el propio BKLC.py y los modulos de stm1 (docstrings de

        modulo, clases y funciones) y escribe la definicion en español e

        ingles. Cada ejecucion usa un uuid nuevo y borra el INFO_*.md

        anterior, asi en la raiz del proyecto queda siempre un solo archivo.

        """



        def __init__(self, raiz: str | Path | None = None) -> None:

            self.raiz = Path(raiz) if raiz is not None else Path(__file__).resolve().parent

            self.uuid = uuid.uuid4()

            self.ruta = self.raiz / f"INFO_{self.uuid}.md"



        def fuentes(self) -> dict[str, str]:

            """Devuelve {nombre: texto} de BKLC.py, stm1 y stm2."""

            textos: dict[str, str] = {}

            propio = Path(__file__).resolve()

            try:

                textos[propio.name] = propio.read_text(encoding="utf-8", errors="replace")

            except OSError:

                pass

            carpeta_stm = self.raiz / "LCstmblk" / "stm1"

            for ruta in sorted(carpeta_stm.glob("BLK*STM1.py")):

                try:

                    textos[f"stm1/{ruta.name}"] = ruta.read_text(encoding="utf-8", errors="replace")

                except OSError:

                    pass

            carpeta_stm2 = self.raiz / "LCstmblk" / "stm2"

            for ruta in sorted(carpeta_stm2.glob("BLK*STM2.py")):

                try:

                    textos[f"stm2/{ruta.name}"] = ruta.read_text(encoding="utf-8", errors="replace")

                except OSError:

                    pass

            return textos



        @staticmethod

        def huella(textos: dict[str, str]) -> str:

            """SHA-256 de todos los textos: cambia si crece o cambia el codigo."""

            mezcla = hashlib.sha256()

            for nombre in sorted(textos):

                mezcla.update(nombre.encode("utf-8"))

                mezcla.update(textos[nombre].encode("utf-8"))

            return mezcla.hexdigest()



        @staticmethod

        def resumen_ast(nombre: str, texto: str) -> dict[str, Any]:

            """Saca docstring y nombres de clases y funciones de un fuente."""

            resultado = {"modulo": nombre, "doc": "", "clases": [], "funciones": []}

            try:

                arbol = ast.parse(texto)

            except SyntaxError:

                return resultado

            doc = ast.get_docstring(arbol) or ""

            resultado["doc"] = " ".join(doc.strip().splitlines()[:1]) if doc else ""

            for nodo in arbol.body:

                if isinstance(nodo, ast.ClassDef):

                    resultado["clases"].append(nodo.name)

                elif isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):

                    resultado["funciones"].append(nodo.name)

            return resultado



        def escribir(self, neurona: Any = None) -> Path:

            """Escribe el INFO_<uuid>.md y borra los INFO_*.md anteriores.



            Las secciones "## Español" y "## English" tienen la misma

            estructura y la misma informacion: descripcion, modulos con sus

            clases y funciones, resultado de la neurona (salida, dispositivo,

            perdida, reparto CPU/GPU) y definicion del modulo importado.

            """

            textos = self.fuentes()

            huella = self.huella(textos)

            resumenes = [self.resumen_ast(nombre, texto) for nombre, texto in textos.items()]

            lineas_clases = [c for r in resumenes for c in r["clases"]]

            lineas_funciones = [f for r in resumenes for f in r["funciones"]]

            salida = neurona.salida if neurona is not None else None

            dispositivo = neurona.dispositivo if neurona is not None else "cpu"

            perdida = neurona.perdida_final if neurona is not None else None

            # Texto del reparto CPU/GPU del entrenamiento (50/50 con GPU) en

            # español e ingles, con la misma informacion.

            reparto = getattr(neurona, "reparto", None) if neurona is not None else None

            if isinstance(reparto, dict):

                cpu_pct = reparto.get("cpu", 0)

                gpu_pct = reparto.get("gpu", 0)

                ej_cpu = reparto.get("ejemplos_cpu", 0)

                ej_gpu = reparto.get("ejemplos_gpu", 0)

                reparto_es = (

                    f"CPU {cpu_pct}% / GPU {gpu_pct}% "

                    f"({ej_cpu} ejemplos CPU, {ej_gpu} ejemplos GPU)"

                )

                reparto_en = (

                    f"CPU {cpu_pct}% / GPU {gpu_pct}% "

                    f"({ej_cpu} CPU examples, {ej_gpu} GPU examples)"

                )

            else:

                reparto_es = "sin datos"

                reparto_en = "no data"

            # Definicion del modulo importado stm2/BLK1STM2.py (clase Avisos):

            # se escribe en el .md despues del resultado de los pesos.

            aviso_doc = ""

            aviso_clases = 0

            aviso_hash = ""

            for r in resumenes:

                if r["modulo"] == "stm2/BLK1STM2.py":

                    aviso_doc = r["doc"] or ""

                    aviso_clases = len(r["clases"])

            try:

                modulo_avisos = NeuronaPrincipal.Avisos.cargar()

                cadena_avisos = modulo_avisos.cadena_de_informacion()

                aviso_hash = cadena_avisos.ultimo().hash

            except Exception:

                aviso_hash = ""

            # Definicion del modulo importado stm2/BLK2STM2.py (clase Filtros).

            filtros_doc = ""

            filtros_clases = 0

            filtros_hash = ""

            for r in resumenes:

                if r["modulo"] == "stm2/BLK2STM2.py":

                    filtros_doc = r["doc"] or ""

                    filtros_clases = len(r["clases"])

            try:

                modulo_filtros = NeuronaPrincipal.Filtros.cargar()

                cadena_filtros = modulo_filtros.cadena_de_informacion()

                filtros_hash = cadena_filtros.ultimo().hash

            except Exception:

                filtros_hash = ""

            # Descripciones amplias de los modulos de stm2 que definen las

            # constantes DESCRIPCION_ES y DESCRIPCION_EN (que hacen y como

            # se construyen). Se añaden al .md en español y en inglés.

            descripciones: list[dict[str, str]] = []

            try:

                import importlib

                raiz_texto = str(Path(__file__).resolve().parent)

                if raiz_texto not in sys.path:

                    sys.path.insert(0, raiz_texto)

                for ruta_mod in sorted((self.raiz / "LCstmblk" / "stm2").glob("BLK*STM2.py")):

                    try:

                        modulo_stm2 = importlib.import_module(f"stm2.{ruta_mod.stem}")

                        texto_es = getattr(modulo_stm2, "DESCRIPCION_ES", "")

                        texto_en = getattr(modulo_stm2, "DESCRIPCION_EN", "")

                        if texto_es or texto_en:

                            descripciones.append({

                                "modulo": f"stm2/{ruta_mod.name}",

                                "es": str(texto_es),

                                "en": str(texto_en),

                            })

                    except Exception:

                        continue

            except Exception:

                descripciones = []



            md: list[str] = [

                f"# INFO_{self.uuid}",

                "",

                f"- UUID: `{self.uuid}`",

                f"- Fecha / Date: {datetime.now(timezone.utc).isoformat()}",

                f"- Huella del codigo / Code fingerprint (SHA-256): `{huella}`",

                f"- Fuentes leidas / Sources read: {len(textos)}",

                "",

                "## Español",

                "",

                "BKLC.py define la Blockchain Local: una cadena de bloques SHA-256",

                "con un bloque por cada modulo de stm1 (BLK1STM1..BLK10STM1).",

                "NeuronaPrincipal toma el estado del sistema como contexto, genera",

                "pesos iniciales, los entrena con ejemplos del propio codigo, los",

                "guarda en ejecucion (PSNRLS), calcula el resultado en GPU",

                "(Intel Arc con PyTorch XPU) o en CPU y escribe este informe.",

                "El entrenamiento reparte el trabajo 50/50 entre CPU y GPU.",

                "Importa ademas stm2/BLK1STM2.py con la clase anidada Avisos y lo",

                "usa como contexto y en el entrenamiento. Importa tambien",

                "stm2/BLK2STM2.py con la clase anidada Filtros (filtros y",

                "presentacion de avisos) y entrena con el en tiempo de ejecucion.",

                "",

                "### Modulos y contenido",

                "",

            ]

            for r in resumenes:

                md.append(f"- `{r['modulo']}`: {r['doc'] or '(sin descripcion)'}")

                md.append(f"  - clases: {len(r['clases'])} | funciones: {len(r['funciones'])}")

            md += [

                "",

                f"Total: {len(lineas_clases)} clases, {len(lineas_funciones)} funciones.",

                "",

                "### Resultado de la neurona",

                "",

                f"- Salida: {salida}",

                f"- Dispositivo: {dispositivo}",

                f"- Perdida final: {perdida}",

                f"- Reparto de entrenamiento: {reparto_es}",

                "",

                "### Modulo importado tras procesar los pesos: stm2/BLK1STM2.py",

                "",

                "Tras el procesamiento de los pesos neuronales, la neurona define",

                "aqui el modulo de avisos importado por `NeuronaPrincipal.Avisos`:",

                f"- Descripcion: {aviso_doc or '(sin descripcion)'}",

                f"- Clases: {aviso_clases} (GestorAvisos con Aviso y Contexto anidadas)",

                f"- Bloque de informacion (SHA-256): {aviso_hash or '(no disponible)'}",

                "- Uso: define avisos con filtros, captura y registro en ctrmd; la",

                "  neurona entrena tambien con su bloque de informacion.",

                "",

                "### Modulo importado tras procesar los pesos: stm2/BLK2STM2.py",

                "",

                "En tiempo de ejecucion la neurona importa tambien el modulo de",

                "filtros y presentacion de avisos con `NeuronaPrincipal.Filtros` y",

                "entrena con el (contexto y ejemplos):",

                f"- Descripcion: {filtros_doc or '(sin descripcion)'}",

                f"- Clase principal: GestorFiltros (con Aviso anidada); {filtros_clases} clases",

                "- Funciones anidadas: compilar, formatear_aviso, mostrar_aviso,",

                "  filterwarnings, simplefilter",

                "- Decoradores anidados: en_cache, valida_filtro, auditado",

                f"- Bloque de informacion (SHA-256): {filtros_hash or '(no disponible)'}",

                "- Uso: valida y añade filtros, formatea y muestra avisos, y registra",

                "  cada filtro o aviso en ctrmd; al cerrar la sesion se entrena la",

                "  neurona y se vacia ctrmd.",

                "- Flujo: contexto -> entrenamiento 50/50 CPU/GPU -> pesos ->",

                "  resultado -> informe (este .md).",

                "",

            ]

            # Descripcion amplia (ES) de los modulos de stm2 que la definen.

            for d in descripciones:

                md += [

                    f"### Descripcion amplia de {d['modulo']}: que hace y como se construye",

                    "",

                    d["es"],

                    "",

                ]

            md += [

                "## English",

                "",

                "BKLC.py defines the Local Blockchain: a SHA-256 block chain with",

                "one block per stm1 module (BLK1STM1..BLK10STM1). NeuronaPrincipal",

                "uses the system state as context, creates initial weights, trains",

                "them with examples from its own code, saves them at runtime in",

                "PSNRLS, computes the result on the GPU (Intel Arc with PyTorch",

                "XPU) when available or on CPU and writes this report. Training",

                "splits the work 50/50 between CPU and GPU. It also imports",

                "stm2/BLK1STM2.py with the nested class Avisos and uses it as",

                "context and in training. It also imports stm2/BLK2STM2.py with",

                "the nested class Filtros (filters and warning display) and",

                "trains with it at runtime.",

                "",

                "### Modules and content",

                "",

            ]

            for r in resumenes:

                md.append(f"- `{r['modulo']}`: {r['doc'] or '(no description)'}")

                md.append(f"  - classes: {len(r['clases'])} | functions: {len(r['funciones'])}")

            md += [

                "",

                f"Total: {len(lineas_clases)} classes, {len(lineas_funciones)} functions.",

                "",

                "### Neuron result",

                "",

                f"- Output: {salida}",

                f"- Device: {dispositivo}",

                f"- Final loss: {perdida}",

                f"- Training split: {reparto_en}",

                "",

                "### Imported module after weight processing: stm2/BLK1STM2.py",

                "",

                "After processing the neural weights, the neuron defines here the",

                "warnings module imported by `NeuronaPrincipal.Avisos`:",

                f"- Description: {aviso_doc or '(no description)'}",

                f"- Classes: {aviso_clases} (GestorAvisos with nested Aviso and Contexto)",

                f"- Information block (SHA-256): {aviso_hash or '(not available)'}",

                "- Use: defines warnings with filters, capture and ctrmd record; the",

                "  neuron also trains with its information block.",

                "",

                "### Imported module after weight processing: stm2/BLK2STM2.py",

                "",

                "At runtime the neuron also imports the filters and warning display",

                "module with `NeuronaPrincipal.Filtros` and trains with it (context",

                "and examples):",

                f"- Description: {filtros_doc or '(no description)'}",

                f"- Main class: GestorFiltros (with nested Aviso); {filtros_clases} classes",

                "- Nested functions: compilar, formatear_aviso, mostrar_aviso,",

                "  filterwarnings, simplefilter",

                "- Nested decorators: en_cache, valida_filtro, auditado",

                f"- Information block (SHA-256): {filtros_hash or '(not available)'}",

                "- Use: validates and adds filters, formats and shows warnings, and",

                "  records each filter or warning in ctrmd; at session close the neuron",

                "  is trained and ctrmd is emptied.",

                "- Flow: context -> 50/50 CPU/GPU training -> weights -> result ->",

                "  report (this .md).",

                "",

            ]

            # Descripcion amplia (EN) de los modulos de stm2 que la definen.

            for d in descripciones:

                md += [

                    f"### Detailed description of {d['modulo']}: what it does and how it is built",

                    "",

                    d["en"],

                    "",

                ]

            md += [

                "---",

                "",

                "Fin del informe / End of report",

                "",

            ]

            self.ruta.write_text("\n".join(md), encoding="utf-8")

            # Deja un solo INFO_*.md en la raiz: borra los anteriores.

            for viejo in self.raiz.glob("INFO_*.md"):

                if viejo.resolve() != self.ruta.resolve():

                    try:

                        viejo.unlink()

                    except OSError:

                        pass

            return self.ruta



    # -------------------------------------------------------------- subsistema 7

    class CicloInforme:

        """Ciclo 2: convierte INFO_<uuid>.md en pesos neuronales y genera un .py.



        Flujo:

          1. Busca el ultimo INFO_*.md de la raiz (o usa la ruta indicada).

          2. Convierte su texto en un vector de numeros (SHA-256 por bloques)

             y usa el hash del informe como semilla: los pesos iniciales y el

             entrenamiento dependen del contenido del .md.

          3. Entrena la neurona con ejemplos sacados de las lineas del .md

             (reparto 50/50 CPU/GPU si hay GPU) y calcula la salida.

          4. Genera en la raiz CICLO_<uuid>.py. Al ejecutarlo muestra en

             terminal lo que construye, crea ConsTructorBKPRCN/ctrmd en

             tiempo de ejecucion y espera el comando `borrar`: entonces

             vacia ctrmd, actualiza el INFO_<uuid>.md y cierra la sesion.

        """



        @staticmethod

        def ultimo_informe(raiz: Path | None = None) -> Path | None:

            """Devuelve el INFO_*.md mas reciente de la raiz (o None)."""

            base = Path(raiz) if raiz is not None else Path(__file__).resolve().parent

            candidatos = sorted(

                base.glob("INFO_*.md"),

                key=lambda p: p.stat().st_mtime,

                reverse=True,

            )

            return candidatos[0] if candidatos else None



        @staticmethod

        def leer_memoria(ruta: str | Path | None) -> dict[str, Any]:

            """Lee la memoria del ciclo anterior escrita en un INFO_*.md.



            Devuelve `variante`, `huella` (SHA-256 del codigo descartado) y

            `archivo` (nombre del CICLO_*.py descartado). Si no hay memoria,

            devuelve variante 0.

            """

            memoria: dict[str, Any] = {"variante": 0, "huella": "", "archivo": ""}

            if ruta is None:

                return memoria

            try:

                texto = Path(ruta).read_text(encoding="utf-8")

            except OSError:

                return memoria

            variantes = re.findall(r"Variante del ciclo:\s*(\d+)", texto)

            huellas = re.findall(r"Huella del codigo:\s*`?([0-9a-f]{64})`?", texto)

            archivos = re.findall(r"Archivo descartado:\s*`([^`]+)`", texto)

            if variantes:

                memoria["variante"] = int(variantes[-1])

            if huellas:

                memoria["huella"] = huellas[-1]

            if archivos:

                memoria["archivo"] = archivos[-1]

            return memoria



        @staticmethod

        def escribir_memoria(ruta: str | Path, memoria: dict[str, Any]) -> None:

            """Escribe la memoria del ciclo antes del pie del INFO_*.md."""

            destino = Path(ruta)

            try:

                texto = destino.read_text(encoding="utf-8")

            except OSError:

                return

            marca = "## Memoria del ciclo / Cycle memory"

            marca_fin = "\n---\n\nFin del informe / End of report"

            if marca in texto:

                cabeza, resto = texto.split(marca, 1)

                if marca_fin in resto:

                    texto = cabeza.rstrip() + marca_fin + resto.split(marca_fin, 1)[1]

                else:

                    texto = cabeza.rstrip() + "\n"

            bloque = (

                marca + "\n\n"

                f"- Variante del ciclo: {int(memoria.get('variante', 0))}\n"

                f"- Huella del codigo: `{memoria.get('huella', '')}`\n"

                f"- Archivo descartado: `{memoria.get('archivo', '')}`\n"

            )

            if marca_fin in texto:

                cabeza, cola = texto.split(marca_fin, 1)

                texto = cabeza.rstrip() + "\n\n" + bloque + marca_fin + cola

            else:

                texto = texto.rstrip() + "\n\n" + bloque

            destino.write_text(texto, encoding="utf-8")



        @staticmethod

        def _codigo_mejoras(variante: int) -> tuple[str, str]:

            """Codigo distinto en cada generacion (mejoras acumuladas).



            Devuelve (definiciones de funciones, lineas para el panel).

            Variante 1 es la base; la 2 añade verificacion de lectura y la 3

            añade el tamaño total escrito en ctrmd.

            """

            definiciones: list[str] = []

            lineas: list[str] = []

            if variante >= 2:

                definiciones.append(

                    "\ndef verificar_lectura(ficheros):\n"

                    '    """Comprueba que los ficheros de ctrmd se pueden leer (variante 2)."""\n'

                    "    revisados = 0\n"

                    "    for fichero in ficheros:\n"

                    "        try:\n"

                    '            fichero.read_text(encoding="utf-8")\n'

                    "            revisados += 1\n"

                    "        except OSError:\n"

                    "            pass\n"

                    "    return revisados\n"

                )

                lineas.append('        f"Verificacion de lectura: {verificar_lectura(ficheros)}/{len(ficheros)} ficheros",')

            if variante >= 3:

                definiciones.append(

                    "\ndef tamano_total(ficheros):\n"

                    '    """Suma los bytes escritos en ctrmd (variante 3)."""\n'

                    "    return sum(f.stat().st_size for f in ficheros if f.exists())\n"

                )

                lineas.append('        f"Tamano total escrito: {tamano_total(ficheros)} bytes",')

            return "".join(definiciones), "\n".join(lineas)



        @staticmethod

        def vector_de_texto(texto: str, entradas: int) -> list[float]:

            """Convierte un texto en un vector de `entradas` valores (0..1).



            Se saca el SHA-256 del texto y cada byte se divide por 255.

            """

            resumen = hashlib.sha256(texto.encode("utf-8")).digest()

            return [resumen[i % len(resumen)] / 255.0 for i in range(entradas)]



        @classmethod

        def ejemplos_de_texto(cls, texto: str, entradas: int,

                              n_ejemplos: int = 13) -> list[tuple[list[float], float]]:

            """Crea ejemplos de entrenamiento con trozos del informe.



            Reparte las lineas con contenido en `n_ejemplos` grupos; cada

            grupo da un vector y un objetivo: +1.0 si el trozo menciona el

            sistema (stm, bklc, neurona o informe), -1.0 si no.

            """

            lineas = [linea for linea in texto.splitlines() if linea.strip()] or [texto]

            grupos = max(1, min(n_ejemplos, len(lineas)))

            ejemplos: list[tuple[list[float], float]] = []

            for i in range(grupos):

                trozo = "\n".join(lineas[i::grupos])

                texto_min = trozo.lower()

                clave = any(p in texto_min for p in ("stm", "bklc", "neurona", "informe"))

                ejemplos.append((cls.vector_de_texto(trozo, entradas), 1.0 if clave else -1.0))

            return ejemplos



        @classmethod

        def generar(cls, ruta_md: str | Path | None = None,

                    epocas: int = 100) -> dict[str, Any]:

            """Convierte el informe en pesos y genera CICLO_<uuid>.py."""

            raiz = Path(__file__).resolve().parent

            ruta = Path(ruta_md) if ruta_md is not None else cls.ultimo_informe(raiz)

            if ruta is None:

                # Si no hay .md todavia, se hace primero el ciclo normal.

                neurona_ciclo = NeuronaPrincipal(guardar=True)

                ruta = neurona_ciclo.informe.ruta

            ruta = Path(ruta)

            texto = ruta.read_text(encoding="utf-8")

            uuid_md = ruta.stem[5:] if ruta.stem.startswith("INFO_") else ruta.stem

            # La memoria del ciclo anterior fija la variante nueva: el codigo

            # generado no repite el anterior y aplica una mejora mas.

            memoria = cls.leer_memoria(ruta)

            variante = int(memoria.get("variante", 0)) + 1

            plan = {

                1: "mantener la construccion y el cierre bilingue del ciclo",

                2: "verificar la lectura de los ficheros creados en ctrmd",

                3: "medir el tamano total escrito en ctrmd",

                4: "revisar el panel y el resumen del cierre",

            }

            siguiente = variante + 1

            mejora_siguiente = (

                f"Variante {siguiente}: "

                f"{plan.get(siguiente, 'revisar y mejorar la construccion de ctrmd')}."

            )

            # 1) El contenido del .md da la semilla y el vector de entrada.

            semilla = int(hashlib.sha256(texto.encode("utf-8")).hexdigest()[:8], 16)

            neurona = NeuronaPrincipal(semilla=semilla, guardar=True, escribir_informe=False)

            neurona.vector = cls.vector_de_texto(texto, len(neurona.vector))

            neurona.nombres = [f"md_{i:02d}" for i in range(len(neurona.vector))]

            ejemplos = cls.ejemplos_de_texto(texto, len(neurona.vector))

            # 2) Entrenamiento (50/50 CPU/GPU) sin reescribir el .md aqui.

            neurona.entrenar(ejemplos=ejemplos, epocas=epocas, escribir_informe=False)

            # Reune en PSNRLS todos los pesos neuronales del sistema.

            try:

                NeuronaPrincipal.PesosNeuronalesSTMLC.enviar_todo(neurona=neurona)

            except Exception:

                pass

            # Procesa los pesos de PSNRLS en VRAM y RAM, lo describe en el .md y vacia la carpeta.

            try:

                NeuronaPrincipal.procesar_y_limpiar_psnrls(ruta)

            except Exception:

                pass

            datos = {

                "uuid": uuid_md,

                "informe": ruta.name,

                "semilla": semilla,

                "vector": neurona.vector,

                "nombres": neurona.nombres,

                "ejemplos": len(ejemplos),

                "epocas": epocas,

                "perdida_inicial": neurona.perdida_inicial,

                "perdida_final": neurona.perdida_final,

                "salida": neurona.salida,

                "dispositivo": neurona.dispositivo,

                "pesos": neurona.pesos.a_diccionario(),

                "variante": variante,

                "archivo_anterior": memoria.get("archivo", ""),

                "huella_anterior": memoria.get("huella", ""),

                "mejora_siguiente": mejora_siguiente,

            }

            # 3) Archivo Python que construira ctrmd y esperara `borrar`.

            ruta_py = raiz / f"CICLO_{uuid_md}.py"

            for viejo in raiz.glob("CICLO_*.py"):

                if viejo.resolve() != ruta_py.resolve():

                    try:

                        viejo.unlink()

                    except OSError:

                        pass

            ruta_py.write_text(cls._plantilla_python(datos), encoding="utf-8")

            return {

                "informe": str(ruta),

                "uuid": uuid_md,

                "archivo_python": str(ruta_py),

                "salida": neurona.salida,

                "perdida_inicial": neurona.perdida_inicial,

                "perdida_final": neurona.perdida_final,

                "reparto": neurona.reparto,

                "dispositivo": neurona.dispositivo,

                "ejemplos": len(ejemplos),

                "variante": variante,

            }



        @staticmethod

        def _plantilla_python(datos: dict[str, Any]) -> str:

            """Devuelve el codigo completo del archivo CICLO_<uuid>.py."""

            # Cadena cruda (r'''): los \\n del codigo generado quedan como

            # secuencias de escape validas dentro de sus cadenas.

            plantilla = r'''"""CICLO_<uuid>.py - ciclo 2 generado por BKLC.NeuronaPrincipal.CicloInforme.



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

DATOS = __DATOS__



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



    LC_CONSTRUCTOR = next((c for c in (
    RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "LCconstructor" / "LC_constructor.py",
    RAIZ.parent / "STM_RFC" / "STM_RFPRMN" / "LC_constructor.py",
    RAIZ.parent.parent / "STM_RFC" / "STM_RFPRMN" / "LC_constructor.py",
) if c.is_file()), RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "LCconstructor" / "LC_constructor.py")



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

            resultado = (LC.crear_archivo() if hasattr(LC, "crear_archivo")
                         else LC.crear_carpeta())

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



    RFPRMN_MOD = next((c for c in (
    RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "RFPRMN.py",
    RAIZ.parent / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py",
    RAIZ.parent.parent / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py",
) if c.is_file()), RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "RFPRMN.py")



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

    TLLDCD_SRC = next((c for c in (RAIZ.parent.parent / "TLLDCD" / "src", RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src") if c.is_dir()), RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src")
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

    TLLDCD_SRC = next((c for c in (RAIZ.parent.parent / "TLLDCD" / "src", RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src") if c.is_dir()), RAIZ / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src")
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

    RFPRMN_MOD = next((c for c in (
    RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "RFPRMN.py",
    RAIZ.parent / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py",
    RAIZ.parent.parent / "STM_RFC" / "STM_RFPRMN" / "RFPRMN.py",
) if c.is_file()), RAIZ / "ConstruccionDeVersionLC" / "RFC" / "STMRFC" / "STMRFPRMNLC" / "RFPRMN.py")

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

__MEJORAS__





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

__LINEAS_MEJORAS__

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

'''

            texto = plantilla.replace("__DATOS__", repr(datos))

            definiciones, lineas = NeuronaPrincipal.CicloInforme._codigo_mejoras(int(datos["variante"]))

            texto = texto.replace("__MEJORAS__", definiciones)

            return texto.replace("__LINEAS_MEJORAS__", lineas)



    # -------------------------------------------------------------- construccion

    def __init__(self, semilla: int | None = 20261223, guardar: bool = True,

                 escribir_informe: bool = True) -> None:

        # 1. Contexto del sistema principal -> vector de entradas.

        self.contexto = self.Contexto()

        self.vector, self.nombres = self.contexto.construir()

        # 2. Pesos iniciales (con semilla fija son siempre los mismos).

        self.pesos = self.Pesos(

            len(self.vector), self.CAPA_OCULTA,

            20261223 if semilla is None else int(semilla),

        )

        self.salida: float | None = None

        self.dispositivo = "cpu"

        self.dispositivo_entrenamiento = "cpu"

        self.descripcion_dispositivo = "CPU"

        self.reparto: dict[str, Any] | None = None

        self.perdida_inicial: float | None = None

        self.perdida_final: float | None = None

        # 2b. Red neuronal externa (RedNeuronal): cinco capas mas de pesos.

        self.red = self.RedNeuronal(self.vector, self.nombres,

                                    20261223 if semilla is None else int(semilla))

        self.salida_red: float | None = None

        # 3. Ficheros de ejecucion: pesos y neuronas en PSNRLS.

        self.ruta_pesos = self.ruta_runtime()

        self.carpeta_psnrls = self.ruta_psnrls()

        # 4. Subsistema del informe INFO_<uuid>.md.

        self.informe = self.Documentacion()

        if guardar:

            try:

                self.guardar_pesos()

            except OSError:

                pass

            try:

                self.guardar_neuronas()

            except OSError:

                pass

            _atexit.register(self.borrar_pesos)

            if not getattr(NeuronaPrincipal, "_limpieza_registrada", False):

                _atexit.register(NeuronaPrincipal.limpiar_psnrls)

                NeuronaPrincipal._limpieza_registrada = True

            if escribir_informe:

                try:

                    self.informe.escribir(self)

                except OSError:

                    pass



    def ruta_runtime(self) -> Path:

        """Devuelve la ruta del fichero de pesos de ejecucion.



        Se guarda en ConsTructorBKPRCN/PSNRLS, junto a las fichas de las

        neuronas: existe mientras dura la ejecucion y se borra al terminar.

        CHPY queda solo para la cache de Python (.pyc).

        """

        return self.ruta_psnrls() / f"{self.NOMBRE}_pesos.json"



    @staticmethod

    def ruta_psnrls() -> Path:

        """Devuelve la carpeta unica de pesos: ConsTructorBKPRCN/PSNRLS."""

        return _CHPY.parent / "PSNRLS"



    @staticmethod

    def ruta_psnrls_procesados() -> Path:

        """Alias de la carpeta unica de pesos: ConsTructorBKPRCN/PSNRLS."""

        return _CHPY.parent / "PSNRLS"



    # -------------------------------------------------------------- ejecucion

    def activar(self) -> float:

        """Calcula la salida de la neurona con el contexto actual.



        Delega en `Acelerador.ejecutar`: usa la GPU si hay (CUDA/MPS) y si

        no calcula en CPU. Guarda el resultado y el dispositivo usado.

        """

        self.salida, self.dispositivo = self.Acelerador.ejecutar(self.vector, self.pesos)

        # La red externa (RedNeuronal) aporta sus cinco capas de pesos: la

        # salida final mezcla la de la neurona con la media de sus capas.

        salida_red = float(self.red.activar(self.vector)["salida"])

        self.salida_red = salida_red

        self.salida = math.tanh((1.0 - self.RedNeuronal.MEZCLA) * self.salida

                                + self.RedNeuronal.MEZCLA * salida_red)

        return self.salida



    def entrenar(self, ejemplos: list[tuple[list[float], float]] | None = None,

                 epocas: int = 300, tasa: float = 0.05,

                 escribir_informe: bool = True) -> dict[str, Any]:

        """Entrena la neurona con ejemplos del propio codigo.



        El calculo de gradientes se reparte 50/50 entre CPU y GPU mediante

        `Acelerador.entrenar()`: la mitad de los ejemplos se procesa en CPU

        (Python puro) y la otra mitad en la GPU (Intel Arc con `torch.xpu`,

        o CUDA/MPS si existieran). Los gradientes de ambas mitades se suman

        y actualizan los pesos con `tasa`. Al final guarda pesos y neuronas

        (PSNRLS), calcula la salida con `activar()` y actualiza el .md.

        """

        datos = ejemplos if ejemplos is not None else self.Datos(self.contexto).construir()

        resultado = self.Acelerador.entrenar(self.pesos, datos, epocas=epocas, tasa=tasa)

        self.perdida_inicial = resultado["perdida_inicial"]

        self.perdida_final = resultado["perdida_final"]

        self.dispositivo_entrenamiento = resultado["dispositivo_entrenamiento"]

        self.descripcion_dispositivo = resultado["descripcion"]

        self.reparto = resultado["reparto"]

        # Entrenar la red externa con los mismos ejemplos del ciclo.

        self.red.entrenar(datos)

        # Guardar pesos y neuronas en ejecucion, calcular y actualizar informe.

        try:

            self.guardar_pesos()

        except OSError:

            pass

        try:

            self.guardar_neuronas()

        except OSError:

            pass

        self.activar()

        if escribir_informe:

            try:

                self.informe.escribir(self)

            except OSError:

                pass

        return {

            "ejemplos": len(datos),

            "epocas": max(1, epocas),

            "perdida_inicial": self.perdida_inicial,

            "perdida_final": self.perdida_final,

            "salida": self.salida,

            "salida_red": self.salida_red,

            "red_neuronal": self.red.resumen(),

            "dispositivo": self.dispositivo,

            "dispositivo_entrenamiento": self.dispositivo_entrenamiento,

            "descripcion": self.descripcion_dispositivo,

            "reparto": self.reparto,

            "informe": str(self.informe.ruta),

        }



    def estado(self) -> dict[str, Any]:

        """Devuelve un resumen: contexto, pesos, salida y rutas de ejecucion."""

        return {

            "nombre": self.NOMBRE,

            "entradas": dict(zip(self.nombres, self.vector)),

            "pesos": self.pesos.a_diccionario(),

            "salida": self.salida,

            "salida_red": self.salida_red,

            "red_neuronal": self.red.resumen(),

            "dispositivo": self.dispositivo,

            "dispositivo_entrenamiento": self.dispositivo_entrenamiento,

            "descripcion": self.descripcion_dispositivo,

            "reparto": self.reparto,

            "perdida_inicial": self.perdida_inicial,

            "perdida_final": self.perdida_final,

            "ruta_pesos": str(self.ruta_pesos),

            "pesos_en_disco": self.ruta_pesos.exists(),

            "carpeta_psnrls": str(self.carpeta_psnrls),

            "informe": str(self.informe.ruta),

        }



    # -------------------------------------------------------------- neuronas PSNRLS

    def guardar_neuronas(self) -> Path:

        """Guarda una ficha JSON por cada neurona en ConsTructorBKPRCN/PSNRLS.



        Escribe la capa oculta (una por neurona con sus pesos y sesgo), la

        neurona de salida y un indice. Carpeta solo de ejecucion: se borra

        al terminar la sesion.

        """

        carpeta = self.ruta_psnrls()

        try:

            carpeta.mkdir(parents=True, exist_ok=True)

        except OSError:

            return carpeta

        ficheros: list[str] = []

        for j in range(self.pesos.n_ocultas):

            ficha = {

                "capa": "oculta",

                "indice": j,

                "entradas": len(self.vector),

                "pesos": [self.pesos.w_oculta[i][j] for i in range(len(self.vector))],

                "sesgo": self.pesos.b_oculta[j],

            }

            ruta = carpeta / f"neurona_oculta_{j:02d}.json"

            try:

                ruta.write_text(json.dumps(ficha, indent=2, ensure_ascii=False), encoding="utf-8")

            except OSError:

                pass

            ficheros.append(ruta.name)

        salida = {

            "capa": "salida",

            "pesos": list(self.pesos.w_salida),

            "sesgo": self.pesos.b_salida,

        }

        ruta_salida = carpeta / "neurona_salida.json"

        try:

            ruta_salida.write_text(json.dumps(salida, indent=2, ensure_ascii=False), encoding="utf-8")

        except OSError:

            pass

        ficheros.append(ruta_salida.name)

        # Fichas de la red externa: una por capa y su indice.

        try:

            ficheros.extend(self.red.guardar(carpeta))

        except OSError:

            pass

        indice = {

            "neurona": self.NOMBRE,

            "fecha": datetime.now(timezone.utc).isoformat(),

            "entradas": self.nombres,

            "total": len(ficheros),

            "ficheros": ficheros,

        }

        try:

            (carpeta / "indice.json").write_text(

                json.dumps(indice, indent=2, ensure_ascii=False), encoding="utf-8")

        except OSError:

            pass

        return carpeta



    @staticmethod

    def limpiar_psnrls() -> None:

        """Vacia ConsTructorBKPRCN/PSNRLS dejando la carpeta vacia."""

        carpeta = _CHPY.parent / "PSNRLS"

        if not carpeta.is_dir():

            return

        for hijo in list(carpeta.iterdir()):

            if hijo.is_dir():

                _shutil.rmtree(hijo, ignore_errors=True)

            else:

                try:

                    hijo.unlink()

                except OSError:

                    pass



    @staticmethod

    def _extraer_pesos_archivo(ruta: Path) -> list[float]:

        """Extrae valores numericos de un archivo de pesos en PSNRLS."""

        valores: list[float] = []

        def _recolectar(obj: Any) -> None:

            if len(valores) >= 8192:

                return

            if isinstance(obj, bool):

                return

            if isinstance(obj, (int, float)):

                v = float(obj)

                if math.isfinite(v):

                    valores.append(v)

            elif isinstance(obj, (list, tuple)):

                for elem in obj:

                    _recolectar(elem)

            elif isinstance(obj, dict):

                for elem in obj.values():

                    _recolectar(elem)

        sufijo = ruta.suffix.lower()

        try:

            if sufijo == ".json":

                datos = json.loads(ruta.read_text(encoding="utf-8", errors="ignore"))

                _recolectar(datos)

            elif sufijo == ".npz":

                import numpy as np  # type: ignore

                with np.load(ruta, allow_pickle=False) as arc:

                    for k in arc.files:

                        arr = arc[k].ravel().astype(float).tolist()

                        for v in arr:

                            if len(valores) >= 8192:

                                break

                            if math.isfinite(v):

                                valores.append(v)

            elif sufijo == ".pkl":

                import pickle

                with ruta.open("rb") as f:

                    obj = pickle.load(f)

                _recolectar(obj)

        except Exception:

            valores = []

        if not valores:

            try:

                crudo = ruta.read_bytes()[:2048]

                valores = [b / 255.0 for b in crudo]

            except OSError:

                valores = []

        return valores



    @classmethod

    def procesar_y_limpiar_psnrls(cls, informe_ruta: str | Path | None = None) -> dict[str, Any]:

        """Lee pesos de origen, procesa en VRAM y RAM, guarda procesados en destino y describe en el .md.

        Al cerrar la sesion, `limpiar_psnrls()` (atexit) vacia ambas rutas.

        """

        origen = cls.ruta_psnrls()

        destino = cls.ruta_psnrls_procesados()

        resumen: dict[str, Any] = {

            "origen": str(origen),

            "destino": str(destino),

            "carpeta": str(origen),

            "archivos": [],

            "total_archivos": 0,

            "total_valores": 0,

            "dispositivo_vram": "cpu",

            "descripcion_vram": "CPU (sin GPU usable)",

            "guardados": 0,

            "limpiado": False,

        }

        if not origen.is_dir():

            return resumen

        destino.mkdir(parents=True, exist_ok=True)



        nombre_disp, torch_mod = cls.Acelerador.dispositivo()

        hay_vram = torch_mod is not None and nombre_disp != "cpu"

        resumen["dispositivo_vram"] = nombre_disp if hay_vram else "cpu"

        resumen["descripcion_vram"] = (

            cls.Acelerador.nombre_dispositivo(nombre_disp, torch_mod)

            if hay_vram

            else "CPU (sin GPU usable)"

        )



        archivos = sorted(p for p in origen.rglob("*") if p.is_file())

        for ruta in archivos:

            rel = str(ruta.relative_to(origen))

            try:

                tamano = ruta.stat().st_size

            except OSError:

                tamano = 0

            valores = cls._extraer_pesos_archivo(ruta)

            n = len(valores)

            # Procesamiento en RAM (Python puro).

            if n > 0:

                media_ram = sum(valores) / n

                norma_ram = math.sqrt(sum(v * v for v in valores))

                min_ram = min(valores)

                max_ram = max(valores)

                pesos_proc_ram = [round(math.tanh(v), 6) for v in valores[:256]]

            else:

                media_ram = norma_ram = min_ram = max_ram = 0.0

                pesos_proc_ram = []

            # Procesamiento en VRAM (si hay GPU con PyTorch).

            media_vram: float | None = None

            norma_vram: float | None = None

            activacion_vram: float | None = None

            pesos_proc_vram: list[float] | None = None

            if hay_vram and torch_mod is not None and n > 0:

                try:

                    t = torch_mod.tensor(valores, dtype=torch_mod.float32, device=nombre_disp)

                    t_act = torch_mod.tanh(t)

                    media_vram = float(t.mean().item())

                    norma_vram = float(torch_mod.linalg.norm(t).item())

                    activacion_vram = float(t_act.mean().item())

                    pesos_proc_vram = [round(float(x), 6) for x in t_act[:256].cpu().tolist()]

                except Exception:

                    hay_vram = False

                    resumen["dispositivo_vram"] = "cpu"

                    resumen["descripcion_vram"] = "CPU (fallback tras error VRAM)"

            ficha = {

                "archivo": rel,

                "bytes": tamano,

                "valores": n,

                "ram_media": media_ram,

                "ram_norma": norma_ram,

                "ram_min": min_ram,

                "ram_max": max_ram,

                "vram_media": media_vram,

                "vram_norma": norma_vram,

                "vram_tanh": activacion_vram,

                "dispositivo_vram": resumen["dispositivo_vram"],

                "pesos_procesados": pesos_proc_vram if pesos_proc_vram is not None else pesos_proc_ram,

            }

            # Guarda el peso procesado en LCstmblk/ConsTructorBKPRCN/PSNRLS.

            nombre_out = re.sub(r"[^A-Za-z0-9._-]+", "_", rel).strip("_") or "peso"

            ruta_out = destino / f"{nombre_out}_procesado.json"

            try:

                ruta_out.write_text(

                    json.dumps(ficha, indent=2, ensure_ascii=False),

                    encoding="utf-8",

                )

                resumen["guardados"] += 1

            except OSError:

                pass

            resumen["archivos"].append({k: v for k, v in ficha.items() if k != "pesos_procesados"})

            resumen["total_valores"] += n

        resumen["total_archivos"] = len(resumen["archivos"])



        try:

            (destino / "_indice_procesados.json").write_text(

                json.dumps(resumen, indent=2, ensure_ascii=False),

                encoding="utf-8",

            )

        except OSError:

            pass



        # Escribe la descripcion en el .md (INFO_<uuid>.md).

        ruta_md: Path | None = (

            Path(informe_ruta) if informe_ruta is not None else cls.CicloInforme.ultimo_informe()

        )

        if ruta_md is not None and ruta_md.is_file():

            marca_ini = "<!-- PSNRLS_VRAM_RAM_INICIO -->"

            marca_fin = "<!-- PSNRLS_VRAM_RAM_FIN -->"

            lineas = [

                marca_ini,

                "",

                "## Procesamiento PSNRLS (VRAM + RAM)",

                "",

                f"- Origen: `{origen}`",

                f"- Destino procesados: `{destino}`",

                f"- Archivos procesados: {resumen['total_archivos']}",

                f"- Pesos procesados guardados: {resumen['guardados']}",

                f"- Total de valores de pesos: {resumen['total_valores']}",

                f"- Dispositivo VRAM: {resumen['descripcion_vram']}",

                "- Limpieza al cerrar sesion: ambas rutas vaciadas por `limpiar_psnrls()` (`atexit`).",

                "",

            ]

            if resumen["archivos"]:

                lineas.append("| Archivo | Bytes | Valores | RAM media | RAM norma | VRAM media | VRAM norma | VRAM tanh |")

                lineas.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

                for item in resumen["archivos"]:

                    vm = f"{item['vram_media']:.6f}" if item["vram_media"] is not None else "n/a"

                    vn = f"{item['vram_norma']:.6f}" if item["vram_norma"] is not None else "n/a"

                    vt = f"{item['vram_tanh']:.6f}" if item["vram_tanh"] is not None else "n/a"

                    lineas.append(

                        f"| `{item['archivo']}` | {item['bytes']} | {item['valores']} "

                        f"| {item['ram_media']:.6f} | {item['ram_norma']:.6f} "

                        f"| {vm} | {vn} | {vt} |"

                    )

            else:

                lineas.append("_No habia archivos de pesos en PSNRLS de origen._")

            lineas.extend(["", marca_fin])

            bloque = "\n".join(lineas)

            try:

                texto_md = ruta_md.read_text(encoding="utf-8")

                if marca_ini in texto_md and marca_fin in texto_md:

                    antes = texto_md.split(marca_ini, 1)[0].rstrip()

                    despues = texto_md.split(marca_fin, 1)[1].lstrip()

                    nuevo = antes + "\n\n" + bloque + ("\n\n" + despues if despues else "\n")

                else:

                    nuevo = texto_md.rstrip() + "\n\n" + bloque + "\n"

                ruta_md.write_text(nuevo, encoding="utf-8")

            except OSError:

                pass

        return resumen



    # -------------------------------------------------------------- guardado

    def guardar_pesos(self) -> Path:

        """Guarda los pesos en el fichero de ejecucion y devuelve la ruta."""

        datos = {

            "nombre": self.NOMBRE,

            "fecha": datetime.now(timezone.utc).isoformat(),

            "entradas": self.nombres,

            "pesos": self.pesos.a_diccionario(),

        }

        try:

            self.ruta_pesos.parent.mkdir(parents=True, exist_ok=True)

            self.ruta_pesos.write_text(

                json.dumps(datos, indent=2, ensure_ascii=False),

                encoding="utf-8",

            )

        except OSError:

            pass

        return self.ruta_pesos



    def cargar_pesos(self) -> bool:

        """Carga los pesos desde el fichero de ejecucion. True si lo logro."""

        try:

            datos = json.loads(self.ruta_pesos.read_text(encoding="utf-8"))

            self.pesos = self.Pesos.desde_diccionario(datos.get("pesos", {}))

            return True

        except (OSError, ValueError):

            return False



    def borrar_pesos(self) -> bool:

        """Borra el fichero de pesos de ejecucion. True si lo borro."""

        return self.Pesos.eliminar(self.ruta_pesos)



    # ------------------------------------------------------ red neuronal externa

    class RedNeuronal:

        """Red neuronal externa (carpeta RedNeuronal) unida al ciclo principal.



        Usa los cinco paquetes de `E:/STMPY/RedNeuronal` como cinco capas de

        pesos mas para la neurona principal:

          - ENRN  : capa de entrada, inicializador He, paso Adam.

          - RF_EN : capa de refuerzo, inicializador Xavier, paso AMSGrad.

          - RF_SL : capa supervisada, inicializador ortogonal, AdaGrad-Norm.

          - RNP   : capa de pesos, inicializador LeCun, paso Adamax.

          - SLRN  : capa de aprendizaje, inicializador espectral, AdaDelta.



        Cada capa toma el mismo contexto que la neurona principal, se entrena

        con los mismos ejemplos (descenso real por gradiente de MSE) y guarda

        sus pesos en ConsTructorBKPRCN/PSNRLS: `red_neuronal_<capa>.json` y

        `red_neuronal_indice.json`. La salida media de las cinco capas se

        mezcla con la salida de la neurona principal (`MEZCLA`).



        Los inicializadores y los pasos de optimizador se toman de los propios

        paquetes. Si numpy o los paquetes no estan, todo sigue funcionando con

        la version en Python puro (descenso simple).

        """



        RUTA = _RAIZ_PROYECTO / "RedNeuronal"

        # (paquete, capa, inicializador, optimizador)

        CAPAS = (

            ("ENRN", "entrada", "he", "adam"),

            ("RF_EN", "refuerzo", "xavier", "amsgrad"),

            ("RF_SL", "supervisado", "ortogonal", "adagrad"),

            ("RNP", "pesos", "lecun", "adamax"),

            ("SLRN", "aprendizaje", "espectral", "adadelta"),

        )

        MEZCLA = 0.4  # cuanto pesa la red externa en la salida de la neurona

        _MODULOS: dict[str, Any] | None = None



        def __init__(self, entradas: list[float], nombres: list[str],

                     semilla: int = 20261223) -> None:

            self.entradas = [float(v) for v in entradas]

            self.nombres = list(nombres)

            self.semilla = int(semilla)

            self.capas: list[dict[str, Any]] = []

            self.perdida_inicial: float | None = None

            self.perdida_final: float | None = None

            self.salida: float | None = None

            self._inicializar()



        @classmethod

        def _cargar_modulos(cls) -> dict[str, Any]:

            """Carga numpy y las clases de los paquetes de RedNeuronal (una vez)."""

            if cls._MODULOS is not None:

                return cls._MODULOS

            datos: dict[str, Any] = {}

            try:

                import importlib

                import numpy as np  # type: ignore

                if str(cls.RUTA) not in _sys.path:

                    _sys.path.insert(0, str(cls.RUTA))

                datos["np"] = np

                datos["InicializadoresRL"] = importlib.import_module(

                    "RF_EN._rfen_base").InicializadoresRL

                datos["Precision"] = importlib.import_module(

                    "SLRN._sl_math").MathematicalPrecision2026

                datos["LossCalculator"] = importlib.import_module(

                    "RF_SL.RFSL1._rfsl_base").LossCalculator

            except Exception:

                datos = {}  # sin numpy o sin paquetes: Python puro

            cls._MODULOS = datos

            return datos



        def _inicializar(self) -> None:

            """Crea las cinco capas y sus pesos iniciales."""

            n = max(1, len(self.entradas))

            modulos = self._cargar_modulos()

            np = modulos.get("np")

            inicializadores = modulos.get("InicializadoresRL")

            for indice, (paquete, capa, nombre_ini, optimizador) in enumerate(self.CAPAS):

                pesos = None

                if np is not None and inicializadores is not None:

                    try:

                        funcion = getattr(inicializadores, nombre_ini)

                        semilla = self.semilla + indice

                        if nombre_ini == "xavier":

                            pesos = funcion((n,), n, n, seed=semilla)

                        elif nombre_ini == "ortogonal":

                            pesos = funcion((n, n), seed=semilla)[:, 0]

                        elif nombre_ini == "espectral":

                            pesos = funcion((1, n), seed=semilla)[0]

                        else:

                            pesos = funcion((n,), n, seed=semilla)

                        pesos = [float(v) for v in np.ravel(pesos)[:n]]

                    except Exception:

                        pesos = None

                if not pesos:

                    azar = random.Random(self.semilla + indice)

                    escala = 1.0 / math.sqrt(n)

                    pesos = [azar.uniform(-escala, escala) for _ in range(n)]

                self.capas.append({

                    "paquete": paquete,

                    "capa": capa,

                    "inicializador": nombre_ini,

                    "optimizador": optimizador,

                    "pesos": pesos,

                    "sesgo": 0.0,

                    "estado": {},  # memoria del optimizador de la capa

                    "paso": 0,

                    "historial": [],  # perdida por epoca

                })



        def total_pesos(self) -> int:

            """Cuenta los pesos de la red: pesos de cada capa mas su sesgo."""

            return sum(len(capa["pesos"]) + 1 for capa in self.capas)



        def _salida_capa(self, capa: dict[str, Any], vector: list[float]) -> float:

            """Calcula tanh(pesos . vector + sesgo) para una capa."""

            suma = float(capa["sesgo"])

            for i, peso in enumerate(capa["pesos"]):

                if i < len(vector):

                    suma += peso * vector[i]

            return math.tanh(suma)



        def activar(self, vector: list[float] | None = None) -> dict[str, Any]:

            """Devuelve la salida de cada capa y la salida media de la red."""

            x = self.entradas if vector is None else [float(v) for v in vector]

            salidas = {capa["capa"]: self._salida_capa(capa, x) for capa in self.capas}

            valores = list(salidas.values())

            self.salida = sum(valores) / len(valores) if valores else 0.0

            return {"salida": self.salida, "capas": salidas, "pesos": self.total_pesos()}



        def _mse(self, ejemplos: list[tuple[list[float], float]]) -> float:

            """Perdida cuadratica media de la red sobre los ejemplos del ciclo."""

            modulos = self._cargar_modulos()

            np = modulos.get("np")

            calculadora = modulos.get("LossCalculator")

            if np is not None and calculadora is not None:

                try:

                    pred = np.array([self.activar(x)["salida"] for x, _ in ejemplos], dtype=float)

                    targ = np.array([t for _, t in ejemplos], dtype=float)

                    return float(calculadora("mse").compute(pred, targ))

                except Exception:

                    pass

            total = 0.0

            for x, objetivo in ejemplos:

                error = self.activar(x)["salida"] - float(objetivo)

                total += error * error

            return total / max(1, len(ejemplos))



        def _aplicar(self, capa: dict[str, Any], gradiente: list[float], tasa: float) -> None:

            """Actualiza pesos y sesgo de una capa con el optimizador de su paquete."""

            capa["paso"] += 1

            paso_numero = capa["paso"]

            estado = capa["estado"]

            modulos = self._cargar_modulos()

            np = modulos.get("np")

            precision = modulos.get("Precision")

            actuales = list(capa["pesos"]) + [float(capa["sesgo"])]

            if np is None or precision is None:

                nuevo = [v - tasa * g for v, g in zip(actuales, gradiente)]

            else:

                g = np.asarray(gradiente, dtype=float)

                theta = np.asarray(actuales, dtype=float)

                opcion = capa["optimizador"]

                try:

                    if opcion == "adam":

                        m = estado.setdefault("m", np.zeros_like(theta))

                        v = estado.setdefault("v", np.zeros_like(theta))

                        paso, m, v = precision.adam_step(g, m, v, 0.9, 0.999, 1e-8, paso_numero)

                        estado["m"], estado["v"] = m, v

                        nuevo = theta - tasa * paso

                    elif opcion == "amsgrad":

                        m = estado.setdefault("m", np.zeros_like(theta))

                        v = estado.setdefault("v", np.zeros_like(theta))

                        vmax = estado.setdefault("vmax", np.zeros_like(theta))

                        paso, m, v, vmax = precision.amsgrad_step(

                            g, m, v, vmax, 0.9, 0.999, 1e-8, paso_numero)

                        estado["m"], estado["v"], estado["vmax"] = m, v, vmax

                        nuevo = theta - tasa * paso

                    elif opcion == "adagrad":

                        # AdaGrad-Norm ya devuelve el paso escalado por la tasa.

                        paso, acumulado = precision.adagrad_norm_step(

                            g, float(estado.get("b", 0.0)), tasa, 1e-8)

                        estado["b"] = acumulado

                        nuevo = theta - paso

                    elif opcion == "adamax":

                        m = estado.setdefault("m", np.zeros_like(theta))

                        u = estado.setdefault("u", np.zeros_like(theta))

                        paso, m, u = precision.adamax_step(

                            g, m, u, 0.9, 0.999, 1e-8, paso_numero)

                        estado["m"], estado["u"] = m, u

                        nuevo = theta - tasa * paso

                    else:  # adadelta: el paso ya es un desplazamiento completo

                        sq_g = estado.setdefault("sq_g", np.zeros_like(theta))

                        sq_d = estado.setdefault("sq_d", np.zeros_like(theta))

                        paso, sq_g, sq_d = precision.adadelta_step(

                            g, sq_g, sq_d, 0.95, 1e-8)

                        estado["sq_g"], estado["sq_d"] = sq_g, sq_d

                        nuevo = theta + paso

                except Exception:

                    nuevo = theta - tasa * g

                nuevo = [float(v) for v in np.ravel(nuevo)]

            capa["pesos"] = nuevo[:-1]

            capa["sesgo"] = nuevo[-1]



        def entrenar(self, ejemplos: list[tuple[list[float], float]],

                     epocas: int = 60, tasa: float = 0.05) -> dict[str, Any]:

            """Entrena las cinco capas con los ejemplos del ciclo principal."""

            if not ejemplos or not self.capas:

                return self.resumen()

            self.perdida_inicial = self._mse(ejemplos)

            for _ in range(max(1, int(epocas))):

                for x, objetivo in ejemplos:

                    vector = [float(v) for v in x]

                    for capa in self.capas:

                        salida = self._salida_capa(capa, vector)

                        delta = (salida - float(objetivo)) * (1.0 - salida * salida)

                        gradiente = [delta * (vector[i] if i < len(vector) else 0.0)

                                     for i in range(len(capa["pesos"]))]

                        gradiente.append(delta)  # gradiente del sesgo

                        self._aplicar(capa, gradiente, tasa)

                for capa in self.capas:

                    capa["historial"] = capa["historial"][-9:] + [round(self._mse(ejemplos), 6)]

            self.perdida_final = self._mse(ejemplos)

            self.activar()

            return self.resumen()



        def guardar(self, carpeta: Path) -> list[str]:

            """Escribe una ficha por capa y un indice en PSNRLS."""

            carpeta.mkdir(parents=True, exist_ok=True)

            salidas = self.activar()["capas"]

            ficheros: list[str] = []

            for capa in self.capas:

                ficha = {

                    "red": "RedNeuronal",

                    "paquete": capa["paquete"],

                    "capa": capa["capa"],

                    "inicializador": capa["inicializador"],

                    "optimizador": capa["optimizador"],

                    "entradas": self.nombres,

                    "pesos": capa["pesos"],

                    "sesgo": capa["sesgo"],

                    "salida": salidas.get(capa["capa"]),

                    "pasos": capa["paso"],

                    "historial_perdida": capa["historial"][-5:],

                }

                ruta = carpeta / f"red_neuronal_{capa['capa']}.json"

                ruta.write_text(json.dumps(ficha, indent=2, ensure_ascii=False), encoding="utf-8")

                ficheros.append(ruta.name)

            indice = {

                "red": "RedNeuronal",

                "ruta": str(self.RUTA),

                "fecha": datetime.now(timezone.utc).isoformat(),

                "capas": [capa["capa"] for capa in self.capas],

                "paquetes": [capa["paquete"] for capa in self.capas],

                "total_pesos": self.total_pesos(),

                "salida": self.salida,

                "mezcla": self.MEZCLA,

                "perdida_inicial": self.perdida_inicial,

                "perdida_final": self.perdida_final,

                "ficheros": ficheros,

            }

            ruta_indice = carpeta / "red_neuronal_indice.json"

            ruta_indice.write_text(json.dumps(indice, indent=2, ensure_ascii=False), encoding="utf-8")

            ficheros.append(ruta_indice.name)

            return ficheros



        def resumen(self) -> dict[str, Any]:

            """Devuelve un resumen de la red para el estado, el panel y el .md."""

            return {

                "ruta": str(self.RUTA),

                "capas": [capa["capa"] for capa in self.capas],

                "paquetes": [capa["paquete"] for capa in self.capas],

                "total_pesos": self.total_pesos(),

                "salida": self.salida,

                "mezcla": self.MEZCLA,

                "perdida_inicial": self.perdida_inicial,

                "perdida_final": self.perdida_final,

            }



    # ---------------------------------------------------- modulos aceptados

    # El comando `aceptado` de CICLO_<uuid>.py escribe aqui una clase por

    # cada archivo aceptado: STMGNLC_<uuid>/stmMDLC_<uuid>.py. La clase tiene

    # las funciones principales del modulo (ruta, cargar, datos, huella,

    # resumen y ejecutar). Todo lo que hay entre las marcas se reescribe; no

    # conviene editarlo a mano.

    # @@STMGNLC_INICIO@@
    MODULOS_ACEPTADOS: tuple[str, ...] = ()
    CARPETA_ACEPTADOS: str = ''
    MODULOS_EN_CARPETA: int = 0
    # @@STMGNLC_FIN@@





_BASE = _Path(__file__).resolve().parent

_RAIZ = _BASE.parent if _BASE.name == "stm1" else _BASE

_CHPY = _RAIZ / "ConsTructorBKPRCN" / "CHPY"

if not getattr(_sys, "_chpy_registrado", False):

    setattr(_sys, "pycache_prefix", str(_CHPY))

    _CHPY.mkdir(parents=True, exist_ok=True)



    def _pycache_sobrantes() -> list[Path]:

        """Devuelve todos los __pycache__ del proyecto salvo ConsTructorBKPRCN."""

        resultado: list[Path] = []

        for raiz_actual, dirs, _archivos in os.walk(_RAIZ):

            if "ConsTructorBKPRCN" in dirs:

                dirs.remove("ConsTructorBKPRCN")

            if "__pycache__" in dirs:

                resultado.append(_Path(raiz_actual) / "__pycache__")

                dirs.remove("__pycache__")

        return resultado



    def _recoger_pycache() -> None:

        """Pasa los .pyc de los __pycache__ del proyecto a CHPY y los borra.



        Python escribe el .pyc de BKLC en STMPY/__pycache__ antes de ejecutar

        este bloque; aqui se mueve a CHPY y se quita la carpeta sobrante.

        """

        for _sobrante in _pycache_sobrantes():

            if not _sobrante.is_dir():

                continue

            for _pyc in _sobrante.glob("*.pyc"):

                _destino_pyc = _CHPY / _pyc.name

                try:

                    if not _destino_pyc.exists():

                        _shutil.move(str(_pyc), str(_destino_pyc))

                except OSError:

                    continue

            _shutil.rmtree(_sobrante, ignore_errors=True)



    def _limpiar_chpy() -> None:

        """Borra el contenido de CHPY y los __pycache__ del proyecto."""

        for _hijo in list(_CHPY.iterdir()):

            if _hijo.is_dir():

                _shutil.rmtree(_hijo, ignore_errors=True)

            else:

                _hijo.unlink(missing_ok=True)

        for _sobrante in _pycache_sobrantes():

            _shutil.rmtree(_sobrante, ignore_errors=True)



    _recoger_pycache()

    _atexit.register(_limpiar_chpy)

    setattr(_sys, "_chpy_registrado", True)



# Carpeta con los modulos que aportan los bloques iniciales.

CARPETA_MODULOS = Path(__file__).resolve().parent / "LCstmblk" / "stm1"

# Modulos que forman la cadena inicial, en orden.

MODULOS_INICIALES: tuple[str, ...] = tuple(f"BLK{i}STM1" for i in range(1, 11))

HASH_GENESIS = "0" * 64  # hash previo ficticio del primer bloque





# ------------------------------------------------------------------ decoradores

def cacheado(func: Callable[..., Any]) -> Callable[..., Any]:

    """Decorador: guarda el resultado de `func` en `self._cache`.



    La clave es (nombre de la funcion, argumentos, kwargs ordenados). La

    segunda llamada con los mismos datos devuelve lo guardado sin volver a

    leer o importar el modulo.

    """



    @functools.wraps(func)

    def envoltura(self: Any, *args: Any, **kwargs: Any) -> Any:

        clave = (func.__name__, args, tuple(sorted(kwargs.items())))

        if clave not in self._cache:

            self._cache[clave] = func(self, *args, **kwargs)

        return self._cache[clave]



    return envoltura





def resiliente(func: Callable[..., Any]) -> Callable[..., Any]:

    """Decorador: si `func` lanza una excepcion, devuelve None.



    Se usa al cargar los modulos de `stm1`: si uno falta o falla, la cadena

    se construye igual con los demas y el fallo queda en `self.errores`.

    """



    @functools.wraps(func)

    def envoltura(*args: Any, **kwargs: Any) -> Any:

        try:

            return func(*args, **kwargs)

        except Exception:

            return None



    return envoltura





# ================================================================== bloques

class Bloque:

    """Un bloque de la cadena principal con su huella SHA-256.



    `calcular_hash()` junta indice, marca de tiempo, datos y hash previo en

    un texto JSON ordenado, lo pasa a UTF-8 y saca su SHA-256 hexadecimal.

    """



    def __init__(

        self,

        indice: int,

        datos: Any,

        hash_previo: str = HASH_GENESIS,

        marca_tiempo: str | None = None,

    ) -> None:

        self.indice = indice

        self.datos = datos

        self.hash_previo = hash_previo

        # Si no se pasa marca de tiempo se usa la hora actual en UTC.

        self.marca_tiempo = marca_tiempo or datetime.now(timezone.utc).isoformat()

        self.hash = self.calcular_hash()



    def calcular_hash(self) -> str:

        """Devuelve el SHA-256 (hexadecimal) del contenido del bloque."""

        contenido = json.dumps(

            {

                "indice": self.indice,

                "marca_tiempo": self.marca_tiempo,

                "datos": self.datos,

                "hash_previo": self.hash_previo,

            },

            sort_keys=True,

            ensure_ascii=False,

            default=str,

        )

        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()



    def como_diccionario(self) -> dict[str, Any]:

        """Devuelve el bloque como diccionario."""

        return {

            "indice": self.indice,

            "marca_tiempo": self.marca_tiempo,

            "datos": self.datos,

            "hash_previo": self.hash_previo,

            "hash": self.hash,

        }



    @classmethod

    def desde_diccionario(cls, datos: dict[str, Any]) -> "Bloque":

        """Reconstruye un bloque guardado en JSON SIN recalcular su hash.



        Guarda el hash tal como venia en el fichero; asi `es_valida()`

        detecta si los datos o el hash fueron alterados.

        """

        bloque = cls(

            int(datos["indice"]),

            datos.get("datos"),

            datos.get("hash_previo", HASH_GENESIS),

            datos.get("marca_tiempo"),

        )

        bloque.hash = datos.get("hash", bloque.hash)

        return bloque





class CadenaBlockchain:

    """Cadena de bloques enlazados por hash.



    Empieza con un bloque genesis. `agregar_bloque()` añade un bloque

    enlazado al ultimo. `es_valida()` comprueba que cada bloque conserve su

    hash y apunte al hash del anterior.

    """



    def __init__(self) -> None:

        self.bloques: list[Bloque] = [

            Bloque(0, {"tipo": "genesis", "modulo": "BKLC"}, HASH_GENESIS)

        ]



    def ultimo(self) -> Bloque:

        """Devuelve el ultimo bloque de la cadena."""

        return self.bloques[-1]



    def agregar_bloque(self, datos: Any) -> Bloque:

        """Crea un bloque con `datos`, lo enlaza al anterior y lo añade."""

        anterior = self.ultimo()

        bloque = Bloque(len(self.bloques), datos, anterior.hash)

        self.bloques.append(bloque)

        return bloque



    def es_valida(self) -> bool:

        """Devuelve True si la cadena no fue alterada."""

        for posicion, bloque in enumerate(self.bloques):

            if bloque.calcular_hash() != bloque.hash:

                return False

            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:

                return False

        return True



    def como_diccionario(self) -> dict[str, Any]:

        """Devuelve la cadena como diccionario listo para JSON."""

        return {

            "modulo": "BKLC",

            "generado": datetime.now(timezone.utc).isoformat(),

            "valida": self.es_valida(),

            "bloques": [bloque.como_diccionario() for bloque in self.bloques],

        }



    @classmethod

    def desde_diccionario(cls, datos: dict[str, Any]) -> "CadenaBlockchain":

        """Reconstruye una cadena desde el diccionario de un fichero JSON."""

        cadena = cls()

        bloques = datos.get("bloques", [])

        if bloques:

            cadena.bloques = [Bloque.desde_diccionario(b) for b in bloques]

        return cadena



    def resumen(self) -> dict[str, Any]:

        """Devuelve total de bloques, validez y modulos incluidos."""

        return {

            "bloques": len(self.bloques),

            "valida": self.es_valida(),

            "modulos": [

                bloque.datos.get("modulo")

                for bloque in self.bloques

                if isinstance(bloque.datos, dict) and bloque.datos.get("modulo")

            ],

        }





# ================================================================== clase principal

class BlockchainSTM:

    """Cadena de bloques principal del sistema, con los bloques de stm1.



    Al crear `BlockchainSTM()` la cadena solo tiene el bloque genesis.

    `construir_inicial()` añade un bloque por cada modulo de `stm1`

    (BLK1STM1..BLK10STM1) en orden. De cada modulo toma:

      - su bloque de informacion (descripcion y uso que el modulo guarda

        en su propia cadena),

      - el hash SHA-256 de ese bloque del modulo,

      - si la cadena propia del modulo es valida.

    """



    def __init__(self, carpeta: str | Path | None = None) -> None:

        self.carpeta = Path(carpeta) if carpeta is not None else CARPETA_MODULOS

        self.cadena = CadenaBlockchain()

        self.modulos: dict[str, Any] = {}

        self.errores: dict[str, str] = {}

        self._cache: dict[Any, Any] = {}

        # Cada instancia nueva empieza con la cadena inicial de stm1.

        self.construir_inicial()



    # ---------------------------------------------------------- carga de modulos

    @cacheado

    def ruta_modulo(self, nombre: str) -> Path:

        """Devuelve la ruta del fichero `nombre.py` dentro de `self.carpeta`."""

        return self.carpeta / f"{nombre}.py"



    @cacheado

    @resiliente

    def cargar_modulo(self, nombre: str) -> Any:

        """Carga el modulo `nombre` de `stm1` por su ruta y lo devuelve.



        Usa `importlib.util` para no depender de que `stm1` sea un paquete.

        Si el fichero no existe o falla su carga, guarda el motivo en

        `self.errores` y devuelve None.

        """

        ruta = self.ruta_modulo(nombre)

        if not ruta.is_file():

            self.errores[nombre] = f"no existe {ruta.name}"

            return None

        try:

            especificacion = importlib.util.spec_from_file_location(nombre, ruta)

            if especificacion is None or especificacion.loader is None:

                raise ImportError(f"no se puede cargar {ruta.name}")

            modulo = importlib.util.module_from_spec(especificacion)

            especificacion.loader.exec_module(modulo)

            self.modulos[nombre] = modulo

            return modulo

        except Exception as err:

            self.errores[nombre] = f"{type(err).__name__}: {err}"

            return None



    @cacheado

    def datos_de_modulo(self, nombre: str) -> dict[str, Any]:

        """Devuelve los datos del bloque inicial aportados por un modulo.



        Llama a `cadena_de_informacion()` del modulo (su propio bloque con

        hash SHA-256) y arma el diccionario que se guarda en el bloque de la

        cadena principal. Si el modulo no carga o no tiene esa funcion, el

        diccionario lo indica en `error`.

        """

        base: dict[str, Any] = {

            "origen": f"stm1/{nombre}.py",

            "modulo": nombre,

            "descripcion": "",

            "uso": "",

            "hash_modulo": "",

            "cadena_modulo_valida": False,

            "texto_info": [],

        }

        modulo = self.cargar_modulo(nombre)

        if modulo is None:

            base["error"] = self.errores.get(nombre, "modulo no disponible")

            return base

        try:

            cadena_modulo = modulo.cadena_de_informacion()

            bloque_modulo = cadena_modulo.ultimo()

            datos_b = bloque_modulo.datos if isinstance(bloque_modulo.datos, dict) else {}

            base.update({

                "descripcion": datos_b.get("descripcion", ""),

                "uso": datos_b.get("uso", ""),

                "hash_modulo": bloque_modulo.hash,

                "cadena_modulo_valida": cadena_modulo.es_valida(),

                "texto_info": list(getattr(modulo, "TEXTO_INFO", [])),

            })

        except Exception as err:

            base["error"] = f"{type(err).__name__}: {err}"

        return base



    # ---------------------------------------------------------- cadena

    def construir_inicial(self) -> dict[str, Any]:

        """Añade a la cadena un bloque por cada modulo de `stm1`.



        Los bloques se añaden en el orden de `MODULOS_INICIALES`. Si se

        llama dos veces, no duplica los modulos que ya estan en la cadena.

        Devuelve el resumen de la cadena.

        """

        ya_incluidos = {

            bloque.datos.get("modulo")

            for bloque in self.cadena.bloques

            if isinstance(bloque.datos, dict)

        }

        for nombre in MODULOS_INICIALES:

            if nombre in ya_incluidos:

                continue

            self.cadena.agregar_bloque(self.datos_de_modulo(nombre))

        return self.cadena.resumen()



    def bloque_de_modulo(self, nombre: str) -> Bloque | None:

        """Devuelve el bloque de la cadena que corresponde al modulo `nombre`."""

        for bloque in self.cadena.bloques:

            if isinstance(bloque.datos, dict) and bloque.datos.get("modulo") == nombre:

                return bloque

        return None



    def validar(self) -> bool:

        """Devuelve True si la cadena principal no fue alterada."""

        return self.cadena.es_valida()



    # ---------------------------------------------------------- ficheros

    def guardar(self, ruta: str | Path) -> Path:

        """Guarda la cadena en un fichero JSON y devuelve su ruta."""

        destino = Path(ruta)

        if destino.parent and not destino.parent.exists():

            destino.parent.mkdir(parents=True, exist_ok=True)

        destino.write_text(

            json.dumps(self.cadena.como_diccionario(), indent=2, ensure_ascii=False, default=str),

            encoding="utf-8",

        )

        return destino



    def cargar(self, ruta: str | Path) -> bool:

        """Carga la cadena desde un fichero JSON (sustituye la actual).



        Devuelve True si el fichero se leyo y la cadena cargada es valida.

        """

        try:

            datos = json.loads(Path(ruta).read_text(encoding="utf-8"))

        except (OSError, ValueError) as err:

            self.errores["fichero"] = f"{type(err).__name__}: {err}"

            return False

        self.cadena = CadenaBlockchain.desde_diccionario(datos)

        return self.validar()



    # ---------------------------------------------------------- resumen e info

    def resumen(self) -> dict[str, Any]:

        """Devuelve un resumen de la cadena y de los modulos cargados."""

        resumen = self.cadena.resumen()

        resumen["errores"] = dict(self.errores)

        return resumen



    def info(self) -> dict[str, Any]:

        """Devuelve el panel de informacion de BKLC con su hash SHA-256."""

        cadena_info = CadenaBlockchain()

        bloque = cadena_info.bloques[0]

        lineas = TEXTO_INFO + [""] + _lineas_aceptados() + _lineas_red_neuronal() + [

            "",

            f"Bloque #{bloque.indice}  hash SHA-256:",

            bloque.hash,

            f"Cadena valida: {cadena_info.es_valida()}",

        ]

        return {

            "panel": crear_panel(lineas),

            "bloque": bloque.como_diccionario(),

            "valida": cadena_info.es_valida(),

        }





# ------------------------------------------------------------------ extensiones

# [NUEVO - COMENTADO POR EL MOMENTO]

# Subrutina sugerida para añadir a la cadena un bloque suelto con datos

# propios (por ejemplo un evento del sistema), enlazado al ultimo bloque.

#

# def anadir_evento(self, evento: str, datos: dict) -> Bloque:

#     """Añade un bloque de tipo evento a la cadena principal."""

#     return self.cadena.agregar_bloque(

#         {"origen": "BKLC", "modulo": "EVENTO", "evento": evento, "datos": datos}

#     )





# ================================================================== bloque de BKLC

TEXTO_INFO = [

    "BKLC - BLOCKCHAIN LOCAL",

    "",

    "QUE HACE:",

    "  Cadena de bloques SHA-256 llamada Blockchain Local. Su cadena inicial",

    "  lleva un bloque por cada modulo de stm1 (BLK1STM1..BLK10STM1), con la",

    "  descripcion, el uso y el hash propio de cada modulo. Permite validar,",

    "  guardar y cargar la cadena en JSON.",

    "",

    "COMO SE USA:",

    "  terminal:   python BKLC.py cadena [--json] [--guardar cadena.json]",

    "              python BKLC.py validar [--fichero cadena.json]",

    "              python BKLC.py info",

    "  en codigo:  from BKLC import BlockchainSTM",

    "              bc = BlockchainSTM()            # cadena inicial de stm1",

    "              bc.validar()                   -> True/False",

    "              bc.guardar('cadena.json')",

    "              bc.bloque_de_modulo('BLK1STM1')",

    "",

    "MODULOS ACEPTADOS:",

    "  El comando `aceptado` de CICLO_<uuid>.py guarda el archivo en",

    "  STMGNLC_<uuid>/stmMDLC_<uuid>.py y lo importa como clase dentro de",

    "  NeuronaPrincipal. La carpeta es la misma hasta llegar a 10 modulos;",

    "  despues se abre otra carpeta. El comando `reinicio` pone el contador",

    "  a cero y borra esas carpetas.",

    "",

    "BLOCKCHAIN:",

    "  El bloque de informacion de BKLC es el genesis de la cadena.",

    "  Su identidad es el hash SHA-256 que se muestra abajo.",

    "  Los 10 bloques iniciales (BLK1STM1..BLK10STM1) se enlazan despues",

    "  del genesis con su propio hash SHA-256.",

]





def crear_panel(lineas: list[str], ancho: int = 78) -> str:

    """Dibuja un panel de texto con bordes ASCII para la terminal."""

    interior = ancho - 4

    envueltas: list[str] = []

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





# ------------------------------------------------------------------ linea de ordenes

def configurar_salida() -> None:

    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""

    for flujo in (sys.stdout, sys.stderr):

        try:

            if flujo.isatty():

                continue

            codificacion = (flujo.encoding or "").lower().replace("-", "")

            if codificacion != "utf8":

                reconfigurar = getattr(flujo, "reconfigure", None)

                if callable(reconfigurar):

                    reconfigurar(encoding="utf-8", errors="replace")

        except Exception:

            pass





def construir_parser() -> argparse.ArgumentParser:

    """Crea el parser con las ordenes: cadena, validar e info."""

    parser = argparse.ArgumentParser(

        prog="BKLC",

        description="Blockchain principal del sistema (bloques de stm1).",

    )

    sub = parser.add_subparsers(dest="orden", required=True)



    p = sub.add_parser("cadena", help="construye y muestra la cadena inicial de stm1")

    p.add_argument("--json", action="store_true")

    p.add_argument("--guardar", default="", help="ruta del fichero JSON donde guardarla")

    p.set_defaults(orden="cadena")



    p = sub.add_parser("validar", help="valida la cadena inicial o un fichero guardado")

    p.add_argument("--fichero", default="", help="fichero JSON de la cadena")

    p.add_argument("--json", action="store_true")

    p.set_defaults(orden="validar")



    p = sub.add_parser("info", help="muestra el panel de informacion y el hash SHA-256")

    p.add_argument("--json", action="store_true")

    p.set_defaults(orden="info")



    p = sub.add_parser(

        "ciclo2",

        help="convierte INFO_<uuid>.md en pesos neuronales y genera CICLO_<uuid>.py",

    )

    p.add_argument("--json", action="store_true")

    p.set_defaults(orden="ciclo2")

    return parser





def _mostrar_cadena(bc: BlockchainSTM) -> None:

    """Imprime un resumen legible de los bloques de la cadena."""

    for bloque in bc.cadena.bloques:

        datos = bloque.datos if isinstance(bloque.datos, dict) else {}

        origen = datos.get("origen") or datos.get("modulo", "desconocido")

        print(f"#{bloque.indice:<2} {origen:<22} {bloque.hash[:16]}...  {bloque.hash}")

        if datos.get("error"):

            print(f"      aviso: {datos['error']}")

    resumen = bc.resumen()

    print(f"\n{resumen['bloques']} bloques | valida: {resumen['valida']} | "

          f"modulos: {', '.join(m for m in resumen['modulos'] if m != 'BKLC')}")

    if resumen["errores"]:

        print(f"errores: {resumen['errores']}")





def _ciclo_neuronal() -> str:

    """Ciclo completo de la neurona principal al ejecutar el sistema.



    Crea `NeuronaPrincipal` (genera un uuid nuevo: escribe INFO_<uuid>.md y

    borra el INFO_*.md anterior), entrena con los datos del propio codigo,

    guarda los pesos y las neuronas en PSNRLS, y calcula la salida

    (GPU si hay, si no CPU). Al terminar la sesion, PSNRLS queda vacia y

    CHPY queda solo con la cache de Python (atexit). Devuelve el nombre del INFO_<uuid>.md de esta ejecucion.

    """

    anterior = NeuronaPrincipal.CicloInforme.ultimo_informe()

    memoria = NeuronaPrincipal.CicloInforme.leer_memoria(anterior)

    neurona = NeuronaPrincipal()  # nuevo uuid -> nuevo INFO_<uuid>.md

    neurona.entrenar()            # entrena, guarda y calcula el resultado

    # Reune en PSNRLS todos los pesos neuronales del sistema.

    try:

        NeuronaPrincipal.PesosNeuronalesSTMLC.enviar_todo(neurona=neurona)

    except Exception:

        pass

    # Procesa los pesos de PSNRLS en VRAM y RAM, lo describe en el .md y vacia la carpeta.

    try:

        NeuronaPrincipal.procesar_y_limpiar_psnrls(neurona.informe.ruta)

    except Exception:

        pass

    if memoria.get("variante"):

        # El .md nuevo conserva la variante y la huella del codigo descartado

        # para que la siguiente generacion no repita ese codigo.

        try:

            NeuronaPrincipal.CicloInforme.escribir_memoria(neurona.informe.ruta, memoria)

        except OSError:

            pass

    return neurona.informe.ruta.name





def _ciclo2(ruta_md: str | Path | None = None) -> dict[str, Any]:

    """Ciclo 2: convierte el INFO_<uuid>.md en pesos y genera CICLO_<uuid>.py.



    Usa `NeuronaPrincipal.CicloInforme.generar()`: lee el ultimo

    INFO_*.md, lo convierte en vector/ejemplos y pesos neuronales

    (entrenamiento 50/50 CPU/GPU), calcula la salida y escribe en la raiz

    CICLO_<uuid>.py (un solo archivo: borra los anteriores). Al ejecutar

    ese archivo se construye ctrmd y, con el comando `borrar`, se vacia,

    se actualiza el .md y se cierra la sesion.

    """

    return NeuronaPrincipal.CicloInforme.generar(ruta_md)





def main(argv: list[str] | None = None) -> int:

    """Punto de entrada: sin orden muestra la ayuda y el panel y devuelve 0."""

    configurar_salida()

    # Cada ejecucion del sistema principal recorre el ciclo de la neurona:

    # uuid nuevo del INFO_<uuid>.md, entrenamiento, PSNRLS y calculo.

    _ciclo_neuronal()

    argumentos = sys.argv[1:] if argv is None else argv

    parser = construir_parser()

    if not argumentos:

        # Sin orden: panel de Blockchain Local y los 10 bloques iniciales

        # (los bloques de BLK1STM1..BLK10STM1) en la terminal.

        print(_panel_info())

        print()

        bc = BlockchainSTM()

        _mostrar_cadena(bc)

        # Bloques de stm2 (BLK1STM2, BLK2STM2 y BLK3STM2) en la terminal.

        print()

        print("Bloques de stm2:")

        for nombre_stm2 in ("BLK1STM2", "BLK2STM2", "BLK3STM2"):

            try:

                import importlib as _importlib

                modulo_stm2 = _importlib.import_module("stm2." + nombre_stm2)

                bloque_stm2 = modulo_stm2.cadena_de_informacion().ultimo()

                print(f"#0  stm2/{nombre_stm2}.py  {bloque_stm2.hash}")

            except Exception as error_stm2:

                print(f"#0  stm2/{nombre_stm2}.py  error: {error_stm2}")

        # Ciclo 2 automatico: el INFO_<uuid>.md recien escrito se convierte

        # en pesos neuronales y se genera CICLO_<uuid>.py para ejecutarlo.

        try:

            ciclo2 = _ciclo2()

            print(f"\nCiclo 2: {Path(ciclo2['informe']).name} -> pesos neuronales -> "

                  f"{Path(ciclo2['archivo_python']).name} "

                  f"(ejecutalo y escribe: borrar o aceptado)")

            print(f"Modulos aceptados en BKLC.py: {len(NeuronaPrincipal.MODULOS_ACEPTADOS)}")

        except Exception as error:

            print(f"\nCiclo 2 no disponible: {error}")

        return 0 if bc.validar() else 1

    args = parser.parse_args(argumentos)

    if args.orden == "info":

        datos_info = _info_bklc()

        print(json.dumps(datos_info, indent=2, ensure_ascii=False)

              if args.json else datos_info["panel"])

        return 0

    if args.orden == "ciclo2":

        # Orden `ciclo2`: convierte el ultimo INFO_*.md en pesos neuronales

        # y genera CICLO_<uuid>.py.

        try:

            resultado_ciclo2 = _ciclo2()

            codigo = 0

        except Exception as error:

            resultado_ciclo2 = {"error": str(error)}

            codigo = 1

        if args.json:

            print(json.dumps(resultado_ciclo2, indent=2, ensure_ascii=False))

        else:

            lineas_ciclo2 = ["CICLO 2 - INFORME CONVERTIDO EN PESOS NEURONALES"]

            for clave, valor in resultado_ciclo2.items():

                lineas_ciclo2.append(f"{clave}: {valor}")

            print(crear_panel(lineas_ciclo2))

        return codigo

    if args.orden == "validar":

        bc = BlockchainSTM()

        if args.fichero:

            valida = bc.cargar(args.fichero)

        else:

            valida = bc.validar()

        resultado = {"valida": valida, "bloques": len(bc.cadena.bloques),

                     "errores": dict(bc.errores)}

        if args.json:

            print(json.dumps(resultado, indent=2, ensure_ascii=False))

        else:

            print(f"Cadena valida: {'si' if valida else 'NO'} ({resultado['bloques']} bloques)")

        return 0 if valida else 1

    # Orden `cadena`: construir inicial, mostrar y opcionalmente guardar.

    bc = BlockchainSTM()

    if args.guardar:

        ruta = bc.guardar(args.guardar)

        if not args.json:

            print(f"Guardada en {ruta}")

    if args.json:

        print(json.dumps(bc.cadena.como_diccionario(), indent=2, ensure_ascii=False, default=str))

    else:

        _mostrar_cadena(bc)

    return 0 if bc.validar() else 1





def _lineas_red_neuronal() -> list[str]:

    """Devuelve las lineas del panel con la red neuronal externa.



    Lee `NeuronaPrincipal.RedNeuronal` (sus capas y paquetes) sin cargar

    numpy ni los paquetes: el panel se dibuja rapido.

    """

    red = NeuronaPrincipal.RedNeuronal

    return [

        f"RED NEURONAL EXTERNA ({len(red.CAPAS)} capas):",

        "  Paquetes: " + ", ".join(capa[0] for capa in red.CAPAS),

        "  Capas: " + ", ".join(capa[1] for capa in red.CAPAS),

        f"  Ruta: {red.RUTA}",

        "  Pesos en PSNRLS: red_neuronal_<capa>.json",

        f"  Peso en la salida (mezcla): {red.MEZCLA}",

    ]





def _lineas_aceptados() -> list[str]:

    """Devuelve las lineas del panel con los modulos aceptados.



    Lee `NeuronaPrincipal.MODULOS_ACEPTADOS` y la clase de cada modulo

    (`NeuronaPrincipal.STMGNLC_<uuid>`) que escribio el comando `aceptado`.

    Muestra el nombre de la clase, su variante, su archivo y si existe.

    """

    uuid_lista = tuple(NeuronaPrincipal.MODULOS_ACEPTADOS)

    carpeta = NeuronaPrincipal.CARPETA_ACEPTADOS

    cuenta = NeuronaPrincipal.MODULOS_EN_CARPETA

    lineas = [f"MODULOS ACEPTADOS ({len(uuid_lista)}):"]

    if not uuid_lista:

        lineas.append("  ninguno: usa el comando aceptado en CICLO_<uuid>.py")

        return lineas

    if carpeta:

        lineas.append(f"  carpeta en uso: STMGNLC_{carpeta} | modulos dentro: {cuenta}/10")

        lineas.append("  al llegar a 10 el siguiente aceptado abre otra carpeta")

    for uuid in uuid_lista:

        clase = getattr(NeuronaPrincipal, "STMGNLC_" + uuid.replace("-", "_"), None)

        if clase is None:

            lineas.append(f"  - {uuid}: clase no encontrada en BKLC.py")

            continue

        try:

            resumen = clase.resumen()

        except Exception as error:

            lineas.append(f"  - {uuid}: no se puede cargar ({type(error).__name__})")

            continue

        try:

            ruta = clase.ruta()

            existe = ruta.is_file()

            tamano = ruta.stat().st_size if existe else 0

        except Exception:

            existe, tamano = False, 0

        lineas.append(f"  - {resumen['clase']}")

        lineas.append(f"    variante {resumen['variante']} | {tamano} bytes | "

                      f"existe: {'si' if existe else 'NO'}")

        lineas.append(f"    archivo: {resumen['ruta']}")

        lineas.append(f"    huella SHA-256: {resumen['huella'][:32]}...")

    return lineas





def _info_bklc() -> dict[str, Any]:

    """Devuelve el panel de BKLC sin instanciar `BlockchainSTM`.



    Evita cargar los 10 modulos solo para mostrar el panel de informacion.

    """

    cadena_info = CadenaBlockchain()

    bloque = cadena_info.bloques[0]

    lineas = TEXTO_INFO + [""] + _lineas_aceptados() + _lineas_red_neuronal() + [

        "",

        f"Bloque #{bloque.indice}  hash SHA-256:",

        bloque.hash,

        f"Cadena valida: {cadena_info.es_valida()}",

    ]

    aceptados = []

    for uuid in NeuronaPrincipal.MODULOS_ACEPTADOS:

        clase = getattr(NeuronaPrincipal, "STMGNLC_" + uuid.replace("-", "_"), None)

        if clase is None:

            aceptados.append({"uuid": uuid, "error": "clase no encontrada"})

            continue

        try:

            aceptados.append(clase.resumen())

        except Exception as error:

            aceptados.append({"uuid": uuid, "error": f"{type(error).__name__}: {error}"})

    return {

        "panel": crear_panel(lineas),

        "bloque": bloque.como_diccionario(),

        "valida": cadena_info.es_valida(),

        "aceptados": aceptados,

    }





def _panel_info() -> str:

    """Devuelve solo el texto del panel de BKLC."""

    return _info_bklc()["panel"]





# Inventario real de ArChivosLC + bloque en blockchain + articulo .md.

if __name__ == "__main__":

    try:

        _res = NeuronaPrincipal.ArChivosLC.registrar_bloque("bklc-inventario")

        print("ArChivosLC: bloque", _res["bloque"], "creado |",

              _res["total_archivos"], "archivos | hash", _res["hash"][:16])

        print("  descripcion: Inventario de", _res["total_archivos"],

              "archivos de codigo del proyecto")

        print("  cadena:", _res["cadena"])

        print("  articulo:", _res["articulo"])

    except Exception as error:

        print("ArChivosLC fallo:", type(error).__name__, error)



# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.

if __name__ == "__main__":

    raise SystemExit(main())