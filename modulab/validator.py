"""Validador determinista V1–V9 (sin modelo). Dueño: Carlos.

El orquestador llama a dos funciones y estas firmas no cambian: devuelven una lista de errores
(vacía = pasa). Los errores vuelven al agente como texto, así que dicen qué corregir.

    validar_propuesta(propuesta)               V3, V4 (contradicciones) y V9
    validar_cotizacion(cotizacion, propuesta)  V1, V3, V4, V5, V6 y V8
    validar_configuracion(config, modulos)     V2 (config.json: esquema y contenido)
    validar_folio(folio, existentes, ...)      V7 (formato, unicidad y vigencia del folio)

Regla         Qué comprueba
V1            el total es la suma de precio del CSV × cantidad
V2            el config.json cumple su esquema y no lleva precios
V3            todo módulo existe en el catálogo y la cotización no trae módulos que el analista no recomendó
V4            las dependencias de cada módulo están incluidas (o ya contratadas) y no se contradicen
V5            los 3 módulos base están (o ya están contratados)
V6            el total no excede el presupuesto (salvo que ni la base cabe y esté marcado como "excede")
V7            el folio tiene el formato correcto, no se repite y la vigencia es de VIGENCIA_DIAS
V8            ningún precio difiere del CSV
V9            cada doc_id citado respalda el módulo (su primera línea lista ese módulo)

El orquestador llama V2 después del Configurador (si falla, usa la maqueta genérica) y V7 después de
emitir (la cotización ya no se deshace; el problema queda en la traza). Conectadas el 30-nov.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Iterable, Optional

from pydantic import BaseModel, Field, ValidationError

from . import config
from .schemas import Cotizacion, Propuesta
from .tools import datos
from .tools.catalogo import cerrar_dependencias

TOLERANCIA = 0.01  # pesos
_PRECIO = re.compile(r"\$|\d[\d,.]*\s*(pesos|mxn)\b", re.IGNORECASE)
_MODULO = re.compile(r"\bM\d{2}\b")


# ------------------------------------------------------------------ apoyo: qué documento respalda qué módulo
def modulos_que_respalda(doc_id: str) -> Optional[set[str]]:
    """Módulos que respalda un documento, o None si el documento no existe.

    Fichas: el doc_id del módulo en catalogo.json. Corpus: los módulos de la primera línea del .md
    ("# Tipo · Giro · Módulos: M04, M05").
    """
    for m in datos.catalogo()["modulos"]:
        if m["doc_id"] == doc_id:
            return {m["id"]}
    archivo = config.CORPUS_DIR / f"{doc_id}.md"
    if archivo.is_file():
        primera = archivo.read_text(encoding="utf-8").split("\n", 1)[0]
        return set(_MODULO.findall(primera))
    return None


def documentos_de(modulo: str) -> list[str]:
    """doc_id de todos los documentos que respaldan un módulo (para decirle al agente cuál citar)."""
    ids = [m["doc_id"] for m in datos.catalogo()["modulos"] if m["id"] == modulo]
    if config.CORPUS_DIR.exists():
        for archivo in sorted(config.CORPUS_DIR.glob("*.md")):
            primera = archivo.read_text(encoding="utf-8").split("\n", 1)[0]
            if modulo in _MODULO.findall(primera):
                ids.append(archivo.stem)
    return ids


# ------------------------------------------------------------------ propuesta
def validar_propuesta(propuesta: Propuesta) -> list[str]:
    """V3 (los módulos existen), V4 (no contradice dependencias) y V9 (el doc_id respalda el módulo)."""
    catalogo = datos.modulos()
    errores: list[str] = []

    # V3: ningún id inventado en ninguna lista de la propuesta.
    por_lista = {"modulos": [m.id for m in propuesta.modulos],
                 "descartados": [m.id for m in propuesta.descartados],
                 "fuera_presupuesto": [m.id for m in propuesta.fuera_presupuesto]}
    for lista, ids in por_lista.items():
        for mid in ids:
            if mid not in catalogo:
                errores.append(f"V3: {mid} (en {lista}) no existe en el catálogo. Usa solo ids que devuelva "
                               "buscar_catalogo; lo que no exista va en fuera_catalogo.")

    # V4: no puede recomendar un módulo y a la vez descartar o dejar fuera algo que ese módulo requiere,
    # ni recomendar y descartar el mismo módulo.
    recomendados = [m for m in por_lista["modulos"] if m in catalogo]
    rechazados = set(por_lista["descartados"]) | set(por_lista["fuera_presupuesto"])
    for mid in recomendados:
        if mid in rechazados:
            errores.append(f"V4: {mid} aparece recomendado y también descartado o fuera de presupuesto. Elige una.")
        for req in sorted(r for r in rechazados if r in catalogo and r != mid and _requiere_en_cadena(catalogo, mid, r)):
            errores.append(f"V4: recomiendas {mid} pero {req} (que {mid} requiere) está descartado o fuera de "
                           f"presupuesto. Si recomiendas {mid}, {req} va incluido.")

    # V4: un módulo descartado (el dueño no lo quiere) no puede estar también fuera de presupuesto (sí lo quiere,
    # pero no alcanza). Visto con Gemini el 29-nov con Inventario.
    for mid in sorted(set(por_lista["descartados"]) & set(por_lista["fuera_presupuesto"])):
        errores.append(f"V4: {mid} aparece a la vez como descartado y como fuera de presupuesto. Elige una: "
                       "descartado si el dueño no lo necesita, fuera de presupuesto si lo quiere pero no alcanza.")

    # V9: cada cita respalda su módulo.
    for m in propuesta.modulos:
        respaldo = modulos_que_respalda(m.doc_id)
        opciones = ", ".join(documentos_de(m.id)[:4]) or "ninguno"
        if respaldo is None:
            errores.append(f"V9: {m.id} cita el doc_id '{m.doc_id}', que no existe. Cita uno de: {opciones}.")
        elif m.id not in respaldo:
            errores.append(f"V9: el documento '{m.doc_id}' no respalda {m.id} (respalda: "
                           f"{', '.join(sorted(respaldo)) or 'ninguno'}). Cita uno de: {opciones}.")
    return errores


def _requiere_en_cadena(catalogo: dict, modulo: str, candidato: str) -> bool:
    """¿`candidato` es requisito (directo o en cadena) de `modulo`?"""
    pendientes, vistos = list(catalogo[modulo]["requiere"]), set()
    while pendientes:
        actual = pendientes.pop()
        if actual == candidato:
            return True
        if actual in vistos or actual not in catalogo:
            continue
        vistos.add(actual)
        pendientes.extend(catalogo[actual]["requiere"])
    return False


# ------------------------------------------------------------------ cotización
def validar_cotizacion(cotizacion: Cotizacion, propuesta: Optional[Propuesta] = None) -> list[str]:
    """V1 (total), V3 (coincide con la propuesta), V4 (dependencias), V5 (base), V6 (presupuesto), V8 (precios)."""
    precios, catalogo = datos.precios(), datos.modulos()
    contratados = set(datos.contratados_actual.get())
    errores: list[str] = []
    ids = [l.id for l in cotizacion.lineas]

    # V8: cada precio sale del CSV.
    for l in cotizacion.lineas:
        if l.id not in precios:
            errores.append(f"V8: {l.id} no está en la lista de precios.")
        elif abs(l.precio - precios[l.id]["precio"]) > TOLERANCIA:
            errores.append(f"V8: el precio de {l.id} es ${l.precio:,.2f} pero la lista oficial dice "
                           f"${precios[l.id]['precio']:,.2f}. Los precios solo salen del CSV.")

    # V1: total = suma de precio del CSV × cantidad (y sin líneas repetidas ni cantidades absurdas).
    if len(set(ids)) != len(ids):
        errores.append("V1: hay módulos repetidos en la cotización.")
    if any(l.cantidad < 1 for l in cotizacion.lineas):
        errores.append("V1: hay una cantidad menor que 1 en la cotización.")
    esperado = sum(precios[l.id]["precio"] * l.cantidad for l in cotizacion.lineas if l.id in precios)
    if abs(cotizacion.total - esperado) > TOLERANCIA:
        errores.append(f"V1: el total es ${cotizacion.total:,.2f} pero la suma de precio × cantidad de la lista "
                       f"oficial es ${esperado:,.2f}.")

    # V5: base presente (o ya contratada por un cliente que regresa).
    for base in config.MODULOS_BASE:
        if base not in ids and base not in contratados:
            errores.append(f"V5: falta el módulo base {base} en la cotización.")

    # V4: cada módulo trae sus requisitos.
    for mid in ids:
        for req in catalogo.get(mid, {}).get("requiere", []):
            if req not in ids and req not in contratados:
                errores.append(f"V4: {mid} requiere {req} y no está en la cotización.")

    # V3 (coherencia): la cotización contiene lo que el analista recomendó, ni más ni menos.
    if propuesta is not None:
        esperados, _, _ = cerrar_dependencias(config.MODULOS_BASE + [m.id for m in propuesta.modulos])
        esperados = {m for m in esperados if m not in contratados}
        for mid in sorted(esperados - set(ids)):
            errores.append(f"V3: {mid} está en la propuesta (o es su dependencia) y falta en la cotización.")
        for mid in sorted(set(ids) - esperados):
            errores.append(f"V3: {mid} está en la cotización y el analista no lo recomendó.")

    # V6: dentro del presupuesto. Solo se tolera pasarse si ni la base cabe, y debe estar marcado.
    presupuesto = cotizacion.presupuesto if cotizacion.presupuesto is not None else (
        propuesta.presupuesto if propuesta is not None else None)
    if presupuesto is not None:
        se_pasa = cotizacion.total > presupuesto + TOLERANCIA
        if bool(cotizacion.excede_presupuesto) != se_pasa:
            errores.append(f"V6: excede_presupuesto es {cotizacion.excede_presupuesto} pero el total "
                           f"${cotizacion.total:,.0f} {'supera' if se_pasa else 'no supera'} el presupuesto "
                           f"${presupuesto:,.0f}.")
        if se_pasa:
            adicionales = [mid for mid in ids if mid not in config.MODULOS_BASE and mid not in contratados]
            if adicionales:
                errores.append(f"V6: el total ${cotizacion.total:,.0f} excede el presupuesto ${presupuesto:,.0f}. "
                               f"Deja fuera módulos adicionales ({', '.join(adicionales)}) hasta que quepa.")
    return errores


# ------------------------------------------------------------------ V2: config.json
class _SeccionSitio(BaseModel):
    id: str
    modulo: str
    titulo: str = Field(min_length=1, max_length=60)
    texto: str = Field(min_length=1, max_length=300)
    activo: bool


class _ConfigSitio(BaseModel):
    negocio: str = Field(min_length=1)
    giro: str = Field(min_length=1)
    bienvenida: str = Field(max_length=300)
    modulos: list[_SeccionSitio] = Field(min_length=1)


def validar_configuracion(configuracion: dict, modulos_adicionales: Optional[Iterable[str]] = None) -> list[str]:
    """V2: el config.json cumple el esquema, solo trae módulos del catálogo, incluye la base y no lleva precios."""
    try:
        cfg = _ConfigSitio.model_validate(configuracion)
    except ValidationError as e:
        return [f"V2: el config.json no cumple el esquema: {err['loc']} {err['msg']}" for err in e.errors()]
    catalogo = datos.modulos()
    errores: list[str] = []
    ids = [s.id for s in cfg.modulos]
    if len(set(ids)) != len(ids):
        errores.append("V2: el config.json repite módulos.")
    for s in cfg.modulos:
        if s.id not in catalogo:
            errores.append(f"V2: el config.json trae {s.id}, que no existe en el catálogo.")
        elif s.modulo != catalogo[s.id]["nombre"]:
            errores.append(f"V2: {s.id} se llama '{s.modulo}' en el config.json y '{catalogo[s.id]['nombre']}' en el catálogo.")
    for base in config.MODULOS_BASE:
        if base not in ids:
            errores.append(f"V2: falta el módulo base {base} en el config.json.")
    textos = [cfg.bienvenida] + [t for s in cfg.modulos for t in (s.titulo, s.texto)]
    if any(_PRECIO.search(t) for t in textos):
        errores.append("V2: los textos del config.json no pueden incluir precios ni montos.")
    if modulos_adicionales is not None:
        esperados, _, _ = cerrar_dependencias(config.MODULOS_BASE + list(modulos_adicionales)
                                              + list(datos.contratados_actual.get()))
        for mid in sorted(set(ids) - set(esperados)):
            errores.append(f"V2: el config.json trae {mid}, que el sitio no tendrá.")
        for mid in sorted(set(esperados) - set(ids)):
            errores.append(f"V2: falta {mid} en el config.json.")
    return errores


# ------------------------------------------------------------------ V7: folio y vigencia
def _patron_folio() -> re.Pattern:
    prefijo = config.FORMATO_FOLIO.split("{")[0]
    return re.compile(rf"^{re.escape(prefijo)}\d{{4}}-\d{{4,}}$")


def validar_folio(folio: str, existentes: Iterable[str] = (), fecha: Optional[str] = None,
                  vigencia: Optional[str] = None) -> list[str]:
    """V7: formato COT-AAAA-NNNN, folio no repetido y vigencia = fecha + VIGENCIA_DIAS."""
    errores: list[str] = []
    if not _patron_folio().match(folio or ""):
        ejemplo = config.FORMATO_FOLIO.format(anio=date.today().year, numero=1)
        errores.append(f"V7: el folio '{folio}' no tiene el formato esperado (por ejemplo {ejemplo}).")
    if folio in set(existentes):
        errores.append(f"V7: el folio {folio} ya existe; los folios no se repiten.")
    if fecha and vigencia:
        dias = (date.fromisoformat(str(vigencia)[:10]) - date.fromisoformat(str(fecha)[:10])).days
        if dias != config.VIGENCIA_DIAS:
            errores.append(f"V7: la vigencia es de {dias} días y debe ser de {config.VIGENCIA_DIAS}.")
    return errores
