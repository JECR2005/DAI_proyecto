"""Fuentes externas: el texto ORIGINAL que escribió cada persona ajena al equipo, antes de ser un caso.

Un caso externo pasa por tres etapas:
  1. Fuente (eval/fuentes_externas/externo-NN.json): lo que escribió la persona. No se carga como caso, así que
     nunca entra a una evaluación incompleto.
  2. Etiquetado ciego: dos integrantes deciden por separado qué módulos le corresponden (eval/etiquetado.py).
  3. Caso (eval/casos/externo-NN.json): se crea con `python -m eval.nuevo_caso --desde externo-NN --esperados ...`.
     La fuente se conserva siempre como evidencia de quién lo redactó y con qué palabras.

Formato de una fuente:
  id, origen (quién lo redactó, sin datos personales), giro, categoria, presupuesto,
  mensaje_inicial   lo que el dueño escribe al empezar, en las palabras de la persona,
  peticion_extra    algo que pide y quizá no exista en el catálogo (o null); se agrega al mensaje inicial porque
                    el usuario simulado solo cuenta lo que le preguntan,
  hechos            [{tema, valor}] lo que contestaría si se lo preguntan.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .caso import CASOS_DIR, cargar_casos

FUENTES_DIR = Path(__file__).resolve().parent / "fuentes_externas"
CLAVES = ("id", "origen", "giro", "categoria", "presupuesto", "mensaje_inicial", "hechos")


def cargar_fuentes(carpeta: Path = FUENTES_DIR) -> list[dict]:
    """Todas las fuentes, ordenadas por id."""
    fuentes = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(carpeta.glob("*.json"))]
    for f in fuentes:
        faltan = [k for k in CLAVES if k not in f]
        if faltan:
            raise ValueError(f"La fuente {f.get('id', '?')} no tiene: {faltan}")
    ids = [f["id"] for f in fuentes]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        raise ValueError(f"ids de fuente repetidos: {sorted(repetidos)}")
    return fuentes


def cargar_fuente(id: str, carpeta: Path = FUENTES_DIR) -> dict:
    for f in cargar_fuentes(carpeta):
        if f["id"] == id:
            return f
    raise ValueError(f"No existe la fuente '{id}' en {carpeta.name}/")


def descripcion_inicial(fuente: dict) -> str:
    """El mensaje inicial de la persona y, si la hizo, su petición extra (con sus mismas palabras)."""
    partes = [fuente["mensaje_inicial"].strip()]
    if fuente.get("peticion_extra"):
        partes.append(fuente["peticion_extra"].strip())
    return " ".join(partes)


def hechos(fuente: dict) -> list[tuple[str, str]]:
    return [(h["tema"], h["valor"]) for h in fuente["hechos"]]


def pendientes(carpeta: Path = FUENTES_DIR, casos: Path = CASOS_DIR) -> list[dict]:
    """Fuentes que todavía no son un caso (les falta el etiquetado y `nuevo_caso --desde`)."""
    ya = {c.id for c in cargar_casos("todos", carpeta=casos)}
    return [f for f in cargar_fuentes(carpeta) if f["id"] not in ya]


def entrada_de_hoja(fuente: dict) -> dict:
    """Entrada en blanco para la hoja de etiquetado: lo que ve quien etiqueta, sin respuesta."""
    return {"descripcion": descripcion_inicial(fuente), "presupuesto": fuente["presupuesto"],
            "perfil": [f"{t}: {v}" for t, v in hechos(fuente)], "modulos": [],
            "fuera_catalogo": None}  # True si lo que pide la persona NO existe en el catálogo
