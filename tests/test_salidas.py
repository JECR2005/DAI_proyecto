"""Maqueta Jinja2 y cotizaciones en PDF (Gustavo). Sin modelo."""
import re

import pytest

from modulab import config
from modulab.tools import datos
from modulab.tools.salidas import (ArgsGenerarConfiguracion, ArgsGenerarCotizacionPdf, generar_configuracion,
                                   generar_cotizacion_pdf, generar_documento_oficial, lineas_de)


@pytest.fixture(autouse=True)
def _carpeta(tmp_path):
    marca = datos.carpeta_sesion.set(tmp_path)
    yield
    datos.carpeta_sesion.reset(marca)


def _maqueta(**kw) -> str:
    args = dict(modulos=["M05", "M06"], giro="estética infantil", nombre_negocio="Estética de ejemplo") | kw
    res = generar_configuracion(ArgsGenerarConfiguracion(**args))
    return open(res["maqueta_html"], encoding="utf-8").read()


def _texto_pdf(ruta: str) -> str:
    pypdf = pytest.importorskip("pypdf")
    return " ".join(p.extract_text() for p in pypdf.PdfReader(ruta).pages)


# ------------------------------------------------------------------ maqueta
def test_hay_un_fragmento_por_modulo_del_catalogo():
    for mid in datos.modulos():
        assert (config.TEMPLATES_DIR / "modulos" / f"{mid}.html.j2").exists(), mid


def test_la_maqueta_muestra_solo_los_modulos_activados_y_el_nombre_del_negocio():
    html = _maqueta()
    secciones = re.findall(r'<section id="(M\d{2})"', html)
    assert secciones == ["M01", "M02", "M03", "M04", "M05", "M06"]   # base + elegidos + Citas por dependencia
    assert "<h1>Estética de ejemplo</h1>" in html
    assert 'id="M07"' not in html and 'id="M10"' not in html


def test_cada_modulo_trae_su_vista_de_ejemplo():
    html = _maqueta(modulos=["M04", "M07"])
    assert 'class="horario libre"' in html      # agenda de Citas
    assert "Quedan 3" in html                   # aviso de Inventario


def test_la_maqueta_no_muestra_precios_ni_montos():
    html = _maqueta(modulos=["M04", "M05", "M06", "M07", "M08", "M09", "M10", "M11", "M12"])
    cuerpo = html.split("</style>", 1)[1]
    assert "$" not in cuerpo and not re.search(r"\b(pesos|mxn)\b", cuerpo, re.IGNORECASE)


def test_los_textos_del_configurador_se_escapan():
    html = _maqueta(bienvenida="<script>alert(1)</script>",
                    secciones=[{"id": "M05", "titulo": "<b>Avisos</b>", "texto": "Te avisamos"}])
    assert "<script>alert" not in html and "&lt;script&gt;" in html and "&lt;b&gt;Avisos" in html


def test_la_maqueta_avisa_que_son_datos_de_ejemplo():
    assert "datos de ejemplo" in _maqueta()


# ------------------------------------------------------------------ cotizaciones
def test_el_borrador_es_pdf_con_la_marca_borrador_y_sin_folio():
    res = generar_cotizacion_pdf(ArgsGenerarCotizacionPdf(modulos=["M04", "M05", "M06"]))
    assert res["archivo"].endswith("cotizacion_borrador.pdf") and res["total_mxn"] == 7300
    assert open(res["archivo"], "rb").read(5) == b"%PDF-"
    texto = _texto_pdf(res["archivo"])
    assert "BORRADOR" in texto and "Sin folio" in texto and "COT-" not in texto
    assert "$7,300.00" in texto


def test_la_cotizacion_oficial_lleva_folio_vigencia_y_los_precios_del_csv():
    lineas = lineas_de(["M04", "M05", "M06"])
    ruta = generar_documento_oficial(lineas, "COT-2026-0042", "2026-11-29T22:00:00", "2026-12-14")
    assert ruta.endswith("COT-2026-0042.pdf")
    texto = _texto_pdf(ruta)
    assert "COT-2026-0042" in texto and "2026-12-14" in texto and "BORRADOR" not in texto
    assert "$1,800.00" in texto and "$7,300.00" in texto   # Citas y el total salen del CSV


# ------------------------------------------------------------------ cuestionario de los dueños
def test_promedio_del_cuestionario(tmp_path):
    from eval.cuestionario.promedio import resumen
    archivo = tmp_path / "r.csv"
    archivo.write_text("sesion,fecha,giro,real,p1,p2,p3,p4,p5,comentario,traza\n"
                       "D1,2026-11-30,estética infantil,si,5,4,4,5,4,,abc\n"
                       "D2,2026-11-30,restaurante o venta de comida,no,4,3,4,4,3,,def\n", encoding="utf-8")
    r = resumen(archivo)
    assert r["promedio"] == pytest.approx((4.4 + 3.6) / 2) and r["reales"] == 1 and r["cumple"]
    assert r["por_pregunta"]["p2"] == 3.5
