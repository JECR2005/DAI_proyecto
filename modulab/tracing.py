"""Trazas por ejecución (un registro por paso del agente).

Cada paso se guarda siempre en outputs/trazas/<ejecucion>.jsonl y, con TRAZAS_EN_BASE=1 (por defecto),
también en la tabla dbo.trazas de la base (ficha v3, sección 6). Dueño: Carlos.

La traza nunca debe tumbar una conversación: si la base falla, el paso queda igual en el archivo y la
escritura en base se apaga para esa ejecución (así una base caída no cuesta 5 s de espera en cada paso).
Se puede reconstruir una ejecución con `leer(ejecucion_id)`.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional

from . import config, db
from .schemas import Traza


class Trazador:
    def __init__(self, ejecucion_id: Optional[str] = None, carpeta: Optional[Path] = None,
                 en_consola: bool = False, en_base: Optional[bool] = None):
        self.ejecucion_id = ejecucion_id or uuid.uuid4().hex[:12]
        # La carpeta se lee al crear el trazador (no al importar el módulo): así respeta config.TRAZAS_DIR vigente.
        self.archivo = (carpeta or config.TRAZAS_DIR) / f"{self.ejecucion_id}.jsonl"
        self.en_consola = en_consola
        self.en_base = config.TRAZAS_EN_BASE if en_base is None else en_base
        self.error_en_base: Optional[str] = None  # por qué se apagó la escritura en base (si pasó)
        self.registros: list[Traza] = []

    def registrar(self, **campos) -> Traza:
        traza = Traza(ejecucion_id=self.ejecucion_id, **campos)
        self.registros.append(traza)
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        with self.archivo.open("a", encoding="utf-8") as f:
            f.write(traza.model_dump_json() + "\n")
        if self.en_base:
            try:
                db.repositorio().guardar_traza(traza)
            except Exception as e:  # la traza no puede romper la conversación
                self.en_base = False
                self.error_en_base = f"{type(e).__name__}: {str(e)[:200]}"
        if self.en_consola:
            if traza.agente == "validador":
                # V2 y V7 revisan lo ya generado (maqueta, folio); las demás regresan la propuesta al agente.
                accion = ("revisión" if (traza.error or "").startswith(("V2", "V7"))
                          else "propuesta regresada para corregir")
                print(f"   [traza] validador: {accion} -> {traza.error}")
            else:
                detalle = traza.herramienta or traza.razonamiento or "respuesta"
                print(f"   [traza] {traza.agente} paso {traza.paso}: {detalle}"
                      + (f" (error: {traza.error})" if traza.error else ""))
        return traza

    @property
    def herramientas_usadas(self) -> list[str]:
        return [t.herramienta for t in self.registros if t.herramienta]


def leer(ejecucion_id: str) -> list[Traza]:
    """Reconstruye una ejecución: primero desde la base y, si no está ahí, desde el archivo .jsonl."""
    try:
        desde_base = db.repositorio().leer_trazas(ejecucion_id)
        if desde_base:
            return desde_base
    except Exception:
        pass
    archivo = config.TRAZAS_DIR / f"{ejecucion_id}.jsonl"
    if not archivo.exists():
        return []
    return [Traza.model_validate_json(l) for l in archivo.read_text(encoding="utf-8").splitlines() if l.strip()]
