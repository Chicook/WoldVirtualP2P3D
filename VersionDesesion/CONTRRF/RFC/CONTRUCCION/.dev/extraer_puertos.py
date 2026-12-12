"""Extrae metodos por balance de llaves y diffea pares (nuestro bloque vs partial base)."""
from __future__ import annotations

import difflib
import re
from pathlib import Path

DEV = Path(__file__).resolve().parent
HM = DEV.parent / "TLLDCD" / "src" / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas"
BLOQUE = DEV / "_mw_bloque_ours.cs"

RED = HM / "MainWindow.Red.cs"
MUNDO = HM / "MainWindow.Mundo.cs"
CHAT = HM / "MainWindow.Chat.cs"


def extraer_metodo(texto: str, firma: str) -> str | None:
    """Devuelve el texto del metodo cuya firma contiene `firma`, por balance de llaves."""
    idx = texto.find(firma)
    while idx != -1:
        inicio = texto.rfind("\n", 0, idx) + 1
        abre = texto.find("{", idx)
        if abre == -1:
            return None
        profundidad = 0
        for i in range(abre, len(texto)):
            c = texto[i]
            if c == "{":
                profundidad += 1
            elif c == "}":
                profundidad -= 1
                if profundidad == 0:
                    return texto[inicio:i + 1] + "\n"
        return None
    return None


def diff_metodo(nombre: str, nuestro: str | None, base: str | None) -> str:
    if nuestro is None and base is None:
        return f"\n===== {nombre}: NO ENCONTRADO EN NINGUNO =====\n"
    if nuestro is None:
        return f"\n===== {nombre}: SOLO EN BASE =====\n"
    if base is None:
        return f"\n===== {nombre}: SOLO EN NUESTRO (metodo nuevo, hay que añadirlo) =====\n"
    d = list(difflib.unified_diff(
        base.splitlines(), nuestro.splitlines(),
        fromfile=f"BASE/{nombre}", tofile=f"NUESTRO/{nombre}", lineterm=""))
    if not d:
        return f"\n===== {nombre}: IDENTICO =====\n"
    return "\n" + "\n".join(d) + "\n"


bloque = BLOQUE.read_text(encoding="utf-8")
red = RED.read_text(encoding="utf-8")
mundo = MUNDO.read_text(encoding="utf-8")
chat = CHAT.read_text(encoding="utf-8")

PARES: list[tuple[str, str, str, str]] = [
    ("IniciarGodotMain", "private void IniciarGodotMain", mundo, "private void IniciarGodotMain"),
    ("ReiniciarMotor3D", "private void ReiniciarMotor3D", mundo, "private void ReiniciarMotor3D"),
    ("MostrarDireccionAnfitrion", "private void MostrarDireccionAnfitrion", red, "private void MostrarDireccionAnfitrion"),
    ("MostrarEnlacePublico", "private void MostrarEnlacePublico(string url)", red, "private void MostrarEnlacePublico(string url)"),
    ("GuardarP2PSessionConfig", "private void GuardarP2PSessionConfig", red, "private void GuardarP2PSessionConfig"),
    ("IniciarP2P", "private async void IniciarP2P", red, "private async void IniciarP2P"),
    ("IniciarChatSesion", "private void IniciarChatSesion", chat, "private void IniciarChatSesion"),
    ("DetenerChatSesion", "private void DetenerChatSesion", chat, "private void DetenerChatSesion"),
    ("ActualizarBotonChat", "private void ActualizarBotonChat", chat, "private void ActualizarBotonChat"),
    ("OnCopiarUrlP2PClicked", "private void OnCopiarUrlP2PClicked", red, "private void OnCopiarUrlP2PClicked"),
    ("OnWebNodoClicked", "private async void OnWebNodoClicked", red, "private async void OnWebNodoClicked"),
    ("EstablecerTunelEfimeroAsync", "private async Task EstablecerTunelEfimeroAsync", red, "private async Task EstablecerTunelEfimeroAsync"),
    ("EstablecerTunelEfimeroCoreAsync", "private async Task EstablecerTunelEfimeroCoreAsync", red, "private async Task EstablecerTunelEfimeroCoreAsync"),
    ("DetenerTunelWebNodo", "private void DetenerTunelWebNodo", red, "private void DetenerTunelWebNodo"),
    ("TryRunProcessTunnelAsync", "EphemeralTunnelResult?> TryRunProcessTunnelAsync", red, "EphemeralTunnelResult?> TryRunProcessTunnelAsync"),
    ("BuscarODescargarCloudflaredAsync", "private async Task<string?> BuscarODescargarCloudflaredAsync", red, "private async Task<string?> BuscarODescargarCloudflaredAsync"),
    ("PollSolicitudValidacionTunel", "private void PollSolicitudValidacionTunel", red, "private void PollSolicitudValidacionTunel"),
    ("PollIpcDao", "private void PollIpcDao", red, "private void PollIpcDao"),
    ("ConectarOficinaAsync", "private async Task ConectarOficinaAsync", red, "private async Task ConectarOficinaAsync"),
    ("EscribirResultadoValidacion", "private void EscribirResultadoValidacion", red, "private void EscribirResultadoValidacion"),
    ("VigilarCaidaTunel", "private void VigilarCaidaTunel", red, "private void VigilarCaidaTunel"),
    ("ReiniciarConexionAsync", "private async Task ReiniciarConexionAsync", red, "private async Task ReiniciarConexionAsync"),
    ("ResumirErrorTunel", "private static string ResumirErrorTunel", red, "private static string ResumirErrorTunel"),
    ("ValidarSesionInternaAsync", "private async Task ValidarSesionInternaAsync", red, "private async Task ValidarSesionInternaAsync"),
    ("ComprobarPuertoLocalActivo", "private static bool ComprobarPuertoLocalActivo", red, "private static bool ComprobarPuertoLocalActivo"),
]

salida: list[str] = []
for nombre, firma_nuestro, fichero_base, firma_base in PARES:
    nuestro = extraer_metodo(bloque, firma_nuestro)
    base = extraer_metodo(fichero_base, firma_base)
    salida.append(diff_metodo(nombre, nuestro, base))

(DEV / "_puertos_diffs.txt").write_text("".join(salida), encoding="utf-8")
print("listo")
