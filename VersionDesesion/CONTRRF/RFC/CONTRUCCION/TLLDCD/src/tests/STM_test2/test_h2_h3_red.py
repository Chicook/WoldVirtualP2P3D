"""Tests para arnés H2 y resolución de red LAN H3 (Issue #1).

Verifica que el endpoint de red se propague de extremo a extremo sin fijar 8911
y que la extracción de runtime valide hashes SHA-256 e impida zip slip.
"""
from __future__ import annotations

import re
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[2]


def test_red_gd_propaga_puerto_dinamico():
    """Red.gd debe usar el puerto resuelto en resolver_url_ws y respetar --port (H3)."""
    red_gd = SRC_DIR / "MTBGT" / "WoldVirtualP2P3D" / "gdscrip" / "Red.gd"
    assert red_gd.is_file(), "Red.gd no encontrado"
    contenido = red_gd.read_text(encoding="utf-8")

    # resolver_url_ws debe aceptar port y no ignorarlo
    assert "resolver_url_ws(host: String, port: int" in contenido
    assert "final_port := port if (port > 0 and port <= 65535) else PUERTO_WS" in contenido
    assert 'url = "ws://%s:%d" % [h, final_port]' in contenido

    # --force-host debe respetar cli_port
    assert 'if cli_force_host:' in contenido
    assert 'res["port"] = cli_port' in contenido

    # buscar_host_en_lan debe parsear _WS_ si viene en el beacon
    assert 'var idx_ws := msg.find("_WS_")' in contenido
    assert 'beacon_port = p_sub' in contenido


def test_app_extractor_valida_hashes_e_impide_zip_slip():
    """AppExtractor.cs debe validar SHA-256 del PCK/motor y proteger contra zip slip (H4)."""
    extractor_cs = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas" / "AppExtractor.cs"
    assert extractor_cs.is_file(), "AppExtractor.cs no encontrado"
    contenido = extractor_cs.read_text(encoding="utf-8")

    # Protección contra Zip Slip mediante el confinamiento centralizado de rutas
    assert "RutasSeguras.ResolverEntradaZip" in contenido
    rutas = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "Seguridad" / "Blindaje" / "RutasSeguras.cs"
    assert "CombinarBajoRaiz" in rutas.read_text(encoding="utf-8")

    # Validación de hash SHA-256 en lugar de solo existencia
    assert "CalcularSha256" in contenido
    assert "pck_sha256=" in contenido
    assert "godot_sha256=" in contenido


def test_mainwindow_usa_puerto_dinamico_en_nodos_lan():
    """La clase MainWindow debe propagar el puerto descubierto en la baliza LAN (H3).

    Desde la partición F3 la clase vive en ficheros parciales: los campos en
    MainWindow.xaml.cs y los métodos en MainWindow.*.cs (Red, Mundo, Chat...).
    """
    herra = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas"
    main_cs = herra / "MainWindow.xaml.cs"
    assert main_cs.is_file(), "MainWindow.xaml.cs no encontrado"

    contenido = "\n".join(
        p.read_text(encoding="utf-8") for p in sorted(herra.glob("MainWindow*.cs"))
    )

    assert "_puertosRedLan" in contenido
    assert "_indiceNodoSeleccionado" in contenido
    assert "int puerto = _puertosRedLan.TryGetValue(ip, out int p) ? p : DescubrimientoP2P.PuertoGodot;" in contenido


def test_descubrimiento_p2p_captura_puerto_baliza():
    """DescubrimientoP2P.cs debe capturar el puerto si el beacon incluye _WS_ (H3)."""
    desc_cs = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "Services" / "DescubrimientoP2P.cs"
    assert desc_cs.is_file(), "DescubrimientoP2P.cs no encontrado"
    contenido = desc_cs.read_text(encoding="utf-8")

    assert "public Dictionary<string, int> Puertos" in contenido
    assert 'mensaje.IndexOf("_WS_"' in contenido
    assert "res.Puertos[ip] = puerto;" in contenido


def test_token_invitacion_no_se_imprime_en_logs():
    """Los logs del visor y del motor redactan ?invitacion= antes de imprimir (F2)."""
    visor = SRC_DIR / "VSC#" / "Visor3Ddesarrollo"
    url_sesion = (visor / "RedP2P" / "UrlSesion.cs").read_text(encoding="utf-8")
    assert "public static string RedactarInvitacion(string? url)" in url_sesion

    mundo = (visor / "HerraMientas" / "MainWindow.Mundo.cs").read_text(encoding="utf-8")
    assert "UrlSesion.RedactarInvitacion(peerUrl)" in mundo
    assert "UrlSesion.RedactarInvitacion(userArgs)" in mundo
    assert "(peer-url={peerUrl})" not in mundo
    assert "inyectados: {userArgs}" not in mundo

    hwnd = (visor / "HerraMientas" / "GodotHwndHost.cs").read_text(encoding="utf-8")
    assert "UrlSesion.RedactarInvitacion(args)" in hwnd
    assert "UrlSesion.RedactarInvitacion(_userArgs)" in hwnd

    lanzador = (visor / "VisorLinux" / "Linux" / "LanzadorMundo.cs").read_text(encoding="utf-8")
    assert "UrlSesion.RedactarInvitacion(peerUrl)" in lanzador

    red_gd = (SRC_DIR / "MTBGT" / "WoldVirtualP2P3D" / "gdscrip" / "Red.gd").read_text(encoding="utf-8")
    assert 's.to_lower().find("invitacion=")' in red_gd
    assert 'print("[Red/WS] Args evaluados para resolver rol/host: ", args_log)' in red_gd
