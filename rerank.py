"""Reranker (Runde 12): bewertet Frage und Chunk gemeinsam und sortiert die Kandidaten der Suche neu.

Embedding und BM25 vergleichen Frage und Chunk getrennt voneinander. Ein Cross-Encoder liest beide zusammen und erkennt so
genauer, ob der Chunk die Frage beantwortet. Das ist für alle Chunks zu langsam, deshalb nur für die Kandidaten.

Mit 6 GB VRAM teilt sich der Reranker die GPU mit Ollama: Er liegt im RAM und wandert nur zum Rechnen auf die GPU.
"""
import threading

import config

_model = None
_lock = threading.Lock()


def _load():
    global _model
    if _model is None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        tok = AutoTokenizer.from_pretrained(config.RERANK_MODEL)
        mod = AutoModelForSequenceClassification.from_pretrained(config.RERANK_MODEL, dtype=dtype).eval()
        _model = (tok, mod)
    return _model


def rerank(query: str, hits: list[dict], n: int) -> list[dict]:
    """Gibt die n relevantesten Treffer zurück, absteigend nach Reranker-Score."""
    import torch
    if not hits:
        return []
    # Dokumenttyp und Berichtsjahr stehen nicht im Chunk-Text (wie in hybrid.py)
    texts = [f"{h['meta'].get('doc_type', '')} {h['meta'].get('year', '')}: {h['text']}" for h in hits]
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))        # ähnliche Längen je Batch, weniger Padding
    scores = [0.0] * len(texts)
    with _lock, torch.inference_mode():
        tok, mod = _load()
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        mod.to(dev)
        try:
            for s in range(0, len(order), config.RERANK_BATCH):
                ids = order[s:s + config.RERANK_BATCH]
                enc = tok([query] * len(ids), [texts[i] for i in ids], padding=True, truncation="only_second",
                          max_length=config.RERANK_MAX_TOKENS, return_tensors="pt").to(dev)
                for i, v in zip(ids, mod(**enc).logits.view(-1).float().tolist()):
                    scores[i] = v
        finally:
            if dev == "cuda":                                              # VRAM für das LLM freigeben
                mod.to("cpu")
                torch.cuda.empty_cache()
    best = sorted(range(len(hits)), key=lambda i: scores[i], reverse=True)[:n]
    return [{**hits[i], "rerank": round(scores[i], 3)} for i in best]
