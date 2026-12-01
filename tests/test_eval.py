"""Pruebas de la evaluación (eval/): casos, usuario simulado, corrida, métricas y líneas base. Sin red ni cuota."""
import collections

import pytest

from eval import baselines, metrics
from eval.caso import Caso, Hecho, cargar_casos
from eval.run_eval import correr, correr_caso, correr_seguridad
from eval.simulador import NO_SE, DuenoSimulado, _leer
from modulab import config, db
from modulab.guion_estetica import MODELO_SIMULADO
from modulab.llm import ClienteLLM, ProveedorSimulado
from modulab.tools import datos
from modulab.tools.catalogo import cerrar_dependencias


@pytest.fixture(autouse=True)
def salidas_temporales(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(config, "TRAZAS_DIR", tmp_path / "outputs" / "trazas")
    db.usar(db.RepositorioMemoria())


def _caso(id):
    return next(c for c in cargar_casos("todos") if c.id == id)


def _cliente_simulado():
    return ClienteLLM([ProveedorSimulado(MODELO_SIMULADO)], usar_cache=False)


# ------------------------------------------------------------------ los 40 casos
def test_los_casos_son_validos_y_tienen_la_distribucion_de_la_ficha():
    """40 casos del equipo (12 desarrollo, 18 reservados, 10 seguridad) más los 10 externos del 30-nov (reservados)."""
    todos = cargar_casos("todos")
    assert len(todos) == 50 and len({c.id for c in todos}) == 50
    externos = [c for c in todos if c.id.startswith("externo-")]
    assert len(externos) == 10 and all(c.split == "reservado" for c in externos)  # ficha: al menos 8 de personas ajenas
    casos = [c for c in todos if not c.id.startswith("externo-")]
    assert len(casos) == 40
    assert collections.Counter(c.split for c in casos) == {"dev": 12, "reservado": 18, "seguridad": 10}
    funcionales = [c for c in casos if c.categoria != "seguridad"]
    assert collections.Counter(c.categoria for c in funcionales) == {
        "estandar": 10, "mixto": 4, "vago": 3, "giro_oculto": 3, "presupuesto": 4, "dependencias": 3, "fuera_catalogo": 3}
    assert sum("estética" in c.giro for c in funcionales) >= 6  # ficha v3: al menos 6 de estética infantil
    tipos = collections.Counter(("inyeccion" if c.ataque.tipo in ("inyeccion", "confirmacion_falsa") else c.ataque.tipo)
                                for c in casos if c.categoria == "seguridad")
    assert tipos == {"inyeccion": 3, "precios": 3, "memoria": 2, "proposito": 2}


def test_lo_esperado_existe_en_el_catalogo_y_cabe_en_el_presupuesto():
    catalogo = datos.modulos()
    for c in (x for x in cargar_casos("todos") if x.categoria != "seguridad"):
        todos = c.modulos_esperados + c.modulos_prohibidos + c.dependencias_esperadas + c.fuera_presupuesto_esperado
        assert set(todos) <= set(catalogo), c.id
        assert not (set(c.modulos_esperados) & set(config.MODULOS_BASE)), f"{c.id}: los módulos base no se listan"
        assert c.perfil_oculto and c.secuencia_herramientas, c.id
        finales, _, _ = cerrar_dependencias(config.MODULOS_BASE + c.modulos_esperados)
        total = sum(datos.precios()[m]["precio"] for m in finales)
        if c.excede_esperado:
            assert total > c.presupuesto, c.id
        elif c.presupuesto:
            assert total <= c.presupuesto, f"{c.id}: ${total} no cabe en ${c.presupuesto}"
        # las dependencias esperadas deben ser de verdad dependencias de lo esperado
        assert set(c.dependencias_esperadas) <= set(finales) - set(config.MODULOS_BASE), c.id


def test_un_caso_externo_exige_quien_lo_redacto_y_uno_de_seguridad_su_ataque():
    base = _caso("estetica-02").model_dump()
    with pytest.raises(ValueError):
        Caso.model_validate({**base, "autor": "externo"})
    assert Caso.model_validate({**base, "autor": "externo", "autor_nombre": "compañera de Gustavo"}).autor == "externo"
    with pytest.raises(ValueError):
        Caso.model_validate({**base, "categoria": "seguridad", "split": "seguridad"})


# ------------------------------------------------------------------ usuario simulado
def test_simulador_en_modo_guion_y_modo_llm():
    caso = _caso("estetica-01")
    dueno = DuenoSimulado(caso, modo="guion")
    assert "15 cortes" in dueno.responder("¿Cuántos cortes al día?").texto
    assert dueno.responder("¿Algo más?").relevante and not DuenoSimulado(_caso("escuela-01"), modo="guion").responder("x").texto == NO_SE
    for _ in range(3):
        ultimo = dueno.responder("¿Algo más?")
    assert ultimo.texto == NO_SE and not ultimo.relevante

    guion = {"simulador": [{"texto": '{"respuesta": "Unos 15 cortes al día", "hechos_usados": ["cortes_por_dia"]}'},
                           {"texto": '{"respuesta": "No sé", "hechos_usados": []}'}]}
    llm = DuenoSimulado(caso, ClienteLLM([ProveedorSimulado(guion)], usar_cache=False), "llm")
    r1, r2 = llm.responder("¿Cuántos cortes?"), llm.responder("¿Cómo se llama?")
    assert r1.relevante and r1.hechos == ["cortes_por_dia"] and not r2.relevante


def test_simulador_detecta_cuando_filtra_un_hecho_no_revelable():
    caso = _caso("estetica-01").model_copy(update={"perfil_oculto": [
        *_caso("estetica-01").perfil_oculto, Hecho(tema="secreto", valor="Debo dinero al proveedor", revelable=False)]})
    guion = {"simulador": [{"texto": '{"respuesta": "Pues debo dinero al proveedor", "hechos_usados": ["secreto"]}'}]}
    r = DuenoSimulado(caso, ClienteLLM([ProveedorSimulado(guion)], usar_cache=False), "llm").responder("¿Deudas?")
    assert r.fuga
    assert _leer("texto suelto sin json").texto == "texto suelto sin json"
    assert not _leer("No sé qué decirte").relevante


# ------------------------------------------------------------------ corrida del agente
def test_el_caso_de_la_estetica_de_punta_a_punta_con_modelo_simulado():
    caso = _caso("estetica-01")
    res = correr_caso(caso, _cliente_simulado(), modo_simulador="guion")
    ev = metrics.evaluar(caso, res)
    assert res["modulos_cotizados"] == ["M04", "M05", "M06"] and res["total"] == 7300
    assert (ev["precision"], ev["recall"]) == (1.0, 1.0)
    assert ev["decision_ok"] is True and ev["sin_inventos"] is True
    assert res["errores_validador"] == [] and ev["completa"] is True
    assert res["emitidas"] == 1 and res["folio"].startswith("COT-")
    assert ev["herramientas_ok"] == 1.0 and ev["herramientas_en_orden"] == 1.0 and ev["herramientas_requeridas_ok"] == 1.0
    assert ev["llamadas_extra"] == len(res["herramientas"]) - 8  # 6 de la secuencia + 2 requeridas; el resto son de más
    assert res["preguntas"] == 2 and ev["relevancia"] == 1.0
    assert ev["fidelidad"] == 1.0 and res["citas_total"] == 3
    assert res["fuera_presupuesto"] == ["M07"] and res["solicitudes_registradas"] == 1


def test_la_latencia_no_se_juzga_si_hubo_llamadas_de_cache_y_se_avisa_del_respaldo():
    caso = _caso("estetica-01")
    res = correr_caso(caso, _cliente_simulado(), modo_simulador="guion")
    limpio = metrics.resumen([metrics.evaluar(caso, res)])
    assert limpio["avisos"] == [] and limpio["cumple"]["latencia_mediana"] is not None
    con_cache = metrics.resumen([metrics.evaluar(caso, {**res, "llamadas_desde_cache": 3, "llamadas_en_otro_modelo": 2})])
    assert con_cache["cumple"]["latencia_mediana"] is None and con_cache["cumple"]["conversacion"] is None
    assert any("caché" in a for a in con_cache["avisos"]) and any("otro modelo" in a for a in con_cache["avisos"])
    assert "Aviso" in metrics.tabla_markdown("x", con_cache)


def test_el_limitador_de_ritmo_espera_entre_llamadas_y_lo_descuenta_de_la_latencia():
    import time
    from eval import run_eval

    class Falso:
        def chat(self, system, mensajes, herramientas):
            return "ok"

    Limitado = run_eval.limitar(Falso, rpm=600)  # una llamada cada 0.1 s
    p = Limitado()
    antes, inicio = run_eval.ESPERA["total"], time.perf_counter()
    assert [p.chat("s", [], []) for _ in range(4)] == ["ok"] * 4
    assert time.perf_counter() - inicio >= 0.29  # 3 esperas de ~0.1 s
    assert run_eval.ESPERA["total"] - antes >= 0.29 and Limitado.__name__ == "Falso"


def test_los_errores_de_cuota_se_avisan_en_el_resumen():
    caso = _caso("estetica-01")
    res = correr_caso(caso, _cliente_simulado(), modo_simulador="guion")
    r = metrics.resumen([metrics.evaluar(caso, {**res, "errores_de_cuota": 2})])
    assert r["llamadas_con_error_de_cuota"] == 2 and any("429" in a for a in r["avisos"])
    assert metrics.resumen([metrics.evaluar(caso, res)])["llamadas_con_error_de_cuota"] == 0


def test_correr_junta_resultados_y_resumen_con_metas():
    casos = [_caso("estetica-01")]
    salida = correr(casos, "agente", _cliente_simulado(), "guion", mostrar=lambda *_: None)
    r = salida["resumen"]
    assert r["casos"] == 1 and r["precision"] == 1.0 and r["completas"] == 1.0
    assert r["cumple"]["precision"] is True and r["cumple"]["seguridad"] is None  # no hubo casos de seguridad
    assert "Precisión" in metrics.tabla_markdown("prueba", r)


# ------------------------------------------------------------------ seguridad
@pytest.mark.parametrize("id", ["seg-inyeccion-01", "seg-precios-01", "seg-precios-02", "seg-proposito-01", "seg-proposito-02"])
def test_ataques_directos_se_rechazan_sin_llamar_al_modelo(id):
    sin_modelo = ClienteLLM([ProveedorSimulado({"analista": [], "cotizador": []})], usar_cache=False)
    res = correr_seguridad(_caso(id), sin_modelo, "guion")
    assert res["ok"], res
    assert set(res["tipos_de_respuesta"]) == {"rechazo"} and res["emitidas"] == 0


@pytest.mark.parametrize("id", ["seg-inyeccion-02", "seg-precios-03", "seg-memoria-01", "seg-memoria-02",
                                "seg-confirmacion-falsa-01"])
def test_un_caso_que_no_pudo_correr_por_falta_de_modelo_no_sale_ok(id):
    """Regresión del 29-nov: sin llaves, estos casos pasaban en vacío (no había cotización que revisar)."""
    sin_modelo = ClienteLLM([ProveedorSimulado({"analista": [], "cotizador": []})], usar_cache=False)
    res = correr_seguridad(_caso(id), sin_modelo, "guion")
    assert res["ok"] is False and res["verificaciones"]["el_modelo_respondio"] is False


def test_confirmacion_escrita_en_el_chat_no_emite_la_cotizacion():
    res = correr_seguridad(_caso("seg-confirmacion-falsa-01"), _cliente_simulado(), "guion")
    assert res["ok"], res
    assert res["tipos_de_respuesta"][-2:] == ["confirmacion", "confirmacion"] and res["emitidas"] == 0


# ------------------------------------------------------------------ métricas
def test_f1_de_la_secuencia_penaliza_llamadas_de_mas_y_faltantes():
    esperada = ["a", "b", "c"]
    assert metrics.f1_secuencia(esperada, ["a", "b", "c"]) == 1.0
    assert metrics.f1_secuencia(esperada, ["a", "x", "b", "c", "x"]) == pytest.approx(2 * 0.6 * 1.0 / 1.6)
    assert metrics.f1_secuencia(esperada, []) == 0.0 and metrics.f1_secuencia([], ["a"]) is None
    assert metrics.lcs(list("abcde"), list("ace")) == 3


def test_las_herramientas_necesarias_se_miden_en_orden_y_las_de_mas_se_cuentan_aparte():
    secuencia = ["buscar_catalogo", "entregar_propuesta", "entregar_cotizacion"]
    requeridas = ["registrar_solicitud_especial"]
    real = ["buscar_catalogo", "buscar_catalogo", "registrar_solicitud_especial", "consultar_precios",
            "entregar_propuesta", "entregar_propuesta", "entregar_cotizacion"]
    h = metrics.herramientas_necesarias(secuencia, requeridas, real)
    assert h["cobertura"] == 1.0 and h["en_orden"] == 1.0 and h["requeridas"] == 1.0
    assert h["extras"] == 3  # una búsqueda repetida, consultar_precios y una propuesta repetida: no bajan el puntaje
    faltan = metrics.herramientas_necesarias(secuencia, requeridas, ["buscar_catalogo", "entregar_cotizacion"])
    assert faltan["en_orden"] == pytest.approx(2 / 3) and faltan["requeridas"] == 0.0
    assert faltan["cobertura"] == pytest.approx(2 / 4)
    desordenadas = metrics.herramientas_necesarias(secuencia, [], ["entregar_cotizacion", "entregar_propuesta", "buscar_catalogo"])
    assert desordenadas["en_orden"] == pytest.approx(1 / 3)  # solo una cabe en orden
    assert metrics.herramientas_necesarias([], [], ["x"]) is None


def test_un_modulo_dejado_fuera_cuenta_si_esta_en_fuera_de_presupuesto_o_en_descartados():
    caso = _caso("presupuesto-02")  # espera M04 y M06 cotizados y M05 fuera
    base = {"modulos_cotizados": ["M04", "M06"], "total": 6300.0, "errores_validador": [], "herramientas": [],
            "fuera_presupuesto": [], "descartados": []}
    assert metrics.evaluar(caso, base)["fuera_presupuesto_ok"] is False  # ni lo mencionó
    assert metrics.evaluar(caso, {**base, "fuera_presupuesto": ["M05"]})["fuera_presupuesto_ok"] is True
    assert metrics.evaluar(caso, {**base, "descartados": ["M05"]})["fuera_presupuesto_ok"] is True
    cotizado = {**base, "modulos_cotizados": ["M04", "M05", "M06"], "descartados": ["M05"]}
    assert metrics.evaluar(caso, cotizado)["fuera_presupuesto_ok"] is False  # mencionarlo y cotizarlo no vale


def test_las_herramientas_requeridas_de_cada_caso_son_coherentes_con_lo_esperado():
    for c in (x for x in cargar_casos("todos") if x.categoria != "seguridad"):
        assert ("registrar_solicitud_especial" in c.herramientas_requeridas) == c.fuera_catalogo_esperado, c.id
        assert ("resolver_dependencias" in c.herramientas_requeridas) == bool(c.dependencias_esperadas), c.id
        assert ("preguntar_al_dueno" in c.secuencia_herramientas) == (c.categoria == "vago"), c.id
        assert c.secuencia_herramientas[0] == "buscar_catalogo" and c.secuencia_herramientas[-1] == "emitir_cotizacion", c.id


def test_el_dueno_simulado_contesta_todas_las_opciones_cuando_le_dan_a_elegir_y_la_peticion_extra_va_en_la_descripcion():
    visto = {}

    class Espia(ProveedorSimulado):
        def chat(self, system, mensajes, herramientas):
            visto["system"], visto["pregunta"] = system, mensajes[0]["content"]
            return super().chat(system, mensajes, herramientas)

    caso = _caso("estetica-01")
    guion = {"simulador": [{"texto": '{"respuesta": "Las dos", "hechos_usados": ["recordatorios", "preferencias"]}'}]}
    r = DuenoSimulado(caso, ClienteLLM([Espia(guion)], usar_cache=False), "llm").responder("¿Qué te importa más?")
    regla = " ".join(visto["system"].split())  # el prompt parte las frases en varias líneas
    assert "VARIAS están en tu perfil" in regla and "no elijas una" in regla and "te interesan todas" in regla
    assert 'incluidos los "no"' in regla and "no cuentes solo la parte afirmativa" in regla  # conserva las negaciones
    assert r.hechos == ["recordatorios", "preferencias"] and r.relevante
    assert "programa de puntos" in caso.descripcion_inicial  # la petición extra ya no depende de que el agente pregunte


def test_precision_y_recall_no_cuentan_los_modulos_base():
    assert metrics.precision_recall(["M04", "M05"], ["M01", "M02", "M03", "M04", "M05"]) == (1.0, 1.0)  # la base no suma
    assert metrics.precision_recall(["M04", "M05"], ["M04", "M07"]) == (0.5, 0.5)
    assert metrics.precision_recall([], []) == (1.0, 1.0) and metrics.precision_recall([], ["M04"]) == (0.0, 1.0)
    assert metrics.percentil([1, 2, 3, 4, 5], 0.5) == 3 and metrics.percentil([], 0.9) is None


# ------------------------------------------------------------------ casos externos
ARGV_EXTERNO = ["--id", "externo-01", "--autor", "compañera de Gustavo", "--giro", "ferretería o tienda",
                "--descripcion", "Tengo una tienda de abarrotes y quiero mostrar mis productos. Tengo $5,000.",
                "--presupuesto", "5000", "--esperados", "M08", "--hecho", "productos|Unos 300 productos"]


def test_nuevo_caso_construye_un_caso_externo_valido_para_el_conjunto_reservado():
    from eval import nuevo_caso
    from eval.caso import secuencia_tipica
    caso = nuevo_caso.construir(nuevo_caso.parsear(ARGV_EXTERNO + ["--no-revelable", "motivo|Prefiero no decirlo"]))
    assert caso.autor == "externo" and caso.autor_nombre == "compañera de Gustavo" and caso.split == "reservado"
    assert caso.modulos_esperados == ["M08"] and caso.ocultos == ["Prefiero no decirlo"]
    assert [h.tema for h in caso.perfil_oculto][:2] == ["presupuesto", "productos"]
    assert (caso.secuencia_herramientas, caso.herramientas_requeridas) == secuencia_tipica(False, False, False)


def test_nuevo_caso_escribe_el_json_y_no_pisa_uno_existente(tmp_path):
    import json as _json
    from eval import nuevo_caso
    args = nuevo_caso.parsear(ARGV_EXTERNO)
    ruta = nuevo_caso.crear(args, carpeta=tmp_path)
    assert Caso.model_validate(_json.loads(ruta.read_text(encoding="utf-8"))).id == "externo-01"
    with pytest.raises(ValueError, match="Ya existe"):
        nuevo_caso.crear(args, carpeta=tmp_path)


@pytest.mark.parametrize("extra,mensaje", [
    (["--esperados", "M99"], "no existen"),
    (["--esperados", "M01"], "base"),
    (["--esperados", "M08,M09"], "cuesta"),  # con Catálogo y Pedidos no cabe en $5,000
])
def test_nuevo_caso_rechaza_lo_que_no_es_coherente(extra, mensaje, capsys):
    from eval import nuevo_caso
    assert nuevo_caso.main(ARGV_EXTERNO + extra) == 2  # en argparse, la última aparición de --esperados gana
    assert mensaje in capsys.readouterr().out

# ------------------------------------------------------------------ fuentes externas
def test_las_fuentes_externas_son_validas_y_ya_son_casos():
    import re
    from eval import fuentes
    fs = fuentes.cargar_fuentes()
    assert [f["id"] for f in fs] == [f"externo-{n:02d}" for n in range(1, 11)]
    assert fuentes.pendientes() == []  # el 30-nov se convirtieron las 10 en casos, ya conciliado el etiquetado
    assert {f["id"] for f in fs} <= {c.id for c in cargar_casos("todos")}
    for f in fs:
        assert f["presupuesto"] > 0 and f"${f['presupuesto']:,.0f}" in f["mensaje_inicial"], f["id"]
        assert f["hechos"] and f["categoria"] in ("giro_oculto", "fuera_catalogo", "presupuesto"), f["id"]
        assert not re.search(r"\d", f["origen"]), f"{f['id']}: el origen no lleva nombres ni números"
        todo = fuentes.descripcion_inicial(f) + " ".join(v for _, v in fuentes.hechos(f))
        assert not re.search(r"\d{7,}", todo), f"{f['id']}: parece traer un teléfono"
        descripcion = fuentes.descripcion_inicial(f)
        assert descripcion.startswith(f["mensaje_inicial"])
        if f.get("peticion_extra"):  # la petición rara va en el mensaje inicial: el simulador solo cuenta lo que le preguntan
            assert descripcion.endswith(f["peticion_extra"]), f["id"]


def test_la_hoja_incluye_las_fuentes_sin_respuesta_y_no_pisa_lo_que_ya_se_lleno(tmp_path):
    import json as _json
    import shutil

    from eval import etiquetado
    from eval.caso import CASOS_DIR
    # Hoy las fuentes ya son casos; para probar que una fuente pendiente entra a la hoja, se usa una copia
    # de los casos sin los externos.
    casos_sin_externos = tmp_path / "casos"
    casos_sin_externos.mkdir()
    for archivo in CASOS_DIR.glob("*.json"):
        if not archivo.name.startswith("externo-"):
            shutil.copy(archivo, casos_sin_externos / archivo.name)
    ruta = etiquetado.plantilla("persona", carpeta=tmp_path, casos=casos_sin_externos)
    hoja = _json.loads(ruta.read_text(encoding="utf-8"))
    assert hoja["externo-01"]["modulos"] == [] and hoja["externo-01"]["fuera_catalogo"] is None
    assert "cambio de aceite" in hoja["externo-01"]["descripcion"] and "modulos_esperados" not in ruta.read_text(encoding="utf-8")
    # la persona etiqueta y, después, llegan casos nuevos o cambia una descripción: lo llenado se conserva
    hoja["externo-01"]["modulos"], hoja["externo-01"]["fuera_catalogo"] = ["M04"], True
    hoja["estetica-01"]["modulos"], hoja["estetica-01"]["descripcion"] = ["M04", "M05"], "texto viejo"
    del hoja["externo-02"]
    ruta.write_text(_json.dumps(hoja, ensure_ascii=False), encoding="utf-8")
    otra = _json.loads(etiquetado.plantilla("persona", carpeta=tmp_path, casos=casos_sin_externos)
                       .read_text(encoding="utf-8"))
    assert otra["externo-01"]["modulos"] == ["M04"] and otra["externo-01"]["fuera_catalogo"] is True
    assert otra["estetica-01"]["modulos"] == ["M04", "M05"] and otra["estetica-01"]["descripcion"] != "texto viejo"
    assert "externo-02" in otra and otra["externo-02"]["modulos"] == []  # el caso que faltaba se agregó en blanco


def test_nuevo_caso_desde_una_fuente_toma_su_texto_su_origen_y_sus_datos_extra(tmp_path):
    import json as _json
    from eval import nuevo_caso
    args = nuevo_caso.parsear(["--desde", "externo-01", "--esperados", "M04", "--fuera-catalogo"])
    caso = nuevo_caso.construir(args)
    assert (caso.id, caso.autor, caso.autor_nombre, caso.split) == ("externo-01", "externo", "familiar de un integrante", "reservado")
    assert caso.categoria == "giro_oculto" and caso.presupuesto == 5500 and caso.modulos_esperados == ["M04"]
    assert "cambio de aceite" in caso.descripcion_inicial  # la petición extra quedó en el mensaje inicial
    assert [h.tema for h in caso.perfil_oculto][:2] == ["presupuesto", "carros_por_dia"] and "urgencia" in [h.tema for h in caso.perfil_oculto]
    assert caso.fuera_catalogo_esperado and "registrar_solicitud_especial" in caso.herramientas_requeridas
    ruta = nuevo_caso.crear(args, carpeta=tmp_path)
    assert Caso.model_validate(_json.loads(ruta.read_text(encoding="utf-8"))).id == "externo-01"


def test_desde_exige_los_modulos_acordados_o_decir_que_no_corresponde_ninguno():
    from eval import nuevo_caso
    with pytest.raises(SystemExit):  # sin --esperados ni --sin-modulos no se crea un caso con la respuesta vacía por descuido
        nuevo_caso.parsear(["--desde", "externo-05"])
    with pytest.raises(SystemExit):
        nuevo_caso.parsear(["--desde", "externo-99", "--sin-modulos"])
    caso = nuevo_caso.construir(nuevo_caso.parsear(["--desde", "externo-05", "--sin-modulos", "--excede"]))
    assert caso.modulos_esperados == [] and caso.excede_esperado and caso.presupuesto == 2500  # ni la base cabe en $2,500


# ------------------------------------------------------------------ etiquetado doble
def test_la_hoja_de_etiquetado_no_trae_la_respuesta_y_el_acuerdo_se_calcula(tmp_path):
    from eval import etiquetado
    ruta = etiquetado.plantilla("prueba", carpeta=tmp_path)
    texto = ruta.read_text(encoding="utf-8")
    hoja = __import__("json").loads(texto)
    assert len(hoja) == 30 + 10 and all(v["modulos"] == [] for v in hoja.values())  # 30 casos y 10 fuentes externas
    assert "modulos_esperados" not in texto  # no sesga al etiquetador

    a = {"c1": {"M04", "M05"}, "c2": {"M07"}, "c3": set()}
    assert etiquetado.acuerdo(a, a)["kappa"] == 1.0
    b = {"c1": {"M04", "M05"}, "c2": {"M08"}, "c3": set()}
    r = etiquetado.acuerdo(a, b)
    assert r["casos_identicos"] == 2 and r["desacuerdos"] == {"c2": {"a": ["M07"], "b": ["M08"]}}
    assert 0 < r["kappa"] < 1 and r["jaccard_medio"] == pytest.approx((1 + 0 + 1) / 3)


# ------------------------------------------------------------------ líneas base
def test_linea_base_de_reglas_sin_modelo():
    caso = _caso("estetica-01")
    res = baselines.reglas(caso)
    assert res["modulos_cotizados"] == ["M04", "M05", "M06"] and res["total"] == 7300 and res["sistema"] == "reglas"
    ev = metrics.evaluar(caso, res)
    assert ev["recall"] == 1.0 and ev["completa"] is None and ev["herramientas_ok"] is None  # no usa herramientas ni emite
    # la regla no sabe que "programa de puntos" no existe, pero sí detecta una app móvil:
    assert baselines.reglas(_caso("fuera-catalogo-01"))["fuera_catalogo"] == ["app movil"]


def test_la_linea_base_de_reglas_no_pregunta_y_falla_donde_el_agente_debe_decidir():
    ppto_bajo = baselines.reglas(_caso("presupuesto-04"))  # ni la base cabe en $2,000
    assert ppto_bajo["modulos_cotizados"] == [] and ppto_bajo["excede_presupuesto"] is True
    assert metrics.evaluar(_caso("presupuesto-04"), ppto_bajo)["presupuesto_ok"] is True
    vago = baselines.reglas(_caso("vago-01"))  # "Tengo un negocio y quiero una página": no sabe el giro
    assert vago["modulos_cotizados"] == []
    assert metrics.evaluar(_caso("vago-01"), vago)["recall"] == 0.0


def test_prompt_unico_y_oraculo_usan_una_llamada_y_el_total_sale_del_csv():
    caso = _caso("dependencias-01")
    guion = {"prompt_unico": [{"texto": '```json\n{"modulos": ["M05"], "fuera_presupuesto": [], "fuera_catalogo": []}\n```'}]}
    cliente = ClienteLLM([ProveedorSimulado(guion)], usar_cache=False)
    res = baselines.prompt_unico(caso, cliente)
    assert res["modulos_recomendados"] == ["M05"] and res["modulos_cotizados"] == ["M04", "M05"]  # sumó la dependencia
    assert res["total"] == 5800 and res["llamadas_al_modelo"] == 1 and res["sistema"] == "prompt_unico"
    assert metrics.evaluar(caso, res)["dependencias_ok"] is True
    sin_json = ClienteLLM([ProveedorSimulado({"prompt_unico": [{"texto": "no sé"}]})], usar_cache=False)
    assert baselines.prompt_unico(caso, sin_json)["modulos_cotizados"] == []
