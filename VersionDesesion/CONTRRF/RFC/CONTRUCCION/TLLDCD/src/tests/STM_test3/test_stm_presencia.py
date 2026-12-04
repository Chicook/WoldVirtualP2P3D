"""STM_PRESENCIA · nucleo de prueba de presencia zero-trust.

Cubre punto a punto la revision del PR #174 (request changes) sobre el
prototipo de presencia: nonce CSPRNG >=128 bits (el prototipo truncaba un
UUID a 32), ventana de validez temporal, anti-replay, vinculo clave<->peer y
validacion de emisor/testigo en el flujo de aceptacion. Es la especificacion
ejecutable que el port a C#/GDScript debe reproducir.
"""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

SRC_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SRC_DIR))

from STM_HRTS.STM_PRESENCIA import (  # noqa: E402
    CacheAntiReplay,
    PruebaPresencia,
    ReclamoPresencia,
    RegistroIdentidad,
    aceptar_prueba,
    crear_reclamo,
    firmar_reclamo,
    generar_nonce,
    nonce_bien_formado,
    verificar_firma,
)
from STM_HRTS.STM_PRESENCIA.modelo import (  # noqa: E402
    base64_a_firma,
    firma_a_base64,
)
from STM_HRTS.STM_PRESENCIA.prueba import (  # noqa: E402
    ACEPTADA,
    RECHAZADA_EMPAREJAMIENTO_DEGENERADO,
    RECHAZADA_FIRMA_EMISOR,
    RECHAZADA_FIRMA_TESTIGO,
    RECHAZADA_FUERA_DE_VENTANA,
    RECHAZADA_IDENTIDAD_DESCONOCIDA,
    RECHAZADA_INTERNA,
    RECHAZADA_NONCE_DEBIL,
    RECHAZADA_REPLAY,
)

AHORA = 1_700_000_000
CHUNK = "embossed_0_0"
POS = (12.345, 0.0, -7.89)


@pytest.fixture()
def claves():
    emisor = Ed25519PrivateKey.generate()
    testigo = Ed25519PrivateKey.generate()
    intruso = Ed25519PrivateKey.generate()
    return emisor, testigo, intruso


@pytest.fixture()
def registro(claves):
    emisor, testigo, _ = claves
    r = RegistroIdentidad()
    r.registrar("peer-emisor", emisor.public_key())
    r.registrar("peer-testigo", testigo.public_key())
    return r


def _reclamo(nonce=None, timestamp=AHORA, testigo="peer-testigo"):
    return crear_reclamo(
        "peer-emisor", testigo, CHUNK, POS, ahora=timestamp, nonce=nonce
    )


def _prueba(claves, reclamo=None):
    emisor, testigo, _ = claves
    reclamo = reclamo or _reclamo()
    return PruebaPresencia(
        reclamo=reclamo,
        firma_emisor=firmar_reclamo(reclamo, emisor),
        firma_testigo=firmar_reclamo(reclamo, testigo),
    )


def _aceptar(prueba, registro, cache=None, ahora=AHORA, ventana=120):
    return aceptar_prueba(
        prueba, registro, cache if cache is not None else CacheAntiReplay(),
        ahora=ahora, ventana_segundos=ventana,
    )


# --- nonces -----------------------------------------------------------------


class TestNonces:
    def test_nonce_cumple_128_bits_hex(self):
        nonce = generar_nonce()
        assert len(nonce) == 32
        assert nonce_bien_formado(nonce)

    def test_nonces_distintos_en_serie(self):
        vistos = {generar_nonce() for _ in range(1000)}
        assert len(vistos) == 1000

    def test_nonce_prototipo_32_bits_rechazado(self):
        # El patron del codigo revisado: Guid.NewGuid().ToString("N")[..8]
        assert not nonce_bien_formado("a1b2c3d4")

    def test_nonce_no_hex_rechazado(self):
        assert not nonce_bien_formado("z" * 32)
        assert not nonce_bien_formado("")
        assert not nonce_bien_formado(None)
        assert not nonce_bien_formado(1234567890123456)

    def test_nonce_mayor_de_128_bits_aceptado(self):
        assert nonce_bien_formado("ab" * 24)  # 192 bits sigue siendo valido


# --- creacion del reclamo ----------------------------------------------------


class TestCreacionReclamo:
    def test_reclamo_redondea_posicion_a_2_decimales(self):
        reclamo = _reclamo()
        assert reclamo.x == 12.35
        assert reclamo.z == -7.89

    def test_emisor_testigo_vacios_lanzan(self):
        with pytest.raises(ValueError):
            crear_reclamo("", "peer-testigo", CHUNK, POS, ahora=AHORA)
        with pytest.raises(ValueError):
            crear_reclamo("peer-emisor", "", CHUNK, POS, ahora=AHORA)

    def test_emisor_igual_testigo_lanza(self):
        with pytest.raises(ValueError):
            crear_reclamo("peer-x", "peer-x", CHUNK, POS, ahora=AHORA)


# --- firma y verificacion ----------------------------------------------------


