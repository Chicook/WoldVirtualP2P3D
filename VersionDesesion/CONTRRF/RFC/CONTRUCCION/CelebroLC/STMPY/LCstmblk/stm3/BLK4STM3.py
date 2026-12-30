"""
BLK4STM3 - Informe general de rutas, servicios y visor del entorno WoldVirtualP2P3D.

Que hace:
  - Reune en un solo informe el estado de las rutas de .dev, la frontera del
    repositorio, el interprete Python, el servidor blockchain (8545), el
    cerebro LucIA 3D (8765 + Ollama), el visor .NET/Godot y la seguridad de
    sesion unica.
  - Escribe el informe en ctrmd durante la ejecucion y lo borra al cerrar.

Estructura:
  - `InformeGeneralEntorno`: clase principal con funciones concretas:
    frontera, venv_info, rutas_entorno, estado_blockchain, estado_lucia,
    estado_visor, recolectar, lineas_reporte, escribir_temporal, ejecutar,
    mostrar_informe, cerrar y bloque_terminal.
  - `InformeGeneralEntorno.CacheComprobaciones`: clase anidada con la
    subrutina `obtener()`, que evita repetir stat, sockets, HTTP y dotnet
    cuando varios apartados del informe necesitan el mismo dato.

Se puede importar sin ejecutar nada. Uso: python stm3/BLK4STM3.py
"""

from __future__ import annotations

import atexit  # borrado del informe temporal al cerrar
import json  # lectura del ledger y de la respuesta de Ollama
import shutil  # localizar dotnet
import socket  # comprobacion de puertos TCP
import subprocess  # version de dotnet
import sys  # interprete activo
import time  # fecha de modificacion de la DLL
import urllib.error  # errores HTTP de Ollama
import urllib.request  # consulta de modelos Ollama
from pathlib import Path  # rutas del entorno
from typing import Any, Callable

# ------------------------------------------------------------------ constantes
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent
_CONSTRUCCION = (_STMPY_DIR.parent
                 if ((_STMPY_DIR.parent / ".dev").is_dir()
                     or (_STMPY_DIR.parent / "python").is_dir())
                 else _STMPY_DIR.parent.parent)
CONSTRUCCION_DIR: Path = _CONSTRUCCION
CTRMD_DIR: Path = _STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"
SALIDA_DEFECTO: Path = CTRMD_DIR / "informe_general_entorno.txt"

PUERTO_BLOCKCHAIN = 8545
PUERTO_LUCIA = 8765
URL_OLLAMA = "http://127.0.0.1:11434/api/tags"

__all__ = [
    "CONSTRUCCION_DIR",
    "CTRMD_DIR",
    "SALIDA_DEFECTO",
    "InformeGeneralEntorno",
    "main",
]


