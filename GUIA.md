# Guía: Verificador de noticias (BETO + Qdrant + Mistral + n8n)

Esta guía monta el proyecto completo en tu PC. El sistema funciona así:

```
Formulario n8n ──► BETO (FAKE / REAL / SATIRE)
                ──► Busca evidencias parecidas en Qdrant (25 artículos de verificadores)
                ──► Mistral 7B (Ollama) escribe un veredicto explicado con fuentes
                ──► Se muestra el resultado en el formulario
```

Todo corre en Docker. **No necesitas cuentas ni claves de API.**

---

## 0. Requisitos

- **Docker Desktop** instalado y abierto (https://www.docker.com/products/docker-desktop/).
- Unos **12 GB libres** en disco.
- **8 GB de RAM** o más.
- Una GPU NVIDIA es opcional pero recomendable: sin GPU, Mistral responde más lento.

---

## 1. Preparar la carpeta del proyecto

1. Descarga el proyecto. Puedes hacerlo de dos formas:
   - Con git: `git clone https://github.com/Jairo-commit/verificador-noticias.git`
   - Sin git: en la página del repositorio, pulsa **Code → Download ZIP** y descomprímelo.
2. Dentro de la carpeta del proyecto, crea una subcarpeta llamada **`modelo_beto`**.
3. Desde la carpeta de Drive del equipo, descarga estos 4 archivos y ponlos dentro de `modelo_beto`:
   - `config.json`
   - `model.safetensors`
   - `tokenizer.json`
   - `tokenizer_config.json`

   El modelo no está en el repositorio porque pesa demasiado.

Al final debe quedar así:

```
verificador-noticias/
├── docker-compose.yml
├── flujo_n8n.json
├── beto-api/      (Dockerfile, app.py)
├── modelo_beto/   (config.json, model.safetensors, tokenizer.json, tokenizer_config.json)
├── evidencias/    (fuente 1.txt ... fuente 25.txt)
└── scripts/       (ingest.py, search.py)
```

> **¿Tu PC no tiene GPU NVIDIA?** Abre `docker-compose.yml` y borra el bloque del servicio `ollama` que va desde `deploy:` hasta `capabilities: [gpu]` (son 6 líneas). Todo lo demás funciona igual, solo que más lento.

---

## 2. Levantar los servicios

Abre una terminal (PowerShell en Windows) **dentro de la carpeta del proyecto** y ejecuta:

```bash
docker compose up -d --build
```

La primera vez tarda varios minutos, porque descarga las imágenes y PyTorch. Comprueba que todo esté arriba:

```bash
docker compose ps
```

Deben aparecer `ollama`, `qdrant`, `beto-api` y `n8n` en estado *running*.

---

## 3. Descargar los modelos de Ollama

```bash
docker compose exec ollama ollama pull mistral:7b-instruct-q4_0
docker compose exec ollama ollama pull nomic-embed-text
```

- `mistral:7b-instruct-q4_0` es el LLM de 7B cuantizado en Q4 (~4.1 GB) que escribe el veredicto.
- `nomic-embed-text` (~270 MB) convierte los textos en vectores para buscar evidencias.

---

## 4. Cargar las evidencias en Qdrant (solo una vez)

```bash
docker compose run --rm -w /app/evidencias -e QDRANT_URL=http://qdrant:6333 -e OLLAMA_URL=http://ollama:11434 beto-api python /app/scripts/ingest.py
```

Al final debe decir `Ingesta completada.` y mostrar el total de fragmentos. Para comprobar que la búsqueda funciona:

```bash
docker compose run --rm -e QDRANT_URL=http://qdrant:6333 -e OLLAMA_URL=http://ollama:11434 beto-api python /app/scripts/search.py
```

---

## 5. Probar BETO (opcional)

```bash
curl -X POST http://localhost:8000/clasificar -H "Content-Type: application/json" -d "{\"text\": \"La NASA confirmó que encontró agua en Marte.\"}"
```

Debe responder algo como `{"prediction":"REAL", ...}`. También puedes abrir http://localhost:8000/docs en el navegador y probar desde ahí.

---

## 6. Importar el flujo en n8n

1. Abre **http://localhost:5678**. La primera vez te pide crear una cuenta local; es solo para tu PC y puedes inventar los datos.
2. Arriba a la derecha haz clic en **⋯ → Import from File…** y elige `flujo_n8n.json`.
3. Guarda con **Save**.
4. Activa el flujo con el interruptor **Inactive → Active**, arriba a la derecha.

El flujo tiene estos nodos:

| Nodo | Qué hace |
|---|---|
| Formulario | Página con una caja de texto para pegar la noticia |
| Clasificar con BETO | Llama a `http://beto-api:8000/clasificar` |
| Crear embedding | Convierte la noticia en vector con `nomic-embed-text` |
| Buscar en Qdrant | Trae los 3 fragmentos de evidencia más parecidos |
| Armar prompt | Junta la noticia, el resultado de BETO y las evidencias |
| Veredicto con Mistral | Mistral 7B redacta la conclusión |
| Armar respuesta / Mostrar resultado | Muestra todo en la página del formulario |

---

## 7. Usarlo

Abre **http://localhost:5678/form/verificar-noticia**, pega una noticia y pulsa enviar.

Ejemplos para probar:
- `Bill Gates modificó genéticamente garrapatas para provocar alergia a la carne.`
- `Beber leche cruda es más saludable que la leche pasteurizada.`
- `La NASA confirmó que encontró agua en Marte.`

Verás:
- la clasificación de BETO con sus porcentajes;
- el veredicto de Mistral, que cita las evidencias como [1], [2] y [3];
- las fuentes con sus enlaces.

> La **primera** consulta tarda más (1 a 5 minutos según tu PC), porque Mistral tiene que cargarse en memoria. Las siguientes son más rápidas. El modelo queda cargado 30 minutos.

---

## 8. Problemas frecuentes

| Problema | Solución |
|---|---|
| `could not select device driver "nvidia"` | Tu PC no tiene GPU NVIDIA: borra el bloque `deploy:` del servicio `ollama` (paso 1) y vuelve a ejecutar `docker compose up -d` |
| `port is already allocated` | Otro programa usa ese puerto (5678, 6333, 8000 u 11434). Ciérralo o cambia el número de la izquierda en `ports:` |
| El formulario se queda cargando mucho rato | Es normal en la primera consulta. Revisa el progreso en n8n → pestaña **Executions** |
| Error en "Buscar en Qdrant" (404) | No se hizo la ingesta: repite el paso 4 |
| Error en "Veredicto con Mistral" (model not found) | Falta descargar el modelo: repite el paso 3 |
| `beto-api` se reinicia una y otra vez | Revisa que `modelo_beto/` tenga los 4 archivos: `docker compose logs beto-api` |

## Apagar y volver a encender

```bash
docker compose stop     # apagar
docker compose start    # encender
```

Los modelos, las evidencias de Qdrant y el flujo de n8n se quedan guardados en volúmenes de Docker, así que no hay que repetir los pasos 3, 4 y 6.
