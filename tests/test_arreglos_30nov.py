"""Arreglos del 30-nov en el área de agentes (pendientes de docs/PENDIENTES.md, sección de Jesús).

1. Si la base falla al emitir, la confirmación no se pierde (pedido de Carlos en el PR #2).
2. V2 (validar_configuracion) y V7 (validar_folio) conectados al orquestador.
3. Un módulo no puede estar a la vez en "descartados" y en "fuera de presupuesto" (visto con Gemini el 29-nov).
4. La consola advierte que no se escriban datos de clientes, igual que la web.
"""
import copy
import json

import pytest

from modulab import config, db, validator
from modulab.confirmation import ProveedorConfirmacion
from modulab.guion_estetica import DUENO, MODELO_SIMULADO
from modulab.llm import ClienteLLM, ProveedorSimulado
from modulab.orchestrator import Orquestador
from modulab.schemas import Propuesta


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(config, "TRAZAS_DIR", tmp_path / "outputs" / "trazas")
    repo = db.RepositorioMemoria()
    db.usar(repo)
    return repo


def _orq(guion=MODELO_SIMULADO):
    return Orquestador(ClienteLLM([ProveedorSimulado(copy.deepcopy(guion))], usar_cache=False),
                       ProveedorConfirmacion("ui"))


def _hasta_propuesta(orq, sesion="s"):
    r = None
    for texto in DUENO:
        r = orq.responder(sesion, texto)
    assert r.requiere_confirmacion and r.accion_pendiente == "emitir_cotizacion"
    return r


class _BaseCaida:
    """Falla al emitir las primeras `veces` llamadas, como un SQL Server caído o sin permiso."""
    def __init__(self, repo, veces=1):
        self.repo, self.veces = repo, veces

    def __call__(self, *a, **kw):
        if self.veces > 0:
            self.veces -= 1
            raise ConnectionError("[08001] No se pudo conectar con SQL Server")
        return self._original(*a, **kw)


def _tumbar_emision(entorno, monkeypatch, veces=1):
    caida = _BaseCaida(entorno, veces)
    caida._original = entorno.emitir_cotizacion
    monkeypatch.setattr(entorno, "emitir_cotizacion", caida)


# ------------------------------------------------------------------ 1. la confirmación no se pierde
def test_si_la_base_falla_al_emitir_la_accion_sigue_pendiente_y_el_reintento_emite(entorno, monkeypatch):
    orq = _orq()
    _hasta_propuesta(orq)
    _tumbar_emision(entorno, monkeypatch)

    r = orq.confirmar("s", True)
    estado = orq.sesiones["s"]
    assert r.tipo == "confirmacion" and r.requiere_confirmacion and r.accion_pendiente == "emitir_cotizacion"
    assert "vuelve a presionar Confirmar" in r.texto and r.folio is None
    assert entorno.cotizaciones() == [] and len(estado.pendientes) == 1
    codigo = estado.codigo  # el perfil del cliente nuevo ya se creó

    r = orq.confirmar("s", True)  # el reintento: un clic nuevo crea un token nuevo
    assert r.tipo == "emitida" and r.folio and len(entorno.cotizaciones()) == 1
    # Sigue siendo cliente nuevo: se le da su código y no se le propone sobrescribir su propio perfil.
    assert r.codigo_negocio == codigo and codigo in r.texto and r.accion_pendiente is None
    assert len(entorno.perfiles) == 1 and entorno.historial == []


def test_si_la_base_falla_al_crear_el_perfil_tampoco_se_pierde_la_accion(entorno, monkeypatch):
    orq = _orq()
    _hasta_propuesta(orq)
    original = entorno.crear_perfil
    fallas = {"n": 1}

    def guardar_que_falla(*a, **kw):
        if fallas["n"]:
            fallas["n"] -= 1
            raise ConnectionError("[08001] No se pudo conectar con SQL Server")
        return original(*a, **kw)

    monkeypatch.setattr(entorno, "crear_perfil", guardar_que_falla)
    r = orq.confirmar("s", True)
    assert r.requiere_confirmacion and entorno.cotizaciones() == [] and orq.sesiones["s"].codigo is None
    r = orq.confirmar("s", True)
    assert r.tipo == "emitida" and r.codigo_negocio and len(entorno.cotizaciones()) == 1


