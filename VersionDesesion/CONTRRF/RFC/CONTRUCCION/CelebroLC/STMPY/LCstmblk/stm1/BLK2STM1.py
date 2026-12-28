"""
BLK2STM1 - Modulo de linea de ordenes de integridad, cuarentena y control.

Este modulo recibe las ordenes del usuario (sellar, integridad, cuarentena,
puerta, arranque, servicio, firma, estado, informe, info), llama al motor
de defensa y presenta el resultado por pantalla. Cada orden se implementa
como un metodo de la clase CLI y todas comparten la misma logica de salida
(texto o JSON) y el mismo codigo de retorno.

Codigo de retorno comun:
    0 -> la orden termino bien (o todo esta correcto).
    1 -> la orden encontro hallazgos, alertas o un bloqueo.
    2 -> faltan datos obligatorios en la orden (solo en `firma`).

Se puede importar sin ejecutar nada: solo define la clase `CLI`.
"""

# ------------------------------------------------------------------ imports
import argparse  # lee las opciones de la linea de ordenes
import hashlib  # calcula el SHA-256 de cada bloque de informacion
import json  # imprime los datos en formato JSON
import sys  # escribe mensajes de error en la salida de errores
import textwrap  # parte las lineas largas en el recuadro de informacion
from datetime import datetime, timezone  # marca de tiempo de cada bloque
from pathlib import Path  # convierte textos en rutas de archivo
from typing import Any  # tipo generico para los marcadores temporales

# ------------------------------------------------------------------ cache pyc
# Los .pyc del proyecto no se guardan en __pycache__ junto al codigo: se
# guardan en ConsTructorBKPRCN/CHPY mientras el programa se ejecuta y se
# borran al terminar (la carpeta queda vacia). Se consigue con
# sys.pycache_prefix, que le dice a Python donde escribir los .pyc.
import atexit as _atexit, shutil as _shutil, sys as _sys
from pathlib import Path as _Path

_BASE = _Path(__file__).resolve().parent
_RAIZ = _BASE.parent if _BASE.name == "stm1" else _BASE
_CHPY = _RAIZ / "ConsTructorBKPRCN" / "CHPY"
if not getattr(_sys, "_chpy_registrado", False):
    _sys.pycache_prefix = str(_CHPY)
    _CHPY.mkdir(parents=True, exist_ok=True)

    def _limpiar_chpy() -> None:
        """Borra el contenido de CHPY y los __pycache__ del proyecto."""
        for _hijo in list(_CHPY.iterdir()):
            if _hijo.is_dir():
                _shutil.rmtree(_hijo, ignore_errors=True)
            else:
                _hijo.unlink(missing_ok=True)
        for _sobrante in (_RAIZ / "__pycache__", _RAIZ / "stm1" / "__pycache__"):
            _shutil.rmtree(_sobrante, ignore_errors=True)

    _atexit.register(_limpiar_chpy)
    _sys._chpy_registrado = True

# ------------------------------------------------------------------ modulos del proyecto
# [TEMPORAL] Los modulos siguientes todavia no existen en este arbol de
# archivos. Cuando existan, descomenta cada linea y borra su marcador
# temporal de abajo:
#
# from . import arranque        # arranque seguro del equipo (fail-closed)
# from . import firma_release   # claves y verificacion de firma de un binario
# from . import servicio        # servicio de vigilancia en segundo plano
# from .motor import MotorDefensa, informe_a_diccionario, alerta_a_diccionario
#
# Mientras tanto se usan marcadores vacios tipados como `Any` para que el
# archivo se pueda importar y el editor no marque variables sin definir.
arranque: Any = None
firma_release: Any = None
servicio: Any = None
informe_a_diccionario: Any = None
alerta_a_diccionario: Any = None


