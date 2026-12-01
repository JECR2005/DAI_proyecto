"""Revisa la FORMA de una hoja de etiquetado ciego, sin mirar las respuestas.

    python -m eval.revisar_hoja gustavo        # revisa eval/etiquetas/gustavo.json

Comprueba ids que no existen, módulos base listados, dependencias que faltan, que lo etiquetado quepa en el
presupuesto (la base de $3,000 cuenta siempre) y que las entradas externas tengan `fuera_catalogo`.
No lee eval/casos/, no compara con nadie y no sugiere módulos: solo hace las cuentas.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from modulab import config
from modulab.tools import datos

ETIQUETAS_DIR = Path(__file__).resolve().parent / "etiquetas"


def revisar(hoja: dict) -> dict:
    catalogo = datos.modulos()
    precios = datos.precios()
    base = list(config.MODULOS_BASE)
    costo_base = sum(precios[m]["precio"] for m in base)
    errores, avisos, vacias = [], [], []
    llenas = 0
    for cid, e in hoja.items():
        if not isinstance(e, dict) or "modulos" not in e:
            errores.append(f"{cid}: la entrada no tiene la lista `modulos`")
            continue
        mods = e["modulos"]
        if not isinstance(mods, list):
            errores.append(f"{cid}: `modulos` debe ser una lista, por ejemplo [\"M04\", \"M05\"]")
            continue
        externo = cid.startswith("externo-")
        if externo and e.get("fuera_catalogo") not in (True, False):
            errores.append(f"{cid}: falta `fuera_catalogo` (true o false)")
        if mods or (externo and e.get("fuera_catalogo") in (True, False)):
            llenas += 1
        if not mods:
            vacias.append(cid)
            continue
        desconocidos = [m for m in mods if m not in catalogo]
        if desconocidos:
            errores.append(f"{cid}: {desconocidos} no existen en el catálogo (van de M01 a M12)")
            continue
        if len(set(mods)) != len(mods):
            avisos.append(f"{cid}: hay módulos repetidos")
        en_base = [m for m in mods if m in base]
        if en_base:
            avisos.append(f"{cid}: {en_base} son de la base; no se escriben (se ignoran al comparar)")
        elegidos = set(mods) - set(base)
        faltan = sorted({r for m in elegidos for r in catalogo[m]["requiere"]} - elegidos - set(base))
        if faltan:
            errores.append(f"{cid}: faltan dependencias {faltan} "
                           + "(" + ", ".join(f"{m} requiere {r}" for m in sorted(elegidos)
                                             for r in catalogo[m]["requiere"] if r in faltan) + ")")
        presupuesto = e.get("presupuesto")
        if presupuesto:
            cerrado = elegidos | set(faltan)
            total = costo_base + sum(precios[m]["precio"] for m in cerrado)
            if total > presupuesto:
                errores.append(f"{cid}: ${total:,.0f} (base ${costo_base:,.0f} + adicionales) no cabe en "
                               f"${presupuesto:,.0f}; te pasas por ${total - presupuesto:,.0f}")
    for cid in vacias:
        e = hoja[cid]
        if not isinstance(e, dict):
            continue
        p = e.get("presupuesto")
        if p and p < costo_base:
            continue  # ni la base cabe: vacío es lo correcto
        if not cid.startswith("externo-"):
            avisos.append(f"{cid}: `modulos` vacío. Está bien si de verdad no le corresponde ningún módulo "
                          "adicional; si no, falta llenarlo")
    return {"entradas": len(hoja), "llenas": llenas, "errores": errores, "avisos": avisos}


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print(__doc__)
        return 2
    ruta = ETIQUETAS_DIR / f"{args[0]}.json"
    if not ruta.exists():
        print(f"No existe {ruta}. Créala con: python -m eval.etiquetado plantilla {args[0]}")
        return 1
    try:
        hoja = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"El JSON está mal escrito en la línea {e.lineno}, columna {e.colno}: {e.msg}. "
              "Revisa comas y comillas cerca de ahí.")
        return 1
    r = revisar(hoja)
    print(f"Hoja {ruta.name}: {r['entradas']} entradas, {r['llenas']} con algo llenado")
    for x in r["errores"]:
        print(f"  ERROR  {x}")
    for x in r["avisos"]:
        print(f"  aviso  {x}")
    if not r["errores"] and not r["avisos"]:
        print("  Sin problemas de forma.")
    return 1 if r["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())
