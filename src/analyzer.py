"""
Analyzer: toma los datos recolectados y los pasa a Claude para que genere
el resumen ejecutivo, contextualice los indicadores y filtre las noticias
por relevancia al mercado de crédito argentino.

El output de esta función es lo que `report_builder.py` usa para armar el PDF.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any

from anthropic import Anthropic

logger = logging.getLogger(__name__)

MODELO = "claude-opus-4-5"  # alternativa más barata: "claude-sonnet-4-5"

SYSTEM_PROMPT = """Sos un analista económico senior especializado en mercado de crédito argentino.
Trabajás para un equipo de economistas que necesita información accionable, sintética y
verificable cada mañana antes de la apertura del mercado.

Tu output debe ser un JSON estructurado (sin texto adicional, sin markdown wrapper) con
las siguientes claves de nivel superior:

{
  "resumen_ejecutivo": [
    "Bullet 1: lo más importante del día para crédito (1-2 oraciones).",
    "Bullet 2: ...",
    "...3 a 5 bullets en total..."
  ],
  "highlights_indicadores": [
    {
      "indicador": "Reservas brutas BCRA",
      "comentario": "Texto de 1-2 oraciones interpretando la variación.",
      "criticidad": "alta|media|baja"
    }
  ],
  "noticias_relevantes": [
    {
      "titulo": "...",
      "medio": "...",
      "url": "...",
      "por_que_importa": "1 oración explicando por qué impacta al mercado de crédito.",
      "relevancia": "alta|media|baja"
    }
  ],
  "riesgos_a_monitorear": [
    "Riesgo 1 (1 oración)",
    "Riesgo 2 (1 oración)"
  ],
  "agenda_proximas_48h": [
    "Evento o publicación esperada con fecha"
  ]
}

Reglas estrictas:
- Tono profesional, sobrio, sin adjetivos sensacionalistas.
- NO inventes datos. Si no tenés un dato en el input, no lo menciones.
- NO inventes URLs. Sólo usá las URLs que aparezcan en el input.
- Para "noticias_relevantes", elegí entre 5 y 10 items priorizando las que afecten:
  curva de pesos (LECAP/BONCER), bonos soberanos en USD (AL30/GD30/etc.), tasas BCRA,
  brecha cambiaria, riesgo país, licitaciones del Tesoro, calificación crediticia,
  flujos del FMI, ley de bases, política monetaria, regulaciones bancarias.
- Descartá noticias de farándula, deportes, política partidaria sin impacto económico.
- Si un dato del input parece anómalo (variación >20% día contra día), mencionalo
  como "verificar fuente" en lugar de afirmarlo.
- Para criticidad/relevancia: 'alta' es algo que mueve el mercado HOY; 'media' es
  contextual; 'baja' es informativo.
