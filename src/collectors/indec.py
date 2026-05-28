"""
Collector para series de INDEC y otros organismos vía la API
de series.datos.gob.ar (Portal de Datos Abiertos).

Docs: https://apis.datos.gob.ar/series/api/
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

import requests

logger = logging.getLogger(__name__)

DATOS_BASE = "https://apis.datos.gob.ar/series/api/series"

# IDs de series relevantes. Cada serie tiene un identificador único que
# se obtiene desde https://datos.gob.ar/series.
# Algunos IDs útiles (verificar/actualizar periódicamente):
SERIES_CLAVE: dict[str, dict[str, str]] = {
    "ipc_nivel_general_mensual": {
        "id": "148.3_INIVELNAL_DICI_M_26",
        "descripcion": "IPC Nacional - Nivel general (var. % mensual)",
        "unidad": "% m/m",
        "fuente_publica": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31",
    },
    "ipc_interanual": {
        "id": "148.3_INIVELNAL_DICI_M_15",
        "descripcion": "IPC Nacional - Nivel general (var. % interanual)",
        "unidad": "% i.a.",
        "fuente_publica": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31",
    },
    "emae": {
        "id": "143.3_NO_PR_2004_A_21",
        "descripcion": "EMAE - Estimador Mensual de Actividad Económica (var. % i.a.)",
        "unidad": "% i.a.",
        "fuente_publica": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-9-48",
    },
    "recaudacion_total": {
        "id": "168.1_T_RECURSOS_TRIBUTARIOS_0_M_15",
        "descripcion": "Recaudación tributaria total (ARS millones)",
        "unidad": "ARS M",
        "fuente_publica": "https://www.argentina.gob.ar/economia",
    },
}


def _fetch_serie(ids_str: str, start_date: date) -> dict[str, Any]:
    """Pide una o más series concatenadas por coma a la API."""
    params = {
        "ids": ids_str,
        "start_date": start_date.isoformat(),
        "limit": 1000,
        "format": "json",
    }
    try:
        r = requests.get(DATOS_BASE, params=params, timeout=20)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        logger.warning("INDEC/datos.gob.ar: fallo en %s: %s", ids_str, e)
        return {"data": [], "meta": []}


def fetch_all(meses_historia: int = 24) -> dict[str, Any]:
    """Trae todas las series clave de los últimos `meses_historia` meses."""
    desde = date.today() - timedelta(days=meses_historia * 31)
    out: dict[str, Any] = {
        "fecha_corrida": date.today().isoformat(),
        "fuente": "INDEC y otros - datos.gob.ar API series v2",
        "url_fuente": DATOS_BASE,
        "variables": {},
    }

    for nombre, meta in SERIES_CLAVE.items():
        payload = _fetch_serie(meta["id"], desde)
        # La API devuelve data como [["YYYY-MM-DD", valor], ...]
        rows = payload.get("data", [])
        serie = [
            {"fecha": row[0], "valor": float(row[1])}
            for row in rows
            if row and len(row) >= 2 and row[1] is not None
        ]
        out["variables"][nombre] = {
            "descripcion": meta["descripcion"],
            "unidad": meta["unidad"],
            "url_publica": meta["fuente_publica"],
            "id_serie": meta["id"],
            "serie": serie,
        }
        logger.info("datos.gob.ar: %s -> %d obs", nombre, len(serie))

    return out


if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    data = fetch_all()
    print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])
