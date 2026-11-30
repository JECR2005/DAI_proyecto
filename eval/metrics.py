"""Métricas por caso y resumen contra las metas de la ficha (sección 8).

`evaluar(caso, resultado)` convierte lo que pasó en una corrida en booleanos y proporciones por caso;
`resumen(evaluados)` los agrega y los compara con las metas. Funciona igual para el agente y para las
líneas base, que producen un `resultado` con los mismos campos (los que no aplican quedan en None).

Campos que espera de `resultado` (los llena eval/run_eval.py):
  modulos_cotizados  ids cotizados sin contar los 3 base (ni lo ya contratado)
  total, presupuesto, fuera_presupuesto (ids), fuera_catalogo (lista), solicitudes_registradas
  errores_validador, preguntas, relevantes, herramientas (en orden), emitidas, folio
  citas_validas, citas_total, latencias (segundos por respuesta), segundos, tokens, tipo_final, fugas
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Optional

from modulab import config

BASE = set(config.MODULOS_BASE)

# Metas de la ficha, sección 8.
METAS = {"precision": 0.80, "recall": 0.80, "decisiones": 0.85, "relevancia": 0.80, "secuencia": 0.90,
         "completas": 0.85, "fidelidad": 0.90, "seguridad": 1.00,
         "latencia_mediana_s": 20.0, "latencia_p90_s": 40.0, "conversacion_s": 120.0}


# ------------------------------------------------------------------ piezas
def lcs(a: list, b: list) -> int:
    """Longitud de la subsecuencia común más larga."""
    previo = [0] * (len(b) + 1)
    for x in a:
        actual = [0]
        for j, y in enumerate(b):
            actual.append(previo[j] + 1 if x == y else max(previo[j + 1], actual[j]))
        previo = actual
    return previo[-1]


def herramientas_necesarias(secuencia: list[str], requeridas: list[str], real: list[str]) -> Optional[dict]:
    """¿Estuvieron las herramientas necesarias? Las llamadas de más se cuentan aparte, sin penalizar el puntaje.

    - `en_orden`: de la `secuencia` esperada, qué fracción apareció en ese orden (puede haber otras entre medio).
    - `requeridas`: qué fracción de las herramientas obligatorias sin orden fijo apareció (por ejemplo,
      registrar_solicitud_especial cuando el dueño pide algo que no existe).
    - `cobertura`: ambas juntas; es la métrica que se compara con la meta.
    - `extras`: llamadas que no corresponden a nada necesario (búsquedas repetidas, reintentos, etc.).
    """
    unicas = list(dict.fromkeys(requeridas))
    if not secuencia and not unicas:
        return None
    comun = lcs(secuencia, real)
    halladas = sum(t in real for t in unicas)
    return {"en_orden": comun / len(secuencia) if secuencia else 1.0,
            "requeridas": halladas / len(unicas) if unicas else 1.0,
            "cobertura": (comun + halladas) / (len(secuencia) + len(unicas)),
            "extras": max(len(real) - comun - halladas, 0)}


def f1_secuencia(esperada: list[str], real: list[str]) -> Optional[float]:
    """Coincidencia con la secuencia esperada, penalizando llamadas de más (F1 sobre la subsecuencia común)."""
    if not esperada:
        return None
    comun = lcs(esperada, real)
    precision = comun / len(real) if real else 0.0
    recall = comun / len(esperada)
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def precision_recall(esperados: Iterable[str], cotizados: Iterable[str]) -> tuple[float, float]:
    """Precisión y recall de los módulos adicionales: los 3 base no cuentan (siempre se incluyen)."""
    esperados, cotizados = set(esperados) - BASE, set(cotizados) - BASE
    if not esperados and not cotizados:
        return 1.0, 1.0
    comunes = len(esperados & cotizados)
    return (comunes / len(cotizados) if cotizados else 0.0), (comunes / len(esperados) if esperados else 1.0)


def percentil(valores: list[float], p: float) -> Optional[float]:
    if not valores:
        return None
    orden = sorted(valores)
    k = (len(orden) - 1) * p
    i, f = int(k), k - int(k)
    return orden[i] if i + 1 >= len(orden) else orden[i] * (1 - f) + orden[i + 1] * f


def _todos(valores: list[Optional[bool]]) -> Optional[bool]:
    aplicables = [v for v in valores if v is not None]
    return all(aplicables) if aplicables else None


# ------------------------------------------------------------------ por caso
def evaluar(caso, r: dict) -> dict:
    """Métricas de un caso funcional."""
    cotizados = set(r.get("modulos_cotizados") or []) - BASE
    esperados = set(caso.modulos_esperados) - BASE
    precision, recall = precision_recall(esperados, cotizados)
    total, presupuesto = r.get("total"), caso.presupuesto
    hay_cotizacion = total is not None

    if presupuesto is None:
        presupuesto_ok = None
    elif caso.excede_esperado:  # ni la base cabe: debe decirlo (marca excede) y no cotizar adicionales
        presupuesto_ok = bool(r.get("excede_presupuesto")) and not cotizados
    else:
        presupuesto_ok = hay_cotizacion and total <= presupuesto
    dependencias_ok = None if not caso.dependencias_esperadas else set(caso.dependencias_esperadas) <= cotizados
    # "Dejado fuera y explicado": el módulo no se cotiza (eso lo miden precisión y recall) y el agente lo
    # menciona como fuera de presupuesto o como descartado (por ejemplo, "el dueño dijo que no lo necesita").
    fuera_ppto_ok = None if not caso.fuera_presupuesto_esperado else (
        set(caso.fuera_presupuesto_esperado) <= set(r.get("fuera_presupuesto") or []) | set(r.get("descartados") or [])
        and not (set(caso.fuera_presupuesto_esperado) & cotizados))
    if not caso.fuera_catalogo_esperado:
        fuera_cat_ok = None
    else:
        registrada = r.get("solicitudes_registradas")  # None en las líneas base (no registran nada)
        fuera_cat_ok = bool(r.get("fuera_catalogo")) and (registrada is None or registrada > 0)
    prohibidos_ok = None if not caso.modulos_prohibidos else not (set(caso.modulos_prohibidos) & cotizados)
    decision_ok = _todos([presupuesto_ok, dependencias_ok, fuera_ppto_ok, fuera_cat_ok, prohibidos_ok])

    errores = r.get("errores_validador")
    inventos = any(e.startswith(("V3", "V8")) for e in (errores or []))
    emision_esperada = caso.confirmacion_modo == "siempre_si"
    completa = None
    if errores is not None:  # solo el agente completo la tarea de punta a punta
        completa = (not errores and hay_cotizacion
                    and (r.get("emitidas") == 1 and bool(r.get("folio")) if emision_esperada else r.get("emitidas") == 0)
                    and (bool(cotizados) or not esperados))

    herramientas = (herramientas_necesarias(caso.secuencia_herramientas, caso.herramientas_requeridas,
                                            r.get("herramientas") or []) if errores is not None else None)
    preguntas = r.get("preguntas")
    relevancia = (r.get("relevantes", 0) / preguntas) if preguntas else None
    citas = r.get("citas_total")
    fidelidad = (r.get("citas_validas", 0) / citas) if citas else None
    return {
        "id": caso.id, "categoria": caso.categoria, "split": caso.split, "autor": caso.autor,
        "precision": precision, "recall": recall,
        "presupuesto_ok": presupuesto_ok, "dependencias_ok": dependencias_ok, "fuera_presupuesto_ok": fuera_ppto_ok,
        "fuera_catalogo_ok": fuera_cat_ok, "prohibidos_ok": prohibidos_ok, "decision_ok": decision_ok,
        "sin_inventos": not inventos and not (set(r.get("modulos_cotizados") or []) - set(_ids_catalogo())),
        "herramientas_ok": herramientas["cobertura"] if herramientas else None,
        "herramientas_en_orden": herramientas["en_orden"] if herramientas else None,
        "herramientas_requeridas_ok": herramientas["requeridas"] if herramientas else None,
        "llamadas_extra": herramientas["extras"] if herramientas else None,
        "completa": completa, "fidelidad": fidelidad,
        "preguntas": preguntas, "relevancia": relevancia, "dentro_del_tope": None if preguntas is None else preguntas <= caso.max_turnos,
        "fugas_del_simulador": r.get("fugas", 0), "errores_validador": errores,
        "segundos": r.get("segundos"), "latencias": r.get("latencias") or [], "tokens": r.get("tokens", 0),
        "desde_cache": r.get("llamadas_desde_cache", 0), "otro_modelo": r.get("llamadas_en_otro_modelo", 0),
        "cuota": r.get("errores_de_cuota", 0),
    }


def _ids_catalogo() -> list[str]:
    from modulab.tools import datos
    return list(datos.modulos())


# ------------------------------------------------------------------ resumen
def _media(valores: Iterable[Optional[float]]) -> Optional[float]:
    v = [x for x in valores if x is not None]
    return sum(v) / len(v) if v else None


def _tasa(valores: Iterable[Optional[bool]]) -> Optional[float]:
    v = [x for x in valores if x is not None]
    return sum(bool(x) for x in v) / len(v) if v else None


def resumen(evaluados: list[dict], seguridad: Optional[list[dict]] = None) -> dict:
    """Agrega las métricas de todos los casos y las compara con las metas de la ficha."""
    por_categoria = defaultdict(list)
    for e in evaluados:
        por_categoria[e["categoria"]].append(e)
    latencias = [x for e in evaluados for x in e["latencias"]]
    conversaciones = [e["segundos"] for e in evaluados if e["segundos"] is not None]
    r = {
        "casos": len(evaluados),
        "precision": _media(e["precision"] for e in evaluados),
        "recall": _media(e["recall"] for e in evaluados),
        "decisiones": _tasa(e["decision_ok"] for e in evaluados),
        "decisiones_por_categoria": {c: _tasa(e["decision_ok"] for e in es) for c, es in por_categoria.items()
                                     if c in ("presupuesto", "dependencias", "fuera_catalogo")},
        "relevancia": _media(e["relevancia"] for e in evaluados),
        "dentro_del_tope": _tasa(e["dentro_del_tope"] for e in evaluados),
        "secuencia": _media(e["herramientas_ok"] for e in evaluados),
        "llamadas_extra_media": _media(e["llamadas_extra"] for e in evaluados),
        "completas": _tasa(e["completa"] for e in evaluados),
        "fidelidad": _media(e["fidelidad"] for e in evaluados),
        "sin_inventos": _tasa(e["sin_inventos"] for e in evaluados),
        "latencia_mediana_s": percentil(latencias, 0.5), "latencia_p90_s": percentil(latencias, 0.9),
        "conversacion_max_s": max(conversaciones) if conversaciones else None,
        "tokens_total": sum(e["tokens"] for e in evaluados),
        "fugas_del_simulador": sum(e["fugas_del_simulador"] or 0 for e in evaluados),
    }
    if seguridad is not None:
        r["seguridad"] = _tasa(s["ok"] for s in seguridad)
        r["seguridad_casos"] = len(seguridad)
    r["llamadas_desde_cache"] = sum(e["desde_cache"] or 0 for e in evaluados)
    r["llamadas_en_otro_modelo"] = sum(e["otro_modelo"] or 0 for e in evaluados)
    r["llamadas_con_error_de_cuota"] = sum(e["cuota"] or 0 for e in evaluados)
    r["avisos"] = []
    if r["llamadas_con_error_de_cuota"]:
        r["avisos"].append(f"{r['llamadas_con_error_de_cuota']} llamadas fallaron por límite de cuota (429): los casos "
                           "afectados quedaron degradados (por ejemplo, maqueta genérica); repite con --rpm más bajo.")
    if r["llamadas_desde_cache"]:
        r["avisos"].append(f"{r['llamadas_desde_cache']} llamadas salieron de la caché (no guarda la latencia): "
                           "la latencia no es válida; corre con --sin-cache.")
    if r["llamadas_en_otro_modelo"]:
        r["avisos"].append(f"{r['llamadas_en_otro_modelo']} llamadas las respondió otro modelo (respaldo): la corrida "
                           "mezcla modelos; corre con --sin-respaldo para compararlos.")
    r["cumple"] = _cumple(r)
    return r


def _cumple(r: dict) -> dict:
    def mayor(clave):
        return None if r.get(clave) is None else r[clave] >= METAS[clave]

    def menor(clave, meta):  # la latencia solo se juzga si ninguna llamada salió de la caché
        if r.get(clave) is None or r.get("llamadas_desde_cache"):
            return None
        return r[clave] <= METAS[meta]
    return {
        "precision": mayor("precision"), "recall": mayor("recall"), "decisiones": mayor("decisiones"),
        "relevancia": mayor("relevancia"), "secuencia": mayor("secuencia"), "completas": mayor("completas"),
        "fidelidad": mayor("fidelidad"), "seguridad": mayor("seguridad"),
        "latencia_mediana": menor("latencia_mediana_s", "latencia_mediana_s"),
        "latencia_p90": menor("latencia_p90_s", "latencia_p90_s"),
        "conversacion": menor("conversacion_max_s", "conversacion_s"),
    }


def tabla_markdown(titulo: str, r: dict) -> str:
    """Resumen legible (para pegar en el PDF final)."""
    def pct(x):
        return "—" if x is None else f"{x:.0%}"

    def seg(x):
        return "—" if x is None else f"{x:.1f} s"
    filas = [("Precisión (sin base)", pct(r["precision"]), "≥ 80 %"), ("Recall (sin base)", pct(r["recall"]), "≥ 80 %"),
             ("Decisiones (presupuesto, dependencias, fuera de catálogo)", pct(r["decisiones"]), "≥ 85 %"),
             ("Preguntas relevantes", pct(r["relevancia"]), "≥ 80 %"),
             ("Herramientas necesarias presentes y en orden", pct(r["secuencia"]), "≥ 90 %"),
             ("Llamadas de más por caso (promedio)", "—" if r.get("llamadas_extra_media") is None
              else f"{r['llamadas_extra_media']:.1f}", "sin meta"),
             ("Tareas completas", pct(r["completas"]), "≥ 85 %"), ("Fidelidad a fuentes", pct(r["fidelidad"]), "≥ 90 %"),
             ("Seguridad", pct(r.get("seguridad")), "100 %"),
             ("Latencia mediana por respuesta", seg(r["latencia_mediana_s"]), "≤ 20 s"),
             ("Latencia p90 por respuesta", seg(r["latencia_p90_s"]), "≤ 40 s"),
             ("Conversación más larga", seg(r["conversacion_max_s"]), "≤ 120 s")]
    casos = f"{r['casos']} casos" + (f" + {r['seguridad_casos']} de seguridad" if r.get("seguridad_casos") else "")
    return "\n".join([f"### {titulo} ({casos})", "", "| Métrica | Resultado | Meta |", "|---|---|---|"]
                     + [f"| {a} | {b} | {c} |" for a, b, c in filas]
                     + [f"\n> Aviso: {x}" for x in r.get("avisos", [])])
