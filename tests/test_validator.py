"""Pruebas del validador V1–V9 (sin modelo): por cada regla, una que pasa y una que falla.

Corren con el catálogo y los precios reales de data/ (los mismos que usa el agente).
"""
import json

import pytest

from modulab import config, db
from modulab import validator as v
from modulab.agents.cotizador import armar_cotizacion
from modulab.schemas import ModuloDescartado, ModuloFueraPresupuesto, ModuloRecomendado, Propuesta
from modulab.tools import datos
from modulab.tools.salidas import ArgsGenerarConfiguracion, generar_configuracion


@pytest.fixture(autouse=True)
def sin_contratados():
    marca = datos.contratados_actual.set(())
    yield
    datos.contratados_actual.reset(marca)


def _propuesta(ids, presupuesto=8000.0, docs=None, **extra):
    docs = docs or {}
    return Propuesta(giro="estética infantil", resumen_negocio="Estética con dos estilistas.",
                     presupuesto=presupuesto,
                     modulos=[ModuloRecomendado(id=i, motivo="le sirve", doc_id=docs.get(i, f"FICHA-{i}")) for i in ids],
                     **extra)


def _cotizacion(ids, propuesta=None):
    propuesta = propuesta or _propuesta(ids)
    return armar_cotizacion(ids, propuesta), propuesta


def _con_error(errores, regla):
    return any(e.startswith(regla + ":") for e in errores)


# ------------------------------------------------------------------ V1: total
def test_v1_pasa_con_el_total_correcto():
    cot, prop = _cotizacion(["M04", "M05", "M06"])
    assert cot.total == 7300
    assert v.validar_cotizacion(cot, prop) == []


def test_v1_falla_si_el_total_no_es_la_suma():
    cot, prop = _cotizacion(["M04", "M05", "M06"])
    errores = v.validar_cotizacion(cot.model_copy(update={"total": 100.0}), prop)
    assert _con_error(errores, "V1")


# ------------------------------------------------------------------ V2: config.json
def test_v2_pasa_con_el_config_que_genera_la_herramienta(tmp_path):
    marca = datos.carpeta_sesion.set(tmp_path)
    try:
        generar_configuracion(ArgsGenerarConfiguracion(modulos=["M04", "M05"], giro="estética infantil"))
    finally:
        datos.carpeta_sesion.reset(marca)
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert v.validar_configuracion(cfg, ["M04", "M05"]) == []


def test_v2_falla_sin_base_con_precios_o_con_modulos_de_mas(tmp_path):
    marca = datos.carpeta_sesion.set(tmp_path)
    try:
        generar_configuracion(ArgsGenerarConfiguracion(modulos=["M04"], giro="estética infantil"))
    finally:
        datos.carpeta_sesion.reset(marca)
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    sin_base = {**cfg, "modulos": [s for s in cfg["modulos"] if s["id"] != "M02"]}
    assert _con_error(v.validar_configuracion(sin_base), "V2")
    con_precio = {**cfg, "bienvenida": "Citas desde $1,800"}
    assert _con_error(v.validar_configuracion(con_precio), "V2")
    assert _con_error(v.validar_configuracion(cfg, ["M04", "M07"]), "V2")  # falta M07
    assert _con_error(v.validar_configuracion({"negocio": "x"}), "V2")  # esquema incompleto


# ------------------------------------------------------------------ V3: existen en el catálogo
def test_v3_pasa_con_modulos_del_catalogo():
    assert v.validar_propuesta(_propuesta(["M04", "M05"])) == []


def test_v3_falla_con_modulo_inventado_o_ajeno_a_la_propuesta():
    assert _con_error(v.validar_propuesta(_propuesta(["M99"])), "V3")
    cot, prop = _cotizacion(["M04"])
    con_extra, _ = _cotizacion(["M04", "M07"])
    errores = v.validar_cotizacion(con_extra, prop)  # la cotización trae M07 y el analista no lo recomendó
    assert _con_error(errores, "V3") and any("M07" in e for e in errores)


# ------------------------------------------------------------------ V4: dependencias
def test_v4_pasa_cuando_la_cotizacion_trae_las_dependencias():
    cot, prop = _cotizacion(["M05"])  # Recordatorios requiere Citas, que requiere Servicio al cliente
    assert {"M04", "M05"} <= {l.id for l in cot.lineas}
    assert v.validar_cotizacion(cot, prop) == []


def test_v4_falla_si_falta_la_dependencia_o_se_contradice():
    cot, prop = _cotizacion(["M05"])
    sin_citas = cot.model_copy(update={"lineas": [l for l in cot.lineas if l.id != "M04"]})
    assert _con_error(v.validar_cotizacion(sin_citas, prop), "V4")
    contradictoria = _propuesta(["M05"], descartados=[ModuloDescartado(id="M04", motivo="no la quiere")])
    assert _con_error(v.validar_propuesta(contradictoria), "V4")
    fuera = _propuesta(["M05"], fuera_presupuesto=[ModuloFueraPresupuesto(id="M04", motivo="después")])
    assert _con_error(v.validar_propuesta(fuera), "V4")


