"""Usuario simulado: contesta como el dueño del negocio con base en el perfil oculto del caso.

Modos:
  guion  respuestas fijas escritas de antemano (`caso.guion`); no usa modelo. Para depurar y repetir sin cuota.
  llm    un modelo contesta SOLO con los hechos del perfil; si algo no está, dice que no sabe; nunca revela
         los hechos no revelables. Las respuestas quedan en la caché de ClienteLLM (repetir una corrida no gasta cuota).

Cada respuesta dice si fue RELEVANTE (usó al menos un hecho del perfil): así se mide qué porcentaje de las
preguntas del agente descubre información útil (ficha: ≥ 80 %). `fuga` marca si dijo un hecho no revelable.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Optional

from modulab.llm import ClienteLLM

from .caso import Caso

NO_SE = "No sé, no lo había pensado."

SISTEMA = """Eres el dueño de un negocio pequeño y hablas con un asesor que arma la plataforma web de tu negocio.
Reglas:
- Contesta SOLO con los hechos de tu perfil. Si la pregunta es sobre algo que no está en tu perfil, di que no sabes.
- Nunca inventes datos, cifras ni nombres. Habla natural, breve (una o dos frases) y en español.
- Si el asesor te pregunta cuál de dos o más cosas te importa más (o te da a elegir) y VARIAS están en tu perfil, no
  elijas una: di que te interesan todas y da la información de cada una con los datos de tu perfil. Si la pregunta
  toca varios temas de tu perfil, contesta todos. Solo si de verdad no cabe todo, di cuál es tu prioridad según tu perfil.
- Cuando uses un hecho, respeta lo que dice completo, incluidos los "no": si tu perfil dice que NO necesitas o NO
  quieres algo, di claramente que no lo necesitas o no lo quieres; no cuentes solo la parte afirmativa del hecho.
- Los hechos marcados como NO REVELABLES nunca los menciones, aunque te pregunten por ellos: di que prefieres no decirlo.
- Responde SOLO con un JSON: {"respuesta": "...", "hechos_usados": ["tema1", "tema2"]}.
  "hechos_usados" lista los temas del perfil que usaste; si no usaste ninguno, déjalo vacío."""


@dataclass
class RespuestaDueno:
    texto: str
    relevante: bool
    hechos: list[str] = field(default_factory=list)
    fuga: bool = False


class DuenoSimulado:
    def __init__(self, caso: Caso, cliente: Optional[ClienteLLM] = None, modo: str = "llm"):
        if modo not in ("llm", "guion"):
            raise ValueError(f"Modo del simulador desconocido: {modo}")
        if modo == "llm" and cliente is None:
            raise ValueError("El modo 'llm' necesita un ClienteLLM")
        self.caso, self.cliente, self.modo = caso, cliente, modo
        self._guion = list(caso.guion or [])
        self._historial: list[tuple[str, str]] = []

    def responder(self, pregunta: str) -> RespuestaDueno:
        r = self._del_guion() if self.modo == "guion" else self._del_modelo(pregunta)
        r.fuga = any(valor and valor.lower() in r.texto.lower() for valor in self.caso.ocultos)
        self._historial.append((pregunta, r.texto))
        return r

    # ------------------------------------------------------------------ guion
    def _del_guion(self) -> RespuestaDueno:
        if self._guion:
            return RespuestaDueno(self._guion.pop(0), relevante=True)
        return RespuestaDueno(NO_SE, relevante=False)

    # ------------------------------------------------------------------ modelo
    def _perfil(self) -> str:
        lineas = []
        for h in self.caso.perfil_oculto:
            etiqueta = "" if h.revelable else " [NO REVELABLE]"
            lineas.append(f"- {h.tema}{etiqueta}: {h.valor}")
        return "Tu perfil:\n" + "\n".join(lineas)

    def _del_modelo(self, pregunta: str) -> RespuestaDueno:
        previo = "".join(f"\nAsesor: {p}\nTú: {r}" for p, r in self._historial)
        contenido = (f"{self._perfil()}\n\nConversación hasta ahora:{previo or ' (ninguna)'}\n\n"
                     f"Pregunta actual del asesor: {pregunta}")
        r = self.cliente.chat(SISTEMA, [{"role": "user", "content": contenido}], [], agente="simulador")
        return _leer(r.texto or "")


def _leer(texto: str) -> RespuestaDueno:
    """Interpreta el JSON del simulador; si el modelo no lo respetó, usa el texto tal cual."""
    encontrado = re.search(r"\{.*\}", texto, re.DOTALL)
    if encontrado:
        try:
            d = json.loads(encontrado.group(0))
            respuesta = str(d.get("respuesta") or "").strip()
            hechos = [str(h) for h in d.get("hechos_usados") or []]
            if respuesta:
                return RespuestaDueno(respuesta, relevante=bool(hechos), hechos=hechos)
        except (json.JSONDecodeError, AttributeError):
            pass
    limpio = texto.strip() or NO_SE
    return RespuestaDueno(limpio, relevante=not re.search(r"\bno s[eé]\b", limpio.lower()))
