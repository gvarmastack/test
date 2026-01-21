from fastapi import FastAPI
from flask import app


import requests

app = FastAPI()

OLLAMA_URL = "http://localhost:11434"
@app.post("/ask")
def ask(question: str):
    prompt = f"""
You are a legal assistant.
Answer the question accurately and briefly.

Question:
{question}

Answer:
""".strip()

    r = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
    )

    return {"answer": r.json()["response"].strip()}
