"""
Collector de mercado de deuda soberana argentina.

Este módulo es un placeholder. Las opciones más realistas para obtener
precios de bonos soberanos (AL30, GD30, AL35, GD35, GD41, GD46) son:

1. **Rava Bursátil**: tiene endpoints semi-públicos:
   https://clasico.rava.com/empresas/precioshistoricos.php?e={TICKER}&csv=1
   El acceso desde GitHub Actions puede requerir headers de User-Agent.

2. **IAMC** (Instituto Argentino de Mercado de Capitales): publica precios
   diarios en formato Excel descargable en https://www.iamc.com.ar/

3. **BYMA**: tiene web pero el scraping es frágil.

4. **yfinance**: bonos cotizan en NYSE para algunos (no todos).
   Ej. el AL30 cotiza como bono en BYMA pero no tiene ticker en Yahoo
   directamente; sí algunos ADRs argentinos.

5. **Riesgo país (EMBI+)**: lo publica JP Morgan; no hay API pública.
   Se puede scrapear desde Ámbito: https://www.ambito.com/contenidos/riesgo-pais-historico.html

Para una implementación robusta, sugerimos suscribirse a un proveedor de
datos de mercado (Refinitiv, Bloomberg) o pagar IAMC institucional.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

import requests

logger = logging.getLogger(__name__)


def fetch_riesgo_pais() -> dict[str, Any]:
    """
    Intento básico de obtener el último valor del Riesgo País EMBI+
    scrapeando Ámbito. Frágil — verificar si el HTML cambia.
    """
    url = "https://mercados.ambito.com/riesgopais/historico-general/info"
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        # Ámbito devuelve JSON con histórico
        datos = r.json()
        # Estructura aproximada: [[fecha, valor], ...]
        if isinstance(datos, list) and datos:
            ultimo = datos[-1]
            return {
                "fuente": "Ámbito Financiero / JP Morgan EMBI+",
                "url_publica": "https://www.ambito.com/contenidos/riesgo-pais.html",
                "ultimo_valor": float(ultimo[1]) if len(ultimo) >= 2 else None,
                "fecha": ultimo[0] if ultimo else None,
                "serie_reciente": datos[-30:] if len(datos) >= 30 else datos,
            }
    except Exception as e:
        logger.warning("Riesgo país: %s", e)

    return {
        "fuente": "Ámbito Financiero / JP Morgan EMBI+",
        "url_publica": "https://www.ambito.com/contenidos/riesgo-pais.html",
        "ultimo_valor": None,
        "error": "no se pudo obtener; revisar scraping de Ámbito",
    }


def fetch_all() -> dict[str, Any]:
    """Trae lo que se pueda del mercado de deuda."""
    return {
        "fecha_corrida": datetime.now().isoformat(),
        "riesgo_pais": fetch_riesgo_pais(),
        # TODO: agregar bonos AL30, GD30, etc. cuando se defina la fuente
        "bonos_soberanos": {
            "estado": "no_implementado",
            "nota": "Ver src/collectors/mercado.py para opciones de fuentes",
        },
    }


if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(fetch_all(), indent=2, ensure_ascii=False))
