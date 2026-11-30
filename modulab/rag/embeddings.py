"""Embeddings de Gemini con caché en disco.

- Documentos con task_type RETRIEVAL_DOCUMENT y consultas con RETRIEVAL_QUERY (recomendación de Google).
- output_dimensionality reducido (768 por defecto): con menos de 3072 dimensiones Google no entrega el
  vector normalizado, así que se normaliza aquí.
- La caché vive en .cache_llm/embeddings/ (fuera de Git): la misma consulta no gasta cuota dos veces.
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from typing import Optional

from .. import config

DOCUMENTO = "RETRIEVAL_DOCUMENT"
CONSULTA = "RETRIEVAL_QUERY"


class ErrorEmbeddings(Exception):
    pass


def normalizar(v: list[float]) -> list[float]:
    norma = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norma for x in v]


def similitud(a: list[float], b: list[float]) -> float:
    """Coseno entre dos vectores ya normalizados."""
    return sum(x * y for x, y in zip(a, b))


class EmbeddingsGemini:
    nombre = "gemini"

    def __init__(self, modelo: str = None, dimension: int = None, api_key: str = None,
                 usar_cache: Optional[bool] = None, lote: int = 20):
        self.modelo = modelo or config.RAG_MODELO_EMBEDDINGS
        self.dimension = dimension or config.RAG_DIMENSION
        self._api_key = api_key if api_key is not None else config.GEMINI_API_KEY
        self.usar_cache = config.USAR_CACHE if usar_cache is None else usar_cache
        self.lote = lote
        self.llamadas_reales = 0
        self._cliente = None

    def _cliente_gemini(self):
        if self._cliente is None:
            if not self._api_key:
                raise ErrorEmbeddings("Falta GEMINI_API_KEY en .env")
            try:
                from google import genai
                from google.genai import types
            except ImportError as e:  # pragma: no cover
                raise ErrorEmbeddings("Instala google-genai (pip install -r requirements.txt)") from e
            self._types = types
            self._cliente = genai.Client(api_key=self._api_key)
        return self._cliente

    def _archivo(self, texto: str, tarea: str):
        clave = hashlib.sha256(f"{self.modelo}|{self.dimension}|{tarea}|{texto}".encode("utf-8")).hexdigest()
        return config.CACHE_DIR / "embeddings" / f"{clave}.json"

    def _pedir(self, textos: list[str], tarea: str) -> list[list[float]]:
        cliente = self._cliente_gemini()
        configuracion = self._types.EmbedContentConfig(task_type=tarea, output_dimensionality=self.dimension)
        for intento in range(3):
            try:
                r = cliente.models.embed_content(model=self.modelo, contents=textos, config=configuracion)
                self.llamadas_reales += 1
                return [normalizar(list(e.values)) for e in r.embeddings]
            except Exception as e:  # 429/503: esperar y reintentar; lo demás no se arregla reintentando
                codigo = getattr(e, "code", None) or getattr(e, "status_code", None)
                if codigo in (429, 500, 503) and intento < 2:
                    time.sleep(5 * (intento + 1))
                    continue
                raise ErrorEmbeddings(f"Gemini embeddings: {e}") from e
        raise ErrorEmbeddings("Gemini embeddings: sin respuesta")  # pragma: no cover

    def vectores(self, textos: list[str], tarea: str) -> list[list[float]]:
        salida: list[Optional[list[float]]] = [None] * len(textos)
        faltan = []
        for i, t in enumerate(textos):
            archivo = self._archivo(t, tarea)
            if self.usar_cache and archivo.exists():
                salida[i] = json.loads(archivo.read_text(encoding="utf-8"))
            else:
                faltan.append(i)
        for inicio in range(0, len(faltan), self.lote):
            grupo = faltan[inicio:inicio + self.lote]
            for i, v in zip(grupo, self._pedir([textos[i] for i in grupo], tarea)):
                salida[i] = v
                if self.usar_cache:
                    archivo = self._archivo(textos[i], tarea)
                    archivo.parent.mkdir(parents=True, exist_ok=True)
                    archivo.write_text(json.dumps(v), encoding="utf-8")
        return salida  # type: ignore[return-value]

    def vector(self, texto: str, tarea: str = CONSULTA) -> list[float]:
        return self.vectores([texto], tarea)[0]