def test_si_falla_solo_el_pdf_el_folio_queda_y_no_se_reintenta(entorno, monkeypatch):
    """Si la base ya guardó el folio, reintentar duplicaría la cotización: se informa y no se repite."""
    from modulab.tools import emision
    orq = _orq()
    _hasta_propuesta(orq)

    def pdf_roto(*a, **kw):
        raise OSError("No hay espacio en disco")

    monkeypatch.setattr(emision, "generar_documento_oficial", pdf_roto)
    r = orq.confirmar("s", True)
    assert r.tipo == "emitida" and r.folio and len(entorno.cotizaciones()) == 1
    assert "no se pudo generar el documento" in r.texto and not orq.sesiones["s"].pendientes


# ------------------------------------------------------------------ 2. V2 y V7 en el orquestador
def test_v2_si_la_configuracion_del_configurador_no_pasa_se_usa_la_generica(entorno, monkeypatch):
    orq = _orq()
    monkeypatch.setattr(validator, "validar_configuracion",
                        lambda cfg, modulos=None: ["V2: prueba forzada"] if cfg.get("bienvenida") else [])
    r = _hasta_propuesta(orq)
    cfg = json.loads(open(r.archivos["config"], encoding="utf-8").read())
    assert cfg["bienvenida"] == ""  # la genérica, no la del Configurador
    trazas = orq.sesiones["s"].trazador.registros
    assert any(t.agente == "validador" and t.error and "V2" in t.error for t in trazas)
    assert any(t.agente == "configurador" and t.error and "genérica" in t.error for t in trazas)


def test_v2_la_configuracion_correcta_se_conserva(entorno):
    orq = _orq()
    r = _hasta_propuesta(orq)
    cfg = json.loads(open(r.archivos["config"], encoding="utf-8").read())
    assert cfg["bienvenida"]  # la del Configurador
    assert not any(t.agente == "validador" and t.error and "V2" in (t.error or "")
                   for t in orq.sesiones["s"].trazador.registros)


def test_v7_se_revisa_el_folio_al_emitir(entorno, monkeypatch):
    orq = _orq()
    _hasta_propuesta(orq)
    llamadas = []
    original = validator.validar_folio

    def espia(folio, existentes=(), fecha=None, vigencia=None):
        llamadas.append((folio, list(existentes), fecha, vigencia))
        return original(folio, existentes, fecha, vigencia)

    monkeypatch.setattr(validator, "validar_folio", espia)
    r = orq.confirmar("s", True)
    assert r.tipo == "emitida" and len(llamadas) == 1
    folio, existentes, fecha, vigencia = llamadas[0]
    assert folio == r.folio and folio not in existentes and fecha and vigencia == r.vigencia
    assert not any(t.agente == "validador" and t.error for t in orq.sesiones["s"].trazador.registros
                   if t.error and "V7" in t.error)


def test_v7_un_folio_con_problema_queda_marcado_en_la_traza(entorno, monkeypatch):
    orq = _orq()
    _hasta_propuesta(orq)
    monkeypatch.setattr(validator, "validar_folio", lambda *a, **kw: ["V7: prueba forzada"])
    r = orq.confirmar("s", True)
    assert r.tipo == "emitida"  # ya quedó registrada: no se deshace, pero se reporta
    assert any(t.agente == "validador" and t.error and "V7" in t.error
               for t in orq.sesiones["s"].trazador.registros)


# ------------------------------------------------------------------ 3. descartado y fuera de presupuesto a la vez
def test_un_modulo_no_puede_estar_descartado_y_fuera_de_presupuesto():
    base = MODELO_SIMULADO["analista"][-1]["llamadas"][0]["args"]
    contradictoria = Propuesta.model_validate({**base, "descartados": base["descartados"] + [
        {"id": "M07", "motivo": "No vende tantos productos."}]})  # M07 ya está en fuera_presupuesto
    errores = validator.validar_propuesta(contradictoria)
    assert any("M07" in e and "descartado" in e and "fuera de presupuesto" in e for e in errores)
    assert validator.validar_propuesta(Propuesta.model_validate(base)) == []


# ------------------------------------------------------------------ 4. aviso de privacidad en la consola
def test_la_consola_advierte_que_no_se_escriban_datos_de_clientes(capsys, monkeypatch):
    from modulab import demo
    monkeypatch.setattr("builtins.input", lambda *a: "salir")
    demo.main(["--simulado"])
    assert "No escribas nombres, teléfonos ni datos de tus clientes" in capsys.readouterr().out
