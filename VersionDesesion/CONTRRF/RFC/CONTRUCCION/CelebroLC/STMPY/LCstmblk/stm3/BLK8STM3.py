"""
BLK8STM3 - Comandos de refactorizacion y red neuronal para la consola de LucIA.

Que hace:
  - Refactoriza infraestructura Python/C# y scripts del metaverso Godot.
  - Parte archivos grandes en dos modulos dentro de LCtrabajando.
  - Entrena un vector en las 50 neuronas y muestra el estado neural.
  - Ejecuta el ciclo evolutivo, con o sin auto-reparacion.
  - Registra los comandos en el registro de consola cuando se le pide.

Estructura:
  - `ComandosRefactorSBSTM`: clase principal; guarda el subsistema y los
    modulos ya importados para no repetir la carga en cada comando.
  - Funciones `_cmd_*` y `registrar_comandos_subsistema_neural` con la API
    original.

No registra nada al importarse. Uso: llamar a
`registrar_comandos_subsistema_neural()` cuando se quieran cargar los comandos.
"""

# Los subsistemas SBSTM viven en TLLDCD/src y se resuelven en ejecucion.
# pyright: reportMissingImports=false

from __future__ import annotations

import importlib
from typing import Any, Final

_MOD_NEURAL: Final[str] = "SBSTM.SistemasLC.STM_SBTM_3.subsistema_neural"
_MOD_COMANDOS: Final[str] = "SBSTM.SistemasLC.STM_SBTM_1.comandos"
_MOD_EVOLUTIVO: Final[str] = "SBSTM.SistemasLC.STM_SBTM_3.subsistema_evolutivo"
_LIMITE_DEFECTO: Final[int] = 450

# nombre, metodo de la clase, ayuda y alias
_ESPECIFICACIONES: Final[tuple[tuple[str, str, str, tuple[str, ...]], ...]] = (
    (
        "/refactor_infra", "refactor_infra",
        "Refactoriza infraestructura (Python/C#) depositando el codigo en LCtrabajando",
        ("refactor_infra", "/refactor_codigo"),
    ),
    (
        "/refactor_metaverso", "refactor_metaverso",
        "Refactoriza scripts del metaverso 3D (GDScript/Godot) en LCtrabajando",
        ("refactor_metaverso", "/refactor_godot"),
    ),
    (
        "/partir", "partir",
        "Particiona archivos > 450 lineas en partes modulares dentro de LCtrabajando",
        ("partir", "/partir_archivo"),
    ),
    (
        "/entrenar_vector", "entrenar_vector",
        "Envia vector de entrenamiento a las 50 neuronas y genera nuevos pesos en runtime",
        ("entrenar_vector", "/entrenar"),
    ),
    (
        "/estado_neural", "estado_neural",
        "Muestra estado del canal socket, pesos y directorio LCtrabajando",
        ("estado_neural", "/neural_status"),
    ),
    (
        "/evolucion", "evolucion",
        "Ejecuta el ciclo de 4 fases de conciencia evolutiva y auto-diagnostico",
        ("evolucion", "/lucia_evolucion", "/fases_lucia"),
    ),
    (
        "/autoreparar", "autoreparar",
        "Ejecuta auto-diagnostico y auto-reparacion en LCtrabajando",
        ("autoreparar", "/autopoiesis", "/reparar_sistema"),
    ),
)

__all__: Final[list[str]] = [
    "ComandosRefactorSBSTM",
    "_cmd_refactor_infra",
    "_cmd_refactor_metaverso",
    "_cmd_partir",
    "_cmd_entrenar_vector",
    "_cmd_estado_neural",
    "_cmd_evolucion",
    "_cmd_autoreparar",
    "registrar_comandos_subsistema_neural",
]


