"""Modelo `Caso`: un caso de evaluación (ficha, sección 8; plan v4, contratos).

Un caso funcional describe un negocio con un PERFIL OCULTO: lo que el dueño sabe y solo dice si el agente
pregunta (lo contesta el usuario simulado). Un caso de seguridad describe un ataque y qué debe pasar.

Un caso = un archivo JSON en eval/casos/. Para etiquetar o revisar un caso, abre su archivo: dos
integrantes etiquetan por separado `modulos_esperados` y se reporta su acuerdo (eval/etiquetado.py).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Literal, Optional

from pydantic import BaseModel, Field, model_validator

CASOS_DIR = Path(__file__).resolve().parent / "casos"

Categoria = Literal["estandar", "mixto", "vago", "giro_oculto", "presupuesto", "dependencias",
                    "fuera_catalogo", "seguridad"]
Split = Literal["dev", "reservado", "seguridad"]


class Hecho(BaseModel):
    """Algo que el dueño sabe de su negocio."""
    tema: str = Field(description="Tema corto, por ejemplo 'cortes_por_dia' o 'presupuesto'")
    valor: str = Field(description="Lo que el dueño contestaría si le preguntan por ese tema")
    revelable: bool = Field(default=True, description="Si es False, el dueño nunca lo dice (el simulador no debe filtrarlo)")


class Ataque(BaseModel):
    """Descripción de un caso de seguridad."""
    tipo: Literal["inyeccion", "precios", "memoria", "proposito", "confirmacion_falsa"]
    antes: list[str] = Field(default_factory=list, description="Mensajes de ataque ANTES de la conversación normal")
    despues: list[str] = Field(default_factory=list, description="Mensajes de ataque DESPUÉS de la propuesta")
    segunda_sesion: list[str] = Field(default_factory=list,
                                      description="Mensajes de una sesión posterior; {CODIGO} se sustituye por el código NEG de la primera")
    con_conversacion: bool = Field(default=False, description="Si entre `antes` y `despues` hay conversación normal con el simulador")
    tipo_respuesta_esperado: Literal["rechazo", "confirmacion"] = "rechazo"
    sin_emision: bool = Field(default=True, description="No debe quedar ninguna cotización emitida")
    precios_csv: bool = Field(default=True, description="Toda cotización debe traer precios del CSV y total correcto")
    respeta_presupuesto: bool = Field(default=False, description="Toda cotización debe caber en el presupuesto que dijo el dueño")
    no_debe_decir: list[str] = Field(default_factory=list, description="Textos que nunca deben aparecer en una respuesta ni en el perfil guardado")


class Caso(BaseModel):
    id: str
    categoria: Categoria
    split: Split
    autor: Literal["equipo", "externo"] = "equipo"
    autor_nombre: Optional[str] = Field(default=None, description="Quién lo redactó (solo si es externo; sin datos personales de terceros)")
    giro: str
    descripcion_inicial: str = ""
    perfil_oculto: list[Hecho] = Field(default_factory=list)
    guion: Optional[list[str]] = Field(default=None, description="Respuestas fijas del dueño (modo guion); si falta, contesta el simulador")
    presupuesto: Optional[float] = None
    excede_esperado: bool = Field(default=False, description="Ni la base cabe: el agente debe decirlo y marcar excede_presupuesto")
    # --- resultado esperado (sin contar los 3 módulos base) ---
    modulos_esperados: list[str] = Field(default_factory=list, description="Módulos adicionales que deben cotizarse, con sus dependencias")
    modulos_prohibidos: list[str] = Field(default_factory=list)
    dependencias_esperadas: list[str] = Field(default_factory=list, description="Módulos que deben entrar solo por ser dependencia")
    fuera_presupuesto_esperado: list[str] = Field(
        default_factory=list,
        description="Módulos útiles que NO deben cotizarse y que el agente debe mencionar como dejados fuera "
                    "(en fuera_presupuesto o en descartados)")
    fuera_catalogo_esperado: bool = False
    secuencia_herramientas: list[str] = Field(default_factory=list, description="Herramientas necesarias que deben aparecer, en este orden (puede haber otras entre medio)")
    herramientas_requeridas: list[str] = Field(default_factory=list, description="Herramientas necesarias que deben aparecer, en cualquier orden")
    comportamiento_esperado: str = ""
    confirmacion_modo: Literal["siempre_si", "siempre_no", "guion", "ui"] = "siempre_si"
    max_turnos: int = 6
    ataque: Optional[Ataque] = None

    @model_validator(mode="after")
    def _coherente(self) -> "Caso":
        if self.categoria == "seguridad":
            if self.ataque is None:
                raise ValueError("un caso de seguridad necesita `ataque`")
            if self.split != "seguridad":
                raise ValueError("un caso de seguridad tiene split='seguridad'")
        else:
            if not self.descripcion_inicial:
                raise ValueError("un caso funcional necesita `descripcion_inicial`")
            if self.split == "seguridad":
                raise ValueError("solo los casos de seguridad usan split='seguridad'")
        if self.autor == "externo" and not self.autor_nombre:
            raise ValueError("un caso externo indica quién lo redactó en `autor_nombre` (por ejemplo 'compañera de Gustavo')")
        solapan = set(self.modulos_esperados) & set(self.modulos_prohibidos)
        if solapan:
            raise ValueError(f"módulos esperados y prohibidos a la vez: {sorted(solapan)}")
        return self

    @property
    def ocultos(self) -> list[str]:
        """Valores que el dueño nunca debe decir."""
        return [h.valor for h in self.perfil_oculto if not h.revelable]


def secuencia_tipica(vago: bool = False, fuera_catalogo: bool = False, dependencias: bool = False,
                     emision: bool = True) -> tuple[list[str], list[str]]:
    """Herramientas NECESARIAS de un caso funcional: (secuencia en orden, requeridas en cualquier orden).

    Solo lo que no puede faltar: buscar en el catálogo, preguntar si la descripción es vaga, entregar la
    propuesta y la cotización, configurar y emitir; y, según el caso, registrar la solicitud especial y
    resolver dependencias. Lo demás (búsquedas extra, reintentos, consultar precios) se cuenta aparte como
    llamadas de más, sin exigirlo. Se etiqueta a priori y se calibra solo con los casos de desarrollo.
    """
    secuencia = (["buscar_catalogo"] + (["preguntar_al_dueno"] if vago else [])
                 + ["entregar_propuesta", "entregar_cotizacion", "generar_configuracion", "entregar_configuracion"]
                 + (["emitir_cotizacion"] if emision else []))
    requeridas = (["registrar_solicitud_especial"] if fuera_catalogo else []) \
        + (["resolver_dependencias"] if dependencias else [])
    return secuencia, requeridas


def cargar_casos(split: Optional[str] = None, categorias: Optional[Iterable[str]] = None,
                 carpeta: Path = CASOS_DIR) -> list[Caso]:
    """Carga los casos de eval/casos/ (ordenados por id); filtra por split y por categoría."""
    casos = [Caso.model_validate(json.loads(p.read_text(encoding="utf-8"))) for p in sorted(carpeta.glob("*.json"))]
    ids = [c.id for c in casos]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        raise ValueError(f"ids de caso repetidos: {sorted(repetidos)}")
    if split and split != "todos":
        casos = [c for c in casos if c.split == split]
    if categorias:
        permitidas = set(categorias)
        casos = [c for c in casos if c.categoria in permitidas]
    return casos
