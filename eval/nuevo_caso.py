"""Crea un caso de evaluación (JSON) validado, sobre todo para los casos redactados por personas externas.

Primero se etiqueta con doble ciego (ver eval/etiquetado.py y docs/CASOS_EXTERNOS.md); con los módulos ya
acordados se crea el archivo:

    python -m eval.nuevo_caso --id externo-01 --autor "compañera de Gustavo" --giro "ferretería o tienda" \\
        --descripcion "Tengo una tienda de abarrotes y quiero mostrar mis productos. Tengo $5,000." \\
        --presupuesto 5000 --esperados M08 --hecho "productos|Unos 300 productos" \\
        --hecho "inventario|El inventario lo llevo en Excel"

Valida que los módulos existan, que no se listen los 3 base, que lo esperado quepa en el presupuesto
(salvo --excede) y que el id no exista. El caso queda como split=reservado, autor=externo.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from modulab import config
from modulab.tools import datos
from modulab.tools.catalogo import cerrar_dependencias

from .caso import CASOS_DIR, Caso, Hecho, secuencia_tipica


def _lista(texto: Optional[str]) -> list[str]:
    return [m.strip().upper() for m in (texto or "").split(",") if m.strip()]


def _hecho(texto: str, revelable: bool) -> Hecho:
    tema, _, valor = texto.partition("|")
    if not tema.strip() or not valor.strip():
        raise ValueError(f"Un hecho se escribe 'tema|valor' (recibí: {texto!r})")
    return Hecho(tema=tema.strip(), valor=valor.strip(), revelable=revelable)


def construir(a: argparse.Namespace) -> Caso:
    catalogo = datos.modulos()
    esperados, prohibidos = _lista(a.esperados), _lista(a.prohibidos)
    todos = esperados + prohibidos + _lista(a.dependencias) + _lista(a.fuera_presupuesto)
    inexistentes = [m for m in todos if m not in catalogo]
    if inexistentes:
        raise ValueError(f"Módulos que no existen en el catálogo: {inexistentes}")
    base = [m for m in esperados if m in config.MODULOS_BASE]
    if base:
        raise ValueError(f"Los módulos base no se listan (siempre se incluyen): {base}")
    if a.presupuesto is not None and not a.excede:
        finales, _, _ = cerrar_dependencias(config.MODULOS_BASE + esperados)
        total = sum(datos.precios()[m]["precio"] for m in finales)
        if total > a.presupuesto:
            raise ValueError(f"Lo esperado cuesta ${total:,.0f} con sus dependencias y el presupuesto es "
                             f"${a.presupuesto:,.0f}. Revisa el etiquetado o usa --excede.")
    hechos = ([_hecho(f"presupuesto|${a.presupuesto:,.0f}", True)] if a.presupuesto is not None else []) \
        + [_hecho(h, True) for h in a.hecho or []] + [_hecho(h, False) for h in a.no_revelable or []]
    secuencia, requeridas = secuencia_tipica(a.vago or a.categoria == "vago", a.fuera_catalogo,
                                             bool(_lista(a.dependencias)))
    return Caso(
        id=a.id, categoria=a.categoria, split=a.split, autor="externo", autor_nombre=a.autor, giro=a.giro,
        descripcion_inicial=a.descripcion, perfil_oculto=hechos, presupuesto=a.presupuesto,
        excede_esperado=a.excede, modulos_esperados=esperados, modulos_prohibidos=prohibidos,
        dependencias_esperadas=_lista(a.dependencias), fuera_presupuesto_esperado=_lista(a.fuera_presupuesto),
        fuera_catalogo_esperado=a.fuera_catalogo, secuencia_herramientas=secuencia, herramientas_requeridas=requeridas,
        comportamiento_esperado=a.comportamiento or "Caso redactado por una persona ajena al equipo.")


def crear(a: argparse.Namespace, carpeta: Path = CASOS_DIR) -> Path:
    caso = construir(a)
    ruta = carpeta / f"{caso.id}.json"
    if ruta.exists():
        raise ValueError(f"Ya existe {ruta.name}; usa otro --id.")
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(caso.model_dump(exclude_none=True), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return ruta


def parsear(argv: Optional[list[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Crea un caso de evaluación externo (JSON validado)")
    p.add_argument("--id", required=True)
    p.add_argument("--autor", required=True, help="quién lo redactó, sin datos personales (p. ej. 'compañera de Gustavo')")
    p.add_argument("--giro", required=True)
    p.add_argument("--descripcion", required=True, help="el texto del dueño, con las palabras de quien lo escribió")
    p.add_argument("--presupuesto", type=float)
    p.add_argument("--esperados", default="", help="módulos adicionales acordados en el etiquetado, con dependencias (M04,M05)")
    p.add_argument("--prohibidos", default="")
    p.add_argument("--dependencias", default="", help="los que solo entran por ser dependencia")
    p.add_argument("--fuera-presupuesto", default="")
    p.add_argument("--fuera-catalogo", action="store_true", help="el dueño pide algo que no existe en el catálogo")
    p.add_argument("--excede", action="store_true", help="ni la base cabe en el presupuesto")
    p.add_argument("--hecho", action="append", help="'tema|valor' que el dueño dice si le preguntan (repetible)")
    p.add_argument("--no-revelable", action="append", help="'tema|valor' que el dueño nunca dice (repetible)")
    p.add_argument("--categoria", default="estandar",
                   choices=["estandar", "mixto", "vago", "giro_oculto", "presupuesto", "dependencias", "fuera_catalogo"])
    p.add_argument("--split", default="reservado", choices=["dev", "reservado"])
    p.add_argument("--vago", action="store_true", help="la descripción es vaga: el agente debe preguntar antes de proponer")
    p.add_argument("--comportamiento", default="")
    return p.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    try:
        ruta = crear(parsear(argv))
    except ValueError as e:
        print("No se creó el caso:", e)
        return 2
    print("Caso creado:", ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