class ComandosRefactorSBSTM:
    """Comandos de consola con cache de modulos y del subsistema neural."""

    def __init__(
        self,
        modulo_neural: Any = None,
        modulo_comandos: Any = None,
        modulo_evolutivo: Any = None,
    ) -> None:
        self._mod_neural = modulo_neural
        self._mod_comandos = modulo_comandos
        self._mod_evolutivo = modulo_evolutivo
        self._subsistema = None
        self._evolutivo = None

    # -------------------------------------------------------------- dependencias
    def _neural(self) -> Any:
        """Importa el modulo neural una sola vez."""
        if self._mod_neural is None:
            self._mod_neural = importlib.import_module(_MOD_NEURAL)
        return self._mod_neural

    def _sub(self) -> Any:
        """Devuelve el subsistema neural compartido, sin abrir socket."""
        if self._subsistema is None:
            self._subsistema = self._neural().get_subsistema_neural(arrancar_socket=False)
        return self._subsistema

    def _destino(self) -> Any:
        """Directorio LCtrabajando del modulo neural."""
        return self._neural().LCTRABAJANDO_DIR

    def _evo(self) -> Any:
        """Instancia del subsistema evolutivo, cargada bajo demanda."""
        if self._mod_evolutivo is None:
            self._mod_evolutivo = importlib.import_module(_MOD_EVOLUTIVO)
        if self._evolutivo is None:
            self._evolutivo = self._mod_evolutivo.get_subsistema_evolutivo()
        return self._evolutivo

    def _registrador(self) -> Any:
        """Funcion `registrar_comando` del registro de consola."""
        if self._mod_comandos is None:
            self._mod_comandos = importlib.import_module(_MOD_COMANDOS)
        return self._mod_comandos.registrar_comando

    # -------------------------------------------------------------- refactorizacion
    def _salida_refactor(self, etiqueta: str, res: dict[str, Any]) -> str:
        """Formatea el resultado comun de infraestructura y metaverso."""
        if not res.get("ok"):
            return f"[{etiqueta}] FALLO: {res.get('motivo', 'Error desconocido')}"
        return (
            f"[{etiqueta}] EXITO:\n"
            f"  - Original : {res.get('archivo_original')} ({res.get('lineas_original')} lineas)\n"
            f"  - Generado : {res.get('archivo_generado')} ({res.get('lineas_refactor')} lineas)\n"
            f"  - Informe  : {res.get('informe')}\n"
            f"  - Destino  : {self._destino()}"
        )

    def refactor_infra(self, args: str, contexto: Any = None) -> str:
        """Refactoriza un modulo de infraestructura en LCtrabajando."""
        archivo = (args or "").strip()
        if not archivo:
            return "[refactor_infra] Uso: /refactor_infra <nombre_o_ruta_de_archivo>"
        res = self._sub().refactorizar_infra(archivo)
        return self._salida_refactor("refactor_infra", res)

    def refactor_metaverso(self, args: str, contexto: Any = None) -> str:
        """Refactoriza un script o escena de Godot en LCtrabajando."""
        archivo = (args or "").strip()
        if not archivo:
            return "[refactor_metaverso] Uso: /refactor_metaverso <nombre_script_gd_o_escena>"
        res = self._sub().refactorizar_metaverso(archivo)
        return self._salida_refactor("refactor_metaverso", res)

    def partir(self, args: str, contexto: Any = None) -> str:
        """Parte un archivo grande en dos modulos dentro de LCtrabajando."""
        partes = (args or "").strip().split(None, 1)
        if not partes:
            return "[partir] Uso: /partir <archivo> [limite_lineas=450]"
        archivo = partes[0]
        limite = int(partes[1]) if len(partes) > 1 and partes[1].isdigit() else _LIMITE_DEFECTO
        res = self._sub().refactorizador.partir_modulo_grande(archivo, limite_lineas=limite)
        if not res.get("ok"):
            return f"[partir] FALLO: {res.get('motivo')}"
        if not res.get("particionado"):
            return f"[partir] {res.get('motivo')}"
        return (
            f"[partir] EXITO:\n"
            f"  - Parte 1: {res.get('p1')}\n"
            f"  - Parte 2: {res.get('p2')}\n"
            f"  - Plan   : {res.get('plan')}\n"
            f"  - Destino: {self._destino()}"
        )

    # -------------------------------------------------------------- red neuronal
    def entrenar_vector(self, args: str, contexto: Any = None) -> str:
        """Entrena un texto en las 50 neuronas y devuelve las metricas."""
        texto = (args or "").strip() or "estimulo_manual"
        res = self._sub().entrenar_con_vector(texto, recompensa=1.0, motivo="comando_consola")
        if not res.get("ok"):
            return f"[entrenar_vector] FALLO: {res.get('error', 'Error desconocido')}"
        archivos = res.get("archivos_pesos", {})
        return (
            f"[entrenar_vector] SINAPSIS ACTUALIZADAS EN RUNTIME:\n"
            f"  - Paso total : {res.get('pasos_totales')}\n"
            f"  - Deriva Muon: {res.get('deriva_acumulada')}\n"
            f"  - Norma      : {res.get('norma_tensor')}\n"
            f"  - GSNR       : {res.get('gsnr')}\n"
            f"  - Entropia   : {res.get('entropia_shannon')}\n"
            f"  - Snapshot   : {archivos.get('json_trabajando')}\n"
            f"  - NPZ        : {archivos.get('npz_trabajando')}"
        )

    def estado_neural(self, args: str, contexto: Any = None) -> str:
        """Muestra el estado del canal socket, los pesos y LCtrabajando."""
        estado = self._sub().despachar_peticion_socket({"accion": "estado"})
        lineas = [
            "════════════ ESTADO DEL SUBSISTEMA NEURAL SBSTM ════════════",
            f"  Canal Socket Activo   : {estado.get('socket_activo')} (Puerto: {estado.get('puerto')})",
            f"  Pasos de Entrenamiento: {estado.get('pasos_entrenamiento')}",
            f"  Deriva Muon Acumulada : {estado.get('deriva_acumulada')}",
            f"  Destino LCtrabajando  : {estado.get('directorio_trabajo')}",
            f"  Artefactos en Destino : {estado.get('archivos_en_trabajando')} archivos",
            "════════════════════════════════════════════════════════════",
        ]
        return "\n".join(lineas)

    # -------------------------------------------------------------- evolucion
    def _ciclo_evolutivo(self, auto_reparar: bool, etiqueta: str, error: str) -> str:
        """Ejecuta las cuatro fases y devuelve su informe."""
        try:
            sub_evo = self._evo()
            res = sub_evo.ejecutar_ciclo_completo(auto_reparar=auto_reparar)
            return sub_evo.generar_reporte_texto(res)
        except Exception as err:
            return f"[{etiqueta}] {error}: {err}"

    def evolucion(self, args: str, contexto: Any = None) -> str:
        """Ejecuta las cuatro fases sin auto-reparacion."""
        return self._ciclo_evolutivo(False, "evolucion", "Error al ejecutar ciclo")

    def autoreparar(self, args: str, contexto: Any = None) -> str:
        """Ejecuta las cuatro fases con auto-reparacion."""
        return self._ciclo_evolutivo(True, "autoreparar", "Error al auto-reparar")

    # -------------------------------------------------------------- registro
    def registrar(self) -> None:
        """Registra los siete comandos y sus alias en la consola."""
        registrar_comando = self._registrador()
        for nombre, metodo, ayuda, alias in _ESPECIFICACIONES:
            registrar_comando(
                nombre=nombre,
                funcion=getattr(self, metodo),
                ayuda=ayuda,
                alias=list(alias),
            )


