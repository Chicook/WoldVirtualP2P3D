"""

voice_engine.py - Motor de Sintesis de Voz Neuronal para LucIA (WoldVirtualP2P3D 2026)
=====================================================================================
Modo de expresion: Voz juvenil, espontanea, dinamica y fresca (estilo chica 18 anos).
Voz oficial: Voz Neuronal LucIA 18 anos (es-ES / Natural / DSP 1.16x / Tono Humano).
- Sintesis primaria: gTTS es-ES (peninsular nativo) + DSP vocal (1.16x + calidez intima de estudio).
- Fallbacks integrados: SAPI OneCore (Laura/Helena) y System.Speech.
- Control en tiempo real: cancel_tts con winmm.dll (MCI) y soporte asincrono en worker.

"""

from __future__ import annotations

import logging
import os
import queue
import subprocess
import tempfile
import threading
import time
from typing import Final, List, Optional, Tuple

from SBSTM.SistemasLC.STM_SBTM_3.voice_helpers import (
    LimpiadorFoneticoLucIA,
    ModuladorExpresivoJuvenil,
    ReproductorMCIWindows,
)

logger = logging.getLogger("lucIA.Voice")

VOZ_OFICIAL: Final[str] = "LucIA-18anos-esES-vocal"
VERSION_VOICE: Final[str] = "2026.4.3"


