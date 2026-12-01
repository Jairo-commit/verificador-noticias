FROM python:3.11-slim

WORKDIR /app

# torch solo CPU (más liviano); el resto para la API y para los scripts de ingesta/búsqueda
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir transformers fastapi uvicorn qdrant-client requests

COPY app.py .

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
