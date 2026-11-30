"""RAG del catálogo (dueño: Gustavo).

Piezas:
    documentos.py   los 42 documentos: 12 fichas de catalogo.json y 30 archivos de data/corpus/
    embeddings.py   embeddings de Gemini (gemini-embedding-001) con caché en disco
    indice.py       índice vectorial en un JSON del repositorio (data/indice_rag.json)
    buscador.py     búsqueda por similitud con umbral; respaldo léxico sin red
    indexar.py      python -m modulab.rag.indexar     (reconstruye el índice)
    calibrar.py     python -m modulab.rag.calibrar    (consultas de prueba y umbral)

Es el "almacén vectorial propio con embeddings de Gemini" de la ficha (plan B de ChromaDB):
42 documentos caben en memoria y el cálculo de similitud es una suma de productos.
"""
