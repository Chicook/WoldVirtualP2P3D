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

    # buscar_host_en_lan valida tamaño, prefijo exacto, puertos y alcance LAN
    assert "const BALIZA_MARCA := \"WOLDVIRTUAL_HOST\"" in contenido
    assert "const BALIZA_MAX_BYTES := 128" in contenido
    assert "static func parsear_puerto_ws_baliza(msg: String) -> int:" in contenido
    assert "static func ip_lan_permitida(ip: String) -> bool:" in contenido
    assert "listener.bind(PUERTO_BEACON)" in contenido
    assert "listener.bind(8912)" not in contenido
    assert "pkt.size() > BALIZA_MAX_BYTES" in contenido
    assert "beacon_port > 0 and ip_lan_permitida(sender_ip)" in contenido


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
    assert "TryParsearBaliza" in contenido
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


def test_baliza_lan_anuncia_puerto_api_y_parser_corta_en_guion_bajo():
    """La baliza LAN lleva _WS_ (mundo) y _API_ (API P2P); los parsers no los mezclan (F2)."""
    gdscrip = SRC_DIR / "MTBGT" / "WoldVirtualP2P3D" / "gdscrip"
    chunk = (gdscrip / "ChunkManager.gd").read_text(encoding="utf-8")
    assert "WOLDVIRTUAL_HOST_WS_%d_API_%d" in chunk
    assert "puerto_api_desde_ws" in chunk

    red_gd = (gdscrip / "Red.gd").read_text(encoding="utf-8")
    assert "static func puerto_api_desde_ws(puerto_ws: int) -> int:" in red_gd
    assert "static func puerto_api_local() -> int:" in red_gd
    assert "static func puerto_ws_local() -> int:" in red_gd
    assert 'var corte := resto.find("_")' in red_gd
    assert "var prefijo_api := \"_API_\"" in red_gd

    desc_cs = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "Services" / "DescubrimientoP2P.cs"
    contenido = desc_cs.read_text(encoding="utf-8")
    assert "public Dictionary<string, int> PuertosApi" in contenido
    assert "res.PuertosApi[ip] = puertoApi.Value;" in contenido
    assert "LongitudMaximaBeacon = 128" in contenido
    assert "TryParsearBaliza" in contenido
    assert "EsIpLanPermitida" in contenido
    assert 'MarcaBeacon + "_WS_"' in contenido
    assert '"_API_"' in contenido


def test_chat_lan_usa_puerto_de_instancia_no_8920_fijo():
    """El relay de chat LAN se desplaza con la instancia del anfitrión (F2)."""
    visor = SRC_DIR / "VSC#" / "Visor3Ddesarrollo"
    config = (visor / "RedP2P" / "ConfigRed.cs").read_text(encoding="utf-8")
    assert "public static int PuertoChatDesdePuertoMundo(int puertoMundo)" in config
    assert "public static int PuertoApiDesdePuertoMundo(int puertoMundo)" in config

    for parcial in (
        visor / "HerraMientas" / "MainWindow.Chat.cs",
        visor / "VisorLinux" / "Vistas" / "VentanaPrincipal.Chat.cs",
    ):
        contenido = parcial.read_text(encoding="utf-8")
        assert "ConfigRed.PuertoChatDesdePuertoMundo(puertoMundo)" in contenido
        assert "ws://{host}:8920/chat" not in contenido, f"{parcial.name} sigue fijando 8920"


