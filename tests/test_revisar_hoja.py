"""Revisor de forma de la hoja de etiquetado (eval/revisar_hoja.py). Hojas inventadas; no usa eval/casos."""
from eval.revisar_hoja import revisar


def _e(modulos, presupuesto=8000, **kw):
    return {"descripcion": "x", "presupuesto": presupuesto, "perfil": [], "modulos": modulos, **kw}


def test_hoja_correcta_no_tiene_errores():
    r = revisar({"a": _e(["M04", "M05", "M06"]), "externo-01": _e(["M10"], fuera_catalogo=False)})
    assert r["errores"] == [] and r["avisos"] == [] and r["llenas"] == 2


def test_detecta_dependencias_que_faltan():
    r = revisar({"a": _e(["M05"]), "b": _e(["M09"]), "c": _e(["M12"])})
    assert any("a: faltan dependencias ['M04']" in x for x in r["errores"])
    assert any("b: faltan dependencias ['M08']" in x for x in r["errores"])
    assert any("c: faltan dependencias ['M11']" in x for x in r["errores"])


def test_detecta_que_no_cabe_en_el_presupuesto_contando_la_base():
    r = revisar({"a": _e(["M04", "M05", "M06", "M07"], presupuesto=8000)})   # 3000 + 5900 = 8900
    assert any("no cabe en $8,000" in x and "$900" in x for x in r["errores"])


def test_ids_inexistentes_base_y_externos_sin_fuera_catalogo():
    r = revisar({"a": _e(["M99"]), "b": _e(["M01", "M04"]), "externo-02": _e(["M04"])})
    assert any("a: ['M99'] no existen" in x for x in r["errores"])
    assert any("b: ['M01'] son de la base" in x for x in r["avisos"])
    assert any("externo-02: falta `fuera_catalogo`" in x for x in r["errores"])


def test_vacio_es_valido_si_ni_la_base_cabe_y_se_avisa_si_no():
    r = revisar({"a": _e([], presupuesto=2500), "b": _e([], presupuesto=9000)})
    assert not any(x.startswith("a:") for x in r["avisos"])
    assert any(x.startswith("b: `modulos` vacío") for x in r["avisos"])
