"""Índice vectorial guardado en el repositorio (data/indice_rag.json).

Se versiona en Git a propósito: así cada integrante y la laptop de la demo buscan con el mismo índice sin
gastar cuota en indexar. Cada entrada guarda la huella del texto indexado; si alguien cambia una ficha o un
documento del corpus sin reindexar, `pendientes()` lo detecta (y una prueba lo vigila).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .. import config
from . import documentos
from .embeddings import DOCUMENTO


class Indice:
    def __init__(self, modelo: str, dimension: int, entradas: dict[str, dict], creado: str = ""):
        self.modelo = modelo
        self.dimension = dimension
        self.entradas = entradas   # doc_id -> {"huella": str, "vector": [float]}
        self.creado = creado

    # ------------------------------------------------------------------ disco
    @staticmethod
    def cargar(ruta: Optional[Path] = None) -> Optional["Indice"]:
        ruta = ruta or config.RAG_INDICE_PATH
        if not ruta.exists():
            return None
        d = json.loads(ruta.read_text(encoding="utf-8"))
        return Indice(d["modelo"], d["dimension"],
                      {e["doc_id"]: {"huella": e["huella"], "vector": e["vector"]} for e in d["documentos"]},
                      d.get("creado", ""))

    def guardar(self, ruta: Optional[Path] = None) -> Path:
        ruta = ruta or config.RAG_INDICE_PATH
        datos = {"modelo": self.modelo, "dimension": self.dimension, "creado": self.creado,
                 "nota": "Generado con python -m modulab.rag.indexar; no se edita a mano.",
                 "documentos": [{"doc_id": i, "huella": e["huella"], "vector": [round(x, 6) for x in e["vector"]]}
                                for i, e in sorted(self.entradas.items())]}
        ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        return ruta

    # ------------------------------------------------------------------ vigencia
    def pendientes(self, docs: Optional[list[dict]] = None) -> list[str]:
        """doc_id nuevos o cambiados desde que se indexó (y los que sobran porque ya no existen)."""
        docs = docs if docs is not None else documentos.todos()
        actuales = {d["doc_id"]: documentos.huella(d) for d in docs}
        cambiados = [i for i, h in actuales.items() if self.entradas.get(i, {}).get("huella") != h]
        sobran = [i for i in self.entradas if i not in actuales]
        return sorted(cambiados + sobran)


def construir(embedder, docs: Optional[list[dict]] = None, anterior: Optional[Indice] = None) -> Indice:
    """Indexa los documentos; reutiliza los vectores del índice anterior cuyo texto no cambió."""
    docs = docs if docs is not None else documentos.todos()
    reutilizables = {}
    if anterior and anterior.modelo == embedder.modelo and anterior.dimension == embedder.dimension:
        reutilizables = anterior.entradas
    entradas, nuevos = {}, []
    for d in docs:
        h = documentos.huella(d)
        if reutilizables.get(d["doc_id"], {}).get("huella") == h:
            entradas[d["doc_id"]] = reutilizables[d["doc_id"]]
        else:
            nuevos.append(d)
    if nuevos:
        for d, v in zip(nuevos, embedder.vectores([d["texto"] for d in nuevos], DOCUMENTO)):
            entradas[d["doc_id"]] = {"huella": documentos.huella(d), "vector": v}
    return Indice(embedder.modelo, embedder.dimension, entradas,
                  datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
