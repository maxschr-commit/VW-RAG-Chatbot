"""GPU-Speicherverwaltung: Es ist immer nur geladen, was die aktuelle Phase zwingend braucht.

Ollama hält Modelle standardmäßig 5 Minuten im Speicher. Vor jeder Phase entlädt
ensure_only() deshalb alles, was nicht benötigt wird. release_all() gibt am Ende
(oder nach einem Abbruch) den gesamten GPU-Speicher frei.
"""
import subprocess
import time

import ollama

import config

_client = ollama.Client(host=config.OLLAMA_HOST)


def _norm(name: str) -> str:
    return name if ":" in name else f"{name}:latest"


def loaded() -> list[str]:
    """Aktuell von Ollama geladene Modelle."""
    try:
        return [m.model for m in _client.ps().models]
    except Exception:
        return []


def unload(name: str, timeout_s: float = 30) -> None:
    """Entlädt ein Modell (funktioniert für LLMs und Embedding-Modelle) und wartet, bis es weg ist."""
    subprocess.run(["ollama", "stop", name], capture_output=True, text=True, timeout=timeout_s)
    deadline = time.time() + timeout_s
    while _norm(name) in loaded() and time.time() < deadline:
        time.sleep(0.5)


def ensure_only(required: set[str]) -> list[str]:
    """Entlädt alle geladenen Modelle, die nicht in `required` stehen. Gibt die entladenen zurück."""
    keep = {_norm(r) for r in required}
    removed = [m for m in loaded() if m not in keep]
    for m in removed:
        unload(m)
    return removed


def release_all() -> list[str]:
    return ensure_only(set())


def retrieval_model(embedding: str) -> str | None:
    """Ollama-Modell, das das Retrieval einer Collection braucht (None = läuft nicht über Ollama)."""
    return config.OLLAMA_EMBED_MODELS.get(embedding)


def status_text() -> str:
    m = loaded()
    return "GPU: " + (", ".join(m) if m else "kein Modell geladen")
