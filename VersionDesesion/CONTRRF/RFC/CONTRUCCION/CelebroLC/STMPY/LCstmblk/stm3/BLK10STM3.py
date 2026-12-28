"""
BLK10STM3 - Clasificador afectivo por lexico para LucIA.

Objetivo:
  Clasificar el afecto de un texto sin dependencias externas.
  La valencia queda normalizada en [-1, 1]:
    > 0.15 positiva, < -0.15 negativa, resto neutral.

Eficiencia:
  - El patron de palabras se compila una sola vez.
  - `AnalizadorEmocional` guarda un unico diccionario token -> polaridad.
  - Los tokens y el resultado se guardan en cache LRU. Un texto repetido
    no vuelve a tokenizarse ni a calcularse.
  - El recorrido es una sola pasada, sin buscar el token anterior.

Se puede importar sin ejecutar nada.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, Dict, Final, List, Sequence, Tuple

POSITIVAS: Final[frozenset[str]] = frozenset(
    "alegre feliz contento genial excelente maravilloso amor encanta "
    "gracias bien bueno mejor increible fantastico bravo exito logro "
    "hermoso bonito divertido risa sonrisa esperanza animo"
    .split()
)

NEGATIVAS: Final[frozenset[str]] = frozenset(
    "triste mal malo peor horrible terrible odio enfado rabia miedo "
    "ansiedad preocupado dolor lloro llorar solo soledad cansado "
    "estres frustrado fracaso error problema dificil imposible "
    "odioso decepcion"
    .split()
)

INTENSIFICADORES: Final[frozenset[str]] = frozenset(
    "muy super tan demasiado realmente totalmente".split()
)
NEGADORES: Final[frozenset[str]] = frozenset("no ni nunca jamas tampoco".split())

_PATRON: Final[re.Pattern[str]] = re.compile(r"[a-záéíóúñü]+")


@lru_cache(maxsize=512)
def _tokens_normalizados(texto: str) -> Tuple[str, ...]:
    """Tokeniza un texto ya pasado a minusculas."""
    return tuple(_PATRON.findall(texto))


class AnalizadorEmocional:
    """Clasifica emociones y modula la prosodia con lexico en memoria."""

    def __init__(self) -> None:
        self._lexico: Dict[str, float] = {t: 1.0 for t in POSITIVAS}
        for t in NEGATIVAS:
            self._lexico.setdefault(t, -1.0)
        self._negadores = NEGADORES
        self._intensificadores = INTENSIFICADORES

    def tokenizar(self, texto: str) -> List[str]:
        """Devuelve las palabras normalizadas del texto."""
        return list(_tokens_normalizados((texto or "").lower()))

    @lru_cache(maxsize=512)
    def _evaluar(self, texto: str) -> Tuple[float, str, float]:
        """Calcula valencia, etiqueta y confianza en una sola pasada."""
        toks = _tokens_normalizados(texto)
        if not toks:
            return 0.0, "neutral", 0.0

        pos = neg = 0.0
        negar = False
        intensificar = False
        for t in toks:
            if t in self._negadores:
                negar = True
                intensificar = False
                continue
            if t in self._intensificadores:
                intensificar = True
                continue

            polaridad = self._lexico.get(t)
            if polaridad is None:
                intensificar = False
                continue

            v = polaridad * 1.5 if intensificar else polaridad
            intensificar = False
            if negar:
                v = -v * 0.7
                negar = False
            if v > 0:
                pos += v
            else:
                neg += -v

        total = pos + neg
        if total == 0:
            return 0.0, "neutral", 0.0

        val = round((pos - neg) / max(len(toks), 1) * 2.0, 3)
        val = max(-1.0, min(1.0, val))
        etiqueta = (
            "positiva" if val > 0.15 else ("negativa" if val < -0.15 else "neutral")
        )
        conf = round(min(1.0, total / max(len(toks), 1)), 3)
        return val, etiqueta, conf

    def analizar(self, texto: str) -> Dict[str, Any]:
        """Clasifica el afecto del texto. Latencia objetivo < 5 ms."""
        val, etiqueta, conf = self._evaluar((texto or "").lower())
        return {"valencia": val, "etiqueta": etiqueta, "confianza": conf}

    def modular_prosodia(
        self, valencia: float, emocion_base: float = 0.0
    ) -> Tuple[float, str]:
        """Combina la emocion del usuario con la base del sistema.

        Devuelve (emocion_resultante, consejo_de_tono).
        """
        v = max(-1.0, min(1.0, float(valencia)))
        if v < -0.4:
            return round((emocion_base + v * 0.3) / 2.0, 3), "empatico"
        if v > 0.4:
            return round((emocion_base + v * 0.5) / 2.0, 3), "celebratorio"
        return round(emocion_base, 3), "neutral"

    def limpiar_cache(self) -> None:
        """Vacia las caches de tokens y resultados."""
        _tokens_normalizados.cache_clear()
        self._evaluar.cache_clear()


_ANALIZADOR = AnalizadorEmocional()

# API de modulo compatible con la version anterior.
_tokens = _ANALIZADOR.tokenizar
analizar_emocion = _ANALIZADOR.analizar
modular_prosodia = _ANALIZADOR.modular_prosodia
limpiar_cache = _ANALIZADOR.limpiar_cache

__all__: Final[List[str]] = [
    "AnalizadorEmocional",
    "POSITIVAS",
    "NEGATIVAS",
    "INTENSIFICADORES",
    "NEGADORES",
    "analizar_emocion",
    "modular_prosodia",
    "limpiar_cache",
]
