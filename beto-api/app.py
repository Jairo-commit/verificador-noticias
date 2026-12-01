# API mínima para consultar el modelo BETO desde n8n.
# La lógica de clasificación es la misma de classify_news() del notebook FINAL_IA_II.

import torch
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_PATH = "/app/modelo_beto"

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
model.eval()

LABELS = {0: "FAKE", 1: "REAL", 2: "SATIRE"}

app = FastAPI(title="BETO - Clasificador de noticias")


class Noticia(BaseModel):
    text: str


def classify_news(text):
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512,
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.softmax(outputs.logits, dim=1)[0]
    prediction_id = torch.argmax(probabilities).item()

    return {
        "prediction": LABELS[prediction_id],
        "class_id": prediction_id,
        "probabilities": {
            "FAKE": round(probabilities[0].item(), 4),
            "REAL": round(probabilities[1].item(), 4),
            "SATIRE": round(probabilities[2].item(), 4),
        },
    }


@app.get("/")
def estado():
    return {"estado": "ok"}


@app.post("/clasificar")
def clasificar(noticia: Noticia):
    return classify_news(noticia.text)
