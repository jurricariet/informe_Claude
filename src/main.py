"""
Orquestador principal del pipeline.

Flujo:
1. Corre todos los collectors y guarda JSON crudo en data/raw/{fecha}/
2. Actualiza CSVs históricos en data/series/
3. Llama al analyzer (Claude)
4. Construye el PDF en informes/{fecha}.pdf
"""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.collectors import bcra, indec, mercado, noticias_rss
from src import analyzer, report_builder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("main")

ROOT = Path(__file__).resolve().parent.parent
DIR_RAW = ROOT / "data" / "raw"
DIR_SERIES = ROOT / "data" / "series"
DIR_INFORMES = ROOT / "informes"


def guardar_raw(fecha: str, nombre: str, datos: dict) -> None:
    out_dir = DIR_RAW / fecha
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{nombre}.json").write_text(
        json.dumps(datos, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def append_series_bcra(datos: dict) -> None:
    """
    Actualiza los CSVs históricos de BCRA con las nuevas observaciones.
    Hacemos merge sobre la columna 'fecha' para evitar duplicados.
    """
    DIR_SERIES.mkdir(parents=True, exist_ok=True)
    for nombre, info in datos.get("variables", {}).items():
        serie = info.get("serie", [])
        if not serie:
            continue
        df_nuevo = pd.DataFrame(serie)
        df_nuevo["fecha"] = pd.to_datetime(df_nuevo["fecha"])

        csv_path = DIR_SERIES / f"bcra_{nombre}.csv"
        if csv_path.exists():
            df_viejo = pd.read_csv(csv_path, parse_dates=["fecha"])
            df = pd.concat([df_viejo, df_nuevo]).drop_duplicates(
                subset=["fecha"], keep="last"
            ).sort_values("fecha")
        else:
            df = df_nuevo.sort_values("fecha")

        df.to_csv(csv_path, index=False)
        logger.info("Serie actualizada: %s (%d filas totales)", csv_path.name, len(df))


def main() -> int:
    fecha = datetime.now().strftime("%Y-%m-%d")
    logger.info("=== INICIO PIPELINE === fecha=%s", fecha)

    # ---- 1. Recolección ----
    logger.info("Recolectando BCRA...")
    datos_bcra = bcra.fetch_all(dias_historia=45)
    guardar_raw(fecha, "bcra", datos_bcra)

    logger.info("Recolectando INDEC / datos.gob.ar...")
    datos_indec = indec.fetch_all(meses_historia=24)
    guardar_raw(fecha, "indec", datos_indec)

    logger.info("Recolectando noticias RSS...")
    datos_noticias = noticias_rss.fetch_all(horas_atras=24)
    guardar_raw(fecha, "noticias", datos_noticias)

    logger.info("Recolectando mercado de deuda...")
    datos_mercado = mercado.fetch_all()
    guardar_raw(fecha, "mercado", datos_mercado)

    # ---- 2. Actualizar series históricas ----
    logger.info("Actualizando series históricas en data/series/...")
    try:
        append_series_bcra(datos_bcra)
    except Exception as e:
        logger.error("Error actualizando series: %s", e)

    # ---- 3. Análisis con Claude ----
    logger.info("Llamando al analyzer...")
    datos_completos = {
        "fecha": fecha,
        "bcra": datos_bcra,
        "indec": datos_indec,
        "noticias": datos_noticias,
        "mercado": datos_mercado,
    }
    try:
        analisis = analyzer.analizar(datos_completos)
    except Exception as e:
        logger.error("Falló el analyzer: %s", e)
        # Fallback mínimo: PDF sin resumen ejecutivo pero con datos
        analisis = {
            "resumen_ejecutivo": [
                "ATENCIÓN: el análisis automático falló. "
                "Los datos de las tablas son válidos; revisar los logs del workflow."
            ],
            "highlights_indicadores": [],
            "noticias_relevantes": [],
            "riesgos_a_monitorear": [],
            "agenda_proximas_48h": [],
        }
        # Calcular indicadores igual para que al menos la tabla se muestre
        from src.analyzer import _resumir_indicadores
        analisis["_indicadores_raw"] = _resumir_indicadores(datos_bcra, datos_indec)

    # Agregar riesgo país al análisis para el PDF
    rp = datos_mercado.get("riesgo_pais", {}).get("ultimo_valor")
    if rp:
        analisis["_riesgo_pais_valor"] = rp

    # Guardar el análisis crudo (útil para debug)
    guardar_raw(fecha, "analisis", analisis)

    # ---- 4. PDF ----
    logger.info("Construyendo PDF...")
    pdf_path = DIR_INFORMES / f"{fecha}.pdf"
    report_builder.construir_pdf(pdf_path, analisis, fecha)

    logger.info("=== FIN PIPELINE === Archivo: %s", pdf_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
