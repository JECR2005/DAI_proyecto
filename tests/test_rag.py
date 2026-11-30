"""Pruebas del RAG sin modelo: un embedder falso (bolsa de palabras con hash) sustituye a Gemini."""
import hashlib
import json

import pytest

from modulab import config
from modulab.rag import buscador, documentos
from modulab.rag.embeddings import ErrorEmbeddings, normalizar
from modulab.rag.indice import Indice, construir
from modulab.tools import catalogo as cat


class EmbedderFalso:
    """Vector por palabras: dos textos se parecen si comparten palabras. Cuenta cuántas veces lo llaman."""
    modelo, dimension = "falso", 64

    def __init__(self):
        self.textos_pedidos = 0

    def vectores(self, textos, tarea):
        self.textos_pedidos += len(textos)
        return [self._vector(t) for t in textos]

    def vector(self, texto, tarea="RETRIEVAL_QUERY"):
        return self._vector(texto)

    def _vector(self, texto):
        v = [0.0] * self.dimension
        for p in cat._palabras(texto):
            v[int(hashlib.md5(p.encode()).hexdigest(), 16) % self.dimension] += 1.0
        return normalizar(v) if any(v) else v


class EmbedderRoto(EmbedderFalso):
    def vector(self, texto, tarea="RETRIEVAL_QUERY"):
        raise ErrorEmbeddings("429 RESOURCE_EXHAUSTED")


@pytest.fixture
def rag(monkeypatch, tmp_path):
    """RAG activo con el embedder falso y un índice en una carpeta temporal."""
    monkeypatch.setattr(config, "RAG_MODO", "rag")
    monkeypatch.setattr(config, "RAG_INDICE_PATH", tmp_path / "indice_rag.json")
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.2)
    embedder = EmbedderFalso()
    indice = construir(embedder)
    indice.guardar()
    buscador.usar(embedder, indice)
    return embedder, indice


# ------------------------------------------------------------------ documentos
def test_hay_42_documentos_con_doc_id_unico():
    docs = documentos.todos()
    ids = [d["doc_id"] for d in docs]
    assert len(docs) == 42 and len(set(ids)) == 42
    assert sum(d["tipo"] == "ficha" for d in docs) == 12
    assert {"caso", "faq", "condicion"} <= {d["tipo"] for d in docs}


def test_los_modulos_de_cada_documento_salen_de_su_primera_linea():
    docs = {d["doc_id"]: d for d in documentos.todos()}
    assert docs["FICHA-M05"]["modulos"] == ["M05"]
    assert docs["CASO-ESTETICA-01"]["modulos"] == ["M04", "M05", "M06"]
    assert docs["COND-01"]["modulos"] == []
    assert "Documento sintético" not in docs["FAQ-01"]["texto"]   # el pie común no se indexa


# ------------------------------------------------------------------ índice
def test_el_indice_se_guarda_y_se_carga_igual(rag):
    _, indice = rag
    cargado = Indice.cargar()
    assert cargado.modelo == "falso" and set(cargado.entradas) == set(indice.entradas)
    assert cargado.pendientes() == []


def test_reindexar_solo_pide_los_documentos_que_cambiaron(rag):
    _, indice = rag
    docs = documentos.todos()
    docs[0] = dict(docs[0], texto=docs[0]["texto"] + " cambio")
    assert indice.pendientes(docs) == [docs[0]["doc_id"]]
    nuevo_embedder = EmbedderFalso()
    construir(nuevo_embedder, docs, indice)
    assert nuevo_embedder.textos_pedidos == 1


def test_indice_desactualizado_usa_el_respaldo_lexico(rag, monkeypatch):
    _, indice = rag
    indice.entradas["FICHA-M04"]["huella"] = "otra"
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="estética infantil citas por WhatsApp"))
    assert r["metodo"] == "lexico" and "desactualizado" in r["respaldo"]
    assert "FICHA-M04" in [x["doc_id"] for x in r["resultados"]]


def test_indice_de_otro_modelo_no_se_usa(rag):
    _, indice = rag
    indice.modelo = "gemini-embedding-001"
    assert "corre python -m modulab.rag.indexar" in buscador.motivo_sin_rag()


def test_el_indice_del_repositorio_esta_vigente():
    """Si cambias catalogo.json o data/corpus/ sin reindexar, esta prueba falla."""
    indice = Indice.cargar(config.DATA_DIR / "indice_rag.json")
    if indice is None:
        pytest.skip("Aún no existe data/indice_rag.json (python -m modulab.rag.indexar)")
    assert indice.pendientes() == [], "Corre python -m modulab.rag.indexar y sube el índice"
    assert len(indice.entradas) == 42


# ------------------------------------------------------------------ búsqueda
def test_buscar_catalogo_usa_el_rag_y_cita_doc_id(rag):
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="agendar citas de corte para niños"))
    assert r["metodo"] == "rag" and "respaldo" not in r
    assert r["resultados"] and all(x["doc_id"] and "fragmento" in x for x in r["resultados"])
    assert "FICHA-M04" in [x["doc_id"] for x in r["resultados"]]


def test_rag_con_id_de_modulo_devuelve_su_ficha_primero(rag):
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="M10 catalogo modulo"))
    assert r["resultados"][0]["doc_id"] == "FICHA-M10"
    ids = [x["doc_id"] for x in cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="fichas M07 M08 M09"))["resultados"]]
    assert ids[:3] == ["FICHA-M07", "FICHA-M08", "FICHA-M09"]


def test_rag_con_umbral_alto_no_devuelve_nada(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.99)
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="programa de puntos clientes frecuentes"))
    assert r["resultados"] == [] and "solicitud especial" in r["nota"]


