"""Automatisierte Evaluation der RAG-Pipeline gegen das Golden Dataset.

Phasen eines Laufs (bewusst getrennt, damit immer nur die nötigen Modelle geladen sind):
  1. Generierung   – rag.py beantwortet alle Fragen   (GPU: Retrieval-Embedding, ggf. lokales LLM)
  2. Metriken      – Context Precision/Recall, Semantic Similarity, Verhalten, Zeiten
                                                      (GPU: nur Similarity-Modell)
  3. Judge         – LLM-as-a-Judge über die Claude Code CLI (keine GPU)
"""
