"""Configuración común de pytest.

Las pruebas corren sin modelo: aunque el .env tenga GEMINI_API_KEY, buscar_catalogo usa la búsqueda por
palabras (RAG_MODO=lexico) para que pytest no gaste cuota ni dependa de la red. Las pruebas del RAG
(tests/test_rag.py) cambian el modo y usan un embedder falso y determinista.
"""
import pytest

from modulab import config
from modulab.rag import buscador


@pytest.fixture(autouse=True)
def _rag_sin_red(monkeypatch):
    monkeypatch.setattr(config, "RAG_MODO", "lexico")
    buscador.usar(None, None)
    yield
    buscador.usar(None, None)
