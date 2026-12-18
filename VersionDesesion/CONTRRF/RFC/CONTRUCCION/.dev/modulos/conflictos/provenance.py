"""Auditoría de procedencia, release y alcance de cambios.

El módulo evalúa un manifiesto de evidencias explícito. No consulta la red, no
ejecuta artefactos, no modifica Git y no recibe secretos. Los datos remotos
(Actions/tags/revisiones) deben recolectarse por un canal autenticado externo y
quedar ligados al SHA exacto que se evalúa.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Mapping

VERSION_ESQUEMA = 1
LIMITE_EVIDENCIA_BYTES = 4 * 1024 * 1024
_SHA1 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ALCANCES = frozenset({"calidad_seguridad", "limpieza_duplicados", "deuda_2026_12_16"})
_CAMPOS_SENSIBLES = frozenset({
    "token", "apitoken", "accesstoken", "refreshtoken", "password", "passwd",
    "secret", "secretkey", "privatekey", "apikey", "accesskey", "authorization",
})
_VALOR_SENSIBLE = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{16,})\b"
    r"|(?:api[_-]?key|token|password|secret)\s*[=:]\s*[^\s,;]+",
    re.IGNORECASE,
)


def _es_sha(valor: Any, patron: re.Pattern[str]) -> bool:
    return isinstance(valor, str) and patron.fullmatch(valor) is not None


def _texto(valor: Any) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def _contiene_campo_sensible(valor: Any, profundidad: int = 0) -> bool:
    """Rechaza campos típicos de secretos sin inspeccionar/mostrar sus valores."""
    if profundidad > 32:
        return True
    if isinstance(valor, Mapping):
        for clave, contenido in valor.items():
            if not isinstance(clave, str):
                return True
            normalizada = re.sub(r"[^a-z0-9]", "", clave.lower())
            if normalizada in _CAMPOS_SENSIBLES:
                return True
            if normalizada == "credentialaudit":
                if _contiene_campo_sensible(contenido, profundidad + 1):
                    return True
                continue
            if _contiene_campo_sensible(contenido, profundidad + 1):
                return True
    elif isinstance(valor, list):
        return any(_contiene_campo_sensible(item, profundidad + 1) for item in valor)
    elif isinstance(valor, str):
        return _VALOR_SENSIBLE.search(valor) is not None
    return False


def auditar_evidencia(documento: Mapping[str, Any]) -> Dict[str, Any]:
    """Valida la evidencia de promoción; ante una omisión, devuelve bloqueo.

    El resultado contiene solo códigos y mensajes fijos: nunca copia valores de
    entrada, correos, tokens, claves ni fragmentos de logs a la salida.
    """
    errores: List[str] = []
    aprobadas: List[str] = []

    def comprobar(condicion: bool, codigo: str) -> None:
        (aprobadas if condicion else errores).append(codigo)

    comprobar(type(documento.get("schema_version")) is int
              and documento.get("schema_version") == VERSION_ESQUEMA, "schema_version")
    comprobar(not _contiene_campo_sensible(documento), "sin_campos_de_credencial")
    result_sha = documento.get("result_sha")
    comprobar(_es_sha(result_sha, _SHA1), "result_sha")

    commit = documento.get("commit")
    if not isinstance(commit, Mapping):
        commit = {}
    comprobar(_es_sha(commit.get("sha"), _SHA1) and commit.get("sha") == result_sha,
              "commit_sha_coincide")
    comprobar(_texto(commit.get("author")) and _texto(commit.get("committer"))
              and commit.get("identity_reviewed") is True, "identidad_revisada")
    credenciales = commit.get("credential_audit")
    if not isinstance(credenciales, Mapping):
        credenciales = {}
    comprobar(credenciales.get("exposure_assessed") is True
              and credenciales.get("material_in_report") is False
              and credenciales.get("rotation") in ("completed", "not_required"),
              "credenciales_auditadas_sin_valores")
    historial = commit.get("related_history")
    if not isinstance(historial, Mapping):
        historial = {}
    comprobar(historial.get("same_actor_reviewed") is True
              and historial.get("opencode_paths_reviewed") is True
              and _texto(historial.get("range")), "historial_relacionado_revisado")
    comprobar(commit.get("session_module_absent") is True
              and commit.get("session_import_absent") is True, "loader_session_ausente")

    loader = documento.get("opencode_init")
    if not isinstance(loader, Mapping):
        loader = {}
    decision_loader = loader.get("decision")
    retirado = (decision_loader == "removed" and loader.get("path_absent") is True
                and loader.get("entrypoint_clean") is True)
    reconstruido = (
        decision_loader == "rebuilt" and loader.get("source_reviewed") is True
        and _texto(loader.get("source_ref"))
        and _es_sha(loader.get("artifact_sha256"), _SHA256)
        and loader.get("artifact_sha256") == loader.get("published_sha256")
    )
    comprobar(retirado or reconstruido, "opencode_init_con_procedencia")

    borrados = documento.get("deletions")
    if not isinstance(borrados, Mapping):
        borrados = {}
    rutas = borrados.get("paths")
    if not isinstance(rutas, list):
        rutas = []
    conteo = borrados.get("reported_count")
    verificado = borrados.get("verified_count")
    conteos_ok = (isinstance(conteo, int) and not isinstance(conteo, bool)
                  and isinstance(verificado, int) and not isinstance(verificado, bool)
                  and conteo == verificado == len(rutas))
    comprobar(_es_sha(borrados.get("baseline_commit"), _SHA1)
              and borrados.get("count_reconciled") is True and conteos_ok,
              "conteo_borrados_reconciliado")
    rutas_vistas: set[str] = set()
    hashes_ok = bool(rutas)
    for fila in rutas:
        if not isinstance(fila, Mapping):
            hashes_ok = False
            continue
        ruta = fila.get("path")
        antes = fila.get("deleted_sha256")
        referencia = fila.get("reference_sha256")
        clase = fila.get("classification")
        if (not _texto(ruta) or ruta in rutas_vistas
                or not _es_sha(antes, _SHA256) or not _es_sha(referencia, _SHA256)):
            hashes_ok = False
            continue
        rutas_vistas.add(ruta)
        if clase == "unique_asset":
            hashes_ok = False
        elif clase == "identical":
            hashes_ok = hashes_ok and antes == referencia
        elif clase == "code_divergent":
            hashes_ok = hashes_ok and antes != referencia and fila.get("review_disposition") in {
                "keep_reference", "keep_deleted_variant"
            } if isinstance(fila.get("review_disposition"), str) else False
        else:
            hashes_ok = False
    comprobar(hashes_ok and len(rutas_vistas) == len(rutas), "hashes_borrados_y_unicidad")

    ci = documento.get("ci")
    if not isinstance(ci, Mapping):
        ci = {}
    jobs = ci.get("jobs")
    requeridos = ci.get("required_jobs")
    if not isinstance(jobs, list):
        jobs = []
    if not isinstance(requeridos, list):
        requeridos = []
    por_nombre = {j.get("name"): j for j in jobs if isinstance(j, Mapping) and _texto(j.get("name"))}
    jobs_ok = bool(jobs) and bool(requeridos) and all(
        _texto(nombre) and nombre in por_nombre
        and por_nombre[nombre].get("status") == "completed"
        and por_nombre[nombre].get("conclusion") == "success"
        for nombre in requeridos
    )
    comprobar(type(ci.get("run_id")) is int and ci.get("run_id", 0) > 0
              and ci.get("status") == "completed"
              and ci.get("event") in ("push", "pull_request", "workflow_dispatch")
              and _texto(ci.get("run_url")) and ci.get("head_sha") == result_sha
              and jobs_ok, "ci_remoto_real_en_sha_resultante")

    alcance = documento.get("pr_scope")
    if not isinstance(alcance, Mapping):
        alcance = {}
    archivos = alcance.get("files")
    if not isinstance(archivos, list):
        archivos = []
    alcances = [fila.get("scope") for fila in archivos if isinstance(fila, Mapping)]
    grupos = {alcance for alcance in alcances if isinstance(alcance, str)}
    archivos_ok = bool(archivos) and all(
        isinstance(fila, Mapping) and _texto(fila.get("path"))
        and _texto(fila.get("scope")) and fila.get("scope") in _ALCANCES for fila in archivos
    )
    comprobar(archivos_ok and len(grupos) == 1 and len(alcances) == len(archivos),
              "alcance_pr_separado")

    release = documento.get("release")
    if not isinstance(release, Mapping):
        release = {}
    decision_release = release.get("decision")
    if decision_release == "not_publishing":
        tag_ok = True
    elif decision_release == "publishing":
        artefactos = release.get("artifacts")
        if not isinstance(artefactos, list):
            artefactos = []
        tag_ok = (
            _texto(release.get("tag")) and release.get("tag_previously_exists") is False
            and release.get("tag_target_sha") == result_sha and bool(artefactos)
            and all(isinstance(a, Mapping) and _texto(a.get("name"))
                    and _es_sha(a.get("sha256"), _SHA256)
                    and a.get("sha256") == a.get("published_sha256") for a in artefactos)
        )
    else:
        tag_ok = False
    comprobar(tag_ok, "tag_y_hashes_trazables")

    cadenas = documento.get("chain_counters")
    if not isinstance(cadenas, list):
        cadenas = []
    filas_cadena = [fila for fila in cadenas if isinstance(fila, Mapping)]
    fuentes = {fila.get("source") for fila in filas_cadena if _texto(fila.get("source"))}
    etiquetas = [fila.get("label") for fila in filas_cadena if _texto(fila.get("label"))]
    cadenas_ok = (
        len(cadenas) == 2 and fuentes == {"dao", "rpc_8545"}
        and all(_texto(f.get("label")) and _texto(f.get("data_origin"))
                for f in cadenas if isinstance(f, Mapping))
        and len(etiquetas) == 2 and len(set(etiquetas)) == 2
    )
    comprobar(cadenas_ok, "contadores_blockchain_distinguidos")

    return {
        "schema_version": VERSION_ESQUEMA,
        "result_sha": result_sha if _es_sha(result_sha, _SHA1) else None,
        "aceptado": not errores,
        "comprobaciones_ok": aprobadas,
        "bloqueos": errores,
    }


def leer_y_auditar_evidencia(ruta: Path) -> Dict[str, Any]:
    """Lee un JSON acotado y lo evalúa sin imprimir ni retornar el documento."""
    ruta = Path(ruta)
    try:
        if ruta.stat().st_size > LIMITE_EVIDENCIA_BYTES:
            return {"aceptado": False, "bloqueos": ["evidencia_supera_limite"],
                    "comprobaciones_ok": [], "result_sha": None, "schema_version": VERSION_ESQUEMA}
        documento = json.loads(
            ruta.read_text(encoding="utf-8"), object_pairs_hook=_rechazar_claves_duplicadas
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return {"aceptado": False, "bloqueos": ["evidencia_ilegible"],
                "comprobaciones_ok": [], "result_sha": None, "schema_version": VERSION_ESQUEMA}
    if not isinstance(documento, dict):
        return {"aceptado": False, "bloqueos": ["raiz_json_no_objeto"],
                "comprobaciones_ok": [], "result_sha": None, "schema_version": VERSION_ESQUEMA}
    return auditar_evidencia(documento)


def _rechazar_claves_duplicadas(pares: List[tuple[str, Any]]) -> Dict[str, Any]:
    resultado: Dict[str, Any] = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError("evidencia con claves JSON duplicadas")
        resultado[clave] = valor
    return resultado


def capturar_identidad_commit(repo: Path, revision: str) -> Dict[str, Any]:
    """Lee identidad Git de una revisión local, sin cambiar refs ni exponer parches."""
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", revision):
        raise ValueError("revisión Git con formato inválido")
    proceso = subprocess.run(
        ["git", "-C", str(Path(repo)), "show", "-s", "--format=%H%x00%an%x00%ae%x00%cn%x00%ce", revision],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        timeout=15,
    )
    if proceso.returncode != 0:
        raise ValueError("no se pudo leer la revisión local")
    campos = proceso.stdout.rstrip("\r\n").split("\0")
    if len(campos) != 5 or not _es_sha(campos[0], _SHA1):
        raise ValueError("Git devolvió metadatos de commit incompletos")
    return {
        "sha": campos[0],
        "author": campos[1],
        "author_email": campos[2],
        "committer": campos[3],
        "committer_email": campos[4],
    }


__all__ = [
    "VERSION_ESQUEMA", "LIMITE_EVIDENCIA_BYTES", "auditar_evidencia",
    "leer_y_auditar_evidencia", "capturar_identidad_commit",
]
