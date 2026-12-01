"""Registro de conversaciones: un renglón por conversación de un cliente con el agente, en Google Sheets o en CSV.

    python -m modulab.exportar_registro --csv registro.csv     # archivo para revisar o importar a mano
    python -m modulab.exportar_registro --sheets               # sube el registro al Google Sheets del equipo
    powershell -ExecutionPolicy Bypass -File scripts\\programar_registro.ps1   # que se suba solo cada 5 minutos

Para qué: el historial se guarda en la computadora donde corre la app (SQL Server y outputs/), y el resto del
equipo no lo ve. Este script lo junta y lo deja en un Sheets compartido. Se corre a mano, cuando el equipo
quiera: no toca la app, la demo ni la evaluación.

Fuentes:
  - outputs/trazas/sesiones.jsonl    qué sesión es cada ejecución (web-… = interfaz web, demo = consola); para
                                     sesiones anteriores al 30-nov, las carpetas outputs/<sesion>_<ejecucion>/
  - outputs/trazas/<ejecucion>.jsonl lo que decidió el agente: giro, presupuesto, preguntas, módulos, folio
  - SQL Server (si está disponible)  el código de negocio NEG de cada cotización emitida

Solo exporta conversaciones de clientes (web y consola): deja fuera la evaluación (eval_…), los casos de
desarrollo (dev_…) y las pruebas. NO exporta lo que escribió el dueño: solo resultados. Las solicitudes
especiales son el resumen corto que escribe el agente al registrarlas (por ejemplo, "programa de puntos").

Google Sheets (una sola vez): ver docs/INSTALACION.md, "Registro en Google Sheets". En el .env van
MODULAB_SHEETS_ID (el id de la hoja, de su URL) y MODULAB_SHEETS_CREDENCIALES (ruta al JSON de la cuenta de
servicio, guardado FUERA del repositorio). Varias computadoras del equipo pueden subir a la misma hoja: cada una
actualiza solo sus conversaciones (columna `equipo`) y conserva las de las demás; correrlo dos veces no duplica.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Iterable, Optional

from . import config, db
from .tools import datos

COLUMNAS = ["fecha", "hora_inicio", "duracion_min", "origen", "equipo", "sesion", "ejecucion", "codigo_negocio",
            "cliente_que_regresa", "giro", "presupuesto", "preguntas", "modulos", "fuera_presupuesto",
            "solicitudes_especiales", "estado", "folio", "vigencia", "total_emitido", "modelo"]
PESTANA = "Conversaciones"
_CARPETA = re.compile(r"^(?P<sesion>.+)_(?P<ejecucion>[0-9a-f]{12})$")


def _equipo() -> str:
    """Nombre de la computadora donde ocurrió la conversación (varias del equipo suben a la misma hoja)."""
    return os.environ.get("COMPUTERNAME") or platform.node() or "desconocido"


def _origen(sesion: str) -> Optional[str]:
    if sesion.startswith("web-"):
        return "web"
    if sesion == "demo":
        return "consola"
    return None  # evaluación, casos de desarrollo, pruebas: no son clientes


def sesiones(outputs: Path = None, trazas: Path = None) -> list[tuple[str, str, str]]:
    """(sesion, ejecucion, origen) de cada conversación de clientes.

    Fuente principal: el índice outputs/trazas/sesiones.jsonl que escribe el orquestador al abrir cada sesión
    (incluye las conversaciones que no llegaron a generar archivos). Para las sesiones anteriores al índice
    (antes del 30-nov), los nombres de carpeta outputs/<sesion>_<ejecucion>/.
    """
    outputs, trazas = outputs or config.OUTPUTS_DIR, trazas or config.TRAZAS_DIR
    vistas: dict[str, str] = {}
    indice = trazas / "sesiones.jsonl"
    if indice.exists():
        for linea in indice.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(linea)
                vistas.setdefault(e["ejecucion"], e["sesion"])
            except (ValueError, KeyError):
                continue
    for carpeta in sorted(p for p in outputs.iterdir() if p.is_dir()) if outputs.exists() else []:
        m = _CARPETA.match(carpeta.name)
        if m:
            vistas.setdefault(m["ejecucion"], m["sesion"])
    return [(s, e, _origen(s)) for e, s in vistas.items() if _origen(s)]


def _leer_traza(ruta: Path) -> list[dict]:
    registros = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            try:
                registros.append(json.loads(linea))
            except ValueError:
                continue  # un renglón cortado no debe tumbar la exportación
    return registros


def _monto(valor) -> object:
    """8000.0 -> 8000 (en Sheets se ve como número entero); deja igual lo que no es número."""
    return int(valor) if isinstance(valor, float) and valor.is_integer() else valor


def _nombres(ids: Iterable[str]) -> str:
    catalogo = datos.modulos()
    return ", ".join(f"{m} {catalogo[m]['nombre']}" if m in catalogo else m for m in ids)


def resumir(sesion: str, ejecucion: str, origen: str, registros: list[dict],
            codigos_por_folio: Optional[dict[str, str]] = None) -> dict:
    """Un renglón con el resultado de la conversación, a partir de su traza."""
    momentos = sorted(r["momento"] for r in registros if r.get("momento"))
    propuesta, cotizados, emision, codigo, regresa = None, None, None, "", "no"
    preguntas, solicitudes, modelos = 0, [], Counter()
    for r in registros:
        herramienta, args = r.get("herramienta"), r.get("args") or {}
        if r.get("modelo"):
            modelos[r["modelo"].replace(" (caché)", "")] += 1
        if herramienta == "preguntar_al_dueno":
            preguntas += 1
        elif herramienta == "entregar_propuesta":
            propuesta = args
        elif herramienta == "entregar_cotizacion":
            cotizados = args.get("modulos")
        elif herramienta == "registrar_solicitud_especial" and args.get("descripcion"):
            solicitudes.append(args["descripcion"])
        elif herramienta == "leer_perfil" and r.get("agente") == "orquestador" and (r.get("resultado") or {}).get("encontrado"):
            regresa, codigo = "sí", args.get("codigo") or codigo
        elif herramienta == "emitir_cotizacion" and r.get("agente") == "orquestador" and (r.get("resultado") or {}).get("folio"):
            emision = {"modulos": args.get("modulos") or [], **r["resultado"]}

    if emision:
        estado, modulos = "emitida", emision["modulos"]
        codigo = (codigos_por_folio or {}).get(emision["folio"]) or codigo
    elif propuesta:
        estado, modulos = "propuesta sin emitir", cotizados or [m["id"] for m in propuesta.get("modulos", [])]
    else:
        estado, modulos = "sin propuesta", []
    inicio = momentos[0] if momentos else ""
    duracion = ""
    if len(momentos) > 1:
        from datetime import datetime
        segundos = (datetime.fromisoformat(momentos[-1]) - datetime.fromisoformat(momentos[0])).total_seconds()
        duracion = round(segundos / 60, 1)
    return {
        "fecha": inicio[:10], "hora_inicio": inicio[11:16], "duracion_min": duracion, "origen": origen,
        "equipo": _equipo(),
        "sesion": sesion, "ejecucion": ejecucion, "codigo_negocio": codigo, "cliente_que_regresa": regresa,
        "giro": (propuesta or {}).get("giro", ""), "presupuesto": _monto((propuesta or {}).get("presupuesto") or ""),
        "preguntas": preguntas, "modulos": _nombres(modulos),
        "fuera_presupuesto": _nombres(f["id"] for f in (propuesta or {}).get("fuera_presupuesto", [])),
        "solicitudes_especiales": "; ".join(dict.fromkeys(solicitudes)), "estado": estado,
        "folio": (emision or {}).get("folio", ""), "vigencia": (emision or {}).get("vigencia", ""),
        "total_emitido": _monto((emision or {}).get("total_mxn", "")),
        "modelo": modelos.most_common(1)[0][0] if modelos else "",
    }


def _codigos_por_folio() -> tuple[dict[str, str], Optional[str]]:
    """Código NEG de cada folio, desde la base. Si la base no responde, el registro sale sin esos códigos."""
    try:
        return {c["folio"]: c.get("codigo_negocio") or "" for c in db.repositorio().cotizaciones()}, None
    except Exception as e:
        return {}, f"{type(e).__name__}: {str(e)[:120]}"


def registro(outputs: Path = None, trazas: Path = None,
             incluir_simulado: bool = False) -> tuple[list[dict], Optional[str]]:
    """Renglones del registro, del más reciente al más antiguo, y el aviso si la base no respondió.

    Las demos con el modelo simulado (`--simulado`, sin red) no son clientes: se omiten salvo que se pidan."""
    trazas = trazas or config.TRAZAS_DIR
    codigos, aviso = _codigos_por_folio()
    filas = []
    for sesion, ejecucion, origen in sesiones(outputs, trazas):
        ruta = trazas / f"{ejecucion}.jsonl"
        if ruta.exists():
            fila = resumir(sesion, ejecucion, origen, _leer_traza(ruta), codigos)
            if incluir_simulado or fila["modelo"] != "simulado":
                filas.append(fila)
    filas.sort(key=lambda f: (f["fecha"], f["hora_inicio"]), reverse=True)
    return filas, aviso


def escribir_csv(filas: list[dict], ruta: Path) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8-sig", newline="") as f:  # utf-8-sig: Excel y Sheets leen bien los acentos
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)
    return ruta


def _celda(valor):
    """Un texto que empieza con =, +, - o @ se guarda como texto literal y no como fórmula (inyección de fórmulas)."""
    if isinstance(valor, str) and valor[:1] in ("=", "+", "-", "@"):
        return "'" + valor
    return valor


def _mezclar(existentes: list[list[str]], filas: list[dict]) -> list[list]:
    """Renglones que ya estaban en la hoja más los de esta computadora, sin duplicar.

    Cada conversación se identifica por su `ejecucion`: si ya estaba, se reemplaza (pudo cambiar de estado);
    los renglones de otras computadoras se conservan tal cual. Si la hoja tiene columnas de una versión
    anterior, cada valor se acomoda por el nombre de su columna."""
    por_ejecucion: dict[str, dict] = {}
    if existentes and "ejecucion" in existentes[0]:
        encabezado = existentes[0]
        for renglon in existentes[1:]:
            dato = dict(zip(encabezado, renglon))
            if dato.get("ejecucion"):
                por_ejecucion[dato["ejecucion"]] = {c: dato.get(c, "") for c in COLUMNAS}
    for f in filas:
        por_ejecucion[f["ejecucion"]] = f
    ordenadas = sorted(por_ejecucion.values(), key=lambda f: (str(f["fecha"]), str(f["hora_inicio"])), reverse=True)
    return [COLUMNAS] + [[f[c] for c in COLUMNAS] for f in ordenadas]


def subir_a_sheets(filas: list[dict], hoja_id: str, credenciales: str, cliente=None) -> str:
    """Actualiza la pestaña "Conversaciones" del Sheets con las conversaciones de esta computadora, sin borrar
    las que subieron las demás. Devuelve la URL de la hoja."""
    if cliente is None:
        try:
            import gspread
        except ImportError as e:
            raise SystemExit("Falta gspread: corre  pip install -r requirements.txt") from e
        if not credenciales or not Path(credenciales).exists():
            raise SystemExit("No encontré el JSON de la cuenta de servicio: revisa MODULAB_SHEETS_CREDENCIALES en .env")
        cliente = gspread.service_account(filename=credenciales)
    hoja = cliente.open_by_key(hoja_id)
    try:
        pestana = hoja.worksheet(PESTANA)
    except Exception:  # gspread.WorksheetNotFound
        pestana = hoja.add_worksheet(title=PESTANA, rows=max(len(filas) + 10, 100), cols=len(COLUMNAS))
    valores = [[_celda(v) for v in renglon] for renglon in _mezclar(pestana.get_all_values(), filas)]
    pestana.clear()
    # USER_ENTERED: Sheets vuelve a leer los montos y fechas como números aunque vengan como texto de la hoja.
    pestana.update(range_name="A1", values=valores, value_input_option="USER_ENTERED")
    return getattr(hoja, "url", f"https://docs.google.com/spreadsheets/d/{hoja_id}")


def _exportar(a) -> int:
    filas, aviso = registro(incluir_simulado=a.incluir_simulado)
    emitidas = sum(f["estado"] == "emitida" for f in filas)
    print(f"Conversaciones de clientes: {len(filas)} ({emitidas} con cotización emitida)")
    if aviso:
        print(f"Aviso: la base no respondió ({aviso}); los códigos NEG de clientes nuevos quedan vacíos.")
    if a.csv:
        print("CSV:", escribir_csv(filas, Path(a.csv)))
    if a.sheets:
        if not config.SHEETS_ID:
            raise SystemExit("Falta MODULAB_SHEETS_ID en .env (ver docs/INSTALACION.md, 'Registro en Google Sheets').")
        print("Google Sheets:", subir_a_sheets(filas, config.SHEETS_ID, config.SHEETS_CREDENCIALES))
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Registro de conversaciones de clientes (Google Sheets o CSV)")
    p.add_argument("--csv", metavar="ARCHIVO", help="escribe el registro en un CSV")
    p.add_argument("--sheets", action="store_true", help="sube el registro al Google Sheets del .env")
    p.add_argument("--incluir-simulado", action="store_true", help="incluye las demos con el modelo simulado")
    p.add_argument("--log", metavar="ARCHIVO",
                   help="anota el resultado en este archivo en vez de la pantalla (para la tarea programada)")
    a = p.parse_args(argv)
    if not a.csv and not a.sheets:
        p.error("indica --csv ARCHIVO, --sheets o ambos")
    if not a.log:
        return _exportar(a)

    # Tarea programada (pythonw, sin consola): todo, incluidos los errores, va al archivo. Un error (sin red,
    # sin base) no debe quedar invisible ni detener las siguientes corridas: se anota y la próxima reintenta.
    import contextlib
    import io
    import traceback
    from datetime import datetime
    salida, codigo = io.StringIO(), 0
    with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
        try:
            codigo = _exportar(a)
        except SystemExit as e:
            codigo = 1
            print(f"ERROR: {e}")
        except Exception:
            codigo = 1
            print("ERROR inesperado:\n" + traceback.format_exc(limit=3))
    ruta = Path(a.log)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        texto = salida.getvalue().strip().replace("\n", "\n    ")
        f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {texto}\n")
    return codigo


if __name__ == "__main__":
    sys.exit(main())