class TestFirma:
    def test_firma_valida_verifica(self, claves):
        emisor, _, _ = claves
        reclamo = _reclamo()
        firma = firmar_reclamo(reclamo, emisor)
        assert verificar_firma(reclamo, firma, emisor.public_key())

    def test_claim_manipulado_tras_firmar_no_verifica(self, claves):
        emisor, _, _ = claves
        reclamo = _reclamo()
        firma = firmar_reclamo(reclamo, emisor)
        manipulado = reclamo.__class__(**{**reclamo.__dict__, "chunk": "otro_chunk"})
        assert not verificar_firma(manipulado, firma, emisor.public_key())

    def test_firma_verificada_con_clave_ajena_no_valida(self, claves):
        emisor, _, intruso = claves
        reclamo = _reclamo()
        firma = firmar_reclamo(reclamo, emisor)
        assert not verificar_firma(reclamo, firma, intruso.public_key())

    def test_firma_mal_formada_no_lanza(self, claves):
        emisor, _, _ = claves
        reclamo = _reclamo()
        assert not verificar_firma(reclamo, "!!!no-base64!!!", emisor.public_key())
        assert not verificar_firma(reclamo, "", emisor.public_key())

    def test_serializacion_canonica_es_determinista(self):
        r1 = _reclamo(nonce="ab" * 16)
        r2 = _reclamo(nonce="ab" * 16)
        assert r1.serializar_canonico() == r2.serializar_canonico()
        assert r1.digerir() == r2.digerir()


# --- flujo de aceptacion: cada garantia de la review -------------------------


