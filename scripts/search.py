import os
import requests
from qdrant_client import QdrantClient

# Configuración
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
COLLECTION_NAME = "fact_checks"
EMBEDDING_MODEL = "nomic-embed-text"

# Función para generar embedding de la consulta
def get_embedding(text):
    """Convierte el texto de consulta en un vector usando Ollama."""
    response = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBEDDING_MODEL, "input": text}
    )
    response.raise_for_status()
    return response.json()["embeddings"][0]

# Función principal de búsqueda

def search_evidence(query, top_k=3):
    """
    Busca fragmentos relevantes en Qdrant para una consulta dada.
    
    Args:
        query (str): El texto de la noticia o afirmación a verificar.
        top_k (int): Cuántos fragmentos devolver (por defecto 3).
    
    Returns:
        list: Lista de diccionarios con el texto, fuente, título, fecha y score.
    """
    # Conectar a Qdrant
    client = QdrantClient(url=QDRANT_URL)
    
    # Convertir la consulta a vector
    query_vector = get_embedding(query)
    
    # Buscar los fragmentos más similares
    search_results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k
    )
    
    # Formatear los resultados
    results = []
    for point in search_results.points:
        results.append({
            "fragmento": point.payload.get("texto", ""),
            "fuente": point.payload.get("fuente", "Desconocida"),
            "titulo": point.payload.get("titulo", "Sin título"),
            "fecha": point.payload.get("fecha", "Sin fecha"),
            "url": point.payload.get("url", ""),
            "score": round(point.score, 4)
        })
    
    return results

# Bloque de prueba 
if __name__ == "__main__":
    # Ejemplos de consultas para probar
    consultas_de_prueba = [
        "El presidente Abelardo de la Espriella hizo una fiesta después del terremoto.",
        "El Ex-presidente Gustavo Petro se va a convertir en líder de la ONU",
        "Elefantes salvan gente de derrumbe en Nepal"
    ]
    
    for consulta in consultas_de_prueba:
        print(f"\nConsulta: {consulta}")
        print("-" * 50)
        
        resultados = search_evidence(consulta, top_k=3)
        
        if not resultados:
            print("No se encontraron resultados.")
            continue
        
        for i, res in enumerate(resultados, 1):
            print(f"\n  Resultado {i}:")
            print(f" Fuente: {res['fuente']}")
            print(f" Título: {res['titulo']}")
            print(f" Fecha: {res['fecha']}")
            print(f" URL: {res['url']}")
            print(f" Score: {res['score']}")
            print(f" Fragmento: {res['fragmento'][:200]}...")