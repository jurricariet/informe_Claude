"""
Genera un PDF de muestra usando report_builder.py con datos realistas
inventados para demostración. Este script NO se ejecuta en producción.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.report_builder import construir_pdf

# Datos de muestra realistas (cifras inventadas a modo ilustrativo)
analisis_muestra = {
    "resumen_ejecutivo": [
        "Las reservas brutas del BCRA cayeron USD 215 M tras una jornada de ventas en el MULC, ubicándose en USD 27.342 M; en la semana acumulan baja de 1,8%, en parte por pagos al FMI.",
        "El Tesoro afronta hoy vencimientos por $1,7 billones; la licitación de ayer renovó el 92% con foco en LECAP cortas y BONCER 2027, marcando una tasa real positiva en torno a 6% anual.",
        "El riesgo país cerró en 695 pb (-12 pb d/d), mínimo desde marzo; los bonares en USD subieron 0,8% impulsados por la mejora en commodities y expectativas de acuerdo con bonistas holdouts.",
        "BADLAR bancos privados se ubicó en 33,8% n.a., +25 pb vs el viernes, en línea con el reacomodamiento tras el último cambio en la tasa de política monetaria.",
        "Atención al dato de IPC de mayo que publica INDEC mañana 12/06; consenso REM espera 2,1% m/m, con núcleo en 2,4%.",
    ],
    "highlights_indicadores": [
        {
            "indicador": "Reservas brutas BCRA",
            "comentario": "La caída diaria de USD 215 M es la mayor en 3 semanas; el saldo del MULC habría sido vendedor por séptima rueda consecutiva.",
            "criticidad": "alta",
        },
        {
            "indicador": "Tipo de cambio mayorista (A 3500)",
            "comentario": "Se movió +0,12% diario al ritmo del crawling; la brecha con CCL se mantiene en torno al 18%.",
            "criticidad": "media",
        },
        {
            "indicador": "BADLAR bancos privados",
            "comentario": "Suba leve refleja necesidad de fondeo bancario tras desarme de pases; relevante para tasa pasiva mayorista.",
            "criticidad": "media",
        },
        {
            "indicador": "Base monetaria",
            "comentario": "Estable en torno a $24,5 bn; la expansión por intereses de pases compensa la contracción por MULC.",
            "criticidad": "baja",
        },
    ],
    "noticias_relevantes": [
        {
            "titulo": "El Tesoro renovó el 92% de los vencimientos en una licitación con fuerte demanda por LECAP",
            "medio": "Ámbito Financiero",
            "url": "https://www.ambito.com/finanzas/tesoro-renovo-vencimientos-licitacion-fuerte-demanda-lecap",
            "por_que_importa": "Define el costo de financiamiento del Tesoro para el próximo mes y la dinámica de la curva de pesos.",
            "relevancia": "alta",
        },
        {
            "titulo": "S&P mejora la perspectiva de Argentina a 'estable' desde 'negativa'",
            "medio": "El Cronista",
            "url": "https://www.cronista.com/finanzas-mercados/sp-mejora-perspectiva-argentina",
            "por_que_importa": "Impacta directamente en la valuación de bonos soberanos y en spreads corporativos.",
            "relevancia": "alta",
        },
        {
            "titulo": "El Gobierno avanza en la negociación con bonistas por canje de deuda en pesos",
            "medio": "La Nación",
            "url": "https://www.lanacion.com.ar/economia/canje-deuda-pesos",
            "por_que_importa": "Un canje exitoso reduciría el roll-over de corto plazo y aliviaría presión sobre la curva CER.",
            "relevancia": "alta",
        },
        {
            "titulo": "Préstamos al sector privado crecen 4,2% real en mayo según el BCRA",
            "medio": "Infobae",
            "url": "https://www.infobae.com/economia/2026/05/27/prestamos-privados",
            "por_que_importa": "Confirma recuperación del crédito; positivo para bancos pero atención a calidad de cartera.",
            "relevancia": "media",
        },
        {
            "titulo": "Rechazos de cheques cayeron 18% en mayo, mínimo desde 2023",
            "medio": "BAE Negocios",
            "url": "https://www.baenegocios.com/finanzas/cheques-rechazados-mayo",
            "por_que_importa": "Indicador adelantado de stress crediticio mejorando; alivia preocupación sobre PyMEs.",
            "relevancia": "media",
        },
        {
            "titulo": "Soja cierra en USD 412/t en Chicago, +1,4% en la rueda",
            "medio": "El Cronista",
            "url": "https://www.cronista.com/finanzas-mercados/soja-cierre-chicago",
            "por_que_importa": "Mejora expectativas de liquidación de exportadores y oferta de divisas en el MULC.",
            "relevancia": "media",
        },
        {
            "titulo": "La Fed mantiene tasa en reunión de junio; mercado descuenta primer recorte en septiembre",
            "medio": "Ámbito Financiero",
            "url": "https://www.ambito.com/finanzas/fed-mantiene-tasa-junio",
            "por_que_importa": "Marco internacional clave para emergentes; un escenario dovish favorece flujos a Argentina.",
            "relevancia": "media",
        },
    ],
    "riesgos_a_monitorear": [
        "Vencimientos del Tesoro por $4,2 billones en los próximos 45 días; un roll-over por debajo del 85% podría tensionar la curva.",
        "Tensiones políticas por aprobación del paquete fiscal en Congreso podrían reactivar la volatilidad en bonos.",
        "Caída sostenida de reservas si el BCRA no logra revertir el saldo en el MULC en las próximas dos semanas.",
        "Posible suba de tasas largas en EE.UU. si datos de inflación de mayo (CPI) salen por encima del consenso.",
    ],
    "agenda_proximas_48h": [
        "12/06 12:00 ART - INDEC publica IPC nacional de mayo",
        "12/06 14:30 ART - BCRA: dato semanal de préstamos y depósitos",
        "13/06 - Vencimiento de LECAP S30M6 por aproximadamente $850 MM",
        "13/06 15:30 ART - EE.UU.: dato de IPC de mayo (consenso 0,1% m/m)",
        "13/06 - Calendario INDEC: salarios (índice promedio)",
    ],
    "_riesgo_pais_valor": 695,
    "_indicadores_raw": [
        {
            "descripcion": "Reservas Internacionales del BCRA (USD M)",
            "fuente": "BCRA",
            "unidad": "USD M",
            "ultimo": {"fecha": "2026-05-27", "valor": 27342.5},
            "var_dia_pct": -0.78,
            "var_semana_pct": -1.82,
            "var_mes_pct": -3.12,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "Tipo de Cambio Mayorista ($/USD) Com A 3500",
            "fuente": "BCRA",
            "unidad": "ARS",
            "ultimo": {"fecha": "2026-05-27", "valor": 1187.50},
            "var_dia_pct": 0.12,
            "var_semana_pct": 0.85,
            "var_mes_pct": 2.41,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "Tasa de Política Monetaria (% n.a.)",
            "fuente": "BCRA",
            "unidad": "% n.a.",
            "ultimo": {"fecha": "2026-05-27", "valor": 32.0},
            "var_dia_pct": 0.0,
            "var_semana_pct": 0.0,
            "var_mes_pct": -2.0,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "BADLAR bancos privados (% n.a.)",
            "fuente": "BCRA",
            "unidad": "% n.a.",
            "ultimo": {"fecha": "2026-05-27", "valor": 33.81},
            "var_dia_pct": 0.74,
            "var_semana_pct": 1.85,
            "var_mes_pct": -1.42,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "TM20 bancos privados (% n.a.)",
            "fuente": "BCRA",
            "unidad": "% n.a.",
            "ultimo": {"fecha": "2026-05-27", "valor": 35.25},
            "var_dia_pct": 0.43,
            "var_semana_pct": 1.20,
            "var_mes_pct": -0.95,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "Base Monetaria (ARS millones)",
            "fuente": "BCRA",
            "unidad": "ARS M",
            "ultimo": {"fecha": "2026-05-27", "valor": 24512800.0},
            "var_dia_pct": 0.18,
            "var_semana_pct": -0.45,
            "var_mes_pct": 1.85,
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
        },
        {
            "descripcion": "Inflación mensual (% m/m)",
            "fuente": "BCRA",
            "unidad": "% m/m",
            "ultimo": {"fecha": "2026-04-30", "valor": 2.8},
            "var_dia_pct": None,
            "var_semana_pct": None,
            "var_mes_pct": -0.40,
            "url_publica": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31",
        },
        {
            "descripcion": "EMAE - Estimador Mensual Actividad (% i.a.)",
            "fuente": "INDEC",
            "unidad": "% i.a.",
            "ultimo": {"fecha": "2026-03-31", "valor": 3.2},
            "var_dia_pct": None,
            "var_semana_pct": None,
            "var_mes_pct": None,
            "url_publica": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-9-48",
        },
    ],
}

from pathlib import Path
out = Path("/home/claude/credito-arg-daily/informes/2026-05-28-MUESTRA.pdf")
construir_pdf(out, analisis_muestra, "2026-05-28")
print(f"PDF de muestra generado: {out}")
print(f"Tamaño: {out.stat().st_size / 1024:.1f} KB")