class TestAceptacion:
    def test_prueba_valida_aceptada(self, claves, registro):
        r = _aceptar(_prueba(claves), registro)
        assert r.aceptada and r.motivo == ACEPTADA

    def test_replay_rechazado(self, claves, registro):
        prueba = _prueba(claves)
        cache = CacheAntiReplay()
        assert _aceptar(prueba, registro, cache).aceptada
        r = _aceptar(prueba, registro, cache)
        assert not r.aceptada and r.motivo == RECHAZADA_REPLAY

    def test_replay_concurrente_solo_se_acepta_una_vez(self, claves, registro):
        prueba = _prueba(claves)
        cache = CacheAntiReplay()
        participantes = 16
        barrera = Barrier(participantes)

        def aceptar(_):
            barrera.wait(timeout=10)
            return _aceptar(prueba, registro, cache)

        with ThreadPoolExecutor(max_workers=participantes) as pool:
            resultados = list(pool.map(aceptar, range(participantes)))

        assert sum(r.aceptada for r in resultados) == 1
        assert sum(r.motivo == RECHAZADA_REPLAY for r in resultados) == participantes - 1
        assert len(cache) == 1

    def test_replay_rechazado_dentro_de_ventana_aunque_ttl_sea_corto(self, claves, registro):
        prueba = _prueba(claves)
        cache = CacheAntiReplay(ttl_segundos=1)
        assert _aceptar(prueba, registro, cache).aceptada
        r = _aceptar(prueba, registro, cache, ahora=AHORA + 120)
        assert not r.aceptada and r.motivo == RECHAZADA_REPLAY

    def test_nonce_distinto_mismo_par_aceptado(self, claves, registro):
        cache = CacheAntiReplay()
        p1 = _prueba(claves, _reclamo(nonce="11" * 16))
        p2 = _prueba(claves, _reclamo(nonce="22" * 16))
        assert _aceptar(p1, registro, cache).aceptada
        assert _aceptar(p2, registro, cache).aceptada

    def test_nonce_debil_rechazado_antes_de_firmas(self, claves, registro):
        prueba = _prueba(claves, _reclamo(nonce="a1b2c3d4"))
        r = _aceptar(prueba, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_NONCE_DEBIL

    def test_claim_pasado_fuera_de_ventana_rechazado(self, claves, registro):
        prueba = _prueba(claves, _reclamo(timestamp=AHORA - 10_000))
        r = _aceptar(prueba, registro, ahora=AHORA)
        assert not r.aceptada and r.motivo == RECHAZADA_FUERA_DE_VENTANA

    def test_claim_futuro_fuera_de_ventana_rechazado(self, claves, registro):
        prueba = _prueba(claves, _reclamo(timestamp=AHORA + 10_000))
        r = _aceptar(prueba, registro, ahora=AHORA)
        assert not r.aceptada and r.motivo == RECHAZADA_FUERA_DE_VENTANA

    def test_claim_dentro_de_ventana_aceptado(self, claves, registro):
        prueba = _prueba(claves, _reclamo(timestamp=AHORA - 119))
        r = _aceptar(prueba, registro, ahora=AHORA)
        assert r.aceptada

    def test_ventana_configurable(self, claves, registro):
        prueba = _prueba(claves, _reclamo(timestamp=AHORA - 300))
        assert _aceptar(prueba, registro, ventana=301).aceptada
        r = _aceptar(_prueba(claves, _reclamo(nonce="33" * 16, timestamp=AHORA - 300)),
                     registro, ventana=120)
        assert not r.aceptada and r.motivo == RECHAZADA_FUERA_DE_VENTANA

    def test_identidad_desconocida_rechazada(self, claves, registro):
        desconocida = _prueba(claves, _reclamo(testigo="peer-fantasma"))
        r = _aceptar(desconocida, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_IDENTIDAD_DESCONOCIDA

    def test_emisor_igual_testigo_rechazado(self, claves, registro):
        # crear_reclamo ya lanza; el rechazo en aceptar_prueba es la defensa
        # para pruebas que lleguen de la red construidas a mano.
        registro.registrar("peer-yo", claves[0].public_key())
        reclamo = ReclamoPresencia(
            emisor="peer-yo", testigo="peer-yo", chunk=CHUNK,
            x=0.0, y=0.0, z=0.0, timestamp=AHORA, nonce="44" * 16,
        )
        prueba = PruebaPresencia(
            reclamo=reclamo,
            firma_emisor=firmar_reclamo(reclamo, claves[0]),
            firma_testigo=firmar_reclamo(reclamo, claves[0]),
        )
        r = _aceptar(prueba, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_EMPAREJAMIENTO_DEGENERADO

    def test_firma_testigo_con_clave_del_emisor_rechazada(self, claves, registro):
        emisor, _, _ = claves
        reclamo = _reclamo()
        prueba = PruebaPresencia(
            reclamo=reclamo,
            firma_emisor=firmar_reclamo(reclamo, emisor),
            firma_testigo=firmar_reclamo(reclamo, emisor),
        )
        r = _aceptar(prueba, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_FIRMA_TESTIGO

    def test_clave_ajena_valida_criptograficamente_rechazada(self, claves, registro):
        # Firma perfectamente valida... pero de una clave que no esta
        # registrada para el emisor del claim: sin vinculo no hay atribucion.
        _, _, intruso = claves
        reclamo = _reclamo()
        prueba = PruebaPresencia(
            reclamo=reclamo,
            firma_emisor=firmar_reclamo(reclamo, intruso),
            firma_testigo=firmar_reclamo(reclamo, claves[1]),
        )
        r = _aceptar(prueba, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_FIRMA_EMISOR

    def test_claim_tocado_rechazado(self, claves, registro):
        prueba = _prueba(claves)
        tocado = PruebaPresencia(
            reclamo=prueba.reclamo.__class__(
                **{**prueba.reclamo.__dict__, "x": 99.99}
            ),
            firma_emisor=prueba.firma_emisor,
            firma_testigo=prueba.firma_testigo,
        )
        r = _aceptar(tocado, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_FIRMA_EMISOR

    def test_excepcion_interna_fail_closed(self, claves, registro, monkeypatch):
        prueba = _prueba(claves)
        monkeypatch.setattr(
            "STM_HRTS.STM_PRESENCIA.prueba.verificar_firma",
            lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")),
        )
        r = _aceptar(prueba, registro)
        assert not r.aceptada and r.motivo == RECHAZADA_INTERNA
        assert len(registro) == 2  # la cache no se toco, el registro tampoco


# --- registro de identidades --------------------------------------------------


class TestRegistroIdentidad:
    def test_rebinding_con_otra_clave_lanza(self, claves, registro):
        with pytest.raises(ValueError):
            registro.registrar("peer-emisor", Ed25519PrivateKey.generate().public_key())

    def test_reregistro_misma_clave_idempotente(self, claves, registro):
        emisor, _, _ = claves
        registro.registrar("peer-emisor", emisor.public_key())
        assert registro.contiene("peer-emisor")

    def test_peer_id_vacio_lanza(self):
        with pytest.raises(ValueError):
            RegistroIdentidad().registrar("  ", Ed25519PrivateKey.generate().public_key())


# --- anti-replay ----------------------------------------------------------------


class TestAntiReplay:
    def test_nonce_caducado_puede_reaparecer(self):
        cache = CacheAntiReplay(ttl_segundos=60)
        cache.marcar("nonce-viejo", ahora=1000)
        assert cache.contiene("nonce-viejo", ahora=1059)
        assert not cache.contiene("nonce-viejo", ahora=1061)

    def test_ttl_positivo_obligatorio(self):
        with pytest.raises(ValueError):
            CacheAntiReplay(ttl_segundos=0)


# --- puerta (evidencia reproducible del subcomando) ------------------------------


class TestPuerta:
    def test_puerta_abierta(self):
        resultado = subprocess.run(
            [sys.executable, "-m", "STM_HRTS.STM_PRESENCIA", "puerta"],
            cwd=SRC_DIR, capture_output=True, text=True, timeout=120,
        )
        assert resultado.returncode == 0, resultado.stdout + resultado.stderr
        assert "PUERTA: ABIERTA" in resultado.stdout

    def test_firma_base64_redonda(self, claves):
        emisor, _, _ = claves
        reclamo = _reclamo()
        b64 = firmar_reclamo(reclamo, emisor)
        assert base64_a_firma(b64)  # round-trip base64 sin excepcion
        assert firma_a_base64(base64_a_firma(b64)) == b64
