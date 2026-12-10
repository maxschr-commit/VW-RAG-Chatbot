"""Embedding-Funktionen für ChromaDB. Der Name wird in den Collection-Metadaten gespeichert,
damit beim Abfragen automatisch dasselbe Modell wie beim Einfügen verwendet wird."""
import time

import ollama
from chromadb import Documents, EmbeddingFunction, Embeddings
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

import config


class OllamaBatchedEmbedding(EmbeddingFunction[Documents]):
    """Embeddings über Ollama in kleinen Paketen mit Wiederholversuchen.

    Chromas eigene OllamaEmbeddingFunction schickt alle Texte in einer Anfrage. Bei
    500 Chunks bricht Ollama nach ca. 60 s ab -> deshalb Pakete à 32 Texte.
    """

    def __init__(self, model: str, batch_size: int = 32, retries: int = 3):
        self.model = model
        self.batch_size = batch_size
        self.retries = retries
        self._client = ollama.Client(host=config.OLLAMA_HOST, timeout=300)

    def __call__(self, input: Documents) -> Embeddings:
        out = []
        for s in range(0, len(input), self.batch_size):
            part = list(input[s:s + self.batch_size])
            for attempt in range(self.retries):
                try:
                    out.extend(self._client.embed(model=self.model, input=part)["embeddings"])
                    break
                except Exception:
                    if attempt == self.retries - 1:
                        raise
                    time.sleep(5 * (attempt + 1))   # Ollama-Runner ggf. neu starten lassen
        return out

    @staticmethod
    def name() -> str:
        return "ollama_batched"

    def get_config(self) -> dict:
        return {"model": self.model, "batch_size": self.batch_size}

    @staticmethod
    def build_from_config(cfg: dict) -> "OllamaBatchedEmbedding":
        return OllamaBatchedEmbedding(cfg["model"], cfg.get("batch_size", 32))


def get_embedding_function(name: str):
    if name == "minilm":
        return DefaultEmbeddingFunction()          # all-MiniLM-L6-v2 (ONNX, CPU)
    if name == "bge-m3":
        return OllamaBatchedEmbedding("bge-m3")
    raise ValueError(f"Unbekanntes Embedding: {name}")
