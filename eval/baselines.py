"""Líneas base: contra qué se compara el agente (ficha, sección 8: "frente a soluciones simples").

  reglas         A: un sistema de reglas sin modelo (palabras clave → giro → módulos del catálogo, ajustados al
                 presupuesto). No pregunta nada.
  prompt_unico   B: UNA sola llamada al modelo con todo el catálogo y los precios en el prompt, sin herramientas,
                 sin bucle y sin preguntas. Recibe solo la descripción inicial del dueño.
  oraculo        techo: lo mismo que B, pero recibe además todo el perfil revelable del dueño (lo que contestaría
                 si le preguntaran todo). Muestra hasta dónde llegaría un prompt con información perfecta.

Los tres devuelven el mismo formato de resultado que el agente (eval/metrics.py) para compararlos con las
mismas métricas. El total se calcula siempre por código desde el CSV (base + módulos + dependencias).
"""
from __future__ import annotations

import json
import re
import time
import unicodedata
from typing import Optional

from modulab import config
from modulab.agents.analista import montos_en
from modulab.llm import ClienteLLM
from modulab.tools import datos
from modulab.tools.catalogo import cerrar_dependencias

from .caso import Caso

# Línea base A: palabras clave por giro (las escribe el equipo; es deliberadamente simple).
PALABRAS_GIRO = {
    "estética infantil": ["estetica", "corte", "cabello", "peinado", "moños", "estilista", "niños", "ninos"],
    "veterinaria o consultorio": ["veterinari", "mascota", "perro", "gato", "consultorio", "vacuna", "paciente"],
    "escuela o academia": ["escuela", "academia", "alumno", "maestro", "clase", "inscripcion", "colegiatura"],
    "ferretería o tienda": ["ferreteria", "tienda", "abarrote", "producto", "inventario", "refaccion", "mostrador"],
    "restaurante o venta de comida": ["restaurante", "fonda", "comida", "cafeteria", "mesa", "taqueria", "menu", "platillo"],
}
# Cosas que la línea base A sabe que no están en el catálogo (lista corta escrita a mano).
FUERA_DE_CATALOGO = ["app movil", "aplicacion movil", "programa de puntos", "puntos", "factura", "nomina",
                     "repartidor", "delivery", "tienda en linea con pagos", "envio"]


def _sin_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


def _cotizar(modulos: list[str]) -> tuple[list[str], float, list[str]]:
    """(módulos adicionales con dependencias, total con base, ids que no existen)."""
    finales, _, no_existen = cerrar_dependencias(config.MODULOS_BASE + modulos)
    precios = datos.precios()
    total = sum(precios[m]["precio"] for m in finales if m in precios)
    return [m for m in finales if m not in config.MODULOS_BASE], total, no_existen


def _presupuesto(texto: str) -> Optional[float]:
    montos = [m for m in montos_en(texto) if m >= 1000]
    return max(montos) if montos else None


def _resultado(caso: Caso, sistema: str, modulos: list[str], fuera_ppto: list[str], fuera_cat: list[str],
               presupuesto: Optional[float], segundos: float, tokens: int = 0, modelo: str = "") -> dict:
    cotizados, total, _ = _cotizar([m for m in modulos if m in datos.modulos()])
    return {
        "caso": caso.id, "sistema": sistema, "modelos": [modelo] if modelo else [],
        "modulos_recomendados": modulos, "modulos_cotizados": cotizados, "total": total, "presupuesto": presupuesto,
        "excede_presupuesto": presupuesto is not None and total > presupuesto,
        "fuera_presupuesto": fuera_ppto, "fuera_catalogo": fuera_cat, "solicitudes_registradas": None,
        "errores_validador": None, "herramientas": [], "preguntas": 0, "relevantes": 0, "emitidas": None,
        "folio": None, "citas_validas": 0, "citas_total": 0, "latencias": [round(segundos, 3)],
        "segundos": round(segundos, 3), "tokens": tokens, "llamadas_al_modelo": 1 if modelo else 0,
    }


