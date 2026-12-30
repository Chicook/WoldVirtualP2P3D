import sys, json, uuid, hashlib
from datetime import datetime, timezone
from pathlib import Path

_STMPY_DIR = "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/CelebroLC/STMPY"


def _bk():
    """Importa BKLC de forma perezosa para evitar importaciones circulares."""
    if _STMPY_DIR not in sys.path:
        sys.path.insert(0, _STMPY_DIR)
    import BKLC  # type: ignore
    return BKLC


def generar(sesion_uuid="bklc-inventario"):
    """Genera un bloque en la blockchain con el resumen de la carpeta de sesion
    y escribe un articulo .md detallado del codigo. Devuelve un diccionario con
    los resultados."""
    BKLC = _bk()
    raiz_proyecto = BKLC.NeuronaPrincipal.ArChivosLC._raiz_proyecto()
    carpeta_sesion = (raiz_proyecto / "VersionDesesion" / "CONTRRF" / "RFC"
                     / "CONTRUCCION" / "CelebroLC"
                     / f"EnTreNamientoLC_{sesion_uuid}")
    json_path = carpeta_sesion / "ArChivosLC.json"

    # Cargar o generar el inventario
    if not json_path.exists():
        json_path = BKLC.NeuronaPrincipal.ArChivosLC.generar_json(
            None, sesion_uuid, calcular_sha256=True)
        json_path = Path(json_path)
    inventario = json.loads(json_path.read_text(encoding="utf-8"))

    # Resumen por directorio principal
    directorios = ["VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev",
                   "VersionDesesion/CONTRRF/RFC/CONTRUCCION/CelebroLC",
                   "VersionDesesion/CONTRRF/RFC/CONTRUCCION/Refactorizacion",
                   "VersionDesesion/CONTRRF/RFC/CONTRUCCION/STM_RFC",
                   "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD",
                   "VersionDesesion/SistemaPrincipal/PRY/Archivo"]
    resumen_dirs = {}
    for d in directorios:
        cnt = sum(1 for a in inventario["archivos"] if a["ruta"].startswith(d))
        langs = {}
        for a in inventario["archivos"]:
            if a["ruta"].startswith(d):
                langs[a["lenguaje"]] = langs.get(a["lenguaje"], 0) + 1
        resumen_dirs[d] = {"total": cnt, "lenguajes": langs}

    # Crear bloque en la blockchain
    bc = BKLC.BlockchainSTM()
    cadena_path = carpeta_sesion / "cadena_ArChivosLC.json"
    if cadena_path.exists():
        try:
            bc.cargar(cadena_path)
        except Exception:
            pass
    datos_bloque = {
        "tipo": "ArChivosLC",
        "modulo": "ArChivosLC",
        "uuid_sesion": sesion_uuid,
        "carpeta": str(carpeta_sesion),
        "json": str(json_path),
        "resumen_lenguajes": inventario["resumen_lenguajes"],
        "total_archivos": len(inventario["archivos"]),
        "directorios": resumen_dirs,
        "generado_utc": inventario["generado_utc"],
        "excluidos_carpetas": inventario["excluidos_carpetas"],
    }
    bloque = bc.cadena.agregar_bloque(datos_bloque)
    carpeta_sesion.mkdir(parents=True, exist_ok=True)
    bc.guardar(cadena_path)

    # Generar el .md con el articulo detallado
    md_path = carpeta_sesion / f"ARTICULO_ArChivosLC_{sesion_uuid}.md"

    nombres_cortos = {
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev": ".dev",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/CelebroLC": "CelebroLC",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/Refactorizacion": "Refactorizacion",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/STM_RFC": "STM_RFC",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD": "TLLDCD",
        "VersionDesesion/SistemaPrincipal/PRY/Archivo": "SistemaPrincipal/PRY/Archivo",
    }

    descripcion_dirs = {
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev": "Entorno de desarrollo y copias de trabajo. Contiene variantes del sistema (fix-ipc, stm_bkch) usadas para pruebas de integracion de procesos (IPC).",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/CelebroLC": "Nucleo del sistema neuronal. Contiene BKLC.py (blockchain local, neurona principal, subsistemas), stm1 (10 bloques iniciales), stm2 (bloques auxiliares) y la carpeta de sesion EnTreNamientoLC.",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/Refactorizacion": "Version refactorizada del sistema. Contiene src/LC_STM (red neuronal RF_SL, RFSL), src/STM_DOC (documentacion modular), src/VSC# (visor 3D).",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/STM_RFC": "Sistema de gestion de archivos y modelos. Contiene STM_RFPRMN (gestion, descarga, fragmentos, analisis, modelos, pesos, calidad, comentarios).",
        "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD": "Visor 3D de escritorio (C# / WPF). Contiene el visor 3D, herramientas, chat, tuneles SSH, actualizador, tests.",
        "VersionDesesion/SistemaPrincipal/PRY/Archivo": "Archivo principal del proyecto. Contiene Comunidad, DocPrincipal, y copias de seguridad (WoldVirtualP2P3D).",
    }

    articulo = []
    articulo.append("# ArChivosLC - Inventario y Analisis del Codigo del Proyecto")
    articulo.append("")
    articulo.append(f"**UUID de sesion:** `{sesion_uuid}`")
    articulo.append(f"**Generado (UTC):** {inventario['generado_utc']}")
    articulo.append(f"**Raiz analizada:** `{inventario['raiz']}`")
    articulo.append(f"**Total de archivos de codigo:** {len(inventario['archivos'])}")
    articulo.append("")
    articulo.append("## Resumen por lenguaje")
    articulo.append("")
    articulo.append("| Lenguaje | Archivos |")
    articulo.append("|----------|----------|")
    for lang, cnt in inventario["resumen_lenguajes"].items():
        articulo.append(f"| {lang} | {cnt} |")
    articulo.append("")
    articulo.append("## Carpetas excluidas")
    articulo.append("")
    articulo.append(", ".join(inventario["excluidos_carpetas"]))
    articulo.append("")
    articulo.append("## Analisis por directorio")
    articulo.append("")
    for d in directorios:
        info = resumen_dirs[d]
        articulo.append(f"### {nombres_cortos[d]}")
        articulo.append(f"_Ruta: `{d}`_")
        articulo.append("")
        articulo.append(descripcion_dirs.get(d, ""))
        articulo.append("")
        articulo.append(f"- Archivos de codigo: {info['total']}")
        for lang, cnt in info["lenguajes"].items():
            articulo.append(f"  - {lang}: {cnt}")
        articulo.append("")

    articulo.append("## Descripcion del sistema BKLC")
    articulo.append("")
    articulo.append("BKLC (Blockchain Local) es el nucleo del sistema. Define:")
    articulo.append("")
    articulo.append("- **CadenaBlockchain**: cadena de bloques SHA-256 enlazados por hash, con bloque genesis.")
    articulo.append("- **BlockchainSTM**: cadena principal que carga los 10 modulos de stm1 (BLK1STM1..BLK10STM1), cada uno con su descripcion, uso y hash propio.")
    articulo.append("- **NeuronaPrincipal**: neurona artificial con vector de entrada, pesos, entrenamiento 50/50 CPU/GPU, y subsistemas.")
    articulo.append("- **ArChivosLC**: inventario de archivos de codigo del proyecto (este documento).")
    articulo.append("- **CicloInforme**: convierte INFO_<uuid>.md en pesos neuronales y genera CICLO_<uuid>.py.")
    articulo.append("- **Documentacion**: genera INFO_<uuid>.md con la definicion del codigo en espanol e ingles.")
    articulo.append("")

    articulo.append("## Subsistemas de NeuronaPrincipal")
    articulo.append("")
    articulo.append("1. **Neurona principal**: vector, pesos, entrenamiento, salida.")
    articulo.append("2. **PesosNeuronalesSTMLC**: envio de pesos a la cadena.")
    articulo.append("3. **CicloInforme**: conversion de .md a pesos y generacion de CICLO_<uuid>.py.")
    articulo.append("4. **Documentacion**: generacion de INFO_<uuid>.md.")
    articulo.append("5. **ArChivosLC**: inventario de archivos de codigo (este).")
    articulo.append("")

    articulo.append("## Registro en blockchain")
    articulo.append("")
    articulo.append(f"- Bloque creado: indice {bloque.indice}")
    articulo.append(f"- Hash del bloque: `{bloque.hash}`")
    articulo.append(f"- Hash previo: `{bloque.hash_previo}`")
    articulo.append(f"- Cadena guardada en: `{cadena_path}`")
    articulo.append(f"- Validez de la cadena: {bc.validar()}")
    articulo.append("")

    articulo.append("## Archivos de codigo registrados (muestra)")
    articulo.append("")
    articulo.append("Primeros 20 archivos del inventario:")
    articulo.append("")
    for a in inventario["archivos"][:20]:
        articulo.append(f"- `{a['ruta']}` ({a['lenguaje']}, {a['bytes']} bytes)")
    articulo.append("")

    articulo.append("---")
    articulo.append("")
    articulo.append("Fin del articulo / End of article")

    md_path.write_text("\n".join(articulo), encoding="utf-8")
    return {
        "bloque": bloque.indice,
        "hash": bloque.hash,
        "cadena": str(cadena_path),
        "articulo": str(md_path),
        "total_archivos": len(inventario["archivos"]),
    }


if __name__ == "__main__":
    resultado = generar()
    print("Bloque creado:", resultado["bloque"], resultado["hash"][:16])
    print("Cadena:", resultado["cadena"])
    print("Articulo:", resultado["articulo"])
    print("Total archivos:", resultado["total_archivos"])