# ================================================================== clase principal
class InformeGeneralEntorno:
    """Genera el informe unificado de rutas, servicios y visor."""

    class CacheComprobaciones:
        """Guarda resultados de funciones para no repetirlos."""

        def __init__(self) -> None:
            self._valores: dict[Any, Any] = {}
            self.aciertos: int = 0
            self.fallos: int = 0

        def obtener(self, clave: Any, funcion: Callable[[], Any]) -> Any:
            """Devuelve el valor guardado o ejecuta `funcion()` y lo guarda."""
            if clave in self._valores:
                self.aciertos += 1
                return self._valores[clave]
            self.fallos += 1
            valor = funcion()
            self._valores[clave] = valor
            return valor

    def __init__(
        self,
        repo_root: Path | str | None = None,
        ctrmd_dir: Path | str | None = None,
        salida: Path | str | None = None,
        timeout: float = 0.25,
    ) -> None:
        raiz = Path(repo_root) if repo_root is not None else self._raiz_por_defecto()
        self.REPO_ROOT = raiz
        if (raiz / "STMPY").is_dir() and (raiz / ".dev").is_dir():
            self.VERSION_DIR = raiz
            self.CONTRRF_DIR = raiz
            self.RFC_DIR = raiz
            self.CONSTRUCCION_DIR = raiz
            self.DEV_DIR = raiz / ".dev"
            self.PYTHON_DIR = raiz / "python" / "3.15"
        else:
            self.VERSION_DIR = raiz / "VersionDesesion"
            self.CONTRRF_DIR = self.VERSION_DIR / "CONTRRF"
            self.RFC_DIR = self.CONTRRF_DIR / "RFC"
            self.CONSTRUCCION_DIR = self.RFC_DIR / "CONTRUCCION"
            self.DEV_DIR = self.CONSTRUCCION_DIR / ".dev"
            self.PYTHON_DIR = self.DEV_DIR / ".python"
        self.PYTHON_EXE = self.PYTHON_DIR / "python.exe"
        self.PYTHONW_EXE = self.PYTHON_DIR / "pythonw.exe"
        self.VENV_DIR = (raiz / "lucIA" if self.CONSTRUCCION_DIR == raiz
                         else self.DEV_DIR / "venv")
        self.VSCODE_DIR = self.DEV_DIR / ".vscode"
        self.DEV_PYTEST_INI = self.DEV_DIR / "pytest.ini"
        self.GITHUB_DIR = self.DEV_DIR / ".github"
        self.TRAE_DIR = self.DEV_DIR / ".trae"
        self.PYTEST_CACHE_DIR = self.DEV_DIR / ".pytest_cache"
        self.TLLDCD_SRC = (
            self.CONSTRUCCION_DIR / "STMPY" / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src"
            if self.CONSTRUCCION_DIR == raiz
            else self.CONSTRUCCION_DIR / "TLLDCD" / "src"
        )
        self.STM_RFC_DIR = self.CONSTRUCCION_DIR / "STM_RFC" / "STM_RFPRMN"
        self.PRY_DIR = raiz / "SistemaPrincipal" / "PRY"
        self.BLOCKCHAIN_SCRIPT = (
            self.TLLDCD_SRC / "STM_BKCH" / "stm_bkch1" / "servidor_oficial.py"
        )
        self.LEDGER_PATH = self.TLLDCD_SRC / "STM_CH" / "blockchain_ledger.json"
        self.LUCIA_SCRIPT = (
            self.TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D" / "lucia3D"
            / "GLTF_lucIA" / "celebro_3D" / "puente_3D" / "servidor_lucia.py"
        )
        self.VISOR_BASE_DIR = self.TLLDCD_SRC / "VSC#" / "Visor3Ddesarrollo"
        self.VISOR_HERRAMIENTAS_DIR = self.VISOR_BASE_DIR / "HerraMientas"
        self.VISOR_CSPROJ = self.VISOR_HERRAMIENTAS_DIR / "Visor3D.csproj"
        self.VISOR_OUTPUT_DIR = (
            self.VISOR_HERRAMIENTAS_DIR / "bin" / "Debug"
            / "net8.0-windows" / "win-x64"
        )
        self.VISOR_OUTPUT_DLL = self.VISOR_OUTPUT_DIR / "DAOLCDMWoldVirtualP2P3Dv*.dll"
        self.GODOT_PROY_DIR = self.TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D"
        self.GODOT_PROJECT_FILE = self.GODOT_PROY_DIR / "project.godot"
        self.SEGURIDAD_SESION_UNICA_DIR = (
            self.VISOR_BASE_DIR / "Seguridad" / "SeguridadSesionUnica"
        )
        # ctrmd siempre es el del proyecto, salvo que se indique otra carpeta.
        self.CTRMD_DIR = Path(ctrmd_dir) if ctrmd_dir is not None else CTRMD_DIR
        self.SALIDA = (
            Path(salida) if salida is not None
            else self.CTRMD_DIR / "informe_general_entorno.txt"
        )
        self.timeout = timeout
        self.cache = self.CacheComprobaciones()
        self._cerrado = False
        self._registrado = False

    @staticmethod
    def _raiz_por_defecto() -> Path:
        if (CONSTRUCCION_DIR / "STMPY").is_dir() and (CONSTRUCCION_DIR / ".dev").is_dir():
            return CONSTRUCCION_DIR
        return CONSTRUCCION_DIR.parents[3]

    # -------------------------------------------------------------- utilidades
    def _cache(self, clave: Any, funcion: Callable[[], Any]) -> Any:
        return self.cache.obtener(clave, funcion)

    def _es_dir(self, ruta: Path) -> bool:
        return bool(self._cache(("dir", str(ruta)), ruta.is_dir))

    def _es_archivo(self, ruta: Path) -> bool:
        return bool(self._cache(("file", str(ruta)), ruta.is_file))

    def _puerto_abierto(self, puerto: int) -> bool:
        """True si 127.0.0.1:puerto acepta conexiones (resultado cacheado)."""
        def _probar() -> bool:
            try:
                with socket.create_connection(("127.0.0.1", puerto), timeout=self.timeout):
                    return True
            except OSError:
                return False

        return bool(self._cache(("puerto", puerto), _probar))

    def _http_json(self, url: str) -> tuple[bool, Any]:
        """Lee un JSON HTTP con timeout corto; cachea el resultado."""
        def _leer() -> tuple[bool, Any]:
            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as res:
                    if res.status == 200:
                        return True, json.loads(res.read().decode("utf-8"))
            except (OSError, urllib.error.URLError, ValueError):
                pass
            return False, None

        return self._cache(("http", url), _leer)

    # -------------------------------------------------------------- secciones
    def frontera(self) -> tuple[bool, list[str]]:
        """Comprueba que las rutas clave no salgan de la raiz del repositorio."""
        raiz = self.REPO_ROOT.resolve()
        clave = [
            self.REPO_ROOT, self.VERSION_DIR, self.CONTRRF_DIR, self.RFC_DIR,
            self.CONSTRUCCION_DIR, self.DEV_DIR, self.PYTHON_DIR, self.VENV_DIR,
            self.VSCODE_DIR, self.GITHUB_DIR, self.TRAE_DIR, self.TLLDCD_SRC,
            self.STM_RFC_DIR, self.PRY_DIR, self.GODOT_PROY_DIR,
            self.VISOR_BASE_DIR,
        ]
        violaciones: list[str] = []
        for ruta in clave:
            try:
                resuelta = ruta.resolve()
            except OSError as exc:
                violaciones.append(f"Ruta invalida: {ruta} ({exc})")
                continue
            if resuelta != raiz and raiz not in resuelta.parents:
                violaciones.append(f"Ruta fuera de la raiz: {ruta} -> {resuelta}")
            eslabon = ruta
            while eslabon != eslabon.parent:
                try:
                    if eslabon.is_symlink() or eslabon.is_junction():
                        violaciones.append(f"Enlace no permitido: {eslabon}")
                        break
                except OSError:
                    break
                if eslabon == raiz:
                    break
                eslabon = eslabon.parent
        return not violaciones, violaciones

    def venv_info(self) -> dict[str, Any]:
        """Diagnostico de contencion del interprete Python activo."""
        interprete = Path(sys.executable).resolve()
        dev = self.DEV_DIR.resolve()
        contenido = dev in interprete.parents
        return {
            "interprete_activo": str(interprete),
            "es_contenido_en_dev": contenido,
            "tiene_venv": self._es_dir(self.VENV_DIR),
            "tiene_python_embebido": self._es_archivo(self.PYTHON_EXE),
        }

    def rutas_entorno(self) -> list[tuple[str, Path, bool]]:
        """Lista (nombre, ruta, existe) para la seccion 1 del informe."""
        return [
            ("Raíz Repositorio", self.REPO_ROOT, self._es_dir(self.REPO_ROOT)),
            ("Versión de Sesión", self.VERSION_DIR, self._es_dir(self.VERSION_DIR)),
            ("CONTRRF", self.CONTRRF_DIR, self._es_dir(self.CONTRRF_DIR)),
            ("RFC", self.RFC_DIR, self._es_dir(self.RFC_DIR)),
            ("CONTRUCCION", self.CONSTRUCCION_DIR, self._es_dir(self.CONSTRUCCION_DIR)),
            ("Carpeta .dev", self.DEV_DIR, self._es_dir(self.DEV_DIR)),
            ("Python base (.python)", self.PYTHON_DIR, self._es_dir(self.PYTHON_DIR)),
            ("Python ejecutable", self.PYTHON_EXE, self._es_archivo(self.PYTHON_EXE)),
            ("Pythonw ejecutable", self.PYTHONW_EXE, self._es_archivo(self.PYTHONW_EXE)),
            ("Entorno venv", self.VENV_DIR, self._es_dir(self.VENV_DIR)),
            ("Config VS Code (.vscode)", self.VSCODE_DIR,
             self._es_archivo(self.VSCODE_DIR / "settings.json")),
            ("Config Pytest (.dev/pytest.ini)", self.DEV_PYTEST_INI,
             self._es_archivo(self.DEV_PYTEST_INI)),
            ("Config GitHub (.dev/.github)", self.GITHUB_DIR,
             self._es_dir(self.GITHUB_DIR / "workflows")),
            ("Config Trae (.dev/.trae)", self.TRAE_DIR, self._es_dir(self.TRAE_DIR)),
            ("Caché Pytest (.pytest_cache)", self.PYTEST_CACHE_DIR,
             self._es_dir(self.PYTEST_CACHE_DIR)),
            ("Taller TLLDCD src", self.TLLDCD_SRC, self._es_dir(self.TLLDCD_SRC)),
            ("STM_RFC STM_RFPRMN", self.STM_RFC_DIR, self._es_dir(self.STM_RFC_DIR)),
            ("Sistema Principal PRY", self.PRY_DIR, self._es_dir(self.PRY_DIR)),
        ]

    def estado_blockchain(self) -> dict[str, Any]:
        """Estado del servidor blockchain (puerto 8545) y ledger en disco."""
        abierto = self._puerto_abierto(PUERTO_BLOCKCHAIN)
        responde_http = False
        info_http: dict[str, Any] = {}
        if abierto:
            ok, datos = self._http_json(f"http://127.0.0.1:{PUERTO_BLOCKCHAIN}/estado")
            responde_http = ok and isinstance(datos, dict)
            info_http = datos if responde_http else {}

        def _ledger() -> tuple[bool, str]:
            if not self.LEDGER_PATH.is_file():
                return False, f"Ledger no encontrado: {self.LEDGER_PATH}"
            try:
                datos = json.loads(self.LEDGER_PATH.read_text(encoding="utf-8"))
                bloques = datos if isinstance(datos, list) else datos.get("blocks", datos.get("bloques", []))
                return True, f"{len(bloques)} bloques en {self.LEDGER_PATH}"
            except (OSError, ValueError) as exc:
                return False, f"Ledger ilegible: {exc}"

        ledger_ok, detalle_ledger = self._cache(("ledger",), _ledger)
        script_existe = self._es_archivo(self.BLOCKCHAIN_SCRIPT)
        return {
            "abierto": abierto,
            "script_existe": script_existe,
            "ruta_script": str(self.BLOCKCHAIN_SCRIPT) if script_existe else "No existe",
            "ledger_ok": ledger_ok,
            "detalle_ledger": detalle_ledger,
            "responde_http": responde_http,
            "info_http": info_http,
        }

    def estado_lucia(self) -> dict[str, Any]:
        """Estado del puente LucIA (8765) y del daemon Ollama (11434)."""
        abierto = self._puerto_abierto(PUERTO_LUCIA)

        def _ollama() -> tuple[bool, list[str]]:
            ok, datos = self._http_json(URL_OLLAMA)
            if not ok or not isinstance(datos, dict):
                return False, []
            modelos = [
                str(m.get("name", "")) for m in datos.get("models", [])
                if isinstance(m, dict) and m.get("name")
            ]
            return True, modelos

        ollama_ok, modelos = self._cache(("ollama",), _ollama)
        script_existe = self._es_archivo(self.LUCIA_SCRIPT)
        return {
            "abierto": abierto,
            "script_existe": script_existe,
            "ruta_script": str(self.LUCIA_SCRIPT) if script_existe else "No existe",
            "ollama_activo": ollama_ok,
            "modelos_ollama": modelos,
        }

    def _dotnet(self) -> tuple[bool, str]:
        """Localiza dotnet y consulta su version (cacheado)."""
        def _probar() -> tuple[bool, str]:
            ejex = shutil.which("dotnet")
            if not ejex:
                return False, "No instalado"
            try:
                res = subprocess.run(
                    [ejex, "--version"], capture_output=True, text=True,
                    timeout=3, check=False,
                )
                version = (res.stdout or res.stderr).strip()
                if res.returncode == 0 and version:
                    return True, version
                return False, version or "Sin respuesta"
            except (OSError, subprocess.SubprocessError) as exc:
                return False, str(exc)

        return self._cache(("dotnet",), _probar)

    def estado_visor(self) -> dict[str, Any]:
        """Estado del Visor 3D .NET, su DLL y el proyecto Godot."""
        dotnet_ok, version = self._dotnet()
        dlls = [
            p for p in self._cache(
                ("dlls",),
                lambda: tuple(self.VISOR_OUTPUT_DIR.glob("DAOLCDMWoldVirtualP2P3Dv*.dll")),
            )
            if p.is_file()
        ]
        dll = max(dlls, key=lambda p: p.stat().st_mtime) if dlls else None
        fecha = time.ctime(dll.stat().st_mtime) if dll is not None else None
        modulos = self._cache(
            ("modulos_cs",),
            lambda: tuple(self.SEGURIDAD_SESION_UNICA_DIR.glob("*.cs"))
            if self.SEGURIDAD_SESION_UNICA_DIR.is_dir() else (),
        )
        return {
            "dotnet_disponible": dotnet_ok,
            "dotnet_version": version,
            "csproj_existe": self._es_archivo(self.VISOR_CSPROJ),
            "ruta_csproj": str(self.VISOR_CSPROJ),
            "dll_compilada": dll is not None,
            "ruta_dll": str(dll or self.VISOR_OUTPUT_DLL),
            "dll_fecha_mod": fecha,
            "godot_proy_existe": self._es_archivo(self.GODOT_PROJECT_FILE),
            "ruta_godot_proy": str(self.GODOT_PROY_DIR),
            "modulos_sesion": len(modulos),
        }

    # -------------------------------------------------------------- informe
    def recolectar(self) -> dict[str, Any]:
        """Reune todos los datos del informe usando la cache."""
        frontera_ok, violaciones = self.frontera()
        rutas = self.rutas_entorno()
        return {
            "frontera": (frontera_ok, violaciones),
            "venv": self.venv_info(),
            "rutas": rutas,
            "blockchain": self.estado_blockchain(),
            "lucia": self.estado_lucia(),
            "visor": self.estado_visor(),
            "cache": (self.cache.aciertos, self.cache.fallos),
        }

    def lineas_reporte(self, datos: dict[str, Any]) -> list[str]:
        """Construye las lineas del informe con el formato original."""
        lineas: list[str] = []
        agregar = lineas.append
        borde = "=" * 76
        agregar(borde)
        agregar("  SISTEMA GENERAL DE RUTAS Y SERVICIOS WOLDVIRTUALP2P3D (.dev)")
        agregar(borde)

        frontera_ok, violaciones = datos["frontera"]
        st_frontera = "[OK] AISLADO" if frontera_ok else "[FALLO] ESCAPE"
        agregar(f"\n--- [0] CONTENCIÓN DE FRONTERAS Y ZERO TRUST ({st_frontera}) ---")
        agregar(f"  Raíz autorizada: {self.REPO_ROOT}")
        diag_venv = datos["venv"]
        st_venv = "[OK] AISLADO EN .DEV" if diag_venv["es_contenido_en_dev"] else "[EXTERNO / SISTEMA]"
        agregar(f"  Intérprete Python: {diag_venv['interprete_activo']} ({st_venv})")
        if not frontera_ok:
            for v in violaciones:
                agregar(f"  [ALERTA] {v}")
        else:
            agregar("  [OK] Todas las rutas del ecosistema residen estrictamente dentro de la jerarquía.")

        agregar("\n--- [1] JERARQUÍA DE DIRECTORIOS Y CONFIGURACIÓN (.dev) ---")
        for nombre, ruta, existe in datos["rutas"]:
            estado = "[OK]" if existe else "[FALTA]"
            agregar(f"  {estado:<8} {nombre:<32} -> {ruta}")

        agregar("\n--- [2] SERVIDOR BLOCKCHAIN OFICIAL (STM_BKCH · Puerto 8545) ---")
        st_bkch = datos["blockchain"]
        puerto_bkch = "[ONLINE]" if st_bkch["abierto"] else "[OFFLINE]"
        agregar(f"  {puerto_bkch:<10} Puerto TCP 8545: "
                f"{'Escuchando' if st_bkch['abierto'] else 'Cerrado/Inactivo'}")
        agregar(f"  {'[OK]' if st_bkch['script_existe'] else '[FALTA]':<10} "
                f"Script: {st_bkch['ruta_script']}")
        agregar(f"  {'[OK]' if st_bkch['ledger_ok'] else '[FALTA]':<10} "
                f"Ledger oficial: {st_bkch['detalle_ledger']}")
        if st_bkch["responde_http"]:
            info = st_bkch["info_http"]
            agregar(f"  [INFO]     Bloques en memoria: {info.get('total_bloques', '?')} "
                    f"| Estado: {info.get('estado', 'OK')}")

        agregar("\n--- [3] SERVIDOR CEREBRO LUCIA 3D (Puente TCP · Puerto 8765) ---")
        st_lucia = datos["lucia"]
        puerto_lucia = "[ONLINE]" if st_lucia["abierto"] else "[OFFLINE]"
        agregar(f"  {puerto_lucia:<10} Puerto TCP 8765: "
                f"{'Escuchando' if st_lucia['abierto'] else 'Cerrado/Inactivo'}")
        agregar(f"  {'[OK]' if st_lucia['script_existe'] else '[FALTA]':<10} "
                f"Script: {st_lucia['ruta_script']}")
        ollama_str = "Activo" if st_lucia["ollama_activo"] else "Desconectado"
        agregar(f"  {'[OK]' if st_lucia['ollama_activo'] else '[AVISO]':<10} "
                f"Ollama (127.0.0.1:11434): {ollama_str}")
        if st_lucia["modelos_ollama"]:
            agregar("  [INFO]     Modelos Ollama disponibles: "
                    + ", ".join(st_lucia["modelos_ollama"][:5]))

        agregar("\n--- [4] VISOR 3D (LCDMWoldVirtualP2P3Dv2.8.4 · .NET 8 WPF) ---")
        st_visor = datos["visor"]
        agregar(f"  {'[OK]' if st_visor['dotnet_disponible'] else '[FALTA]':<10} "
                f"Compilador .NET: {st_visor['dotnet_version']}")
        agregar(f"  {'[OK]' if st_visor['csproj_existe'] else '[FALTA]':<10} "
                f"Proyecto C#: {st_visor['ruta_csproj']}")
        dll_status = "[OK]" if st_visor["dll_compilada"] else "[NO COMPILADO]"
        agregar(f"  {dll_status:<10} Ensamblado DLL: {st_visor['ruta_dll']}")
        if st_visor["dll_fecha_mod"]:
            agregar(f"  [INFO]     Última modificación: {st_visor['dll_fecha_mod']}")
        agregar(f"  {'[OK]' if st_visor['godot_proy_existe'] else '[FALTA]':<10} "
                f"Proyecto Godot 3D: {st_visor['ruta_godot_proy']}")
        sesion_ok = self._es_dir(self.SEGURIDAD_SESION_UNICA_DIR)
        agregar(f"  {'[OK]' if sesion_ok else '[FALTA]':<10} Seguridad Sesión Única: "
                f"{self.SEGURIDAD_SESION_UNICA_DIR} ({st_visor['modulos_sesion']} módulos CS)")

        agregar("\n" + borde)
        agregar("  COMANDOS DISPONIBLES:")
        comandos = (
            "    python gestor_entorno.py sincronizar          (Aplica variables y config VSCode)",
            "    python gestor_entorno.py reconstruir-visor    (Compila Visor3D con dotnet)",
            "    python gestor_entorno.py dependencias         (Verifica .NET, DLLs nativas, Python y Godot)",
            "    python gestor_entorno.py validar-frontera     (Comprueba que nada salga de E:\\WoldVirtualP2P3D)",
            "    python gestor_entorno.py temporales [listar|crear <nombre>|limpiar]",
            "    python gestor_entorno.py vista-previa <exe> [args]  (Extracción del paquete en .dev)",
            "    python gestor_entorno.py blockchain [iniciar|detener|reiniciar|estado]",
            "    python gestor_entorno.py lucia [iniciar|detener|reiniciar|estado]",
            "    python gestor_entorno.py traer-github         (Trae .github de la raíz a .dev/.github)",
            "    python gestor_entorno.py traer-trae           (Trae .trae de la raíz a .dev/.trae)",
            "    python gestor_entorno.py todo                 (Sincroniza, inicia servicios y compila)",
            "    python gestor_entorno.py pytest               (Ejecuta suite de pruebas)",
        )
        lineas.extend(comandos)
        agregar(borde)
        return lineas

    def escribir_temporal(self, lineas: list[str]) -> Path:
        """Escribe el informe en ctrmd durante la ejecucion."""
        self.SALIDA.parent.mkdir(parents=True, exist_ok=True)
        self.SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        return self.SALIDA

    def ejecutar(self) -> dict[str, Any]:
        """Genera el informe y su temporal; registra el borrado al cerrar."""
        if not self._registrado:
            atexit.register(self.cerrar)
            self._registrado = True
        datos = self.recolectar()
        lineas = self.lineas_reporte(datos)
        self.escribir_temporal(lineas)
        rutas = datos["rutas"]
        bkch = datos["blockchain"]
        lucia = datos["lucia"]
        visor = datos["visor"]
        resumen = {
            "rutas_ok": sum(1 for _, _, ok in rutas if ok),
            "rutas_total": len(rutas),
            "frontera_ok": datos["frontera"][0],
            "blockchain_online": bkch["abierto"],
            "lucia_online": lucia["abierto"],
            "ollama_activo": lucia["ollama_activo"],
            "dotnet_disponible": visor["dotnet_disponible"],
            "dll_compilada": visor["dll_compilada"],
            "cache": datos["cache"],
        }
        return {
            "salida": str(self.SALIDA),
            "lineas": lineas,
            "datos": datos,
            "resumen": resumen,
            "bytes": self.SALIDA.stat().st_size,
        }

    def mostrar_informe(self, resultado: dict[str, Any]) -> None:
        """Imprime el informe completo en terminal."""
        for linea in resultado["lineas"]:
            print(linea)

    def cerrar(self) -> None:
        """Borra el informe temporal de ctrmd (idempotente)."""
        if self._cerrado:
            return
        self._cerrado = True
        self.SALIDA.unlink(missing_ok=True)

    def bloque_terminal(self, resultado: dict[str, Any]) -> None:
        """Bloque corto con lo que hace y el resumen del informe."""
        r = resultado["resumen"]
        aciertos, fallos = r["cache"]
        lineas = (
            "BLK4STM3 · Informe general de rutas, servicios y visor (.dev)",
            "Que hace: reúne estado de rutas, frontera, Python, blockchain (8545),",
            "LucIA 3D (8765 + Ollama) y visor .NET/Godot en un solo informe.",
            f"Rutas OK: {r['rutas_ok']}/{r['rutas_total']} | Frontera: "
            f"{'OK' if r['frontera_ok'] else 'FALLO'} | Blockchain: "
            f"{'ONLINE' if r['blockchain_online'] else 'OFFLINE'} | LucIA: "
            f"{'ONLINE' if r['lucia_online'] else 'OFFLINE'} | Ollama: "
            f"{'Activo' if r['ollama_activo'] else 'Desconectado'}",
            f"Visor: dotnet {'OK' if r['dotnet_disponible'] else 'FALTA'} | DLL "
            f"{'OK' if r['dll_compilada'] else 'NO COMPILADA'} | "
            f"Caché: {aciertos} aciertos / {fallos} consultas",
            f"Temporal: {resultado['salida']} ({resultado['bytes']} B) | se borra al cerrar.",
        )
        borde = "=" * 72
        print(borde)
        for linea in lineas:
            print(linea)
        print(borde)


# ================================================================== punto de entrada
def main() -> dict[str, Any]:
    """Punto de entrada: informe, bloque terminal y limpieza de ctrmd."""
    generador = InformeGeneralEntorno()
    try:
        resultado = generador.ejecutar()
        generador.mostrar_informe(resultado)
        generador.bloque_terminal(resultado)
        return resultado
    finally:
        generador.cerrar()


if __name__ == "__main__":
    main()
