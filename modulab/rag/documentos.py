"""Los documentos que indexa el RAG: 12 fichas de módulo (catalogo.json) y el corpus (data/corpus/*.md)."""
from __future__ import annotations

import hashlib
import re

from .. import config
from ..tools import datos

_MODULO = re.compile(r"\bM\d{2}\b")
_PIE = "*Documento sintético"   # pie común a los documentos del equipo: no aporta significado


def _tipo(doc_id: str) -> str:
    prefijo = doc_id.split("-", 1)[0].upper()
    return {"CASO": "caso", "FAQ": "faq", "COND": "condicion"}.get(prefijo, "corpus")


def fichas() -> list[dict]:
    docs = []
    for m in datos.catalogo()["modulos"]:
        giros = "todos los giros" if m["giros"] == ["todos"] else ", ".join(m["giros"])
        texto = (f"Módulo {m['id']} · {m['nombre']}. {m['descripcion']} "
                 f"Ejemplos: {' '.join(m['ejemplos'])} Sirve para: {giros}.")
        docs.append({"doc_id": m["doc_id"], "tipo": "ficha", "modulos": [m["id"]], "texto": texto,
                     "fragmento": f"{m['nombre']}: {m['descripcion']}"})
    return docs


def corpus() -> list[dict]:
    docs = []
    if not config.CORPUS_DIR.exists():
        return docs
    for archivo in sorted(config.CORPUS_DIR.glob("*.md")):
        contenido = archivo.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
        primera = contenido.split("\n", 1)[0] if contenido else ""
        texto = "\n".join(l for l in contenido.split("\n") if not l.startswith(_PIE)).strip()
        docs.append({"doc_id": archivo.stem, "tipo": _tipo(archivo.stem), "modulos": _MODULO.findall(primera),
                     "texto": texto, "fragmento": contenido[:300]})
    return docs


def todos() -> list[dict]:
    return fichas() + corpus()


def huella(doc: dict) -> str:
    """Identifica el texto indexado: si cambia una ficha o un .md, el índice deja de estar vigente."""
    return hashlib.sha256(doc["texto"].encode("utf-8")).hexdigest()[:16]
