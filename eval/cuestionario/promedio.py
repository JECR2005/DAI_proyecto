"""Promedio del cuestionario de los dueños (ficha, sección 8: meta ≥ 4 de 5).

    python -m eval.cuestionario.promedio
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent / "respuestas.csv"
PREGUNTAS = ["p1", "p2", "p3", "p4", "p5"]


def resumen(archivo: Path = ARCHIVO) -> dict:
    with archivo.open(encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if r.get("sesion")]
    por_dueno = []
    for r in filas:
        valores = [int(r[p]) for p in PREGUNTAS]
        if any(v < 1 or v > 5 for v in valores):
            raise ValueError(f"{r['sesion']}: las respuestas van del 1 al 5")
        por_dueno.append({"sesion": r["sesion"], "giro": r["giro"], "real": r["real"],
                          "promedio": sum(valores) / len(valores)})
    por_pregunta = {p: sum(int(r[p]) for r in filas) / len(filas) for p in PREGUNTAS} if filas else {}
    general = sum(d["promedio"] for d in por_dueno) / len(por_dueno) if por_dueno else None
    return {"duenos": por_dueno, "por_pregunta": por_pregunta, "promedio": general,
            "reales": sum(d["real"] == "si" for d in por_dueno), "cumple": general is not None and general >= 4}


def main() -> int:
    r = resumen()
    if r["promedio"] is None:
        print(f"Sin respuestas todavía en {ARCHIVO}")
        return 1
    for d in r["duenos"]:
        print(f"{d['sesion']} ({d['giro']}, {'dueño real' if d['real'] == 'si' else 'papel de un compañero'}): "
              f"{d['promedio']:.2f}")
    print("Por pregunta: " + ", ".join(f"{p.upper()} {v:.2f}" for p, v in r["por_pregunta"].items()))
    print(f"Promedio: {r['promedio']:.2f} de 5 ({r['reales']} dueños reales) · meta ≥ 4: "
          f"{'cumple' if r['cumple'] else 'no cumple'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
