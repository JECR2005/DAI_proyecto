"""Consultas de prueba del RAG y calibración del umbral (necesita GEMINI_API_KEY y el índice).

    python -m modulab.rag.calibrar                 # con el RAG_UMBRAL de .env
    python -m modulab.rag.calibrar --umbral 0.6    # prueba otro umbral sin tocar .env

Revisa las puertas del plan:
  1. 10 consultas en lenguaje del dueño devuelven la ficha correcta entre los 3 primeros resultados.
  2. Para "estética infantil" aparecen las fichas de Citas, Recordatorios, Expediente e Inventario.
  3. Las necesidades que no existen en el catálogo no devuelven ninguna ficha por encima del umbral.
Y sugiere un umbral: entre la ficha correcta con menor similitud y la ficha más parecida a algo que no existe.

Las consultas las redactó el equipo con sus propias palabras: no se copian de eval/casos/ (los casos
reservados no se usan para ajustar nada). Solo programa de puntos viene de la ficha del proyecto.
Cada consulta gasta una llamada de embeddings la primera vez; después sale de la caché.
"""
from __future__ import annotations

import argparse
import json
import sys

from .. import config
from . import buscador

# (consulta, ficha esperada entre los 3 primeros)
DENTRO = [
    ("dejar de apuntar lo que cobro en un cuaderno", "FICHA-M01"),
    ("que la gente aparte su hora en línea en lugar de escribirme", "FICHA-M04"),
    ("mandar un aviso cuando ya le toca regresar al cliente", "FICHA-M05"),
    ("guardar lo que le gusta a cada cliente y lo que se hizo la vez pasada", "FICHA-M06"),
    ("saber cuántas piezas me quedan de cada producto", "FICHA-M07"),
    ("una página con fotos de lo que vendo", "FICHA-M08"),
    ("que me manden su pedido para pasar a recogerlo", "FICHA-M09"),
    ("apartar lugares para grupos grandes en mi local", "FICHA-M10"),
    ("inscribir a los alumnos y acomodarlos por grupo", "FICHA-M11"),
    ("llevar las mensualidades y saber quién me debe", "FICHA-M12"),
]
GIRO = ("estética infantil", ["FICHA-M04", "FICHA-M05", "FICHA-M06", "FICHA-M07"])
# Necesidades que ningún módulo cubre: no debe salir ninguna ficha por encima del umbral.
FUERA = [
    "programa de puntos para clientes frecuentes",
    "pagar la nómina de mis empleados",
    "hacer videollamadas con mis clientes",
    "checar la asistencia de mis trabajadores",
    "rifar premios entre mis clientes",
]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--umbral", type=float, default=None, help="umbral a probar (por defecto RAG_UMBRAL)")
    a = p.parse_args(argv)
    if a.umbral is not None:
        config.RAG_UMBRAL = a.umbral
    config.RAG_MODO = "rag"
    motivo = buscador.motivo_sin_rag()
    if motivo:
        print(f"No se puede usar el RAG: {motivo}")
        return 1

    umbral = config.RAG_UMBRAL
    reporte = {"umbral": umbral, "dentro": [], "giro": None, "fuera": []}
    print(f"Umbral: {umbral}\n\n1) Ficha correcta entre los 3 primeros")
    aciertos, minimo_correcto = 0, 1.0
    for consulta, esperada in DENTRO:
        puntuados = buscador.puntuar(consulta)
        orden = [d["doc_id"] for _, d in puntuados]
        fichas = [(s, d["doc_id"]) for s, d in puntuados if d["tipo"] == "ficha"]
        s_esperada = next(s for s, i in fichas if i == esperada)
        minimo_correcto = min(minimo_correcto, s_esperada)
        resultados = [r["doc_id"] for r in buscador.buscar_semantico(consulta, 5)]
        ok = esperada in resultados[:3]
        aciertos += ok
        print(f"  {'OK ' if ok else 'NO '} {esperada} (sim {s_esperada:.3f}, lugar {orden.index(esperada) + 1}) "
              f"← {consulta!r}\n       top 3: {resultados[:3]}")
        reporte["dentro"].append({"consulta": consulta, "esperada": esperada, "similitud": round(s_esperada, 4),
                                  "top3": resultados[:3], "ok": ok})

    consulta, esperadas = GIRO
    resultados = [r["doc_id"] for r in buscador.buscar_semantico(consulta, 8)]
    faltan = [e for e in esperadas if e not in resultados]
    sim_giro = {d["doc_id"]: s for s, d in buscador.puntuar(consulta) if d["doc_id"] in esperadas}
    print(f"\n2) Giro {consulta!r} (k=8): {resultados}\n   similitud de las fichas esperadas: " +
          ", ".join(f"{i} {sim_giro[i]:.3f}" for i in esperadas) + "\n   " +
          ("OK: aparecen las 4 fichas" if not faltan else f"Faltan: {faltan}"))
    reporte["giro"] = {"consulta": consulta, "resultados": resultados, "faltan": faltan,
                       "similitudes": {i: round(s, 4) for i, s in sim_giro.items()}}

    print("\n3) Necesidades fuera del catálogo (no debe salir ninguna ficha)")
    maximo_fuera, limpias = 0.0, 0
    for consulta in FUERA:
        puntuados = buscador.puntuar(consulta)
        s_ficha, ficha = next((s, d["doc_id"]) for s, d in puntuados if d["tipo"] == "ficha")
        maximo_fuera = max(maximo_fuera, s_ficha)
        fichas_devueltas = [r["doc_id"] for r in buscador.buscar_semantico(consulta, 5)
                            if r["doc_id"].startswith("FICHA-")]
        limpias += not fichas_devueltas
        print(f"  {'OK ' if not fichas_devueltas else 'NO '} ficha más parecida {ficha} (sim {s_ficha:.3f}) "
              f"← {consulta!r}" + (f"\n       devolvió: {fichas_devueltas}" if fichas_devueltas else ""))
        reporte["fuera"].append({"consulta": consulta, "ficha_mas_parecida": ficha, "similitud": round(s_ficha, 4),
                                 "fichas_devueltas": fichas_devueltas})

    print(f"\nResumen: {aciertos}/{len(DENTRO)} en el top 3 · giro {'OK' if not faltan else 'incompleto'} · "
          f"{limpias}/{len(FUERA)} fuera de catálogo sin fichas")
    print(f"Ficha correcta con menor similitud: {minimo_correcto:.3f} · "
          f"ficha más parecida a algo que no existe: {maximo_fuera:.3f} · "
          f"margen: {minimo_correcto - maximo_fuera:+.3f}")
    if maximo_fuera < minimo_correcto:
        sugerido = round((maximo_fuera + minimo_correcto) / 2, 3)
        print(f"Umbral sugerido: {sugerido} (punto medio; ponlo en RAG_UMBRAL y vuelve a correr)")
    else:
        sugerido = None
        print("No hay un umbral que separe los dos grupos: se traslapan. Elige el que deje más aciertos en 1) "
              "con 0 fichas en 3), y anótalo en docs/decisiones.md como limitación.")
    reporte.update(minimo_correcto=round(minimo_correcto, 4), maximo_fuera=round(maximo_fuera, 4),
                   umbral_sugerido=sugerido)
    salida = config.OUTPUTS_DIR / "rag" / "calibracion.json"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Reporte: {salida}")
    return 0 if aciertos >= 10 and not faltan and limpias == len(FUERA) else 2


if __name__ == "__main__":
    sys.exit(main())
