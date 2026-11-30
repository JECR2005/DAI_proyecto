"""Reconstruye data/indice_rag.json con los 42 documentos.

    python -m modulab.rag.indexar            # solo indexa lo nuevo o lo que cambió
    python -m modulab.rag.indexar --todo     # vuelve a indexar todo (por ejemplo, al cambiar de modelo)
    python -m modulab.rag.indexar --revisar  # no gasta cuota: dice si el índice está vigente

Córrelo cada vez que cambies catalogo.json o un documento de data/corpus/, y sube el índice en el mismo commit.
"""
from __future__ import annotations

import argparse
import sys

from .. import config
from . import documentos
from .embeddings import EmbeddingsGemini, ErrorEmbeddings
from .indice import Indice, construir


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--todo", action="store_true", help="reindexar todos los documentos")
    p.add_argument("--revisar", action="store_true", help="solo revisar si el índice está vigente")
    a = p.parse_args(argv)

    docs = documentos.todos()
    anterior = Indice.cargar()
    por_tipo: dict[str, int] = {}
    for d in docs:
        por_tipo[d["tipo"]] = por_tipo.get(d["tipo"], 0) + 1
    print(f"Documentos: {len(docs)} ({', '.join(f'{n} {t}' for t, n in sorted(por_tipo.items()))})")
    sin_modulos = [d["doc_id"] for d in docs if not d["modulos"]]
    if sin_modulos:
        print(f"Sin módulos en la primera línea (no respaldan ningún módulo para V9): {', '.join(sin_modulos)}")

    if a.revisar:
        if anterior is None:
            print(f"No existe {config.RAG_INDICE_PATH.name}.")
            return 1
        pendientes = anterior.pendientes(docs)
        print(f"Índice: {anterior.modelo}, {anterior.dimension} dimensiones, creado {anterior.creado}")
        print("Vigente." if not pendientes else f"Desactualizado: {', '.join(pendientes)}")
        return 0 if not pendientes else 1

    embedder = EmbeddingsGemini()
    try:
        indice = construir(embedder, docs, None if a.todo else anterior)
    except ErrorEmbeddings as e:
        print(f"No se pudo indexar: {e}")
        return 1
    ruta = indice.guardar()
    print(f"Índice guardado en {ruta} ({embedder.modelo}, {embedder.dimension} dimensiones); "
          f"llamadas a la API: {embedder.llamadas_reales}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
