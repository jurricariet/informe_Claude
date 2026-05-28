"""
Collector de titulares económicos vía RSS.

Toma feeds de medios económicos argentinos y devuelve los items publicados
en las últimas N horas. No descarga el texto completo (eso requeriría scraping
de cada nota) — sólo titular, link y resumen del RSS.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import feedparser

logger = logging.getLogger(__name__)

# Lista de feeds. Si alguno deja de funcionar, el resto sigue andando.
# Verificar periódicamente: algunos medios cambian las URLs de RSS sin aviso.
FEEDS: list[dict[str, str]] = [
    {
        "medio": "Ámbito Financiero",
        "seccion": "Economía",
        "url": "https://www.ambito.com/rss/pages/economia.xml",
    },
    {
        "medio": "Ámbito Financiero",
        "seccion": "Finanzas",
        "url": "https://www.ambito.com/rss/pages/finanzas.xml",
    },
    {
        "medio": "El Cronista",
        "seccion": "Finanzas y Mercados",
        "url": "https://www.cronista.com/files/rss/finanzas-mercados.xml",
    },
    {
        "medio": "El Cronista",
        "seccion": "Economía Política",
        "url": "https://www.cronista.com/files/rss/economia-politica.xml",
    },
    {
        "medio": "La Nación",
        "seccion": "Economía",
        "url": "https://www.lanacion.com.ar/arc/outboundfeeds/rss/category/economia/",
    },
    {
        "medio": "Infobae",
        "seccion": "Economía",
        "url": "https://www.infobae.com/feeds/rss/sections/economia.xml",
    },
    {
        "medio": "BAE Negocios",
        "seccion": "Finanzas",
        "url": "https://www.baenegocios.com/rss/finanzas.xml",
    },
]


def _parse_fecha(entry: Any) -> datetime | None:
    """Extrae la fecha de publicación del entry de feedparser."""
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            return datetime(*t[:6], tzinfo=timezone.utc)
    return None


def fetch_all(horas_atras: int = 24) -> dict[str, Any]:
    """
    Devuelve los titulares publicados en las últimas `horas_atras` horas
    de todos los feeds configurados.

    Estructura de retorno:
    {
        "fecha_corrida": "2026-05-28T11:30:00",
        "ventana_horas": 24,
        "items": [
            {
                "medio": "Ámbito",
                "seccion": "Economía",
                "titulo": "...",
                "url": "https://...",
                "publicado": "2026-05-28T10:15:00+00:00",
                "resumen": "..."  # primeras líneas del RSS
            },
            ...
        ]
    }
    """
    corte = datetime.now(timezone.utc) - timedelta(hours=horas_atras)
    items: list[dict[str, Any]] = []

    for feed_def in FEEDS:
        try:
            parsed = feedparser.parse(feed_def["url"])
            for entry in parsed.entries:
                fecha = _parse_fecha(entry)
                if fecha is None or fecha < corte:
                    continue
                resumen = entry.get("summary", "") or entry.get("description", "")
                # feedparser puede devolver HTML en el summary; lo limpiamos básico.
                resumen = _strip_html(resumen)[:400]
                items.append({
                    "medio": feed_def["medio"],
                    "seccion": feed_def["seccion"],
                    "titulo": entry.get("title", "").strip(),
                    "url": entry.get("link", ""),
                    "publicado": fecha.isoformat(),
                    "resumen": resumen,
                })
            logger.info("RSS %s [%s]: %d items recientes",
                        feed_def["medio"], feed_def["seccion"],
                        sum(1 for i in items if i["medio"] == feed_def["medio"]
                            and i["seccion"] == feed_def["seccion"]))
        except Exception as e:
            logger.warning("RSS %s falló: %s", feed_def["url"], e)

    # Ordenar por fecha descendente
    items.sort(key=lambda x: x["publicado"], reverse=True)

    return {
        "fecha_corrida": datetime.now(timezone.utc).isoformat(),
        "ventana_horas": horas_atras,
        "total": len(items),
        "items": items,
    }


def _strip_html(html: str) -> str:
    """Limpieza muy básica de HTML del summary del RSS."""
    try:
        from bs4 import BeautifulSoup
        return BeautifulSoup(html, "html.parser").get_text(separator=" ", strip=True)
    except ImportError:
        # Fallback sin bs4
        import re
        return re.sub(r"<[^>]+>", "", html).strip()


if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    data = fetch_all(horas_atras=24)
    print(f"Total items: {data['total']}")
    print(json.dumps(data["items"][:5], indent=2, ensure_ascii=False))
