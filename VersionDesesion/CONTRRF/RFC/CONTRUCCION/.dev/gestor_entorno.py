"""Gestor del Entorno de Desarrollo y Sistema General de Rutas (.dev)
WoldVirtualP2P3D · Versión canónica modular

Centraliza y orquesta:
- Python base (.dev/.python) y venv (.dev/venv)
- Configuración de VS Code (.dev/.vscode) y Pytest (.dev/pytest.ini)
- Servidor Oficial Blockchain y Cuentas (STM_BKCH puerto 8545)
- Servidor Cerebro de LucIA 3D (puerto 8765)
- Reconstrucción y ciclo de vida del Visor 3D C# WPF (Visor3D.csproj)
- Jerarquía general de rutas canónicas
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

# Añadir el propio directorio .dev a sys.path para resolución de módulos
DEV_DIR_ROOT = Path(__file__).resolve().parent
if str(DEV_DIR_ROOT) not in sys.path:
    sys.path.insert(0, str(DEV_DIR_ROOT))

# Todo bytecode del ecosistema se compila dentro de .dev/pycache: nunca se
# crean carpetas __pycache__ en el árbol de fuentes.
sys.pycache_prefix = str(DEV_DIR_ROOT / "pycache")

# Importar desde el paquete modular de .dev
from modulos import (  # noqa: E402
    BLOCKCHAIN_DIR,
    BLOCKCHAIN_SCRIPT,
    CONTRRF_DIR,
    CONTRUCCION_DIR,
    DEV_DIR,
    DEV_GITHUB_DIR,
    DEV_GITHUB_WORKFLOWS_DIR,
    DEV_PYTEST_INI,
    ESCENA_CANONICA_RES,
    ESCENA_CANONICA_UID,
    ESCENA_CANONICA_VISOR,
    GODOT_PROJECT_FILE,
    GODOT_PROY_DIR,
    IPFS_DIR,
    LEDGER_PATH,
    LUCIA_BAT_VISOR,
    LUCIA_DIR,
    LUCIA_PS1_VISOR,
    LUCIA_SCRIPT,
    PRY_ARCHIVOS_DIR,
    PRY_DIR,
    PSNRL_DIR,
    PYTEST_CACHE_DIR,
    PYTHON_DIR,
    PYTHON_EXE,
    PYTHONW_EXE,
    REPO_GITHUB_DIR,
    REPO_ROOT,
    RUTAS,
    RFC_DIR,
    RUFF_CACHE_DIR,
    STM_RFC_DIR,
    TLLDCD_DIR,
    TLLDCD_SRC,
    VENV_DIR,
    VENV_PYTHON,
    VENV_PYTHONW,
    VERSION_DIR,
    VISOR_BASE_DIR,
    VISOR_CSPROJ,
    VISOR_HERRAMIENTAS_DIR,
    VISOR_OUTPUT_DLL,
    VISOR_OUTPUT_EXE,
    SEGURIDAD_DIR,
    SEGURIDAD_SESION_UNICA_DIR,
    SMTPLC_DIR,
    VSCODE_DIR,
    actualizar_vscode_config,
    comprobar_dotnet,
    configurar_variables_entorno,
    informe_deuda,
    verificar_deuda,
    detener_blockchain,
    detener_lucia,
    ejecutar_pytest,
    estado_blockchain,
    estado_lucia,
    estado_visor,
    iniciar_blockchain,
    iniciar_lucia,
    lanzar_visor,
    limpiar_cache_raiz,
    obtener_python_activo,
    obtener_pythonw_activo,
    reconstruir_visor,
    reiniciar_blockchain,
    reiniciar_lucia,
    desplegar_github_workflows,
    estado_github,
    sincronizar_github_workflows,
    traer_pytest_ini,
    validar_ledger_en_disco,
    validar_frontera_carpetas,
    verificar_fijacion_escena,
    buscar_archivos_dev_desperdigados,
    obtener_version_python_dev,
    asegurar_ruta_en_repositorio,
    formatear_informe_dependencias,
    verificar_requirements,
    instalar_requirements,
    ValidadorFronteraSegura,
    GestorVenvSeguro,
    asegurar_frontera,
    requiere_venv_activo,
    auditar_operacion_entorno,
    ARCHIVO_AUDITORIA_ENTORNO,
    carpeta_temporal,
    listar_temporales,
    limpiar_temporales,
    entorno_bundle_visor,
    lanzar_vista_previa,
    formatear_informe_temporales,
    BUILD_DIR,
    asegurar_build,
    compilar,
    probar,
    estado_compilacion,
    verificar_pck,
    bootstrap,
    estado_bootstrap,
    formatear_higiene,
    revisar_raiz,
    resumen_por_paquete,
    formatear_cobertura,
    guardar_baseline,
    verificar_cobertura,
    revisar_merge,
    formatear_merge,
    ejecutar_suite,
    ejecutar_precommit,
    instalar_precommit,
)


class GestorGithubDev:
    """Centraliza el directorio ``.github`` dentro de ``.dev``.

    La copia editable y versionada vive en ``.dev/.github/workflows``; la
    carpeta ``<raíz>/.github`` solo se materializa para que GitHub Actions
    descubra la CI. Esta clase es el punto único para consultar el estado,
    absorber la raíz y volver a desplegarla cuando haga falta.
    """

    def __init__(self) -> None:
        self.dev_dir: Path = DEV_DIR
        self.canonico: Path = DEV_GITHUB_DIR
        self.workflows: Path = DEV_GITHUB_WORKFLOWS_DIR
        self.raiz_github: Path = REPO_GITHUB_DIR
        self.raiz_workflows: Path = REPO_GITHUB_DIR / "workflows"

    def estado(self) -> dict:
        """Estado de ``.dev/.github`` y de la copia de descubrimiento."""
        return estado_github()

    def sincronizar(self, exportar_a_raiz: bool = False) -> dict:
        """Absorbe ``<raíz>/.github`` en ``.dev/.github`` y retira la raíz."""
        return sincronizar_github_workflows(exportar_a_raiz=exportar_a_raiz)

    def desplegar(self) -> dict:
        """Copia lo canónico a la raíz para activar el descubrimiento de GitHub."""
        return desplegar_github_workflows()

    def resumen(self) -> str:
        """Línea corta de estado para informes y consola."""
        est = self.estado()
        workflows = ", ".join(est["workflows"]) or "ninguno"
        raiz = "presente" if est["raiz_github_presente"] else "retirada"
        return (
            f"{est['directorio_canonico']} ({workflows}); "
            f"raíz {raiz}; CI {'activa' if est['ci_activa'] else 'inactiva'}"
        )


@auditar_operacion_entorno("informe_general")
def mostrar_informe() -> None:
    """Muestra el estado completo y unificado de rutas, servicios y visor."""
    print("=" * 76)
    print("  SISTEMA GENERAL DE RUTAS Y SERVICIOS WOLDVIRTUALP2P3D (.dev)")
    print("=" * 76)

    # 0. Aislamiento y Contención de Fronteras
    validador = ValidadorFronteraSegura()
    frontera_ok, violaciones = validador.auditar_todo_el_arbol()
    st_frontera = "[OK] AISLADO" if frontera_ok else "[FALLO] ESCAPE"
    print(f"\n--- [0] CONTENCIÓN DE FRONTERAS Y ZERO TRUST ({st_frontera}) ---")
    print(f"  Raíz autorizada: {REPO_ROOT}")
    diag_venv = GestorVenvSeguro.verificar_integridad_entorno()
    st_venv = "[OK] AISLADO EN .DEV" if diag_venv["es_contenido_en_dev"] else "[EXTERNO / SISTEMA]"
    print(f"  Intérprete Python: {diag_venv['interprete_activo']} ({st_venv})")
    if not frontera_ok:
        for v in violaciones:
            print(f"  [ALERTA] {v}")
    else:
        print("  [OK] Todas las rutas del ecosistema residen estrictamente dentro de la jerarquía.")

    # 1. Rutas del Entorno
    print("\n--- [1] JERARQUÍA DE DIRECTORIOS Y CONFIGURACIÓN (.dev) ---")
    gh = GestorGithubDev()
    rutas_info = [
        ("Raíz Repositorio", REPO_ROOT, REPO_ROOT.is_dir()),
        ("Versión de Sesión", VERSION_DIR, VERSION_DIR.is_dir()),
        ("CONTRRF", CONTRRF_DIR, CONTRRF_DIR.is_dir()),
        ("RFC", RFC_DIR, RFC_DIR.is_dir()),
        ("CONTRUCCION", CONTRUCCION_DIR, CONTRUCCION_DIR.is_dir()),
        ("Carpeta .dev", DEV_DIR, DEV_DIR.is_dir()),
        ("Python base (.python)", PYTHON_DIR, PYTHON_DIR.is_dir()),
        ("Python ejecutable", PYTHON_EXE, PYTHON_EXE.is_file()),
        ("Pythonw ejecutable", PYTHONW_EXE, PYTHONW_EXE.is_file()),
        ("Entorno venv", VENV_DIR, VENV_DIR.is_dir()),
        ("Config VS Code (.vscode)", VSCODE_DIR, (VSCODE_DIR / "settings.json").is_file()),
        ("Config Pytest (.dev/pytest.ini)", DEV_PYTEST_INI, DEV_PYTEST_INI.is_file()),
        ("Caché Pytest (.pytest_cache)", PYTEST_CACHE_DIR, PYTEST_CACHE_DIR.is_dir()),
        ("Workflows CI (.dev/.github)", gh.workflows, gh.workflows.is_dir()),
        ("Descubrimiento GitHub (raíz, opcional)", gh.raiz_workflows, gh.raiz_workflows.is_dir()),
        ("Escena Visor WoldVirtual3DP2P", ESCENA_CANONICA_VISOR, ESCENA_CANONICA_VISOR.is_file()),
        ("Taller TLLDCD src", TLLDCD_SRC, TLLDCD_SRC.is_dir()),
        ("STM_RFC STM_RFPRMN", STM_RFC_DIR, STM_RFC_DIR.is_dir()),
        ("Sistema Principal PRY", PRY_DIR, PRY_DIR.is_dir()),
    ]
    for nombre, ruta, existe in rutas_info:
        estado = "[OK]" if existe else "[FALTA]"
        print(f"  {estado:<8} {nombre:<32} -> {ruta}")

    info_py = obtener_version_python_dev()
    if info_py["disponible"]:
        tag_315 = "[OK]" if info_py["es_python_315"] else "[AVISO]"
        print(f"  {tag_315:<8} {'Python 3.15 canónico (.python)':<32} -> {info_py['version']} ({info_py['ruta']})")

    # 2. Servidor Blockchain Oficial
    print("\n--- [2] SERVIDOR BLOCKCHAIN OFICIAL (STM_BKCH · Puerto 8545) ---")
    st_bkch = estado_blockchain()
    puerto_bkch = "[ONLINE]" if st_bkch["abierto"] else "[OFFLINE]"
    print(f"  {puerto_bkch:<10} Puerto TCP 8545: {'Escuchando' if st_bkch['abierto'] else 'Cerrado/Inactivo'}")
    print(f"  {'[OK]' if st_bkch['script_existe'] else '[FALTA]':<10} Script: {st_bkch['ruta_script']}")
    print(f"  {'[OK]' if st_bkch['ledger_ok'] else '[FALTA]':<10} Ledger oficial: {st_bkch['detalle_ledger']}")
    if st_bkch["responde_http"]:
        info = st_bkch["info_http"]
        print(f"  [INFO]     Bloques en memoria: {info.get('total_bloques', '?')} | Estado: {info.get('estado', 'OK')}")

    # 3. Servidor LucIA 3D
    print("\n--- [3] SERVIDOR CEREBRO LUCIA 3D (Puente TCP · Puerto 8765) ---")
    st_lucia = estado_lucia()
    puerto_lucia = "[ONLINE]" if st_lucia["abierto"] else "[OFFLINE]"
    print(f"  {puerto_lucia:<10} Puerto TCP 8765: {'Escuchando' if st_lucia['abierto'] else 'Cerrado/Inactivo'}")
    print(f"  {'[OK]' if st_lucia['script_existe'] else '[FALTA]':<10} Script: {st_lucia['ruta_script']}")
    ollama_str = "Activo" if st_lucia["ollama_activo"] else "Desconectado"
    print(f"  {'[OK]' if st_lucia['ollama_activo'] else '[AVISO]':<10} Ollama (127.0.0.1:11434): {ollama_str}")
    if st_lucia["modelos_ollama"]:
        print(f"  [INFO]     Modelos Ollama disponibles: {', '.join(st_lucia['modelos_ollama'][:5])}")

    # 4. Visor 3D (.NET 8 WPF)
    print("\n--- [4] VISOR 3D (versión de VERSION.json · .NET 8 WPF) ---")
    st_visor = estado_visor()
    print(f"  {'[OK]' if st_visor['dotnet_disponible'] else '[FALTA]':<10} Compilador .NET: {st_visor['dotnet_version']}")
    print(f"  {'[OK]' if st_visor['csproj_existe'] else '[FALTA]':<10} Proyecto C#: {st_visor['ruta_csproj']}")
    dll_status = "[OK]" if st_visor["dll_compilada"] else "[NO COMPILADO]"
    print(f"  {dll_status:<10} Ensamblado DLL: {st_visor['ruta_dll']}")
    if st_visor["dll_fecha_mod"]:
        print(f"  [INFO]     Última modificación: {st_visor['dll_fecha_mod']}")
    print(f"  {'[OK]' if st_visor['godot_proy_existe'] else '[FALTA]':<10} Proyecto Godot 3D: {st_visor['ruta_godot_proy']}")
    fij = st_visor.get("escena_fijada", {})
    st_fij = "[OK]" if fij.get("fijada") else "[ALERTA]"
    print(f"  {st_fij:<10} Escena Principal: {fij.get('res_path', 'res://WoldVirtual3DP2P.tscn')} (Fijada, sin acoplamiento)")
    if not fij.get("fijada") and fij.get("detalles"):
        for d in fij["detalles"]:
            print(f"             [AVISO ESCENA] {d}")
    modulos_sesion = list(SEGURIDAD_SESION_UNICA_DIR.glob("*.cs")) if SEGURIDAD_SESION_UNICA_DIR.is_dir() else []
    print(f"  {'[OK]' if SEGURIDAD_SESION_UNICA_DIR.is_dir() else '[FALTA]':<10} Seguridad Sesión Única: {SEGURIDAD_SESION_UNICA_DIR} ({len(modulos_sesion)} módulos CS)")

    print("\n" + "=" * 76)
    print("  COMANDOS DISPONIBLES:")
    print("    python gestor_entorno.py sincronizar          (Aplica variables, config VSCode y CI)")
    print("    python gestor_entorno.py github [estado|desplegar|sinc] (Gestiona y centraliza .github en .dev)")
    print("    python gestor_entorno.py escena-visor         (Valida fijación de res://WoldVirtual3DP2P.tscn)")
    print("    python gestor_entorno.py desperdigados        (Busca configs/.yml dispersos fuera de .dev)")
    print("    python gestor_entorno.py reconstruir-visor    (Compila Visor3D con dotnet)")
    print("    python gestor_entorno.py compilar [servidor|tests] [--limpiar] [--release]")
    print("                                                  (Compila en .dev/build)")
    print("    python gestor_entorno.py probar [servidor]    (xUnit con salida en .dev/build)")
    print("    python gestor_entorno.py estado-build         (Artefactos y rutas de .dev/build)")
    print("    python gestor_entorno.py verificar-pck        (PCK real frente a VERSION.json)")
    print("    python gestor_entorno.py bootstrap            (Crea/verifica .dev/venv sin salir de .dev)")
    print("    python gestor_entorno.py higiene              (Comprueba que la raíz no tiene carpetas de entorno)")
    print("    python gestor_entorno.py verificar-merge [ruta] (Loader/init/PCK en el árbol de merge)")
    print("    python gestor_entorno.py cobertura [--guardar|--verificar]")
    print("                                                  (Cobertura por paquete y línea base)")
    print("    python gestor_entorno.py cobertura --ejecutar (Suite con cobertura y rc de .dev)")
    print("    python gestor_entorno.py pre-commit [--instalar]")
    print("                                                  (Ejecuta o instala el guard de .dev)")
    print("    python gestor_entorno.py dependencias [estado|verificar|instalar]")
    print("                                                  (Requirements de .dev frente a .dev/venv)")
    print("    python gestor_entorno.py validar-frontera     (Comprueba que nada salga de E:\\WoldVirtualP2P3D)")
    print("    python gestor_entorno.py temporales [listar|crear <nombre>|limpiar]")
    print("    python gestor_entorno.py vista-previa <exe> [args]  (Extracción del paquete en .dev)")
    print("    python gestor_entorno.py blockchain [iniciar|detener|reiniciar|estado]")
    print("    python gestor_entorno.py lucia [iniciar|detener|reiniciar|estado]")
    print("    python gestor_entorno.py todo                 (Sincroniza, inicia servicios y compila)")
    print("    python gestor_entorno.py pytest               (Ejecuta suite de pruebas)")
    print("=" * 76)


@asegurar_frontera
@auditar_operacion_entorno("comando_todo")
def comando_todo() -> int:
    """Orquesta la sincronización completa, arranque de servicios y compilación del visor."""
    print(">>> 0/5 Comprobando contención de fronteras del repositorio...")
    f_ok, f_errs = RUTAS.validar_frontera_carpetas()
    if not f_ok:
        print("  [ERROR FATAL] Se detectaron violaciones en la jerarquía de directorios:")
        for e in f_errs:
            print(f"    - {e}")
        return 1
    print("  [OK] Todas las rutas se mantienen confinadas dentro del repositorio.")

    print("\n>>> 1/5 Sincronizando entorno, CI y variables...")
    configurar_variables_entorno()
    traer_pytest_ini()
    gh = GestorGithubDev()
    res_gh = gh.sincronizar()
    print(f"  [INFO CI] {gh.resumen()}")
    for error_gh in res_gh["errores"]:
        print(f"  [AVISO CI] {error_gh}")
    actualizar_vscode_config()
    limpiar_cache_raiz()

    print("\n>>> 2/5 Verificando/Iniciando Servidor Blockchain (8545)...")
    st_b = estado_blockchain()
    if not st_b["abierto"]:
        ok_b, msg_b = iniciar_blockchain(segundo_plano=True)
        print(f"  {msg_b}")
    else:
        print("  Servidor Blockchain ya se encuentra activo en el puerto 8545.")

    print("\n>>> 3/5 Verificando/Iniciando Servidor LucIA 3D (8765)...")
    st_l = estado_lucia()
    if not st_l["abierto"]:
        ok_l, msg_l = iniciar_lucia(segundo_plano=True)
        print(f"  {msg_l}")
    else:
        print("  Servidor LucIA ya se encuentra activo en el puerto 8765.")

    print("\n>>> 4/5 Reconstruyendo Visor 3D...")
    ok_v, msg_v = reconstruir_visor()
    print(f"  {msg_v}")

    print("\n[FIN] Todo el entorno y los servicios han sido preparados.")
    return 0 if ok_v else 1


def main(argv: Optional[List[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    configurar_variables_entorno()

    if not argv or argv[0] in ("informe", "status", "--help", "-h"):
        mostrar_informe()
        return 0

    sub = argv[0].lower()

    if sub == "sincronizar":
        configurar_variables_entorno()
        traer_pytest_ini()
        gh = GestorGithubDev()
        res_gh = gh.sincronizar()
        actualizar_vscode_config()
        limpiar_cache_raiz()
        print(
            f"[OK] Workflows centralizados ({len(res_gh['canonicos'])} en .dev/.github); "
            f"raíz retirada: {'sí' if res_gh['eliminados_de_raiz'] else 'no'}."
        )
        for error_gh in res_gh["errores"]:
            print(f"[AVISO] {error_gh}")
        mostrar_informe()
        return 0

    elif sub in ("compilar", "build-servidor", "compilar-servidor"):
        objetivo = next((a.lower() for a in argv[1:] if not a.startswith("-")), "servidor")
        limpiar = "--limpiar" in argv or "-l" in argv
        release = "--release" in argv or "-r" in argv
        ok, msg = compilar(
            objetivo,
            limpiar=limpiar,
            configuracion="Release" if release else "Debug",
        )
        print(msg)
        if ok:
            estado = estado_compilacion()
            print(f"[BUILD] {estado['build']} · {estado['artefactos_net']} artefactos .NET")
        return 0 if ok else 1

    elif sub in ("probar", "test-servidor", "probar-servidor"):
        objetivo = next((a.lower() for a in argv[1:] if not a.startswith("-")), "servidor")
        ok, msg = probar(objetivo)
        print(msg)
        return 0 if ok else 1

    elif sub in ("estado-build", "estado_compilacion", "build-estado"):
        import json

        print(json.dumps(estado_compilacion(), indent=2, ensure_ascii=False))
        return 0

    elif sub in ("verificar-pck", "pck", "verificar_pck"):
        import json

        informe = verificar_pck()
        print(json.dumps(informe, indent=2, ensure_ascii=False))
        if informe["ok"]:
            print("[OK] El PCK del árbol coincide con VERSION.json.")
            return 0
        print("[ERROR] El PCK no coincide con VERSION.json; no se puede publicar así.")
        return 1

    elif sub in ("pre-commit", "precommit", "hook"):
        if "--instalar" in argv:
            ok, mensaje = instalar_precommit()
            print(mensaje)
            return 0 if ok else 1
        return ejecutar_precommit()

    elif sub in ("verificar-merge", "merge-gate", "merge"):
        ruta = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else None
        informe = revisar_merge(ruta)
        print(formatear_merge(informe))
        return 0 if informe["ok"] else 1

    elif sub in ("bootstrap", "entorno", "venv"):
        ok, mensaje = bootstrap()
        print(mensaje)
        return 0 if ok else 1

    elif sub in ("higiene", "raiz", "limpieza-raiz"):
        informe = revisar_raiz()
        print(formatear_higiene(informe))
        return 0 if informe["ok"] else 1

    elif sub in ("cobertura", "cov", "coverage"):
        try:
            if "--ejecutar" in argv:
                ok, resumen = ejecutar_suite()
                print(resumen)
                if ok:
                    print(formatear_cobertura(resumen_por_paquete()))
                return 0 if ok else 1
            if "--guardar" in argv:
                destino = guardar_baseline()
                print(f"[OK] Línea base de cobertura guardada en {destino}")
                return 0
            if "--verificar" in argv:
                ok, regresiones, resumen = verificar_cobertura()
                print(formatear_cobertura(resumen))
                for regresion in regresiones:
                    print(f"  - {regresion}")
                print("[OK] Sin regresiones de cobertura." if ok else "[ERROR] Cobertura por debajo de la línea base.")
                return 0 if ok else 1
            print(formatear_cobertura(resumen_por_paquete()))
            return 0
        except FileNotFoundError as error:
            print(f"[ERROR] {error}")
            print("        Genera el JSON con: pytest tests --cov --cov-report=json:.dev/build/runtime/coverage.json")
            return 1

    elif sub in ("github", "gh"):
        import json

        accion = argv[1].lower() if len(argv) > 1 else "estado"
        if accion in ("desplegar", "exportar", "desplegar-ci"):
            resultado = desplegar_github_workflows()
            for nombre in resultado.get("exportados", []):
                print(f"  - {nombre}")
            for error in resultado.get("errores", []):
                print(f"  [AVISO] {error}")
            print(f"[OK] Workflows desplegados en {resultado.get('destino')}")
            print("      El push de .github/workflows exige un token con scope 'workflow'.")
            return 0
        if accion in ("sinc", "sincronizar"):
            resultado = sincronizar_github_workflows()
            print(
                f"[OK] {len(resultado.get('canonicos', []))} workflows canónicos; "
                f"raíz limpiada: {resultado.get('eliminados_de_raiz')}"
            )
            for error in resultado.get("errores", []):
                print(f"  [AVISO] {error}")
            return 0
        print(json.dumps(estado_github(), indent=2, ensure_ascii=False))
        return 0

    elif sub in ("reconstruir-visor", "reconstruir_visor", "reconstruir", "build"):
        limpiar = "--limpiar" in argv or "-l" in argv
        publicar = "--publicar" in argv or "-p" in argv
        ok, msg = reconstruir_visor(limpiar=limpiar, publicar_single_file=publicar)
        print(msg)
        return 0 if ok else 1

    elif sub in ("lanzar-visor", "lanzar_visor", "run"):
        return lanzar_visor(argv[1:])

    elif sub == "blockchain":
        accion = argv[1].lower() if len(argv) > 1 else "estado"
        if accion == "iniciar":
            ok, msg = iniciar_blockchain()
            print(msg)
            return 0 if ok else 1
        elif accion == "detener":
            detener_blockchain()
            print("[OK] Servidor Blockchain detenido.")
            return 0
        elif accion == "reiniciar":
            ok, msg = reiniciar_blockchain()
            print(msg)
            return 0 if ok else 1
        elif accion in ("estado", "status"):
            st = estado_blockchain()
            print(f"Puerto 8545 abierto: {st['abierto']}")
            print(f"Ledger: {st['detalle_ledger']}")
            if st["responde_http"]:
                print(f"Info HTTP: {st['info_http']}")
            return 0
        elif accion == "validar":
            ok, tot, msg = validar_ledger_en_disco()
            print(msg)
            return 0 if ok else 1
        else:
            print(f"Acción desconocida para blockchain: {accion}")
            return 1

    elif sub in ("lucia", "lucia3d"):
        accion = argv[1].lower() if len(argv) > 1 else "estado"
        if accion == "iniciar":
            ok, msg = iniciar_lucia()
            print(msg)
            return 0 if ok else 1
        elif accion == "detener":
            detener_lucia()
            print("[OK] Servidor LucIA detenido.")
            return 0
        elif accion == "reiniciar":
            ok, msg = reiniciar_lucia()
            print(msg)
            return 0 if ok else 1
        elif accion in ("estado", "status"):
            st = estado_lucia()
            print(f"Puerto 8765 abierto: {st['abierto']}")
            print(f"LucIA listo: {st['listo']}")
            print(f"Ollama activo: {st['ollama_activo']}")
            if st["modelos_ollama"]:
                print(f"Modelos Ollama: {st['modelos_ollama']}")
            return 0
        else:
            print(f"Acción desconocida para lucia: {accion}")
            return 1

    elif sub in ("temporales", "temps", "tmp"):
        accion = argv[1].lower() if len(argv) > 1 else "listar"
        if accion in ("listar", "ls", "estado"):
            print(formatear_informe_temporales())
            return 0
        elif accion in ("crear", "nuevo"):
            if len(argv) < 3:
                print("Uso: python gestor_entorno.py temporales crear <nombre> [--limpiar]")
                return 1
            try:
                ruta = carpeta_temporal(argv[2], limpiar="--limpiar" in argv)
            except (ValueError, PermissionError) as err:
                print(f"[ERROR] {err}")
                return 1
            print(f"[OK] Espacio temporal listo: {ruta}")
            return 0
        elif accion in ("limpiar", "clean"):
            conservar: List[str] = []
            if "--conservar" in argv:
                idx = argv.index("--conservar")
                conservar = [a for a in argv[idx + 1:] if not a.startswith("-")]
            borradas = limpiar_temporales(conservar)
            if borradas:
                for ruta in borradas:
                    print(f"[OK] Eliminada: {ruta}")
            else:
                print("[OK] No había espacios temporales que eliminar.")
            return 0
        elif accion in ("bundle", "extraccion"):
            env = entorno_bundle_visor()
            print(f"[OK] Base de extracción single-file: {env['DOTNET_BUNDLE_EXTRACT_BASE_DIR']}")
            return 0
        else:
            print(f"Acción desconocida para temporales: {accion}")
            print("  Opciones: listar | crear <nombre> | limpiar [--conservar <n1> <n2>] | bundle")
            return 1

    elif sub in ("vista-previa", "vista_previa", "previsualizar"):
        if len(argv) < 2:
            print("Uso: python gestor_entorno.py vista-previa <ruta-exe> [args...]")
            return 1
        return lanzar_vista_previa(argv[1], argv[2:])

    elif sub == "todo":
        return comando_todo()

    elif sub == "pytest":
        return ejecutar_pytest(argv[1:])

    elif sub in ("traer-pytest", "traer_pytest"):
        traer_pytest_ini()
        return 0

    elif sub == "vscode":
        actualizar_vscode_config()
        return 0

    elif sub in ("github", "workflows"):
        accion = argv[1].lower() if len(argv) > 1 else "estado"
        gh = GestorGithubDev()
        print("=" * 76)
        print("  GESTIÓN Y CENTRALIZACIÓN DE WORKFLOWS GITHUB ACTIONS (.dev/.github)")
        print("=" * 76)
        if accion in ("estado", "status", "centralizar"):
            res = gh.estado()
            print(f"Directorio canónico: {res['directorio_canonico']}")
            print(f"Workflows en .dev  : {', '.join(res['workflows']) if res['workflows'] else 'Ninguno'}")
            print(f"Carpeta raíz existe: {'Sí' if res['raiz_github_presente'] else 'No'}")
            print(f"CI activa          : {'Sí' if res['ci_activa'] else 'No'}")
            print(f"[AVISO] {res['aviso']}")
            return 0
        if accion in ("sincronizar", "absorber"):
            res = gh.sincronizar()
            print(f"Absorbidos         : {', '.join(res['absorbidos']) if res['absorbidos'] else 'Ninguno'}")
            print(f"Canónicos en .dev  : {', '.join(res['canonicos']) if res['canonicos'] else 'Ninguno'}")
            print(f"Raíz retirada      : {'Sí' if res['eliminados_de_raiz'] else 'No'}")
            for error_gh in res["errores"]:
                print(f"[AVISO] {error_gh}")
            return 0 if not res["errores"] else 1
        if accion in ("desplegar", "publicar"):
            res = gh.desplegar()
            print(f"Desplegados en raíz: {', '.join(res['exportados']) if res['exportados'] else 'Ninguno'}")
            print(f"Destino            : {res['destino']}")
            for error_gh in res["errores"]:
                print(f"[AVISO] {error_gh}")
            return 0 if not res["errores"] else 1
        print("Uso: gestor_entorno.py github [estado|sincronizar|desplegar]")
        return 1

    elif sub in ("escena", "escena-visor", "escena_visor", "fijacion"):
        info_e = verificar_fijacion_escena()
        print("=" * 76)
        print("  VERIFICACIÓN DE FIJACIÓN DE ESCENA PRINCIPAL DEL VISOR")
        print("=" * 76)
        print(f"Escena canónica : {info_e['res_path']} ({info_e['ruta_escena']})")
        print(f"UID asignado    : {info_e['uid']} ({'Presente' if info_e['uid_ok'] else 'FALTA'})")
        print(f"Sin acoplamiento: {'Verificado (limpio)' if info_e['sin_acoplamiento_legado'] else 'Detectados vínculos antiguos'}")
        print(f"project.godot   : {'Apunta correctamente' if info_e['main_scene_ok'] else 'Desincronizado'}")
        st = "[OK] FIJADA" if info_e["fijada"] else "[ERROR] DESACOPLADA O ALTERADA"
        print(f"\nEstado global   : {st}")
        if info_e["detalles"]:
            for d in info_e["detalles"]:
                print(f"  - {d}")
        return 0 if info_e["fijada"] else 1

    elif sub in ("desperdigados", "buscar-desperdigados"):
        print("=" * 76)
        print("  BÚSQUEDA DE CONFIGURACIONES Y DEPENDENCIAS FUERA DE .dev")
        print("=" * 76)
        desp = buscar_archivos_dev_desperdigados()
        if not desp:
            print("[OK] No se encontraron archivos .yml ni configs de desarrollo dispersos fuera de .dev.")
            return 0
        print(f"Se encontraron {len(desp)} elementos dispersos:")
        for item in desp:
            print(f"  - {item['archivo']} ({item['tipo']}): {item['sugerencia']}")
        return 0

    elif sub in ("dependencias", "deps"):
        import json

        accion = argv[1].lower() if len(argv) > 1 else "estado"
        if accion in ("verificar", "check", "estado-requirements"):
            informe = verificar_requirements()
            print(json.dumps(informe, indent=2, ensure_ascii=False))
            if informe["ok"]:
                print(f"[OK] requirements.txt coincide con .dev/venv ({informe['total']} paquetes).")
                return 0
            print("[ERROR] requirements.txt y .dev/venv no coinciden.")
            return 1
        if accion in ("instalar", "sync", "instalar-requirements"):
            ok, mensaje = instalar_requirements()
            print(mensaje)
            return 0 if ok else 1
        print(formatear_informe_dependencias())
        return 0

    elif sub in ("validar-frontera", "validar_frontera", "frontera", "aislamiento"):
        ok, errs = RUTAS.validar_frontera_carpetas()
        print("=" * 76)
        print("  VALIDACIÓN DE AISLAMIENTO Y FRONTERAS DEL REPOSITORIO (.dev)")
        print("=" * 76)
        print(f"Raíz permitida: {REPO_ROOT}")
        if ok:
            print("[OK] Aislamiento íntegro: Ningún módulo ni proceso escapa del repositorio.")
            return 0
        else:
            print("[FALLO] Se detectaron rutas fuera del repositorio:")
            for e in errs:
                print(f"  - {e}")
            return 1

    elif sub in ("auditoria", "audit"):
        if ARCHIVO_AUDITORIA_ENTORNO.is_file():
            print("=" * 76)
            print(f"  REGISTRO DE AUDITORÍA DE ENTORNO ({ARCHIVO_AUDITORIA_ENTORNO.name})")
            print("=" * 76)
            lineas = ARCHIVO_AUDITORIA_ENTORNO.read_text(encoding="utf-8").strip().splitlines()
            ultimas = lineas[-20:] if len(lineas) > 20 else lineas
            for l in ultimas:
                print(f"  {l}")
            print(f"\nTotal registros: {len(lineas)}")
        else:
            print("No hay eventos de auditoría registrados todavía.")
        return 0

    elif sub in ("pytest-cache", "pytest_cache", "cache-pytest"):
        limpiar_cache_raiz()
        configurar_variables_entorno()
        traer_pytest_ini()
        print("=" * 76)
        print("  CONFIGURACIÓN CENTRALIZADA DE CACHÉ PYTEST (.dev)")
        print("=" * 76)
        print(f"Caché canónico (.dev) : {PYTEST_CACHE_DIR} ({'Existe' if PYTEST_CACHE_DIR.is_dir() else 'No existe'})")
        print(f"Archivo de config     : {DEV_PYTEST_INI} ({'Existe' if DEV_PYTEST_INI.is_file() else 'No existe'})")
        print(f"Caché en raíz de repo : {'ELIMINADO / LIMPIO' if not (REPO_ROOT / '.pytest_cache').exists() else 'DETECTADO'}")
        print(f"PYTEST_ADDOPTS        : {os.environ.get('PYTEST_ADDOPTS', 'No configurado')}")
        print("[OK] Pytest configurado para operar exclusivamente dentro de .dev/.pytest_cache.")
        return 0

    elif sub in ("deuda", "deuda-tecnica", "deuda_tecnica"):
        accion = argv[1].lower() if len(argv) > 1 else "informe"
        if accion in ("informe", "verificar", "status"):
            print(informe_deuda())
            return 0
        if accion in ("json", "datos"):
            print(json.dumps(verificar_deuda(), ensure_ascii=False, indent=2))
            return 0
        print(f"Acción de deuda desconocida: {accion} (usar: informe | json)")
        return 1

    elif sub == "limpiar":
        borrado = limpiar_cache_raiz()
        traer_pytest_ini()
        print(f"Limpieza en raíz: {'Borrados rastros' if borrado else 'Sin archivos sueltos'}")
        return 0

    else:
        print(f"Comando desconocido: {sub}")
        mostrar_informe()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
