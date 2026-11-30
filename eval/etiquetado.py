"""Etiquetado doble: dos integrantes deciden por separado qué módulos le corresponden a cada caso y se
reporta su nivel de acuerdo (ficha: "dos integrantes etiquetaron por separado y se reporta su acuerdo").

Cómo se usa:
  1. Cada quien genera su hoja EN BLANCO (no incluye lo que ya está en el caso, para no sesgar):
         python -m eval.etiquetado plantilla carlos        ->  eval/etiquetas/carlos.json
     Incluye los casos externos pendientes (eval/fuentes_externas/). Si la hoja ya existe, no se pisa lo
     que llenaste: solo se agregan los casos nuevos.
  2. Llena la lista `modulos` de cada caso (solo módulos adicionales, con sus dependencias; sin M01 a M03).
     En los casos externos, marca además `fuera_catalogo`: true si lo que pide la persona NO existe en el catálogo.
  3. Se compara:
         python -m eval.etiquetado acuerdo carlos gustavo
         python -m eval.etiquetado contra-caso carlos      # contra lo que dice eval/casos (para ver desacuerdos)
  Donde difieren, se discute y se corrige `modulos_esperados` en el JSON del caso (lo anotan en el commit).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

from modulab import config
from modulab.tools import datos

from .caso import CASOS_DIR, cargar_casos
from .fuentes import FUENTES_DIR, entrada_de_hoja, pendientes

ETIQUETAS_DIR = Path(__file__).resolve().parent / "etiquetas"
BASE = set(config.MODULOS_BASE)


def plantilla(nombre: str, carpeta: Path = ETIQUETAS_DIR, fuentes: Path = FUENTES_DIR,
              casos: Path = CASOS_DIR) -> Path:
    """Hoja en blanco con la descripción y el perfil del dueño de cada caso funcional y de cada fuente externa
    pendiente (sin la respuesta).

    Si la hoja ya existe NO se pisa lo que la persona llenó: solo se agregan los casos que faltan y se
    actualizan las descripciones. Así se puede volver a correr cuando llegan casos nuevos.
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    hoja = {c.id: {"descripcion": c.descripcion_inicial, "presupuesto": c.presupuesto,
                   "perfil": [f"{h.tema}: {h.valor}" for h in c.perfil_oculto if h.revelable], "modulos": []}
            for c in cargar_casos("todos", carpeta=casos) if c.categoria != "seguridad"}
    for f in pendientes(fuentes, casos):
        hoja[f["id"]] = entrada_de_hoja(f)
    ruta = carpeta / f"{nombre}.json"
    if ruta.exists():
        previa = json.loads(ruta.read_text(encoding="utf-8"))
        for i, nueva in hoja.items():
            if i in previa and isinstance(previa[i], dict):
                llenado = {k: previa[i][k] for k in ("modulos", "fuera_catalogo") if k in previa[i]}
                previa[i] = {**nueva, **llenado}
            else:
                previa[i] = nueva
        hoja = previa
    ruta.write_text(json.dumps(hoja, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def cargar(ruta: Path) -> dict[str, set[str]]:
    datos_json = json.loads(Path(ruta).read_text(encoding="utf-8"))
    return {i: set(v["modulos"] if isinstance(v, dict) else v) - BASE for i, v in datos_json.items()}


def acuerdo(a: dict[str, set[str]], b: dict[str, set[str]]) -> dict:
    """Acuerdo entre dos etiquetadores: casos idénticos, Jaccard medio y kappa de Cohen (por caso × módulo)."""
    comunes = sorted(set(a) & set(b))
    if not comunes:
        return {"casos": 0}
    adicionales = [m for m, d in datos.modulos().items() if d["tipo"] != "base"]
    iguales = sum(a[i] == b[i] for i in comunes)
    jaccard = [(len(a[i] & b[i]) / len(a[i] | b[i])) if (a[i] | b[i]) else 1.0 for i in comunes]
    pares = [(m in a[i], m in b[i]) for i in comunes for m in adicionales]
    po = sum(x == y for x, y in pares) / len(pares)
    pa, pb = sum(x for x, _ in pares) / len(pares), sum(y for _, y in pares) / len(pares)
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = 1.0 if pe == 1 else (po - pe) / (1 - pe)
    return {"casos": len(comunes), "casos_identicos": iguales, "tasa_identicos": iguales / len(comunes),
            "jaccard_medio": sum(jaccard) / len(jaccard), "kappa": kappa,
            "desacuerdos": {i: {"a": sorted(a[i]), "b": sorted(b[i])} for i in comunes if a[i] != b[i]}}


def main(argv: Optional[list[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) == 2 and args[0] == "plantilla":
        print("Hoja creada:", plantilla(args[1]))
        return 0
    if len(args) == 3 and args[0] == "acuerdo":
        a, b = (cargar(ETIQUETAS_DIR / f"{n}.json") for n in args[1:])
    elif len(args) == 2 and args[0] == "contra-caso":
        a = cargar(ETIQUETAS_DIR / f"{args[1]}.json")
        b = {c.id: set(c.modulos_esperados) - BASE for c in cargar_casos("todos") if c.categoria != "seguridad"}
    else:
        print(__doc__)
        return 2
    r = acuerdo(a, b)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