def test_mainwindow_control_lan_va_a_la_api_no_al_mundo():
    """El plano de control LAN usa HTTP contra la API P2P, no el WebSocket del mundo (F2)."""
    visor = SRC_DIR / "VSC#" / "Visor3Ddesarrollo"
    red_cs = (visor / "HerraMientas" / "MainWindow.Red.cs").read_text(encoding="utf-8")
    contenido = (visor / "HerraMientas" / "MainWindow.xaml.cs").read_text(encoding="utf-8") + red_cs

    assert "_puertosApiRedLan = lan.PuertosApi;" in red_cs
    assert "private string UrlSenalDeDestino(string destino)" in red_cs
    assert "_puertosApiRedLan.TryGetValue(host, out int pa)" in red_cs
    assert "ConfigRed.PuertoApiDesdePuertoMundo(puertoMundo)" in red_cs
    assert 'return $"http://{host}:{puertoApi}";' in red_cs
    assert "ConectarConParAsync(UrlSenalDeDestino(_urlAmigoPendiente))" in red_cs
    assert "private Dictionary<string, int> _puertosApiRedLan" in contenido


def test_ssh_endurecido_y_sin_known_hosts_descartable():
    """F4: los túneles SSH verifican la clave del host y la persisten (sin =no/NUL)."""
    catalogo = (
        SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "RedP2P" / "CatalogoProveedoresTunel.cs"
    ).read_text(encoding="utf-8")
    assert "StrictHostKeyChecking=accept-new" in catalogo
    assert "StrictHostKeyChecking=no" not in catalogo
    assert "UserKnownHostsFile=NUL" not in catalogo
    assert "UserKnownHostsFile=/dev/null" not in catalogo
    assert "PoliticaHostKeySsh = \"accept-new\"" in catalogo
    assert "RutaKnownHostsSsh" in catalogo
    assert "-R 80:127.0.0.1:{{0}}" in catalogo
    assert "-R0:127.0.0.1:{{0}}" in catalogo
    assert "localhost:{{0}}" not in catalogo


def test_portal_publico_se_valida_antes_de_activarlo():
    """#245: la URL pública sólo se activa tras comprobar que sirve el portal."""
    red_cs = (
        SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas" / "MainWindow.Red.cs"
    ).read_text(encoding="utf-8")
    assert "private static async Task<bool> UrlPublicaSirvePortalAsync(string url)" in red_cs
    assert 'html.Contains("Wold Virtual", StringComparison.OrdinalIgnoreCase)' in red_cs
    assert "if (await UrlPublicaSirvePortalAsync(res.Url))" in red_cs
    assert "if (await UrlPublicaSirvePortalAsync(resSsh.Url))" in red_cs
    assert "ActivarTunelWebNodo(res, \"Cloudflare\")" in red_cs
    assert "DetenerProcesoTunel(res.Process)" in red_cs
    assert "internal static async Task<bool> RespondePortalHttpAsync(string url, CancellationToken token)" in red_cs
    assert "internal static (bool Cambio, bool SoyNuevoAnfitrion, string NuevoHost) EvaluarMigracionHost(" in red_cs
    assert "internal static string ConstruirEnlaceInvitacion(string baseUrl, string? hostSesionUrl, string? token)" in red_cs


def test_tuneles_estables_renovacion_y_vigilancia_de_salud():
    """Estabilidad: renovación por vida máxima, watchdog de salud, backoff y cuarentena."""
    base = SRC_DIR / "VSC#" / "Visor3Ddesarrollo"
    manager = (base / "RedP2P" / "P2PTunnelManager.cs").read_text(encoding="utf-8")
    assert 'Motivo: "limite-tiempo"' in manager
    assert "_rotador.DebeRenovar(cand.Clave, inicioSesion)" in manager
    assert "forzarClave = cand.Clave" in manager
    assert "File.Move(temporal, target, overwrite: true)" in manager
    red_cs = (base / "HerraMientas" / "MainWindow.Red.cs").read_text(encoding="utf-8")
    assert "VigilarSaludTunelWebNodoAsync" in red_cs
    assert "SaludTunelIntervaloSeg = 20" in red_cs
    assert "EsperaReconexionTunelWebNodo" in red_cs
    assert "_rotadorTunelWebNodo.EnCuarentena" in red_cs
    assert "_rotadorTunelWebNodo.PonerEnCuarentena" in red_cs
    assert "CancelarVigilanciaSaludTunelWebNodo" in red_cs
