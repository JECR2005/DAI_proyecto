"""generar_configuracion, generar_cotizacion_pdf y el documento oficial (dueño: Gustavo).

- La maqueta sale de las plantillas Jinja2 de templates/: base.html.j2 y un fragmento por módulo
  (modulos/M01..M12.html.j2) con datos de ejemplo. Los textos los pone el Configurador; los módulos los
  decide el código y los precios nunca aparecen en la maqueta.
- La cotización borrador y la oficial son PDF de ReportLab con el mismo diseño: el borrador lleva la marca
  BORRADOR y no tiene folio; la oficial lleva folio y vigencia. Si ReportLab no está instalado, se escribe
  un .txt con el mismo contenido.
Las firmas no cambian: reciben ids de módulo, nunca precios (los precios salen del CSV).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

from .. import config
from . import datos
from .catalogo import cerrar_dependencias


def _carpeta():
    carpeta = datos.carpeta_sesion.get()
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def lineas_de(modulos: list[str]) -> list[dict]:
    """Base + módulos + dependencias, con precios del CSV, sin lo que el negocio ya tiene contratado."""
    finales, _, _ = cerrar_dependencias(config.MODULOS_BASE + modulos)
    contratados = set(datos.contratados_actual.get())
    precios = datos.precios()
    return [{"id": m, "nombre": precios[m]["nombre"], "precio": precios[m]["precio"]}
            for m in finales if m not in contratados]


# ------------------------------------------------------------------ maqueta (Jinja2)
class SeccionConfig(BaseModel):
    id: str = Field(description="Id del módulo (uno de los que tendrá el sitio)")
    titulo: str = Field(max_length=60, description="Título de la sección en el lenguaje del negocio")
    texto: str = Field(max_length=300, description="Una o dos frases para el cliente final, sin precios")


class ArgsGenerarConfiguracion(BaseModel):
    modulos: list[str] = Field(description="Ids de los módulos adicionales elegidos (sin los 3 base)")
    giro: str = Field(description="Giro del negocio")
    nombre_negocio: str = Field(default="Mi negocio", description="Nombre de ejemplo para la maqueta")
    bienvenida: str = Field(default="", max_length=300, description="Texto de bienvenida del sitio, sin precios")
    secciones: list[SeccionConfig] = Field(
        default_factory=list, description="Título y texto por módulo, en el orden en que deben aparecer")


_PRECIO = re.compile(r"\$|\d[\d,.]*\s*(pesos|mxn)\b", re.IGNORECASE)


@lru_cache(maxsize=1)
def _entorno():
    from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
    # autoescape: los textos vienen del modelo; nunca se insertan como HTML.
    return Environment(loader=FileSystemLoader(str(config.TEMPLATES_DIR)), autoescape=select_autoescape(["j2", "html"]),
                       undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def renderizar_maqueta(configuracion: dict) -> str:
    return _entorno().get_template("base.html.j2").render(
        negocio=configuracion["negocio"], giro=configuracion["giro"], bienvenida=configuracion["bienvenida"],
        secciones=configuracion["modulos"])


def generar_configuracion(args: ArgsGenerarConfiguracion) -> dict:
    catalogo = datos.modulos()
    # El sitio muestra todo lo que tendrá el negocio: lo ya contratado más lo nuevo.
    finales, _, no_existen = cerrar_dependencias(config.MODULOS_BASE + list(datos.contratados_actual.get())
                                                 + args.modulos)
    if no_existen:
        return {"error": f"Módulos inexistentes: {no_existen}"}
    # El Configurador solo adapta textos y orden: no agrega módulos ni escribe precios.
    ajenos = [s.id for s in args.secciones if s.id not in finales]
    if ajenos:
        return {"error": f"Secciones de módulos que el sitio no tendrá: {ajenos}. Usa solo {finales}."}
    textos = [args.bienvenida] + [t for s in args.secciones for t in (s.titulo, s.texto)]
    if any(_PRECIO.search(t) for t in textos):
        return {"error": "Los textos no pueden incluir precios ni montos; el precio lo pone la cotización."}
    propias = {s.id: s for s in args.secciones}
    orden = [s.id for s in args.secciones] + [m for m in finales if m not in propias]
    secciones_cfg = [{"id": m, "modulo": catalogo[m]["nombre"],
                      "titulo": propias[m].titulo if m in propias else catalogo[m]["nombre"],
                      "texto": propias[m].texto if m in propias else catalogo[m]["descripcion"],
                      "activo": True} for m in orden]
    configuracion = {"negocio": args.nombre_negocio, "giro": args.giro, "bienvenida": args.bienvenida,
                     "modulos": secciones_cfg}
    carpeta = _carpeta()
    ruta_json = carpeta / "config.json"
    ruta_json.write_text(json.dumps(configuracion, ensure_ascii=False, indent=2), encoding="utf-8")
    ruta_html = carpeta / "maqueta.html"
    ruta_html.write_text(renderizar_maqueta(configuracion), encoding="utf-8")
    return {"config_json": str(ruta_json), "maqueta_html": str(ruta_html), "modulos_activos": finales}


# ------------------------------------------------------------------ cotizaciones (ReportLab)
_MARCA = (0x2F / 255, 0x5D / 255, 0x62 / 255)


def _pesos(valor: float) -> str:
    return f"${valor:,.2f}"


def _texto(lineas: list[dict], titulo: str, datos_doc: list[str], notas: list[str]) -> str:
    total = sum(l["precio"] for l in lineas)
    filas = [titulo, *datos_doc, ""]
    filas += [f"{l['id']}  {l['nombre']:<34} {_pesos(l['precio']):>12}" for l in lineas]
    filas += ["", f"{'TOTAL (MXN)':<39} {_pesos(total):>12}", "", *notas]
    return "\n".join(filas)


def _pdf(ruta: Path, lineas: list[dict], titulo: str, datos_doc: list[str], notas: list[str],
         borrador: bool) -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    marca = colors.Color(*_MARCA)
    estilos = getSampleStyleSheet()
    normal = ParagraphStyle("normal", parent=estilos["Normal"], fontName="Helvetica", fontSize=10, leading=14)
    tenue = ParagraphStyle("tenue", parent=normal, fontSize=8.5, leading=12, textColor=colors.HexColor("#52606d"))
    grande = ParagraphStyle("grande", parent=normal, fontName="Helvetica-Bold", fontSize=18, leading=22,
                            textColor=marca)
    tipos = {mid: m["tipo"] for mid, m in datos.modulos().items()}
    total = sum(l["precio"] for l in lineas)

    tabla = [["Módulo", "Tipo", "Precio (MXN)"]]
    tabla += [[f"{l['id']} · {l['nombre']}", "Base" if tipos.get(l["id"]) == "base" else "Adicional",
               _pesos(l["precio"])] for l in lineas]
    tabla.append(["Total", "", _pesos(total)])
    t = Table(tabla, colWidths=[10.2 * cm, 3 * cm, 3.6 * cm], repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9.5), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("BACKGROUND", (0, 0), (-1, 0), marca),
        ("FONT", (0, 1), (-1, -2), "Helvetica", 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f6f4f1")]),
        ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 11), ("LINEABOVE", (0, -1), (-1, -1), 1, marca),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))

    def pagina(c, doc):
        ancho, alto = letter
        c.saveState()
        c.setFillColor(marca)
        c.rect(0, alto - 1.6 * cm, ancho, 1.6 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(2 * cm, alto - 1.05 * cm, "ModuLab · Cotización de módulos web")
        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor("#7b8794"))
        c.drawString(2 * cm, 1.2 * cm, "Generado por ModuLab. Precios de la lista oficial del desarrollador; "
                                       "el total lo calcula el sistema, no el asistente.")
        c.drawRightString(ancho - 2 * cm, 1.2 * cm, f"Página {doc.page}")
        c.restoreState()

    class Documento(SimpleDocTemplate):
        def afterPage(self):  # la marca de agua va encima del contenido: la tabla no la tapa
            if not borrador:
                return
            ancho, alto = letter
            c = self.canv
            c.saveState()
            c.setFillColor(colors.Color(0.85, 0.2, 0.2, alpha=0.12))
            c.setFont("Helvetica-Bold", 90)
            c.translate(ancho / 2, alto / 2 - 1 * cm)
            c.rotate(35)
            c.drawCentredString(0, 0, "BORRADOR")
            c.restoreState()

    historia = [Paragraph(titulo, grande), Spacer(1, 4)]
    historia += [Paragraph(d, normal) for d in datos_doc]
    historia += [Spacer(1, 14), t, Spacer(1, 16)]
    historia += [Paragraph(n, tenue) for n in notas]
    doc = Documento(str(ruta), pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2.6 * cm, bottomMargin=2.2 * cm, title=titulo, author="ModuLab")
    doc.build(historia, onFirstPage=pagina, onLaterPages=pagina)


def _escribir(nombre: str, lineas: list[dict], titulo: str, datos_doc: list[str], notas: list[str],
              borrador: bool) -> str:
    carpeta = _carpeta()
    try:
        import reportlab  # noqa: F401
    except ImportError:
        ruta = carpeta / f"{nombre}.txt"
        ruta.write_text(_texto(lineas, titulo, datos_doc, notas), encoding="utf-8")
        return str(ruta)
    ruta = carpeta / f"{nombre}.pdf"
    _pdf(ruta, lineas, titulo, datos_doc, notas, borrador)
    return str(ruta)


class ArgsGenerarCotizacionPdf(BaseModel):
    modulos: list[str] = Field(description="Ids de los módulos adicionales elegidos (sin los 3 base)")


def generar_cotizacion_pdf(args: ArgsGenerarCotizacionPdf) -> dict:
    lineas = lineas_de(args.modulos)
    total = sum(l["precio"] for l in lineas)
    archivo = _escribir(
        "cotizacion_borrador", lineas, "Cotización · BORRADOR",
        ["<b>Sin folio.</b> No vale como cotización emitida."],
        ["Este borrador muestra los precios oficiales de los módulos elegidos. Para emitir la cotización con folio "
         f"y vigencia de {config.VIGENCIA_DIAS} días, el dueño debe presionar Confirmar.",
         "Los módulos base (Registro de ventas, Cotizaciones y Servicio al cliente) se incluyen siempre."],
        borrador=True)
    return {"archivo": archivo, "total_mxn": total, "lineas": len(lineas),
            "nota": "Borrador sin folio. Emitir requiere confirmación humana."}


def generar_documento_oficial(lineas: list[dict], folio: str, fecha: str, vigencia: str) -> str:
    """Cotización oficial con folio y vigencia (PDF con ReportLab; texto si no está instalado)."""
    return _escribir(
        folio, lineas, f"Cotización {folio}",
        [f"<b>Fecha de emisión:</b> {fecha[:10]}", f"<b>Vigente hasta:</b> {vigencia} ({config.VIGENCIA_DIAS} días)"],
        ["Esta cotización quedó registrada con su folio y no se puede modificar. Para cambiar módulos se emite una "
         "cotización nueva.",
         "Los módulos base (Registro de ventas, Cotizaciones y Servicio al cliente) se incluyen siempre. Las "
         "necesidades que no están en el catálogo se cotizan aparte como solicitud especial."],
        borrador=False)
