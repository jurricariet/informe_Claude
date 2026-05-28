# credito-arg-daily

Informe diario automatizado sobre el mercado de crédito argentino, generado por un pipeline en GitHub Actions con análisis asistido por Claude.

## Qué hace

Todos los días hábiles a las 08:30 hora Argentina:

1. **Recolecta datos** de fuentes oficiales (BCRA, INDEC, Ministerio de Economía) vía sus APIs públicas.
2. **Scrapea titulares** de medios económicos argentinos vía RSS.
3. **Calcula variaciones** (día, semana, mes) sobre las series históricas guardadas en el repo.
4. **Llama a Claude** para generar un resumen ejecutivo orientado a mercado de crédito y filtrar las noticias relevantes.
5. **Construye un PDF** profesional con tablas, gráficos y links a todas las fuentes.
6. **Commitea** el informe y los datos crudos al repo.

## Estructura

```
credito-arg-daily/
├── .github/workflows/daily-report.yml    # cron job de GitHub Actions
├── src/
│   ├── main.py                            # orquestador del pipeline
│   ├── collectors/
│   │   ├── bcra.py                        # API BCRA (reservas, TC, tasas)
│   │   ├── indec.py                       # series.datos.gob.ar (IPC, EMAE)
│   │   ├── noticias_rss.py                # RSS de medios
│   │   └── mercado.py                     # bonos soberanos (placeholder)
│   ├── analyzer.py                        # llamada a Claude API
│   └── report_builder.py                  # generación del PDF con reportlab
├── data/
│   ├── series/                            # CSVs históricos por indicador
│   └── raw/{YYYY-MM-DD}/                  # JSON crudo del día (auditoría)
├── informes/{YYYY-MM-DD}.pdf              # informe diario final
└── requirements.txt
```

## Setup inicial

1. **Clonar y configurar el repo:**
   ```bash
   git clone <este-repo>
   cd credito-arg-daily
   ```

2. **Configurar el secret de Anthropic** en GitHub:
   - Ir a Settings → Secrets and variables → Actions
   - Crear `ANTHROPIC_API_KEY` con tu API key de console.anthropic.com

3. **Habilitar permisos de escritura** del workflow:
   - Settings → Actions → General → Workflow permissions → "Read and write permissions"

4. **(Opcional) Probar en local:**
   ```bash
   pip install -r requirements.txt
   export ANTHROPIC_API_KEY=sk-...
   python -m src.main
   ```

5. Esperar al cron, o forzar una corrida desde Actions → Daily Report → Run workflow.

## Fuentes utilizadas

| Categoría | Fuente | Cómo se accede |
|---|---|---|
| Reservas, base monetaria, TC, tasas | [BCRA Estadísticas API v3.0](https://www.bcra.gob.ar/Catalogo/principalesvariables.asp) | REST API pública, sin token |
| Rechazos de cheques | [BCRA API Cheques](https://www.bcra.gob.ar/) | REST API pública |
| IPC, EMAE, salarios | [INDEC vía datos.gob.ar](https://apis.datos.gob.ar/series/api) | REST API pública |
| Recaudación, fiscal, deuda | [Ministerio de Economía](https://datos.gob.ar) | REST API pública |
| Titulares económicos | RSS de Ámbito, Cronista, La Nación, Infobae, BAE | Feeds públicos |
| Internacional (Fed, treasuries) | [FRED API](https://fred.stlouisfed.org/docs/api/fred/) | REST API (token gratuito) |

Cada número del informe linkea a la fuente original. Los JSON crudos quedan archivados en `data/raw/` para auditoría.

## Costo estimado

- GitHub Actions: gratis dentro de la cuota (2000 min/mes en repos privados, ilimitado en públicos).
- Anthropic API: ~USD 0.05 - 0.15 por informe diario según contexto. Mensual: ~USD 2-5.

## Extensibilidad

- **Agregar fuentes**: crear un nuevo módulo en `src/collectors/` que devuelva un dict serializable. El orquestador lo levanta solo.
- **Notificaciones**: en `src/main.py` hay un hook para webhook de Slack/Teams al finalizar.
- **Cambiar formato**: `report_builder.py` arma el PDF. Se puede reemplazar por HTML, Markdown o DOCX manteniendo el resto.

## Licencia y descargos

Este repo es una herramienta interna del equipo. Los datos provienen de fuentes públicas y se atribuyen siempre. El resumen ejecutivo es generado por IA y debe ser revisado antes de su uso en decisiones de inversión.