class MotorDefensa:  # [TEMPORAL] marcador hasta que exista el motor real
    """Sustituto temporal de la clase `MotorDefensa` del modulo `.motor`.

    No hace nada: avisa con un error claro si alguien intenta usarla antes
    de que el motor real exista.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise ImportError(
            "MotorDefensa no existe todavia. "
            "Descomenta el import de `.motor` cuando el modulo este listo."
        )


def _exigir(nombre: str, valor: Any) -> Any:
    """Devuelve `valor` o lanza un error claro si el modulo falta.

    Sirve para que las ordenes avisen que falta un modulo del proyecto en
    lugar de fallar con un error poco claro por usar un marcador vacio.
    """
    if valor is None:
        raise ImportError(
            f"Falta el modulo `{nombre}`. "
            "Descomenta su import cuando exista en el proyecto."
        )
    return valor


# ================================================================== blockchain
# Minima arquitectura tipo blockchain para este modulo.
#
# Que construye:
#   - `Bloque`: un bloque con indice, marca de tiempo, datos, hash del bloque
#     anterior y su propio hash SHA-256. Si cambia un dato, cambia el hash.
#   - `CadenaBloques`: una cadena de bloques. Empieza con un bloque genesis y
#     cada bloque nuevo se enlaza al anterior con `hash_previo`. `es_valida()`
#     recorre la cadena y comprueba que ningun bloque fue alterado.
#   - `cadena_de_informacion()`: crea una cadena con un bloque que describe
#     que hace este modulo y como se usa.
#   - `crear_recuadro()`: dibuja un recuadro de texto en consola con esa
#     informacion y con el hash del bloque.

HASH_GENESIS = "0" * 64  # hash previo ficticio del primer bloque


class Bloque:
    """Un bloque de la cadena con su huella SHA-256.

    `calcular_hash()` junta indice, marca de tiempo, datos y hash previo en
    un texto JSON ordenado, lo codifica en UTF-8 y saca su SHA-256 en
    hexadecimal. Cualquier cambio en esos campos produce otro hash.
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
        )
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def como_diccionario(self) -> dict[str, Any]:
        """Devuelve el bloque como diccionario para poder imprimirlo en JSON."""
        return {
            "indice": self.indice,
            "marca_tiempo": self.marca_tiempo,
            "datos": self.datos,
            "hash_previo": self.hash_previo,
            "hash": self.hash,
        }


