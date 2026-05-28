"""
Collector para la API de Estadísticas del BCRA (v3.0).

Docs: https://www.bcra.gob.ar/BCRAyVos/catalogo-de-APIs-banco-central.asp
Endpoint base: https://api.bcra.gob.ar/estadisticas/v3.0/Monetarias

No requiere API key. Cada variable tiene un idVariable; los IDs relevantes
para mercado de crédito están listados en VARIABLES_CLAVE abajo.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any

import requests

logger = logging.getLogger(__name__)

BCRA_BASE = "https://api.bcra.gob.ar/estadisticas/v3.0/Monetarias"

# IDs de variables del BCRA que importan para mercado de crédito.
# La lista completa está en {BCRA_BASE} sin path adicional.
VARIABLES_CLAVE: dict[str, dict[str, str]] = {
    "reservas_brutas": {
        "id": "1",
        "descripcion": "Reservas Internacionales del BCRA (USD millones)",
        "unidad": "USD M",
    },
    "tc_mayorista": {
        "id": "4",
        "descripcion": "Tipo de Cambio Mayorista ($/USD) - Com A 3500",
        "unidad": "ARS",
    },
    "tc_minorista": {
        "id": "5",
        "descripcion": "Tipo de Cambio Minorista ($/USD) - Promedio vendedor",
        "unidad": "ARS",
    },
    "tasa_politica_monetaria": {
        "id": "6",
        "descripcion": "Tasa de Política Monetaria (% n.a.)",
        "unidad": "% n.a.",
    },
    "badlar_bancos_privados": {
        "id": "7",
        "descripcion": "BADLAR en pesos de bancos privados (% n.a.)",
        "unidad": "% n.a.",
    },
    "tm20_bancos_privados": {
        "id": "8",
        "descripcion": "TM20 en pesos de bancos privados (% n.a.)",
        "unidad": "% n.a.",
    },
    "base_monetaria": {
        "id": "15",
        "descripcion": "Base monetaria total (ARS millones)",
        "unidad": "ARS M",
    },
    "inflacion_mensual": {
        "id": "27",
        "descripcion": "Inflación mensual (% var. m/m)",
        "unidad": "% m/m",
    },
    "inflacion_interanual": {
        "id": "28",
        "descripcion": "Inflación interanual (% var. i.a.)",
        "unidad": "% i.a.",
    },
    "uva": {
        "id": "31",
        "descripcion": "Unidad de Valor Adquisitivo (UVA)",
        "unidad": "ARS",
    },
}


def _request_serie(id_variable: str, desde: date, hasta: date) -> list[dict[str, Any]]:
    """Pide una serie histórica al BCRA en el rango indicado."""
    url = f"{BCRA_BASE}/{id_variable}"
    params = {
        "desde": desde.isoformat(),
        "hasta": hasta.isoformat(),
        "limit": 3000,
    }
    try:
        r = requests.get(url, params=params, timeout=20, verify=True)
        r.raise_for_status()
        payload = r.json()
        # La API devuelve {"status": 200, "results": [...]}
        return payload.get("results", [])
    except requests.RequestException as e:
        logger.warning("BCRA: fallo al pedir variable %s: %s", id_variable, e)
        return []


def fetch_all(dias_historia: int = 45) -> dict[str, Any]:
    """
    Trae todas las variables clave de los últimos `dias_historia` días.

    Devuelve un dict con la estructura:
    {
        "fecha_corrida": "2026-05-28",
        "fuente": "BCRA - API Estadísticas v3.0",
        "url_fuente": "https://api.bcra.gob.ar/estadisticas/v3.0/Monetarias",
        "variables": {
            "reservas_brutas": {
                "descripcion": "...",
                "unidad": "...",
                "url_publica": "https://www.bcra.gob.ar/...",
                "serie": [{"fecha": "2026-05-28", "valor": 27500.5}, ...]
            },
            ...
        }
    }
    """
    hasta = date.today()
    desde = hasta - timedelta(days=dias_historia)

    out: dict[str, Any] = {
        "fecha_corrida": hasta.isoformat(),
        "fuente": "BCRA - API Estadísticas v3.0",
        "url_fuente": BCRA_BASE,
        "variables": {},
    }

    for nombre, meta in VARIABLES_CLAVE.items():
        serie = _request_serie(meta["id"], desde, hasta)
        # Normalizar: la API devuelve {"idVariable": ..., "fecha": "YYYY-MM-DD", "valor": ...}
        serie_limpia = [
            {"fecha": item["fecha"], "valor": float(item["valor"])}
            for item in serie
            if item.get("valor") is not None
        ]
        serie_limpia.sort(key=lambda x: x["fecha"])
        out["variables"][nombre] = {
            "descripcion": meta["descripcion"],
            "unidad": meta["unidad"],
            "url_publica": "https://www.bcra.gob.ar/PublicacionesEstadisticas/Principales_variables.asp",
            "serie": serie_limpia,
        }
        logger.info("BCRA: %s -> %d obs", nombre, len(serie_limpia))

    return out


def fetch_cheques_rechazados() -> dict[str, Any]:
    """
    Trae datos de rechazos de cheques (proxy de stress crediticio).
    Endpoint separado del de Monetarias.
    """
    url = "https://api.bcra.gob.ar/cheques/v1.0/entidades"
    try:
        r = requests.get(url, timeout=20, verify=True)
        r.raise_for_status()
        return {
            "fuente": "BCRA - Central de Cheques Rechazados",
            "url_fuente": url,
            "datos": r.json().get("results", []),
        }
    except requests.RequestException as e:
        logger.warning("BCRA cheques: %s", e)
        return {"fuente": "BCRA - Cheques", "url_fuente": url, "datos": [], "error": str(e)}


if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    data = fetch_all(dias_historia=30)
    print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])
