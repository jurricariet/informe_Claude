"""
Constructor del PDF final con reportlab.

Layout pensado para mercado de crédito: portada con resumen ejecutivo en
la primera página, tabla de indicadores con variaciones, sección de
mercado de deuda, noticias filtradas con links a las fuentes, riesgos
a monitorear, y agenda de los próximos eventos.
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable,
)

logger = logging.getLogger(__name__)

# Paleta sobria, financiera
COLOR_PRIMARIO = colors.HexColor("#0B2545")     # azul marino
COLOR_SECUNDARIO = colors.HexColor("#13315C")   # azul medio
COLOR_ACENTO = colors.HexColor("#8DA9C4")       # azul claro
COLOR_VERDE = colors.HexColor("#0F7B3E")        # variación positiva
COLOR_ROJO = colors.HexColor("#B3261E")         # variación negativa
COLOR_GRIS = colors.HexColor("#555555")
COLOR_GRIS_CLARO = colors.HexColor("#EFEFF0")
COLOR_FONDO_TABLA = colors.HexColor("#F8F9FA")


def _styles() -> dict[str, ParagraphStyle]:
    """Estilos del documento."""
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "titulo", parent=base["Title"],
            fontName="Helvetica-Bold", fontSize=20,
            textColor=COLOR_PRIMARIO, spaceAfter=4, alignment=TA_LEFT,
        ),
        "subtitulo": ParagraphStyle(
            "subtitulo", parent=base["Normal"],
            fontName="Helvetica", fontSize=10,
            textColor=COLOR_GRIS, spaceAfter=12, alignment=TA_LEFT,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"],
            fontName="Helvetica-Bold", fontSize=13,
            textColor=COLOR_PRIMARIO, spaceBefore=14, spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"],
            fontName="Helvetica-Bold", fontSize=11,
            textColor=COLOR_SECUNDARIO, spaceBefore=8, spaceAfter=4,
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=13,
            leftIndent=12, bulletIndent=0, spaceAfter=4, alignment=TA_JUSTIFY,
        ),
        "normal": ParagraphStyle(
            "normal", parent=base["Normal"],
            fontName="Helvetica", fontSize=9.5, leading=13,
            spaceAfter=4, alignment=TA_JUSTIFY,
        ),
        "pequena": ParagraphStyle(
            "pequena", parent=base["Normal"],
            fontName="Helvetica", fontSize=8, leading=10,
            textColor=COLOR_GRIS, spaceAfter=2,
        ),
        "link": ParagraphStyle(
            "link", parent=base["Normal"],
            fontName="Helvetica", fontSize=8, leading=10,
            textColor=COLOR_SECUNDARIO,
        ),
        "tabla_cell": ParagraphStyle(
            "tabla_cell", parent=base["Normal"],
            fontName="Helvetica", fontSize=9, leading=11,
        ),
        "tabla_header": ParagraphStyle(
            "tabla_header", parent=base["Normal"],
            fontName="Helvetica-Bold", fontSize=9, leading=11,
            textColor=colors.white,
        ),
    }


def _fmt_num(valor: float | None, decimales: int = 2, prefijo: str = "", sufijo: str = "") -> str:
    if valor is None:
        return "—"
    if abs(valor) >= 1000:
        # Separador de miles con punto, decimales con coma (estilo AR)
        s = f"{valor:,.{decimales}f}"
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    else:
        s = f"{valor:.{decimales}f}".replace(".", ",")
    return f"{prefijo}{s}{sufijo}"


def _fmt_pct(valor: float | None) -> str:
    if valor is None:
        return "—"
    signo = "+" if valor > 0 else ""
    return f"{signo}{valor:.2f}".replace(".", ",") + "%"


def _color_var(valor: float | None):
    if valor is None:
        return COLOR_GRIS
    return COLOR_VERDE if valor > 0 else (COLOR_ROJO if valor < 0 else COLOR_GRIS)


def _pie_pagina(canvas, doc):
    """Footer con número de página y fecha."""
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(COLOR_GRIS)
    ancho, alto = A4
    canvas.drawString(2 * cm, 1 * cm,
                      f"Informe Diario - Mercado de Crédito Argentina · "
                      f"Generado {datetime.now().strftime('%d/%m/%Y %H:%M')} ART")
    canvas.drawRightString(ancho - 2 * cm, 1 * cm, f"Página {doc.page}")
    canvas.setStrokeColor(COLOR_ACENTO)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.3 * cm, ancho - 2 * cm, 1.3 * cm)
    canvas.restoreState()


def construir_pdf(output_path: Path, analisis: dict[str, Any], fecha: str) -> Path:
    """
    Arma el PDF a partir del output del analyzer.

    Args:
        output_path: ruta del PDF a generar
        analisis: dict devuelto por analyzer.analizar()
        fecha: YYYY-MM-DD del informe

    Returns:
        Path al PDF generado.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm,
        leftMargin=2 * cm, rightMargin=2 * cm,
        title=f"Informe Diario - Mercado de Crédito - {fecha}",
        author="credito-arg-daily",
    )
    st = _styles()
    story: list = []

    # ===== ENCABEZADO =====
    fecha_legible = datetime.strptime(fecha, "%Y-%m-%d").strftime("%d de %B de %Y")
    # Convertir mes al español
    meses_es = {
        "January": "enero", "February": "febrero", "March": "marzo",
        "April": "abril", "May": "mayo", "June": "junio",
        "July": "julio", "August": "agosto", "September": "septiembre",
        "October": "octubre", "November": "noviembre", "December": "diciembre",
    }
    for en, es in meses_es.items():
        fecha_legible = fecha_legible.replace(en, es)

    story.append(Paragraph("Informe Diario", st["titulo"]))
    story.append(Paragraph(
        f"Mercado de Crédito - Argentina · {fecha_legible}",
        st["subtitulo"],
    ))
    story.append(HRFlowable(width="100%", thickness=1.2, color=COLOR_PRIMARIO,
                            spaceBefore=0, spaceAfter=10))

    # ===== 1. RESUMEN EJECUTIVO =====
    story.append(Paragraph("1. Resumen ejecutivo", st["h1"]))
    for bullet in analisis.get("resumen_ejecutivo", []):
        story.append(Paragraph(f"• {bullet}", st["bullet"]))

    # ===== 2. INDICADORES MONETARIOS Y CAMBIARIOS =====
    story.append(Paragraph("2. Indicadores monetarios y cambiarios", st["h1"]))

    indicadores = analisis.get("_indicadores_raw", [])
    if indicadores:
        # Cabecera de tabla
        tabla_data = [[
            Paragraph("<b>Indicador</b>", st["tabla_header"]),
            Paragraph("<b>Último</b>", st["tabla_header"]),
            Paragraph("<b>Fecha</b>", st["tabla_header"]),
            Paragraph("<b>Día</b>", st["tabla_header"]),
            Paragraph("<b>Semana</b>", st["tabla_header"]),
            Paragraph("<b>Mes</b>", st["tabla_header"]),
            Paragraph("<b>Fuente</b>", st["tabla_header"]),
        ]]
        row_styles: list[tuple] = []

        for i, ind in enumerate(indicadores, start=1):
            ultimo = ind.get("ultimo", {})
            unidad = ind.get("unidad", "")
            var_dia = ind.get("var_dia_pct")
            var_sem = ind.get("var_semana_pct")
            var_mes = ind.get("var_mes_pct")

            # Si la unidad es %, mostrar valor con sufijo; si no, separador miles
            if "%" in unidad:
                val_str = _fmt_num(ultimo.get("valor"), 2, sufijo=" " + unidad)
            elif "USD" in unidad or "ARS" in unidad:
                val_str = _fmt_num(ultimo.get("valor"), 0)
            else:
                val_str = _fmt_num(ultimo.get("valor"), 2)

            url = ind.get("url_publica", "")
            fuente_link = f'<link href="{url}" color="#13315C">{ind.get("fuente","")}</link>' if url else ind.get("fuente", "")

            tabla_data.append([
                Paragraph(ind.get("descripcion", "")[:55], st["tabla_cell"]),
                Paragraph(val_str, st["tabla_cell"]),
                Paragraph(ultimo.get("fecha", ""), st["tabla_cell"]),
                Paragraph(_fmt_pct(var_dia), st["tabla_cell"]),
                Paragraph(_fmt_pct(var_sem), st["tabla_cell"]),
                Paragraph(_fmt_pct(var_mes), st["tabla_cell"]),
                Paragraph(fuente_link, st["pequena"]),
            ])

            # Colorear variaciones
            row_styles.append(("TEXTCOLOR", (3, i), (3, i), _color_var(var_dia)))
            row_styles.append(("TEXTCOLOR", (4, i), (4, i), _color_var(var_sem)))
            row_styles.append(("TEXTCOLOR", (5, i), (5, i), _color_var(var_mes)))

        tabla = Table(
            tabla_data,
            colWidths=[5.5*cm, 2.4*cm, 1.8*cm, 1.5*cm, 1.5*cm, 1.5*cm, 2.8*cm],
            repeatRows=1,
        )
        estilo_tabla = TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_PRIMARIO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (1, 1), (5, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
            ("TOPPADDING", (0, 1), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_FONDO_TABLA]),
            ("GRID", (0, 0), (-1, -1), 0.25, COLOR_ACENTO),
        ] + row_styles)
        tabla.setStyle(estilo_tabla)
        story.append(tabla)
        story.append(Spacer(1, 8))

    # Highlights de indicadores (comentario interpretativo)
    highlights = analisis.get("highlights_indicadores", [])
    if highlights:
        story.append(Paragraph("Lectura clave:", st["h2"]))
        for h in highlights:
            crit = h.get("criticidad", "media")
            tag_color = {"alta": "#B3261E", "media": "#B58105", "baja": "#555555"}.get(crit, "#555555")
            tag = f'<font color="{tag_color}"><b>[{crit.upper()}]</b></font>'
            story.append(Paragraph(
                f"• {tag} <b>{h.get('indicador','')}</b> — {h.get('comentario','')}",
                st["bullet"],
            ))

    # ===== 3. MERCADO DE DEUDA =====
    # (sección placeholder hasta que tengas la fuente de precios)
    story.append(Paragraph("3. Mercado de deuda soberana", st["h1"]))
    riesgo_pais = analisis.get("_riesgo_pais_valor")
    if riesgo_pais:
        story.append(Paragraph(
            f"Riesgo país EMBI+: <b>{riesgo_pais}</b> puntos básicos. "
            f"Fuente: <link href='https://www.ambito.com/contenidos/riesgo-pais.html'>Ámbito</link>.",
            st["normal"],
        ))
    else:
        story.append(Paragraph(
            "Sección pendiente de integración con fuente de precios de bonos. "
            "Ver <i>src/collectors/mercado.py</i> para opciones.",
            st["normal"],
        ))

    # ===== 4. NOTICIAS RELEVANTES =====
    story.append(Paragraph("4. Noticias relevantes (últimas 24h)", st["h1"]))
    noticias = analisis.get("noticias_relevantes", [])
    if not noticias:
        story.append(Paragraph("Sin novedades destacadas en el período.", st["normal"]))
    else:
        for n in noticias:
            rel = n.get("relevancia", "media")
            tag_color = {"alta": "#B3261E", "media": "#B58105", "baja": "#555555"}.get(rel, "#555555")
            tag = f'<font color="{tag_color}" size="8"><b>[{rel.upper()}]</b></font>'

            titulo_html = (
                f"{tag} <link href='{n.get('url','')}' color='#0B2545'>"
                f"<b>{n.get('titulo','')}</b></link>"
                f" <font color='#777777' size='8'>· {n.get('medio','')}</font>"
            )
            story.append(Paragraph(titulo_html, st["normal"]))
            if n.get("por_que_importa"):
                story.append(Paragraph(
                    f"<i>{n['por_que_importa']}</i>",
                    st["pequena"],
                ))
            story.append(Spacer(1, 4))

    # ===== 5. RIESGOS A MONITOREAR =====
    riesgos = analisis.get("riesgos_a_monitorear", [])
    if riesgos:
        story.append(Paragraph("5. Riesgos a monitorear", st["h1"]))
        for r in riesgos:
            story.append(Paragraph(f"• {r}", st["bullet"]))

    # ===== 6. AGENDA =====
    agenda = analisis.get("agenda_proximas_48h", [])
    if agenda:
        story.append(Paragraph("6. Agenda próximas 48 horas", st["h1"]))
        for a in agenda:
            story.append(Paragraph(f"• {a}", st["bullet"]))

    # ===== PIE: FUENTES =====
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=COLOR_ACENTO))
    story.append(Paragraph("Fuentes consultadas", st["h2"]))
    fuentes_html = (
        "• <link href='https://api.bcra.gob.ar/estadisticas/v3.0/Monetarias'>"
        "BCRA Estadísticas API v3.0</link><br/>"
        "• <link href='https://apis.datos.gob.ar/series/api'>"
        "INDEC / Portal Datos Abiertos Argentina</link><br/>"
        "• Feeds RSS: Ámbito, El Cronista, La Nación, Infobae, BAE Negocios<br/>"
        "• Riesgo país: Ámbito Financiero (JP Morgan EMBI+)<br/>"
    )
    story.append(Paragraph(fuentes_html, st["pequena"]))
    story.append(Paragraph(
        "Datos crudos archivados en <i>data/raw/" + fecha + "/</i> del repo. "
        "El resumen ejecutivo es generado con asistencia de IA y debe ser "
        "revisado antes de su uso en decisiones de inversión.",
        st["pequena"],
    ))

    doc.build(story, onFirstPage=_pie_pagina, onLaterPages=_pie_pagina)
    logger.info("PDF generado: %s", output_path)
    return output_path