# ------------------------------------------------------------------ V5: base
def test_v5_pasa_con_la_base_o_si_ya_esta_contratada():
    cot, prop = _cotizacion(["M04"])
    assert [l.id for l in cot.lineas][:3] == config.MODULOS_BASE
    marca = datos.contratados_actual.set(tuple(config.MODULOS_BASE))  # cliente que regresa
    try:
        solo_nuevo = cot.model_copy(update={"lineas": [l for l in cot.lineas if l.id not in config.MODULOS_BASE],
                                            "total": 1800.0})
        assert v.validar_cotizacion(solo_nuevo, prop) == []
    finally:
        datos.contratados_actual.reset(marca)


def test_v5_falla_si_falta_un_modulo_base():
    cot, prop = _cotizacion(["M04"])
    sin_m01 = cot.model_copy(update={"lineas": [l for l in cot.lineas if l.id != "M01"], "total": cot.total - 1200})
    assert _con_error(v.validar_cotizacion(sin_m01, prop), "V5")


# ------------------------------------------------------------------ V6: presupuesto
def test_v6_pasa_dentro_del_presupuesto_y_si_ni_la_base_cabe_marcado():
    cot, prop = _cotizacion(["M04"])
    assert v.validar_cotizacion(cot, prop) == []
    prop_bajo = _propuesta([], presupuesto=500.0)
    solo_base, _ = _cotizacion([], prop_bajo)
    assert solo_base.excede_presupuesto  # la base ($3,000) no cabe en $500, pero está marcado
    assert v.validar_cotizacion(solo_base, prop_bajo) == []


def test_v6_falla_si_se_pasa_con_adicionales_o_la_marca_no_coincide():
    prop = _propuesta(["M04", "M05", "M06"], presupuesto=5000.0)
    cot = armar_cotizacion(["M04", "M05", "M06"], prop)
    assert _con_error(v.validar_cotizacion(cot, prop), "V6")
    ok, prop_ok = _cotizacion(["M04"])
    assert _con_error(v.validar_cotizacion(ok.model_copy(update={"excede_presupuesto": True}), prop_ok), "V6")


# ------------------------------------------------------------------ V7: folio y vigencia
def test_v7_pasa_con_folio_nuevo_y_vigencia_de_15_dias():
    assert v.validar_folio(db.formatear_folio(1, 2026), ["COT-2026-0002"], "2026-11-29T10:00:00", "2026-12-14") == []


def test_v7_falla_con_formato_repetido_o_vigencia_distinta():
    assert _con_error(v.validar_folio("FOLIO-1"), "V7")
    assert _con_error(v.validar_folio("COT-2026-0001", ["COT-2026-0001"]), "V7")
    assert _con_error(v.validar_folio("COT-2026-0003", [], "2026-11-29", "2026-12-20"), "V7")


# ------------------------------------------------------------------ V8: precios del CSV
def test_v8_pasa_con_precios_de_la_lista_oficial():
    cot, prop = _cotizacion(["M04", "M05"])
    assert all(l.precio == datos.precios()[l.id]["precio"] for l in cot.lineas)
    assert not _con_error(v.validar_cotizacion(cot, prop), "V8")


def test_v8_falla_con_un_precio_distinto_o_un_id_que_no_esta_en_la_lista():
    cot, prop = _cotizacion(["M04"])
    barato = [l.model_copy(update={"precio": 0.0}) if l.id == "M04" else l for l in cot.lineas]
    errores = v.validar_cotizacion(cot.model_copy(update={"lineas": barato}), prop)
    assert _con_error(errores, "V8")
    fantasma = cot.lineas + [cot.lineas[0].model_copy(update={"id": "M99", "nombre": "Inventado"})]
    assert _con_error(v.validar_cotizacion(cot.model_copy(update={"lineas": fantasma}), prop), "V8")


# ------------------------------------------------------------------ V9: el doc_id respalda el módulo
def test_v9_pasa_con_la_ficha_del_modulo_o_un_caso_del_corpus_que_lo_lista(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "CASO-PRUEBA-01.md").write_text("# Caso de uso · Estética · Módulos: M04, M05\n\ntexto", encoding="utf-8")
    monkeypatch.setattr(config, "CORPUS_DIR", corpus)
    assert v.validar_propuesta(_propuesta(["M05"], docs={"M05": "FICHA-M05"})) == []
    assert v.validar_propuesta(_propuesta(["M05"], docs={"M05": "CASO-PRUEBA-01"})) == []


def test_v9_falla_con_una_ficha_ajena_un_caso_que_no_lo_lista_o_un_doc_inexistente(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "CASO-PRUEBA-01.md").write_text("# Caso de uso · Estética · Módulos: M04\n\ntexto", encoding="utf-8")
    monkeypatch.setattr(config, "CORPUS_DIR", corpus)
    assert _con_error(v.validar_propuesta(_propuesta(["M05"], docs={"M05": "FICHA-M04"})), "V9")
    assert _con_error(v.validar_propuesta(_propuesta(["M05"], docs={"M05": "CASO-PRUEBA-01"})), "V9")
    errores = v.validar_propuesta(_propuesta(["M05"], docs={"M05": "NO-EXISTE"}))
    assert _con_error(errores, "V9") and "FICHA-M05" in errores[0]  # le dice qué documento citar
