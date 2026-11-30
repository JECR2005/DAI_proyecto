"""Trazas: archivo .jsonl siempre y, además, la tabla dbo.trazas. La traza nunca tumba la conversación."""
import json

import pytest

from modulab import config, db, tracing
from modulab.guion_estetica import DUENO, MODELO_SIMULADO
from modulab.llm import ClienteLLM, ProveedorSimulado
from modulab.orchestrator import Orquestador
from modulab.tracing import Trazador


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(config, "TRAZAS_DIR", tmp_path / "outputs" / "trazas")
    repo = db.RepositorioMemoria()
    db.usar(repo)
    return repo


def test_cada_paso_queda_en_el_archivo_y_en_la_base(entorno, tmp_path):
    t = Trazador(carpeta=tmp_path, en_base=True)
    t.registrar(agente="analista", paso=1, herramienta="buscar_catalogo", args={"consulta": "x"}, tokens_entrada=10)
    t.registrar(agente="analista", paso=2, herramienta="entregar_propuesta", resultado={"ok": True})
    assert len(t.archivo.read_text(encoding="utf-8").splitlines()) == 2
    guardadas = entorno.leer_trazas(t.ejecucion_id)
    assert [g.paso for g in guardadas] == [1, 2] and guardadas[0].tokens_entrada == 10
    assert guardadas[1].resultado == {"ok": True}
    assert t.error_en_base is None


def test_una_conversacion_completa_deja_las_mismas_trazas_en_archivo_y_base(entorno):
    orq = Orquestador(ClienteLLM([ProveedorSimulado(MODELO_SIMULADO)], usar_cache=False))
    for texto in DUENO:
        orq.responder("s1", texto)
    trazador = orq.sesiones["s1"].trazador
    en_archivo = [json.loads(l) for l in trazador.archivo.read_text(encoding="utf-8").splitlines()]
    en_base = entorno.leer_trazas(trazador.ejecucion_id)
    assert len(en_archivo) == len(en_base) == len(trazador.registros) > 10
    assert [t.herramienta for t in en_base] == [r["herramienta"] for r in en_archivo]


def test_si_la_base_falla_la_traza_sigue_en_el_archivo_y_no_se_vuelve_a_intentar(tmp_path):
    class BaseCaida(db.RepositorioMemoria):
        llamadas = 0

        def guardar_traza(self, traza):
            BaseCaida.llamadas += 1
            raise ConnectionError("SQL Server no responde")

    db.usar(BaseCaida())
    t = Trazador(carpeta=tmp_path, en_base=True)
    for paso in range(1, 6):
        t.registrar(agente="analista", paso=paso)
    assert len(t.archivo.read_text(encoding="utf-8").splitlines()) == 5  # nada se perdió
    assert BaseCaida.llamadas == 1  # una base caída no cuesta una espera por paso
    assert t.en_base is False and "ConnectionError" in t.error_en_base


def test_con_trazas_en_base_apagado_solo_hay_archivo(entorno, tmp_path):
    t = Trazador(carpeta=tmp_path, en_base=False)
    t.registrar(agente="analista", paso=1)
    assert entorno.trazas == [] and t.archivo.exists()


def test_leer_reconstruye_la_ejecucion_desde_la_base_o_desde_el_archivo(entorno):
    t = Trazador(en_base=True)
    t.registrar(agente="orquestador", paso=0, herramienta="emitir_cotizacion")
    assert [x.herramienta for x in tracing.leer(t.ejecucion_id)] == ["emitir_cotizacion"]
    entorno.trazas.clear()  # sin base: cae al archivo
    assert [x.herramienta for x in tracing.leer(t.ejecucion_id)] == ["emitir_cotizacion"]
    assert tracing.leer("no-existe") == []