if __name__ == "__main__":
    # Test rápido con dummy data
    logging.basicConfig(level=logging.INFO)
    dummy = {
        "resumen_ejecutivo": [
            "Las reservas brutas cayeron USD 150 M tras intervención cambiaria.",
            "El Tesoro licita hoy LECAP por $1.5 bn; tasa esperada ~3.8% TEM.",
            "Riesgo país cerró en 720 pb, -15 pb en la semana.",
        ],
        "_indicadores_raw": [
            {
                "descripcion": "Reservas Internacionales (USD M)",
                "fuente": "BCRA",
                "unidad": "USD M",
                "ultimo": {"fecha": "2026-05-27", "valor": 27500.5},
                "var_dia_pct": -0.55,
                "var_semana_pct": 1.2,
                "var_mes_pct": -3.1,
                "url_publica": "https://www.bcra.gob.ar",
            },
        ],
        "highlights_indicadores": [
            {"indicador": "Reservas brutas BCRA",
             "comentario": "La caída diaria modera el avance semanal.",
             "criticidad": "media"},
        ],
        "noticias_relevantes": [
            {"titulo": "Tesoro coloca nueva LECAP", "medio": "Ámbito",
             "url": "https://www.ambito.com/x", "relevancia": "alta",
             "por_que_importa": "Define curva de pesos para próximas semanas."},
        ],
        "riesgos_a_monitorear": ["Vencimientos abultados de deuda en T+30"],
        "agenda_proximas_48h": ["INDEC publica IPC el 12/06"],
    }
    construir_pdf(Path("/tmp/test.pdf"), dummy, "2026-05-28")
    print("OK")