"""


def _resumir_indicadores(datos_bcra: dict, datos_indec: dict) -> list[dict[str, Any]]:
    """
    Calcula últimas observaciones y variaciones para pasarle a Claude
    sin sobrecargar el contexto con series completas.
    """
    resumen = []

    for nombre, info in datos_bcra.get("variables", {}).items():
        serie = info.get("serie", [])
        if not serie:
            continue
        ultimo = serie[-1]
        prev_dia = serie[-2] if len(serie) >= 2 else None
        prev_semana = serie[-6] if len(serie) >= 6 else None  # ~5 días hábiles atrás
        prev_mes = serie[-22] if len(serie) >= 22 else None
        resumen.append({
            "fuente": "BCRA",
            "nombre": nombre,
            "descripcion": info["descripcion"],
            "unidad": info["unidad"],
            "ultimo": {"fecha": ultimo["fecha"], "valor": ultimo["valor"]},
            "var_dia_abs": (ultimo["valor"] - prev_dia["valor"]) if prev_dia else None,
            "var_dia_pct": ((ultimo["valor"] / prev_dia["valor"] - 1) * 100) if prev_dia and prev_dia["valor"] else None,
            "var_semana_pct": ((ultimo["valor"] / prev_semana["valor"] - 1) * 100) if prev_semana and prev_semana["valor"] else None,
            "var_mes_pct": ((ultimo["valor"] / prev_mes["valor"] - 1) * 100) if prev_mes and prev_mes["valor"] else None,
            "url_publica": info.get("url_publica"),
        })

    for nombre, info in datos_indec.get("variables", {}).items():
        serie = info.get("serie", [])
        if not serie:
            continue
        ultimo = serie[-1]
        prev = serie[-2] if len(serie) >= 2 else None
        resumen.append({
            "fuente": "INDEC/datos.gob.ar",
            "nombre": nombre,
            "descripcion": info["descripcion"],
            "unidad": info["unidad"],
            "ultimo": {"fecha": ultimo["fecha"], "valor": ultimo["valor"]},
            "var_mensual_abs": (ultimo["valor"] - prev["valor"]) if prev else None,
            "url_publica": info.get("url_publica"),
        })

    return resumen


def analizar(datos_recolectados: dict[str, Any]) -> dict[str, Any]:
    """
    Llama a Claude con el contexto y devuelve el JSON estructurado.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("Falta ANTHROPIC_API_KEY en el entorno")

    cliente = Anthropic(api_key=api_key)

    # Armamos el contexto compacto que va a Claude
    indicadores = _resumir_indicadores(
        datos_recolectados.get("bcra", {}),
        datos_recolectados.get("indec", {}),
    )
    noticias = datos_recolectados.get("noticias", {}).get("items", [])
    mercado = datos_recolectados.get("mercado", {})

    contexto = {
        "fecha_informe": datos_recolectados.get("fecha"),
        "indicadores_con_variaciones": indicadores,
        "riesgo_pais": mercado.get("riesgo_pais", {}),
        "noticias_24h": [
            {
                "titulo": n["titulo"],
                "medio": n["medio"],
                "seccion": n.get("seccion", ""),
                "url": n["url"],
                "publicado": n["publicado"],
                "resumen": n.get("resumen", "")[:300],
            }
            for n in noticias[:80]  # limitar para no inflar tokens
        ],
    }

    user_msg = (
        "Analizá los siguientes datos del día y generá el informe JSON "
        "según la estructura indicada en el system prompt.\n\n"
        "DATOS:\n"
        f"{json.dumps(contexto, ensure_ascii=False, indent=2)}"
    )

    logger.info("Llamando a Claude (%s)...", MODELO)
    resp = cliente.messages.create(
        model=MODELO,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    texto = "".join(b.text for b in resp.content if hasattr(b, "text"))
    # Limpiar wrappers de markdown si el modelo los agrega igual
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.split("```", 2)[1]
        if texto.startswith("json"):
            texto = texto[4:]
        texto = texto.strip()
        if texto.endswith("```"):
            texto = texto[:-3].strip()

    try:
        analisis = json.loads(texto)
    except json.JSONDecodeError as e:
        logger.error("No se pudo parsear el JSON de Claude: %s", e)
        logger.error("Respuesta cruda:\n%s", texto[:2000])
        # Fallback: devolver estructura mínima
        analisis = {
            "resumen_ejecutivo": ["No se pudo generar el análisis automático. Revisar logs."],
            "highlights_indicadores": [],
            "noticias_relevantes": [],
            "riesgos_a_monitorear": [],
            "agenda_proximas_48h": [],
            "_error": str(e),
            "_raw": texto[:5000],
        }

    # Agregamos los indicadores numéricos al resultado para que el PDF
    # pueda mostrar la tabla aunque Claude no los repita
    analisis["_indicadores_raw"] = indicadores

    return analisis


if __name__ == "__main__":
    # Test rápido con datos dummy
    logging.basicConfig(level=logging.INFO)
    dummy = {
        "fecha": "2026-05-28",
        "bcra": {"variables": {}},
        "indec": {"variables": {}},
        "noticias": {"items": []},
        "mercado": {},
    }
    print(json.dumps(analizar(dummy), indent=2, ensure_ascii=False))