def test_rag_limita_los_documentos_de_apoyo(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.0)
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="estética infantil citas cortes moños shampoo", k=10))
    apoyo = [x for x in r["resultados"] if not x["doc_id"].startswith("FICHA-")]
    assert len(r["resultados"]) == 10 and len(apoyo) <= config.RAG_MAX_APOYO


def test_rag_respeta_k(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.0)
    assert len(cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="ventas", k=3))["resultados"]) == 3


def test_si_la_api_falla_responde_la_busqueda_por_palabras(rag):
    _, indice = rag
    buscador.usar(EmbedderRoto(), indice)
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="estética infantil citas por WhatsApp"))
    assert r["metodo"] == "lexico" and "429" in r["respaldo"]
    assert "FICHA-M04" in [x["doc_id"] for x in r["resultados"]]


def test_modo_auto_sin_llave_usa_palabras(monkeypatch):
    monkeypatch.setattr(config, "RAG_MODO", "auto")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="citas"))
    assert r["metodo"] == "lexico" and "GEMINI_API_KEY" in r["respaldo"]


def test_modo_auto_con_modelo_simulado_no_usa_la_red(monkeypatch):
    monkeypatch.setattr(config, "RAG_MODO", "auto")
    monkeypatch.setattr(config, "MODELO", "simulado")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "llave-falsa")
    assert cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="citas"))["metodo"] == "lexico"


def test_el_resultado_del_rag_es_json_serializable(rag):
    """La traza guarda el resultado de la herramienta tal cual (JSON en archivo y en SQL Server)."""
    json.dumps(cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="inventario de productos")))


# ------------------------------------------------------------------ filtro por giro (calibración del 29-nov)
def test_reconoce_los_giros_del_catalogo_en_la_consulta():
    assert buscador.giros_en("estética infantil") == ["estética infantil"]
    assert buscador.giros_en("tengo una ESTETICA infantil con dos estilistas") == ["estética infantil"]
    assert buscador.giros_en("una veterinaria pequeña") == ["veterinaria o consultorio"]
    assert buscador.giros_en("venta de comida para llevar") == ["restaurante o venta de comida"]
    assert buscador.giros_en("programa de puntos para clientes frecuentes") == []


def test_reconoce_el_giro_en_masculino_plural_y_por_su_nombre_comun():
    """Casos de desarrollo del 29-nov: el analista buscó "veterinario" y no recibió ninguna ficha."""
    assert buscador.giros_en("veterinario") == ["veterinaria o consultorio"]
    assert buscador.giros_en("consultorios médicos") == ["veterinaria o consultorio"]
    assert buscador.giros_en("estética") == ["estética infantil"]
    assert buscador.giros_en("una fonda de comida corrida") == ["restaurante o venta de comida"]
    assert buscador.giros_en("academias de inglés") == ["escuela o academia"]
    assert buscador.giros_en("tiendita de abarrotes") == ["ferretería o tienda"]
    assert buscador.giros_en("citas y recordatorios") == []


def test_consulta_de_giro_trae_sus_fichas_aunque_queden_bajo_el_umbral(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.99)
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="estética infantil"))
    ids = [x["doc_id"] for x in r["resultados"]]
    assert set(ids) == {"FICHA-M04", "FICHA-M05", "FICHA-M06", "FICHA-M07", "FICHA-M08"}
    assert all(x["por_giro"] for x in r["resultados"])


def test_filtro_por_giro_no_agrega_modulos_base_ni_de_otros_giros(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.99)
    ids = [x["doc_id"] for x in cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="escuela", k=10))["resultados"]]
    assert set(ids) == {"FICHA-M04", "FICHA-M11", "FICHA-M12"}


def test_filtro_por_giro_respeta_k_y_el_orden_por_similitud(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.99)
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="estética infantil citas en línea", k=2))
    assert len(r["resultados"]) == 2
    assert r["resultados"][0]["relevancia"] >= r["resultados"][1]["relevancia"]


def test_sin_giro_en_la_consulta_el_umbral_sigue_mandando(rag, monkeypatch):
    monkeypatch.setattr(config, "RAG_UMBRAL", 0.99)
    assert cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="rifar premios entre mis clientes"))["resultados"] == []


# ------------------------------------------------------------------ comparación con el corpus completo (Fase 2)
def test_modo_corpus_entrega_los_42_documentos_completos(monkeypatch):
    monkeypatch.setattr(config, "RAG_MODO", "corpus")
    r = cat.buscar_catalogo(cat.ArgsBuscarCatalogo(consulta="lo que sea", k=3))
    assert r["metodo"] == "corpus" and len(r["resultados"]) == 42
    por_id = {x["doc_id"]: x for x in r["resultados"]}
    assert por_id["CASO-ESTETICA-01"]["fragmento"].startswith("# Caso de uso") and len(por_id["CASO-ESTETICA-01"]["fragmento"]) > 300
    assert por_id["FICHA-M05"]["modulo"] == "M05"
    json.dumps(r)


def test_la_evaluacion_cuenta_las_busquedas_por_metodo():
    from eval.run_eval import _busquedas
    from modulab.schemas import Traza
    registros = [Traza(ejecucion_id="x", agente="analista", paso=1, herramienta="buscar_catalogo",
                       resultado={"metodo": "rag", "resultados": []}),
                 Traza(ejecucion_id="x", agente="analista", paso=2, herramienta="buscar_catalogo",
                       resultado={"metodo": "lexico", "respaldo": "429", "resultados": []}),
                 Traza(ejecucion_id="x", agente="analista", paso=3, herramienta="consultar_precios", resultado={}),
                 Traza(ejecucion_id="x", agente="analista", paso=4, herramienta="buscar_catalogo",
                       resultado={"metodo": "rag", "resultados": []})]
    assert _busquedas(registros) == {"rag": 2, "lexico": 1}
