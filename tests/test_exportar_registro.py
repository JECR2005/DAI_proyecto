"""Registro de conversaciones para Google Sheets (modulab/exportar_registro.py), sin red ni Google."""
import copy
import csv

import pytest

from modulab import config, db
from modulab.confirmation import ProveedorConfirmacion
from modulab.exportar_registro import COLUMNAS, PESTANA, escribir_csv, main, registro, subir_a_sheets
from modulab.guion_estetica import DUENO, MODELO_SIMULADO
from modulab.llm import ClienteLLM, ProveedorSimulado
from modulab.orchestrator import Orquestador


@pytest.fixture(autouse=True)
def entorno(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUTPUTS_DIR", tmp_path / "outputs")
    monkeypatch.setattr(config, "TRAZAS_DIR", tmp_path / "outputs" / "trazas")
    repo = db.RepositorioMemoria()
    db.usar(repo)
    return repo


def _conversar(sesion, confirmar=None):
    orq = Orquestador(ClienteLLM([ProveedorSimulado(copy.deepcopy(MODELO_SIMULADO))], usar_cache=False),
                      ProveedorConfirmacion("ui"))
    for texto in DUENO:
        orq.responder(sesion, texto)
    if confirmar is not None:
        return orq.confirmar(sesion, confirmar)
    return None


def test_un_renglon_por_conversacion_de_clientes_y_nada_de_evaluacion_ni_pruebas(entorno):
    emitida = _conversar("web-1a2b3c4d", confirmar=True)
    _conversar("demo")                       # propuesta sin emitir, desde la consola
    _conversar("eval_estetica-01")           # evaluación: no es cliente
    _conversar("dev_estetica")               # casos de desarrollo: no es cliente
    filas, aviso = registro(incluir_simulado=True)
    assert aviso is None and len(filas) == 2
    por_origen = {f["origen"]: f for f in filas}
    web, consola = por_origen["web"], por_origen["consola"]

    assert web["estado"] == "emitida" and web["folio"] == emitida.folio and web["total_emitido"] == 7300
    assert web["codigo_negocio"] == emitida.codigo_negocio  # sale de la base (folio -> código)
    assert web["giro"] == "estética infantil" and web["presupuesto"] == 8000 and web["preguntas"] == 2
    assert web["modulos"] == "M04 Citas, M05 Recordatorios, M06 Expediente de clientes"
    assert web["fuera_presupuesto"] == "M07 Inventario"
    assert "puntos" in web["solicitudes_especiales"].lower()
    assert consola["estado"] == "propuesta sin emitir" and consola["folio"] == "" and consola["codigo_negocio"] == ""
    assert set(web) == set(COLUMNAS)


def test_no_exporta_lo_que_escribio_el_dueno(entorno, tmp_path):
    _conversar("web-1a2b3c4d", confirmar=True)
    filas, _ = registro(incluir_simulado=True)
    texto = open(escribir_csv(filas, tmp_path / "registro.csv"), encoding="utf-8-sig").read()
    for mensaje in DUENO:
        assert mensaje not in texto
    assert "cuaderno" not in texto and "15 cortes" not in texto


def test_cliente_que_regresa_lleva_su_codigo_aunque_no_emita(entorno):
    primera = _conversar("web-aaaaaaaa", confirmar=True)
    orq = Orquestador(ClienteLLM([ProveedorSimulado({"analista": [{"llamadas": [{"nombre": "preguntar_al_dueno",
                      "args": {"pregunta": "¿Qué te gustaría agregar?"}}]}], "cotizador": []})], usar_cache=False),
                      ProveedorConfirmacion("ui"))
    orq.responder("web-bbbbbbbb", f"Hola, soy {primera.codigo_negocio}")
    regreso = next(f for f in registro(incluir_simulado=True)[0] if f["sesion"] == "web-bbbbbbbb")
    assert regreso["cliente_que_regresa"] == "sí" and regreso["codigo_negocio"] == primera.codigo_negocio
    assert regreso["estado"] == "sin propuesta"


def test_si_la_base_no_responde_el_registro_sale_con_aviso(entorno, monkeypatch):
    _conversar("web-1a2b3c4d", confirmar=True)

    def caida():
        raise ConnectionError("[08001] sin SQL Server")

    monkeypatch.setattr(entorno, "cotizaciones", caida)
    filas, aviso = registro(incluir_simulado=True)
    assert len(filas) == 1 and filas[0]["folio"] and "ConnectionError" in aviso


class _PestanaFalsa:
    def __init__(self):
        self.valores, self.limpiada = None, False

    def clear(self):
        self.limpiada = True

    def update(self, range_name=None, values=None):
        self.valores = values


class _HojaFalsa:
    url = "https://docs.google.com/spreadsheets/d/HOJA"

    def __init__(self):
        self.pestanas = {}

    def worksheet(self, titulo):
        if titulo not in self.pestanas:
            raise LookupError(titulo)
        return self.pestanas[titulo]

    def add_worksheet(self, title, rows, cols):
        self.pestanas[title] = _PestanaFalsa()
        return self.pestanas[title]


class _ClienteFalso:
    def __init__(self):
        self.hoja = _HojaFalsa()

    def open_by_key(self, clave):
        assert clave == "HOJA"
        return self.hoja


def test_sube_a_sheets_reescribiendo_la_pestana_sin_duplicar(entorno):
    _conversar("web-1a2b3c4d", confirmar=True)
    filas, _ = registro(incluir_simulado=True)
    cliente = _ClienteFalso()
    url = subir_a_sheets(filas, "HOJA", "", cliente=cliente)
    pestana = cliente.hoja.pestanas[PESTANA]
    assert url.endswith("/HOJA") and pestana.limpiada
    assert pestana.valores[0] == COLUMNAS and len(pestana.valores) == 2
    subir_a_sheets(filas, "HOJA", "", cliente=cliente)  # segunda exportación: misma cantidad de renglones
    assert len(cliente.hoja.pestanas[PESTANA].valores) == 2


def test_cli_csv(entorno, tmp_path, capsys):
    _conversar("web-1a2b3c4d", confirmar=True)
    salida = tmp_path / "registro.csv"
    assert main(["--csv", str(salida), "--incluir-simulado"]) == 0
    filas = list(csv.DictReader(open(salida, encoding="utf-8-sig")))
    assert len(filas) == 1 and filas[0]["estado"] == "emitida"
    assert "Conversaciones de clientes: 1 (1 con cotización emitida)" in capsys.readouterr().out


def test_cli_sheets_sin_configurar_explica_que_falta(entorno, monkeypatch):
    monkeypatch.setattr(config, "SHEETS_ID", "")
    with pytest.raises(SystemExit, match="MODULAB_SHEETS_ID"):
        main(["--sheets"])


def test_las_demos_simuladas_no_cuentan_como_clientes(entorno):
    _conversar("demo")  # el modelo simulado de las pruebas equivale a `python -m modulab.demo --simulado`
    assert registro()[0] == [] and len(registro(incluir_simulado=True)[0]) == 1


def test_montos_enteros_sin_decimales(entorno):
    _conversar("web-1a2b3c4d", confirmar=True)
    fila = registro(incluir_simulado=True)[0][0]
    assert fila["presupuesto"] == 8000 and isinstance(fila["presupuesto"], int) and fila["total_emitido"] == 7300


def test_con_log_todo_va_al_archivo_incluidos_los_errores(entorno, tmp_path, monkeypatch, capsys):
    """La tarea programada corre con pythonw (sin consola): si algo falla debe quedar escrito, no perderse."""
    _conversar("web-1a2b3c4d", confirmar=True)
    log = tmp_path / "registro_automatico.log"
    assert main(["--csv", str(tmp_path / "r.csv"), "--incluir-simulado", "--log", str(log)]) == 0
    monkeypatch.setattr(config, "SHEETS_ID", "")
    assert main(["--sheets", "--log", str(log)]) == 1  # sin hoja configurada: error anotado, sin excepción
    lineas = log.read_text(encoding="utf-8").splitlines()
    assert lineas[0].startswith("[") and "Conversaciones de clientes: 1" in lineas[0]
    assert any("ERROR" in l and "MODULAB_SHEETS_ID" in l for l in lineas)
    assert capsys.readouterr().out == ""  # nada a la pantalla