class VoiceEngine:
    """
    Sintetizador neuronal de voz para LucIA con voz oficial es-ES natural
    y modulacion prosodica adaptativa de estilo juvenil espontaneo (18 anos).
    """

    def __init__(self, voz: str = VOZ_OFICIAL) -> None:
        self.voz: str = voz
        self._cola_voz: queue.Queue[str] = queue.Queue()
        self._detener_evento = threading.Event()
        self._cancelar_actual = threading.Event()
        self._hilo_worker: Optional[threading.Thread] = None
        self.mci = ReproductorMCIWindows()
        self.modulador = ModuladorExpresivoJuvenil()
        self.limpiador = LimpiadorFoneticoLucIA()
        self._gtts_disponible: bool = False
        self._nivel_emocion: float = 0.65
        self._habilitado: bool = True
        self._ultimo_error: str = ""
        self._onecore_token: Optional[str] = self._descubrir_voz_onecore()
        self._onecore_rate: int = 0
        self._procesador_rn = None
        self._inicializar_procesador_rn()
        self._verificar_gtts()
        self._iniciar_worker()

    def _inicializar_procesador_rn(self) -> None:
        try:
            try:
                from LC_STM.red_neuronal.SLRN.procesador_voz_neuronal import get_procesador_voz_neuronal
            except ImportError:
                import sys
                src_dir = os.path.dirname(os.path.dirname(
                    os.path.dirname(os.path.abspath(__file__))))
                if src_dir not in sys.path:
                    sys.path.insert(0, src_dir)
                from LC_STM.red_neuronal.SLRN.procesador_voz_neuronal import get_procesador_voz_neuronal
            self._procesador_rn = get_procesador_voz_neuronal()
            logger.info("Motor de voz conectado con la Red Neuronal de LucIA (SLRN)")
        except Exception as e:
            logger.warning(f"No se pudo enlazar ProcesadorVozNeuronal: {e}")

    def _verificar_gtts(self) -> None:
        try:
            import gtts
            self._gtts_disponible = True
            logger.info(f"Voz oficial configurada: LucIA 18 anos (es-ES / DSP 1.16x)")
        except ImportError:
            self._gtts_disponible = False
            logger.warning("gTTS no detectado, usando fallback local")

    def _iniciar_worker(self) -> None:
        self._hilo_worker = threading.Thread(
            target=self._procesar_cola, daemon=True, name="LucIA-Voice-Worker"
        )
        self._hilo_worker.start()

    def set_emocion(self, nivel: float) -> None:
        """Ajusta la valencia emocional de la prosodia (0.0 a 1.0)."""
        self._nivel_emocion = max(0.0, min(1.0, float(nivel)))

    def limpiar_texto_para_habla(self, texto: str) -> str:
        """Sanitiza markdown, listas y caracteres extraños."""
        return self.limpiador.sanitizar(texto)

    def _sintetizar_oficial_con_timeout(self, chunk: str, segundos: float = 45.0) -> bool:
        """Sintesis oficial con timeout solo en la fase de red/DSP (no en reproduccion)."""
        from SBSTM.SistemasLC.STM_SBTM_3.voice_helpers import sintetizar_oficial_dsp
        caja: List[Optional[str]] = []
        def _run() -> None:
            try:
                caja.append(sintetizar_oficial_dsp(chunk, self._nivel_emocion))
            except Exception as err:
                self._ultimo_error = f"oficial: {type(err).__name__}: {err}"[:200]
                caja.append(None)
        hilo = threading.Thread(target=_run, daemon=True)
        hilo.start()
        hilo.join(timeout=segundos)
        if hilo.is_alive():
            self._ultimo_error = f"oficial: timeout>{segundos:.0f}s en red gTTS"
            return False
        wav = caja[0] if caja else None
        if not wav:
            if not self._ultimo_error:
                self._ultimo_error = "oficial: sintesis vacia"
            return False
        try:
            from pathlib import Path as _P
            import shutil as _sh
            _aud = _P(__file__).resolve().parent.parent.parent / "tests" / "test_voces"
            _aud.mkdir(parents=True, exist_ok=True)
            _sh.copyfile(wav, str(_aud / "ultima_voz_oficial.wav"))
        except Exception:
            pass
        try:
            if self._cancelar_actual.is_set():
                return False
            ok_mci = self.mci.reproducir_wav(wav, self._cancelar_actual, self._detener_evento)
            self._auditar("oficial-DSP", "ok" if ok_mci else "mci-sin-audio")
            if not ok_mci:
                self._ultimo_error = "oficial: MCI no reprodujo (ver voz_audit.log)"
            return bool(ok_mci)
        finally:
            try:
                if os.path.exists(wav):
                    os.remove(wav)
            except Exception:
                pass

    def _auditar(self, backend: str, detalle: str = "") -> None:
        """Registro persistente del backend de voz usado (tests/test_voces/voz_audit.log)."""
        try:
            from pathlib import Path as _P
            _aud = _P(__file__).resolve().parent.parent.parent / "tests" / "test_voces" / "voz_audit.log"
            _aud.parent.mkdir(parents=True, exist_ok=True)
            with open(_aud, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} backend={backend} {detalle[:200]}\n")
        except Exception:
            pass

    @staticmethod
    def _descubrir_voz_onecore() -> Optional[str]:
        """
        Detecta la mejor voz OneCore instalada en el registro de Windows sin librerías externas.
        Preferencia: Laura (femenina juvenil es-ES) > Helena (femenina es-ES) > Pablo (es-ES).
        Retorna el identificador de token (ej. MSTTS_V110_esES_LauraM) o None si falla.
        """
        preferencias = ["laura", "helena", "pablo"]
        try:
            import winreg
            base_key = r"SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_key) as k:
                n_subkeys, _, _ = winreg.QueryInfoKey(k)
                tokens = [winreg.EnumKey(k, i) for i in range(n_subkeys)]
            for pref in preferencias:
                for tok in tokens:
                    if pref in tok.lower():
                        logger.info(f"Voz OneCore seleccionada por registro: {tok}")
                        return tok
            for tok in tokens:
                if "es" in tok.lower() or "span" in tok.lower():
                    return tok
        except Exception as err:
            logger.warning(f"No se pudo consultar registro OneCore: {err}")
        return None

    def _sintetizar_onecore_powershell(self, texto: str) -> bool:
        """Sintetiza audio con Laura/Helena OneCore mediante PowerShell SAPI y reproduce con MCI."""
        if self._cancelar_actual.is_set():
            return False
        tok_id = self._onecore_token or "MSTTS_V110_esES_LauraM"
        temp_fd, temp_path = tempfile.mkstemp(suffix=".wav")
        os.close(temp_fd)
        try:
            f_norm = temp_path.replace("\\", "/")
            t_san = texto.replace("'", "''").replace('"', '`"')
            ps = f"""
$tokId = '{tok_id}'
$v = New-Object -ComObject SAPI.SpVoice
try {{
    $t = New-Object -ComObject SAPI.SpObjectToken
    $t.SetId('HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Speech_OneCore\\Voices\\Tokens\\' + $tokId)
    $v.Voice = $t
}} catch {{}}
$v.Rate = {self._onecore_rate}
$s = New-Object -ComObject SAPI.SpFileStream
$s.Open('{f_norm}', 3, $false)
$v.AudioOutputStream = $s
$v.Speak(@'
{t_san}
'@)
$s.Close()
"""
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if os.path.exists(temp_path) and os.path.getsize(temp_path) > 1000:
                if not self._cancelar_actual.is_set():
                    ok_mci = self.mci.reproducir_wav(temp_path, self._cancelar_actual, self._detener_evento)
                    return bool(ok_mci)
        except Exception as err:
            logger.warning(f"Error OneCore PowerShell: {err}")
        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
        return False

    def _sintetizar_fallback_windows(self, texto_limpio: str) -> bool:
        """Sintetiza con SAPI OneCore (Laura/Helena) via PowerShell y reproduce con MCI."""
        if self._cancelar_actual.is_set():
            return False

        if self._sintetizar_onecore_powershell(texto_limpio):
            return True

        # Ultimo recurso: PowerShell System.Speech (con velocidad normal Rate = 0)
        logger.warning("Usando System.Speech con Rate=0 como ultimo recurso")
        t_esc = texto_limpio.replace("'", "''").replace('"', '`"')
        cmd = [
            "powershell", "-NoProfile", "-NonInteractive", "-Command",
            f"Add-Type -AssemblyName System.Speech; "
            f"$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$synth.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Female, "
            f"[System.Speech.Synthesis.VoiceAge]::Teen); "
            f"$synth.Rate = 0; "
            f"$synth.Speak(@'\n{t_esc}\n'@)"
        ]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=25)
            return True
        except Exception as err:
            logger.warning(f"Error System.Speech final: {err}")
            return False

    def _sintetizar_red_neuronal_local(self, chunk: str) -> bool:
        """Sintetiza mediante la red neuronal de LucIA (SLRN) de forma autonoma."""
        if self._cancelar_actual.is_set() or self._procesador_rn is None:
            return False
        try:
            import soundfile as sf
            res = self._procesador_rn.generar_audio_frase(chunk, self._nivel_emocion)
            if res is None:
                return False
            audio, sr = res
            temp_fd, temp_path = tempfile.mkstemp(suffix=".wav")
            os.close(temp_fd)
            try:
                sf.write(temp_path, audio, sr)
                if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                    if not self._cancelar_actual.is_set():
                        self.mci.reproducir_wav(temp_path, self._cancelar_actual, self._detener_evento)
                        return True
            finally:
                if os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except Exception:
                        pass
        except Exception as ex:
            logger.warning(f"Error en sintesis con red neuronal local: {ex}")
        return False

    def _procesar_mensaje(self, texto_completo: str) -> None:
        if not self._habilitado:
            return
        try:
            self._auditar("inicio", f"gtts={self._gtts_disponible} onecore={bool(self._onecore_token)} rn={bool(self._procesador_rn)} pid={os.getpid()}")
        except Exception:
            pass
        limpio = self.limpiador.sanitizar(texto_completo)
        if not limpio:
            return
        # Voz: sin muletillas; se habla el texto completo por bloques (sin tope).
        humanizado = self.modulador.humanizar_texto(limpio, aplicar_muletillas=False)
        bloques = self.limpiador.segmentar_frases(humanizado, max_chars=300)
        print(f"  [VOZ] sintetizando voz oficial-DSP ({len(bloques)} bloques)...", flush=True)
        exito, backend, motivo_fallo, hablados = False, "ninguno", "", 0
        if self._gtts_disponible and not self._cancelar_actual.is_set():
            exito = True
