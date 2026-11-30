"""Muestra qué devolvió buscar_catalogo en una traza: consulta, método (rag o lexico) y documentos.

    python -m modulab.rag.revisar_traza                # la traza más reciente de outputs/trazas/
    python -m modulab.rag.revisar_traza e300e52f9372   # una ejecución en particular
    python -m modulab.rag.revisar_traza --todas        # resumen de todas las trazas (para la evaluación)

Sirve para comprobar que una corrida usó el RAG y no el respaldo por palabras.
"""
from __future__ import annotations

import argparse
import json
import sys

from .. import config


def busquedas(ruta) -> list[dict]:
    salida = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        t = json.loads(linea)
        if t.get("herramienta") == "buscar_catalogo" and isinstance(t.get("resultado"), dict):
            salida.append(t)
    return salida


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("ejecucion", nargs="?", help="id de la ejecución (nombre del .jsonl)")
    p.add_argument("--todas", action="store_true", help="contar rag/lexico en todas las trazas")
    a = p.parse_args(argv)
    archivos = sorted(config.TRAZAS_DIR.glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
    if not archivos:
        print(f"No hay trazas en {config.TRAZAS_DIR}")
        return 1

    if a.todas:
        conteo: dict[str, int] = {}
        con_respaldo = []
        for f in archivos:
            for t in busquedas(f):
                metodo = t["resultado"].get("metodo", "lexico (antes del RAG)")
                conteo[metodo] = conteo.get(metodo, 0) + 1
                if t["resultado"].get("respaldo"):
                    con_respaldo.append((f.stem, t["resultado"]["respaldo"]))
        print(f"{len(archivos)} trazas · búsquedas por método: {conteo}")
        for ejecucion, motivo in con_respaldo[:20]:
            print(f"  respaldo léxico en {ejecucion}: {motivo}")
        return 0

    ruta = config.TRAZAS_DIR / f"{a.ejecucion}.jsonl" if a.ejecucion else archivos[-1]
    if not ruta.exists():
        print(f"No existe {ruta}")
        return 1
    print(f"Traza {ruta.stem}")
    for t in busquedas(ruta):
        r = t["resultado"]
        docs = [x["doc_id"] + (" (giro)" if x.get("por_giro") else "") for x in r.get("resultados", [])]
        print(f"- [{t['agente']} paso {t['paso']}] {t['args'].get('consulta')!r} → {r.get('metodo', '?')}"
              + (f" (respaldo: {r['respaldo']})" if r.get("respaldo") else ""))
        print(f"    {docs or 'sin resultados'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
