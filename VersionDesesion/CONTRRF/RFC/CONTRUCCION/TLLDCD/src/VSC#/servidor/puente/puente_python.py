#!/usr/bin/env python3
"""Puente Python del servidor C# unificado (VSC#/servidor).

El servidor C# no reimplementa la lógica Python: la invoca aquí en un proceso
aislado, un comando por petición, y recibe una única línea JSON por stdout.

Comandos:
  estado                   Estado efímero de PSNRL (sesión activa, marca, archivos).
  activar                  Marca PSNRL como sesión activa (pesos_efimeros.activar_sesion).
  cerrar                   Vuelca PSNRL a RAM/VRAM, redacta informe .md y lo vacía.
  orquestador-estado       Diagnóstico de mainLCSTM (obtener_diagnostico_orquestador).
  orquestador-capacidades  Capacidades reales de LucIAPuenteComandos.
  orquestador-detectar     Detección de comando RFPRMN sin ejecutar nada.
  orquestador-atender      Ejecuta LucIAPuenteComandos.atender (solo con
                           WVP_PERMITIR_COMANDOS_RFPRMN=1).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

COMANDOS = (
    "estado", "activar", "cerrar",
    "orquestador-estado", "orquestador-capacidades", "orquestador-detectar", "orquestador-atender",
)


def _resolver_src(indicada: str) -> Path:
    if indicada:
        return Path(indicada).resolve()
    actual = Path(__file__).resolve()
    for padre in actual.parents:
        if (padre / "VERSION.json").is_file() and (padre / "STM_BKCH").is_dir():
            return padre
    raise SystemExit("No se localizó la raíz src (usa --src).")


def _emitir(datos: dict, codigo: int = 0) -> int:
    sys.stdout.write(json.dumps(datos, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()
    return codigo


def _comando_psnrl(args, pesos) -> dict:
    psnrl = Path(args.psnrl_dir).resolve() if args.psnrl_dir else None
    informes = Path(args.informes_dir).resolve() if args.informes_dir else None
    if args.comando == "estado":
        d = psnrl if psnrl is not None else pesos.psnrl_por_defecto()
        info = informes if informes is not None else pesos.informes_por_defecto(d)
        archivos = []
        if d.is_dir():
            for ruta in sorted(p for p in d.rglob("*") if p.is_file() and not p.is_symlink()):
                archivos.append({"nombre": ruta.relative_to(d).as_posix(), "bytes": ruta.stat().st_size})
        marca = None
        ruta_marca = d / pesos.MARCA_SESION
        if ruta_marca.is_file():
            try:
                marca = json.loads(ruta_marca.read_text(encoding="utf-8"))
            except Exception as error:  # noqa: BLE001
                marca = {"error": str(error)}
        return {
            "ok": True,
            "psnrl": str(d),
            "informes": str(info),
            "sesion_activa": pesos.sesion_activa(d),
            "sesion_id": str(marca.get("sesion_id", "")) if isinstance(marca, dict) else "",
            "sesion": marca,
            "archivos": archivos,
            "ultimo_envio_ram": pesos.ultimo_envio_ram(),
        }
    if args.comando == "activar":
        if informes is not None:
            os.environ["LUCIA_INFORMES_DIR"] = str(informes)
        resultado = pesos.activar_sesion(psnrl_dir=psnrl, sesion_id=args.sesion_id or "", modelo=args.modelo or "")
        resultado["sesion_activa"] = pesos.sesion_activa(psnrl)
        destino = Path(resultado["psnrl"])
        resultado["informes"] = str(informes if informes is not None else pesos.informes_por_defecto(destino))
        return resultado
    if args.comando == "cerrar":
        extra = None
        if args.extra_json:
            try:
                cargado = json.loads(args.extra_json)
                extra = cargado if isinstance(cargado, dict) else {"valor": cargado}
            except Exception as error:  # noqa: BLE001
                return {"ok": False, "error": f"extra_json inválido: {error}"}
        if informes is not None:
            os.environ["LUCIA_INFORMES_DIR"] = str(informes)
        return pesos.cerrar_sesion_efimera(
            psnrl_dir=psnrl,
            informes_dir=informes,
            motivo=args.motivo or "cierre_sesion",
            sesion_id=args.sesion_id or "",
            extra=extra,
        )
    raise ValueError(f"comando PSNRL desconocido: {args.comando}")


def _comando_orquestador(args, modulo) -> dict:
    if args.comando == "orquestador-estado":
        return {"ok": True, "diagnostico": modulo.obtener_diagnostico_orquestador()}
    puente = modulo.LucIAPuenteComandos()
    if args.comando == "orquestador-capacidades":
        return {"ok": True, "disponible": bool(puente.disponible), "capacidades": puente.capacidades()}
    texto = (args.texto or "").strip()
    if not texto:
        return {"ok": False, "error": "Falta --texto."}
    if args.comando == "orquestador-detectar":
        deteccion = puente.detectar(texto)
        limpia = None
        if deteccion:
            limpia = {clave: (str(valor) if isinstance(valor, Path) else valor) for clave, valor in deteccion.items()}
        return {
            "ok": True,
            "disponible": bool(puente.disponible),
            "deteccion": limpia,
            "constructor": bool(deteccion.get("constructor")) if deteccion else False,
        }
    if args.comando == "orquestador-atender":
        if os.getenv("WVP_PERMITIR_COMANDOS_RFPRMN", "0") != "1":
            return {"ok": False, "error": "Comandos RFPRMN desactivados (WVP_PERMITIR_COMANDOS_RFPRMN != 1)."}
        return {"ok": True, "resultado": puente.atender(texto)}
    raise ValueError(f"comando de orquestador desconocido: {args.comando}")


def main_cli(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Puente Python del servidor C# unificado.")
    parser.add_argument("--src", default="")
    parser.add_argument("comando", choices=COMANDOS)
    parser.add_argument("--psnrl-dir", default="")
    parser.add_argument("--informes-dir", default="")
    parser.add_argument("--sesion-id", default="")
    parser.add_argument("--modelo", default="")
    parser.add_argument("--motivo", default="")
    parser.add_argument("--texto", default="")
    parser.add_argument("--extra-json", default="")
    args = parser.parse_args(argv)
    try:
        src = _resolver_src(args.src)
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))
        if args.comando in ("estado", "activar", "cerrar"):
            from STM_CH.STM_herramientas import pesos_efimeros

            return _emitir(_comando_psnrl(args, pesos_efimeros))
        from STMGNRL.SistemaGeneral import mainLCSTM

        return _emitir(_comando_orquestador(args, mainLCSTM))
    except Exception as error:  # noqa: BLE001 - el servidor siempre recibe JSON
        return _emitir({"ok": False, "error": f"{error.__class__.__name__}: {error}"}, codigo=1)


if __name__ == "__main__":
    raise SystemExit(main_cli())
