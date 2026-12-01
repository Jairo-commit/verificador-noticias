# Verificador de noticias — Final IA II

Sistema que verifica noticias en español combinando:

- **BETO** (fine-tuned): clasifica la noticia en FAKE / REAL / SATIRE (accuracy 90 %, F1 macro 0.92).
- **Qdrant + nomic-embed-text**: busca evidencias en 25 artículos de verificadores (Maldita.es, EFE Verifica, …).
- **Mistral 7B Q4 (Ollama)**: redacta un veredicto explicado citando las fuentes.
- **n8n**: formulario web que orquesta todo el flujo.

```
Formulario n8n → BETO → embedding → Qdrant (3 evidencias) → Mistral → resultado con fuentes
```

## Cómo ejecutarlo

Sigue la guía paso a paso: **[GUIA.md](GUIA.md)**.

> El modelo BETO (`modelo_beto/`) no está en el repositorio por su tamaño (420 MB); se descarga desde la carpeta de Drive del equipo.

## Estructura

| Ruta | Contenido |
|---|---|
| `docker-compose.yml` | Levanta Ollama, Qdrant, la API de BETO y n8n |
| `beto-api/` | API FastAPI con `classify_news()` del notebook de entrenamiento |
| `scripts/` | `ingest.py` (carga evidencias en Qdrant) y `search.py` (búsqueda) |
| `evidencias/` | 25 artículos de verificación usados como base de conocimiento |
| `flujo_n8n.json` | Flujo de n8n listo para importar |
