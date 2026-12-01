import os
import requests
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

# Configuración: usamos variables de entorno

QDRANT_URL =os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
COLLECTION_NAME = "fact_checks"
EMBEDDING_MODEL = "nomic-embed-text"
VECTOR_SIZE = 768 # nomic-embed-text genera vectores de 768 dimensiones

# Tamaño de los fragmentos (en caracteres)
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Funciones auxiliares
def get_embedding(text):
    """Llama a Ollama para convertir un texto en un vector."""
    response = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBEDDING_MODEL, "input": text}
    )
    response.raise_for_status() # Lanza error si algo falla
    return response.json()["embeddings"][0]

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Divide el texto en fragmentos en solapamiento."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

def parse_metadata(content):
    """Extrae Fuente, Titulo, Fecha y URL del inicio del archivo .txt."""
    metadata = {"fuente": "Desconocida", "titulo": "Sin título", "fecha": "Sin fecha", "url": ""}
    lines = content.split("\n")
    body_start = 0
    
    for i, line in enumerate(lines):
        if line.startswith("FUENTE:"):
            metadata["fuente"] = line.replace("FUENTE:", "").strip()
        elif line.startswith("TITULO:"):
            metadata["titulo"] = line.replace("TITULO:", "").strip()
        elif line.startswith("FECHA:"):
            metadata["fecha"] = line.replace("FECHA:", "").strip()
        elif line.startswith("URL:"):
            metadata["url"] = line.replace("URL:", "").strip()
        elif line.strip() == "":
            body_start = i + 1 # El cuerpo empieza después de la primera línea en blanco
            break
        
    body = "\n".join(lines[body_start:])
    return metadata, body

# Flujo principal
def main():
    # Concectar a Qdrant
    client = QdrantClient(url=QDRANT_URL)
    
    # Crear la colección si no existe
    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)
        )
        print(f"Colección '{COLLECTION_NAME}' creada.")
    else:
        print(f"La colección '{COLLECTION_NAME}' ya existe.")
        
    # Leer todos los archivos .txt de la carpeta actual 
    txt_files = [f for f in os.listdir(".") if f.endswith(".txt")]
    if not txt_files:
        print("No se encontraron archivos .txt en la carpeta.")
        return
    
    print(f"Encontrados {len(txt_files)} archivos .txt.")
    
    point_id = 1
    for filename in txt_files:
        print(f"\n Procesado: {filename}")
        
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()
            
        metadata, body = parse_metadata(content)
        
        if not body.strip():
            print(f"El archivo {filename} está vacío. Saltando...")
            continue
        
        chunks = chunk_text(body)
        print(f"Dividido en {len(chunks)} fragmentos.")
        
        points = []
        for chunk in chunks:
            vector = get_embedding(chunk)
            points.append(PointStruct(
                id=point_id,
                vector=vector,
                payload={
                    "texto": chunk,
                    "fuente": metadata["fuente"],
                    "titulo": metadata["titulo"],
                    "fecha": metadata["fecha"],
                    "url": metadata["url"],
                    "archivo": filename
                }
            ))
            point_id += 1
            
        client.upsert(collection_name=COLLECTION_NAME, points=points)
        print(f"Insertados {len(points)} fragmentos en Qdrant.")
        
    print("\n Ingesta completada.")
    print(f"Total de puntos en la colección: {client.count(collection_name=COLLECTION_NAME).count}")
    
if __name__ == "__main__":
    main()