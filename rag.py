"""RAG-Kern: Retrieval aus ChromaDB + Antwortgenerierung mit qwen3:4b über Ollama."""
from collections.abc import Iterator

import chromadb
import ollama

import config
from embeddings import get_embedding_function

SYSTEM_PROMPT = """Du bist ein hilfreicher Recherche-Assistent für Informationen zur Volkswagen AG.
Du gibst so umfassende Antworten wie möglich. Deine Antworten basieren jedoch nur auf den Quellen,
die dir in dieser Nachricht mitgeschickt werden. Belege jede Aussage mit der Nummer der Quelle in
eckigen Klammern, z. B. [1] oder [2][4]. Wenn du aufgrund der Quellen nicht antworten kannst,
antworte mit "In den Daten liegt kein Hinweis vor." Antworte auf Deutsch."""

_client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
_llm = ollama.Client(host=config.OLLAMA_HOST)


def available_collections() -> list[str]:
    return sorted(c.name for c in _client.list_collections())


def collection_index() -> dict[tuple[str, str], dict]:
    """(strategie, embedding) -> {"name": ..., "count": ...} für alle vorhandenen Collections."""
    index = {}
    for c in _client.list_collections():
        meta = c.metadata or {}
        if "strategy" in meta and "embedding" in meta:
            index[(meta["strategy"], meta["embedding"])] = {"name": c.name, "count": c.count()}
    return index


_collections: dict = {}


def _get_collection(name: str):
    """Öffnet die Collection mit dem Embedding-Modell, mit dem sie gebaut wurde."""
    if name not in _collections:
        meta = _client.get_collection(name).metadata or {}
        ef = get_embedding_function(meta.get("embedding", "minilm"))
        _collections[name] = _client.get_collection(name, embedding_function=ef)
    return _collections[name]


def retrieve(query: str, collection_name: str, n_results: int = config.N_RESULTS) -> list[dict]:
    collection = _get_collection(collection_name)
    res = collection.query(query_texts=[query], n_results=n_results)
    # res enthält je Liste einen Eintrag pro Anfrage -> [0] = Treffer unserer einen Anfrage
    return [
        {"text": doc, "meta": meta, "distance": dist}
        for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


def build_prompt(query: str, hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        m = h["meta"]
        blocks.append(f"[{i}] {m['doc_type']} · {m['source']} · Seite {m['page']}\n{h['text']}")
    return "Quellen:\n\n" + "\n\n---\n\n".join(blocks) + f"\n\n====\nFrage: {query}"


def generate_stream(query: str, hits: list[dict]) -> Iterator[tuple[str, str]]:
    """Streamt (art, text)-Paare mit art = "thinking" oder "answer".

    qwen3:4b ist die Thinking-Variante. Mit think=True trennt Ollama den Denkprozess
    (message.thinking) sauber von der eigentlichen Antwort (message.content).
    """
    stream = _llm.chat(
        model=config.LLM_MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT},
                  {"role": "user", "content": build_prompt(query, hits)}],
        think=True,
        stream=True,
        options={"temperature": config.TEMPERATURE, "top_p": config.TOP_P,
                 "top_k": config.TOP_K, "num_ctx": config.NUM_CTX},
    )
    for part in stream:
        msg = part["message"]
        if msg.get("thinking"):
            yield "thinking", msg["thinking"]
        if msg.get("content"):
            yield "answer", msg["content"]


def answer(query: str, collection_name: str, n_results: int = config.N_RESULTS) -> tuple[str, list[dict]]:
    """Nicht-streamende Variante, z. B. für die automatisierte Evaluation."""
    hits = retrieve(query, collection_name, n_results)
    text = "".join(t for kind, t in generate_stream(query, hits) if kind == "answer")
    return text.strip(), hits
