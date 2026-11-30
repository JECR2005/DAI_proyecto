"""Búsqueda semántica sobre el índice, con umbral y respaldo léxico.

Reglas (en este orden):
1. Si la consulta trae ids de módulo ("M07"), sus fichas van primero (caso fonda del 26-nov).
2. Similitud coseno entre la consulta y los 42 documentos; solo cuenta lo que pasa el umbral
   (RAG_UMBRAL). Una búsqueda por vectores siempre tiene un "más parecido": sin umbral, "programa de
   puntos" devolvería alguna ficha y el agente podría citarla para algo que no existe en el catálogo.
   Excepción (filtro por metadatos): si la consulta nombra un giro del catálogo, las fichas de ese giro
   van primero aunque queden bajo el umbral, marcadas con "por_giro".
3. Como máximo RAG_MAX_APOYO documentos de apoyo (casos, preguntas frecuentes, condiciones) por
   búsqueda, para que no desplacen a las fichas, que son de donde salen los módulos.
4. Si no se puede usar el RAG (modo léxico, sin llave, sin índice, índice desactualizado o error de la
   API), responde la búsqueda por palabras de siempre y el resultado dice por qué (queda en la traza).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

from .. import config
from ..tools import datos
from . import documentos
from .embeddings import CONSULTA, EmbeddingsGemini, ErrorEmbeddings, similitud
from .indice import Indice

_IDS = re.compile(r"\bM\d{2}\b")

# Se crean al primer uso y se reutilizan (las pruebas los reemplazan con usar()).
_embedder = None
_indice: Optional[Indice] = None
_indice_cargado = False


def usar(embedder=None, indice: Optional[Indice] = None) -> None:
    """Fija el embedder y el índice (pruebas, calibración o reindexado en caliente)."""
    global _embedder, _indice, _indice_cargado
    _embedder, _indice, _indice_cargado = embedder, indice, indice is not None


def _obtener_indice() -> Optional[Indice]:
    global _indice, _indice_cargado
    if not _indice_cargado:
        _indice, _indice_cargado = Indice.cargar(), True
    return _indice


def _obtener_embedder():
    global _embedder
    if _embedder is None:
        _embedder = EmbeddingsGemini()
    return _embedder


def motivo_sin_rag() -> Optional[str]:
    """None si el RAG se puede usar; si no, la razón (para la traza y para el respaldo léxico)."""
    modo = config.RAG_MODO
    if modo == "lexico":
        return "RAG_MODO=lexico"
    if modo == "auto":
        if config.MODELO == "simulado":
            return "modelo simulado (sin red)"
        if not config.GEMINI_API_KEY and _embedder is None:
            return "sin GEMINI_API_KEY"
    indice = _obtener_indice()
    if indice is None:
        return f"no existe {config.RAG_INDICE_PATH.name}: corre python -m modulab.rag.indexar"
    embedder = _obtener_embedder()
    if (indice.modelo, indice.dimension) != (embedder.modelo, embedder.dimension):
        return (f"el índice es de {indice.modelo}/{indice.dimension} y la búsqueda usa "
                f"{embedder.modelo}/{embedder.dimension}: corre python -m modulab.rag.indexar")
    pendientes = indice.pendientes()
    if pendientes:
        return f"índice desactualizado ({', '.join(pendientes[:5])}…): corre python -m modulab.rag.indexar"
    return None


def puntuar(consulta: str) -> list[tuple[float, dict]]:
    """Todos los documentos con su similitud, de mayor a menor (sin umbral). Lo usa la calibración."""
    indice = _obtener_indice()
    q = _obtener_embedder().vector(consulta, CONSULTA)
    puntuados = [(similitud(q, indice.entradas[d["doc_id"]]["vector"]), d) for d in documentos.todos()]
    return sorted(puntuados, key=lambda x: -x[0])


def _salida(d: dict, relevancia: float) -> dict:
    return {"doc_id": d["doc_id"], "modulo": ",".join(d["modulos"]) or None, "fragmento": d["fragmento"],
            "relevancia": round(relevancia, 3)}


def _sin_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()


# Raíces con las que se reconoce cada giro: cubren masculino y femenino, singular y plural ("veterinario",
# "veterinarias") y los nombres comunes del giro. Casos de desarrollo del 29-nov: el analista buscó
# "veterinario" y, como el giro dice "veterinaria", no recibió ninguna ficha. Un giro nuevo del catálogo
# sin raíces aquí se reconoce por sus palabras exactas.
RAICES_GIRO = {
    "estética infantil": ["estetic", "peluqueri"],
    "veterinaria o consultorio": ["veterinari", "consultori"],
    "escuela o academia": ["escuel", "academi", "colegio"],
    "ferretería o tienda": ["ferreter", "tienda", "abarrote"],
    "restaurante o venta de comida": ["restaurant", "comida", "fonda", "cocina economica", "cafeteri", "taqueri"],
}


def giros_en(consulta: str) -> list[str]:
    """Giros del catálogo que nombra la consulta ("estética infantil", "veterinario", "una fonda"...).

    Una raíz cuenta si alguna palabra de la consulta empieza con ella (o, si tiene dos palabras, si esas
    dos palabras aparecen seguidas). Sin raíces, un giro se reconoce si todas las palabras de alguna de sus
    partes aparecen en la consulta ("veterinaria o consultorio" → "veterinaria" o "consultorio").
    """
    palabras = re.findall(r"[a-z0-9]+", _sin_acentos(consulta))
    texto = " ".join(palabras)
    encontrados = []
    for giro in datos.catalogo()["giros"]:
        raices = RAICES_GIRO.get(giro)
        if raices:
            if any((" " in r and f" {r}" in f" {texto}") or any(p.startswith(r) for p in palabras) for r in raices):
                encontrados.append(giro)
        elif any(set(parte.split()) <= set(palabras) for parte in _sin_acentos(giro).split(" o ")):
            encontrados.append(giro)
    return encontrados


def buscar_semantico(consulta: str, k: int) -> list[dict]:
    docs = {d["doc_id"]: d for d in documentos.todos()}
    pedidos = list(dict.fromkeys(_IDS.findall(consulta.upper())))
    fichas_pedidas = [d for d in docs.values() if d["tipo"] == "ficha" and d["modulos"][0] in pedidos]
    fichas_pedidas.sort(key=lambda d: pedidos.index(d["modulos"][0]))
    resultados = [_salida(d, 1.0) for d in fichas_pedidas]
    vistos = {d["doc_id"] for d in fichas_pedidas}
    puntuados = puntuar(consulta)

    # Filtro por metadatos: si la consulta nombra un giro, sus fichas (sin las 3 base, que van siempre)
    # van primero, de la más a la menos parecida, aunque queden bajo el umbral. Calibración del 29-nov:
    # con el umbral que deja fuera lo que no existe, "estética infantil" perdía Recordatorios e Inventario.
    giros = giros_en(consulta)
    if giros:
        modulos = datos.modulos()
        for puntos, d in puntuados:
            if len(resultados) >= k:
                break
            if d["tipo"] != "ficha" or d["doc_id"] in vistos:
                continue
            m = modulos[d["modulos"][0]]
            if m["tipo"] != "base" and any(g in m["giros"] for g in giros):
                resultados.append(dict(_salida(d, puntos), por_giro=True))
                vistos.add(d["doc_id"])

    apoyo = 0
    for puntos, d in puntuados:
        if len(resultados) >= k:
            break
        if puntos < config.RAG_UMBRAL:
            break  # ordenados de mayor a menor: lo que sigue tampoco pasa
        if d["doc_id"] in vistos:
            continue
        if d["tipo"] != "ficha":
            if apoyo >= config.RAG_MAX_APOYO:
                continue
            apoyo += 1
        resultados.append(_salida(d, puntos))
    return resultados[:max(k, len(fichas_pedidas))]


def corpus_completo() -> list[dict]:
    """Los 42 documentos completos, sin buscar: la comparación "corpus completo en el prompt" de la ficha.

    Los prompts están congelados, así que el corpus no se pega en el prompt del analista: cada llamada a
    buscar_catalogo lo entrega entero (~6,500 tokens). Todo lo demás (bucle, preguntas, validador) es igual,
    y la comparación aísla lo único que cambia: recuperar 5 documentos o leerlos todos.
    """
    return [{"doc_id": d["doc_id"], "modulo": ",".join(d["modulos"]) or None, "fragmento": d["texto"],
             "relevancia": None} for d in documentos.todos()]


def buscar(consulta: str, k: int, respaldo_lexico) -> dict:
    """Punto de entrada de buscar_catalogo. Devuelve {"resultados", "metodo", ["respaldo"]}."""
    if config.RAG_MODO == "corpus":
        return {"resultados": corpus_completo(), "metodo": "corpus"}
    motivo = motivo_sin_rag()
    if motivo is None:
        try:
            return {"resultados": buscar_semantico(consulta, k), "metodo": "rag"}
        except ErrorEmbeddings as e:
            motivo = str(e)
    return {"resultados": respaldo_lexico(consulta, k), "metodo": "lexico", "respaldo": motivo}