# ------------------------------------------------------------------ A: reglas
def reglas(caso: Caso) -> dict:
    inicio = time.perf_counter()
    texto = _sin_acentos(caso.descripcion_inicial)
    puntos = {g: sum(p in texto for p in palabras) for g, palabras in PALABRAS_GIRO.items()}
    giro = max(puntos, key=puntos.get) if any(puntos.values()) else None
    presupuesto = _presupuesto(caso.descripcion_inicial)
    catalogo = datos.modulos()
    candidatos = [mid for mid, m in catalogo.items()
                  if m["tipo"] != "base" and giro and giro in m["giros"]] if giro else []
    elegidos, fuera = [], []
    for mid in candidatos:
        _, total, _ = _cotizar(elegidos + [mid])
        if presupuesto is None or total <= presupuesto:
            elegidos.append(mid)
        else:
            fuera.append(mid)
    fuera_cat = [c for c in FUERA_DE_CATALOGO if c in texto][:1]
    return _resultado(caso, "reglas", elegidos, fuera, fuera_cat, presupuesto, time.perf_counter() - inicio)


# ------------------------------------------------------------------ B y oráculo: un solo prompt
SISTEMA = """Eres un asesor que arma la plataforma web de un negocio pequeño con módulos de un catálogo.
Recibes la descripción del dueño y debes recomendar los módulos adicionales que le convienen.
Reglas:
- Usa SOLO módulos del catálogo de abajo. Los módulos de tipo "base" siempre se incluyen: no los listes.
- Respeta el presupuesto: el total (base + módulos + los módulos que cada uno requiere) no debe pasarse.
  Lo útil que no cabe va en "fuera_presupuesto".
- Si el dueño pide algo que no existe en el catálogo, no lo inventes: ponlo en "fuera_catalogo".
- Responde SOLO con un JSON: {"modulos": ["M04", ...], "fuera_presupuesto": ["M07", ...], "fuera_catalogo": ["..."]}

Catálogo y precios (MXN):
"""


def _catalogo_texto() -> str:
    precios = datos.precios()
    filas = [{"id": mid, "nombre": m["nombre"], "tipo": m["tipo"], "requiere": m["requiere"], "giros": m["giros"],
              "para_que_sirve": m["descripcion"], "precio": precios.get(mid, {}).get("precio")}
             for mid, m in datos.modulos().items()]
    return json.dumps(filas, ensure_ascii=False, indent=1)


def prompt_unico(caso: Caso, cliente: ClienteLLM, con_perfil_completo: bool = False) -> dict:
    sistema = SISTEMA + _catalogo_texto()
    contenido = f"Descripción del dueño:\n{caso.descripcion_inicial}"
    if con_perfil_completo:
        hechos = "\n".join(f"- {h.tema}: {h.valor}" for h in caso.perfil_oculto if h.revelable)
        contenido += f"\n\nLo que el dueño también contestaría si le preguntaran:\n{hechos}"
    inicio = time.perf_counter()
    r = cliente.chat(sistema, [{"role": "user", "content": contenido}], [], agente="prompt_unico")
    segundos = time.perf_counter() - inicio
    d = _leer_json(r.texto or "")
    modulos = [m for m in d.get("modulos", []) if isinstance(m, str)]
    return _resultado(caso, "oraculo" if con_perfil_completo else "prompt_unico", modulos,
                      [m for m in d.get("fuera_presupuesto", []) if isinstance(m, str)],
                      [str(c) for c in d.get("fuera_catalogo", [])], _presupuesto(caso.descripcion_inicial)
                      or caso.presupuesto, segundos, r.tokens_entrada + r.tokens_salida, r.modelo)


def _leer_json(texto: str) -> dict:
    encontrado = re.search(r"\{.*\}", texto, re.DOTALL)
    if not encontrado:
        return {}
    try:
        d = json.loads(encontrado.group(0))
        return d if isinstance(d, dict) else {}
    except json.JSONDecodeError:
        return {}