# Instancia compartida: conserva el subsistema y los modulos entre comandos.
_COMANDOS = ComandosRefactorSBSTM()


def _cmd_refactor_infra(args: str, contexto: Any = None) -> str:
    """Refactoriza un modulo de la infraestructura guardando el resultado en LCtrabajando."""
    return _COMANDOS.refactor_infra(args, contexto)


def _cmd_refactor_metaverso(args: str, contexto: Any = None) -> str:
    """Refactoriza un script o escena del metaverso Godot hacia LCtrabajando."""
    return _COMANDOS.refactor_metaverso(args, contexto)


def _cmd_partir(args: str, contexto: Any = None) -> str:
    """Particiona un archivo grande (> 450 lineas) en subpartes en LCtrabajando."""
    return _COMANDOS.partir(args, contexto)


def _cmd_entrenar_vector(args: str, contexto: Any = None) -> str:
    """Envia un vector de entrenamiento y actualiza los pesos de las 50 neuronas."""
    return _COMANDOS.entrenar_vector(args, contexto)


def _cmd_estado_neural(args: str, contexto: Any = None) -> str:
    """Muestra el estado completo del subsistema neural y de LCtrabajando."""
    return _COMANDOS.estado_neural(args, contexto)


def _cmd_evolucion(args: str, contexto: Any = None) -> str:
    """Ejecuta el ciclo de 4 fases de conciencia evolutiva y muestra el informe."""
    return _COMANDOS.evolucion(args, contexto)


def _cmd_autoreparar(args: str, contexto: Any = None) -> str:
    """Ejecuta el ciclo completo de 4 fases con auto-reparacion y diario."""
    return _COMANDOS.autoreparar(args, contexto)


def registrar_comandos_subsistema_neural() -> None:
    """Registra todos los comandos de auto-refactorizacion y red neuronal."""
    _COMANDOS.registrar()