class CadenaBloques:
    """Cadena de bloques enlazados por hash.

    Crea un bloque genesis al construirse. `agregar_bloque()` añade un bloque
    nuevo enlazado al ultimo. `es_valida()` comprueba que cada bloque
    conserve su hash y apunte al hash del bloque anterior.
    """

    def __init__(self) -> None:
        self.bloques: list[Bloque] = [
            Bloque(0, {"tipo": "genesis", "modulo": "BLK2STM1"}, HASH_GENESIS)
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
            # El hash guardado debe coincidir con el recalculado.
            if bloque.calcular_hash() != bloque.hash:
                return False
            # Cada bloque debe apuntar al hash del anterior.
            if posicion > 0 and bloque.hash_previo != self.bloques[posicion - 1].hash:
                return False
        return True


# Texto que informa que hace el modulo y como se utiliza.
TEXTO_INFO = [
    "BLK2STM1 - MODULO DE LINEA DE ORDENES DE INTEGRIDAD Y CONTROL",
    "",
    "QUE HACE:",
    "  Recibe ordenes (sellar, integridad, cuarentena, puerta, arranque,",
    "  servicio, firma, estado, informe) y muestra el resultado en texto o",
    "  JSON. Cada orden es un metodo de la clase CLI.",
    "",
    "COMO SE USA:",
    "  importar:   from stm1.BLK2STM1 import CLI",
    "  ordenes:    CLI().cmd_sellar(args)",
    "              CLI().cmd_integridad(args)",
    "              CLI().cmd_cuarentena(args)",
    "              CLI().cmd_puerta(args)",
    "              CLI().cmd_arranque(args)",
    "              CLI().cmd_servicio(args)",
    "              CLI().cmd_firma(args)",
    "              CLI().cmd_estado(args)",
    "              CLI().cmd_informe(args)",
    "  info:       CLI().cmd_info(args)  (muestra este recuadro)",
    "  codigo de retorno: 0 si todo va bien, 1 si hay hallazgos, alertas o",
    "  bloqueo, 2 si faltan datos obligatorios.",
    "",
    "BLOCKCHAIN:",
    "  El bloque de informacion se guarda en una CadenaBloques tipo",
    "  blockchain. Su identidad es el hash SHA-256 que se muestra abajo.",
]


def crear_recuadro(lineas: list[str], ancho: int = 78) -> str:
    """Dibuja un recuadro de texto con bordes ASCII.

    Parte las lineas largas para que quepan dentro del ancho indicado y
    devuelve el recuadro completo como un solo texto con saltos de linea.
    """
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


# Nombre unificado con los bloques nuevos (BLK3..BLK10): `crear_panel` hace
# lo mismo que `crear_recuadro`. Se dejan los dos nombres por compatibilidad.
crear_panel = crear_recuadro


def cadena_de_informacion() -> CadenaBloques:
    """Crea una cadena con un bloque que describe este modulo.

    El bloque guarda en `datos` la descripcion y el uso del modulo. Su hash
    SHA-256 sirve como huella de esa informacion.
    """
    cadena = CadenaBloques()
    cadena.agregar_bloque(
        {
            "modulo": "BLK2STM1",
            "descripcion": "Linea de ordenes de integridad, cuarentena y control basada en la clase CLI.",
            "uso": "CLI().cmd_sellar / cmd_integridad / cmd_cuarentena / cmd_puerta / cmd_arranque / cmd_servicio / cmd_firma / cmd_estado / cmd_informe",
        }
    )
    return cadena


# ------------------------------------------------------------------ clase
class CLI:
    """Agrupa todas las ordenes de la CLI y su salida en un solo objeto.

    Antes cada orden era una funcion suelta (`_cmd_sellar`, `_cmd_integridad`,
    etc.) y cada una repetia el codigo de imprimir en JSON o texto y de
    decidir el codigo de retorno. Aqui ese codigo repetido vive en un solo
    lugar (`imprimir`) para que todas las ordenes se comporten igual.
    """

    # -------------------------------------------------------------- salida
    def imprimir(self, datos: object, como_json: bool) -> None:
        """Muestra `datos` en pantalla.

        Si `como_json` es True los imprime como JSON con sangria para que
        se puedan leer o procesar por otra herramienta. Si es False los
        imprime como texto normal (cadena o diccionario).
        """
        if como_json:
            print(json.dumps(datos, indent=2, ensure_ascii=False))
        else:
            print(datos)

    # -------------------------------------------------------------- ordenes
    def cmd_sellar(self, args: argparse.Namespace) -> int:
        """Orden `sellar`: guarda un sello con el estado de los ficheros.

        Pide al motor que selle el arbol actual. Con `--json` imprime el
        resultado completo. Sin `--json` muestra la ruta del sello y cuantos
        ficheros incluye. Devuelve siempre 0.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        resultado = motor().sellar()
        if args.json:
            self.imprimir(resultado, True)
        else:
            print(f"Sello guardado en {resultado['ruta']} ({resultado['ficheros']} ficheros)")
        return 0

    def cmd_integridad(self, args: argparse.Namespace) -> int:
        """Orden `integridad`: verifica que los ficheros no cambiaron.

        Pide al motor la verificacion de integridad. Con `--json` imprime el
        resultado completo. Sin `--json` muestra si la firma del sello es
        valida, el mensaje del arbol y cada ruta añadida, modificada o
        borrada. Devuelve 0 si todo esta intacto, 1 si no.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        resultado = motor().verificar_integridad()
        if args.json:
            self.imprimir(resultado, True)
        else:
            print(f"Firma del sello: {'valida' if resultado['firma_ok'] else 'INVALIDA'}")
            print(f"Arbol: {resultado['mensaje']}")
            for etiqueta in ("añadidos", "modificados", "borrados"):
                for ruta in resultado.get(etiqueta, []):
                    print(f"  {etiqueta[:-1]}: {ruta}")
        return 0 if resultado.get("intacto") else 1

    def cmd_cuarentena(self, args: argparse.Namespace) -> int:
        """Orden `cuarentena`: verifica, lista o mueve muestras a cuarentena.

        Tiene tres modos segun las opciones:
          - Con `--verificar`: comprueba que las copias en cuarentena sigan
            intactas. Devuelve 0 si estan intactas, 1 si no.
          - Con `--listar` o sin ruta: lista las muestras en cuarentena y
            muestra su SHA-256, origen y motivo. Devuelve 0.
          - Con rutas: pone cada fichero en cuarentena (copia y conserva el
            origen) y muestra el resultado de cada uno. Devuelve 0.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)()
        if args.verificar:
            resultado = motor.verificar_cuarentena()
            if args.json:
                self.imprimir(resultado, True)
            else:
                print(f"Cuarentena: {resultado['total']} muestras | "
                      f"{'INTACTA' if resultado['intacto'] else 'ALTERADA'}")
                for etiqueta in ("alteradas", "ausentes"):
                    for copia in resultado.get(etiqueta, []):
                        print(f"  {etiqueta[:-1]}: {copia}")
            return 0 if resultado.get("intacto") else 1
        if args.listar or not args.ruta:
            registros = motor.listar_cuarentena()
            if args.json:
                self.imprimir(registros, True)
            else:
                for registro in registros:
                    print(f"{registro['sha256'][:16]}  {registro['origen']}  "
                          f"({registro['motivo'] or 's/motivo'})")
                print(f"\n{len(registros)} muestras en cuarentena")
            return 0
        for ruta in args.ruta:
            registro = motor.poner_en_cuarentena(Path(ruta), motivo=args.motivo)
            if args.json:
                self.imprimir(registro, True)
            else:
                print(f"En cuarentena: {registro['copia']}  "
                      f"({registro['sha256'][:16]})  origen intacto")
        return 0

    def cmd_puerta(self, args: argparse.Namespace) -> int:
        """Orden `puerta`: ejecuta la puerta de seguridad.

        Escanea las rutas indicadas (o las de por defecto), verifica la
        integridad y el estado de la cuarentena. Con `--json` imprime el
        resultado completo. Sin `--json` muestra un resumen y si la puerta
        queda BLOQUEADA (con sus motivos) o ABIERTA. Devuelve 1 si bloquea.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        raices = [Path(r) for r in args.rutas] if args.rutas else None
        resultado = motor(raices).puerta_seguridad(raices)
        if args.json:
            self.imprimir(resultado, True)
        else:
            detalle = resultado["detalle"]
            escaneo = detalle["escanear"]
            integridad = detalle.get("integridad", {})
            cuarentena_estado = detalle.get("cuarentena", {})
            print(f"Escaneo    : {escaneo['hallazgos']} hallazgos | veredicto {escaneo['veredicto']}")
            print(f"Integridad : {integridad.get('mensaje', 'n/d')}")
            print(f"Cuarentena : {cuarentena_estado.get('total', 0)} muestras | "
                  f"{'INTACTA' if cuarentena_estado.get('intacto') else 'ALTERADA'}")
            if resultado["bloquea"]:
                print("\nPUERTA: BLOQUEADA")
                for motivo in resultado["bloqueos"]:
                    print(f"  - {motivo}")
            else:
                print("\nPUERTA: ABIERTA (sin bloqueos)")
        return 1 if resultado["bloquea"] else 0

    def cmd_arranque(self, args: argparse.Namespace) -> int:
        """Orden `arranque`: decide si el equipo puede arrancar.

        Llama al arranque seguro con las rutas indicadas (o las de por
        defecto). Con `--json` imprime el resultado completo. Sin `--json`
        muestra el escaneo y la integridad, y si el arranque queda PERMITIDO
        o DETENIDO (fail-closed, con sus motivos). Devuelve 0 si permite.
        """
        modulo_arranque = _exigir("arranque", arranque)
        raices = [Path(r) for r in args.rutas] if args.rutas else None
        resultado = modulo_arranque.arranque_seguro(raices)
        if args.json:
            self.imprimir(resultado, True)
        else:
            escaneo = resultado["detalle"]["escanear"]
            integridad_detalle = resultado["detalle"].get("integridad", {})
            print(f"Escaneo    : {escaneo['hallazgos']} hallazgos | veredicto {escaneo['veredicto']}")
            print(f"Integridad : {integridad_detalle.get('mensaje', 'n/d')}")
            if resultado["permite"]:
                print("\nARRANQUE: PERMITIDO")
            else:
                print("\nARRANQUE: DETENIDO (fail-closed)")
                for motivo in resultado["bloqueos"]:
                    print(f"  - {motivo}")
        return 0 if resultado["permite"] else 1

    def cmd_servicio(self, args: argparse.Namespace) -> int:
        """Orden `servicio`: ejecuta la vigilancia en modo servicio.

        Crea un `ServicioVigilancia` con el intervalo y el resolucion que
        dio el usuario. Si no se pide JSON, cada alerta se imprime en el
        momento como texto. Al terminar (o con Ctrl+C) muestra el resumen
        de ciclos y alertas, o el JSON con resumen y alertas. Devuelve 1 si
        hubo alertas.
        """
        modulo_servicio = _exigir("servicio", servicio)
        aviso = None if args.json else (lambda alerta: print(alerta.como_texto()))
        vigilante = modulo_servicio.ServicioVigilancia(
            intervalo=args.intervalo, resolver=args.resolver, callback=aviso,
        )
        try:
            vigilante.ejecutar(ciclos=args.ciclos)
        except KeyboardInterrupt:
            vigilante.detener()
            print()
        if args.json:
            convertir_alerta = _exigir("alerta_a_diccionario", alerta_a_diccionario)
            self.imprimir({"resumen": vigilante.resumen(),
                           "alertas": [convertir_alerta(a) for a in vigilante.alertas]}, True)
        else:
            print(f"\n{vigilante.ciclos} ciclo(s) | {len(vigilante.alertas)} alertas de red")
        return 0 if not vigilante.alertas else 1

    def cmd_firma(self, args: argparse.Namespace) -> int:
        """Orden `firma`: genera claves o verifica la firma de un binario.

        Con `--generar`: crea un par de claves y muestra la privada, la
        publica (en base64) y su huella SHA-256.
        Si no: exige `--binario`, `--firma` y `--clave`, verifica el fichero
        y muestra algoritmo, SHA-256 y resultado de la firma. Si faltan
        datos escribe un aviso de error y devuelve 2. Devuelve 1 si la firma
        no es valida.
        """
        modulo_firma = _exigir("firma_release", firma_release)
        if args.generar:
            claves = modulo_firma.generar_claves()
            if args.json:
                self.imprimir(claves, True)
            else:
                print(f"Clave privada (b64): {claves['privada']}")
                print(f"Clave publica (b64): {claves['publica']}")
                print(f"Huella (sha256)    : {modulo_firma.huella_clave(claves['publica'])}")
            return 0
        if not (args.binario and args.firma and args.clave):
            print("Indica --binario, --firma y --clave (o usa --generar).", file=sys.stderr)
            return 2
        resultado = modulo_firma.verificar_fichero(Path(args.binario), args.firma, args.clave)
        if args.json:
            self.imprimir(resultado, True)
        else:
            print(f"Algoritmo  : {resultado['algoritmo']} (disponible: {resultado['disponible']})")
            print(f"SHA-256    : {resultado['sha256']}")
            print(f"Firma      : {resultado['mensaje']}")
        return 0 if resultado.get("firma_ok") else 1

    def cmd_estado(self, args: argparse.Namespace) -> int:
        """Orden `estado`: muestra el estado general del blindaje.

        Pide al motor el estado (administrador, fichero hosts, sinkhole DNS,
        politica firmada, resolucion de dominios C2 y conteo de indicadores).
        Con `--json` lo imprime tal cual. Devuelve siempre 0.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        datos = motor().estado()
        if args.json:
            self.imprimir(datos, True)
            return 0
        blindaje_estado = datos["blindaje"]
        print(f"Administrador : {blindaje_estado['admin']}")
        print(f"hosts         : {blindaje_estado['hosts']}")
        print(f"Sinkhole DNS  : {'activo' if blindaje_estado['sinkhole_dns_activo'] else 'inactivo'}")
        print(f"Politica      : {'firmada' if blindaje_estado['politica'] else 'ausente o manipulada'}")
        for fila in blindaje_estado["resolucion_c2"]:
            print(f"  {fila['dominio']:<28} {fila['estado']:<12} {fila['ip']}")
        conteo = datos["iocs"]
        print(f"Indicadores   : {conteo['patrones']} patrones, {conteo['dominios_c2']} dominios C2")
        return 0

    def cmd_informe(self, args: argparse.Namespace) -> int:
        """Orden `informe`: escanea, vigila y resume los resultados.

        Pide al motor un informe completo (escaneo y vigilancia). Con `--json`
        imprime todo el informe como diccionario. Sin `--json` muestra cada
        hallazgo, cada alerta y el resumen en JSON. Devuelve 1 si hay algun
        punto (problema), 0 si no.
        """
        motor = _exigir("MotorDefensa", MotorDefensa)
        informe = motor().informe(escanear=True, vigilar=True, resolver=args.resolver)
        if args.json:
            convertir = _exigir("informe_a_diccionario", informe_a_diccionario)
            self.imprimir(convertir(informe), True)
        else:
            for hallazgo in informe.hallazgos:
                print(hallazgo.como_texto())
            for alerta in informe.alertas:
                print(alerta.como_texto())
            print("\n--- resumen ---")
            self.imprimir(informe.resumen, True)
        return 0 if informe.puntos() == 0 else 1

    def cmd_info(self, args: argparse.Namespace) -> int:
        """Orden `info`: muestra el recuadro de informacion del modulo.

        Crea la cadena de bloques con el bloque de informacion, toma su hash
        SHA-256 y dibuja el recuadro con la descripcion, el uso y el hash.
        Comprueba ademas que la cadena sea valida. Con `--json` devuelve el
        recuadro y la cadena completa como JSON. Devuelve siempre 0.
        """
        cadena = cadena_de_informacion()
        bloque = cadena.ultimo()
        lineas = TEXTO_INFO + [
            "",
            f"Bloque #{bloque.indice}  hash SHA-256:",
            bloque.hash,
            f"Cadena valida: {cadena.es_valida()}",
        ]
        recuadro = crear_recuadro(lineas)
        if args.json:
            self.imprimir(
                {
                    "recuadro": recuadro,
                    "cadena": [b.como_diccionario() for b in cadena.bloques],
                    "valida": cadena.es_valida(),
                },
                True,
            )
        else:
            print(recuadro)
        return 0

# ------------------------------------------------------------------ arranque
# Punto de entrada de la linea de ordenes. Cada orden queda conectada con
# su metodo `cmd_*` de la clase CLI mediante `set_defaults(func=...)`.

def configurar_salida() -> None:
    """Pone la salida en UTF-8 cuando no es consola (redirigida o tuberia)."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            if flujo.isatty():
                continue
            codificacion = (flujo.encoding or "").lower().replace("-", "")
            if codificacion != "utf8":
                flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def construir_parser() -> argparse.ArgumentParser:
    """Crea el parser con las ordenes de integridad, cuarentena y control,
    mas `info`. Devuelve el parser listo para `parse_args`."""
    cli = CLI()
    parser = argparse.ArgumentParser(
        prog="BLK2STM1",
        description="Linea de ordenes de integridad, cuarentena y control.",
    )
    sub = parser.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("sellar", help="calcula y guarda el sello de integridad")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_sellar)

    p = sub.add_parser("integridad", help="verifica el sello de integridad")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_integridad)

    p = sub.add_parser("cuarentena", help="gestiona la cuarentena de muestras")
    p.add_argument("--ruta", action="append", default=[])
    p.add_argument("--motivo", default="")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--verificar", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_cuarentena)

    p = sub.add_parser("puerta", help="puerta de seguridad: escaneo + integridad + cuarentena")
    p.add_argument("rutas", nargs="*")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_puerta)

    p = sub.add_parser("arranque", help="decide si el equipo puede arrancar")
    p.add_argument("rutas", nargs="*")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_arranque)

    p = sub.add_parser("servicio", help="vigilancia en modo servicio")
    p.add_argument("--intervalo", type=float, default=60.0)
    p.add_argument("--resolver", action="store_true")
    p.add_argument("--ciclos", type=int, default=1)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_servicio)

    p = sub.add_parser("firma", help="genera claves o verifica una firma")
    p.add_argument("--generar", action="store_true")
    p.add_argument("--binario", default="")
    p.add_argument("--firma", default="")
    p.add_argument("--clave", default="")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_firma)

    p = sub.add_parser("estado", help="muestra el estado general del blindaje")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_estado)

    p = sub.add_parser("informe", help="escanea, vigila y resume")
    p.add_argument("--resolver", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_informe)

    p = sub.add_parser("info", help="muestra el recuadro de informacion y el hash SHA-256")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cli.cmd_info)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: sin orden muestra la ayuda y el bloque de
    informacion (recuadro con el hash SHA-256) y devuelve 0."""
    configurar_salida()
    argumentos = sys.argv[1:] if argv is None else argv
    parser = construir_parser()
    if not argumentos:
        parser.print_help()
        print()
        CLI().cmd_info(argparse.Namespace(json=False))
        return 0
    args = parser.parse_args(argumentos)
    return int(args.func(args))


# Solo se ejecuta al lanzar el archivo directamente; al importarlo no corre.
if __name__ == "__main__":
    raise SystemExit(main())
