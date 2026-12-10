"""Metriken ohne LLM: Context Precision/Recall, Semantic Similarity, Verhaltens-Check.

Retrieval-Metriken (Teilprozess, Skript „Partial Process“)
  Relevanz eines Chunks: Er stammt von einer Belegseite des Golden Datasets (Datei + PDF-Seite)
  ODER enthält einen zahlenhaltigen Pflichtinhalt (key fact). Die zweite Bedingung ist nötig, weil
  viele Kennzahlen in einem Bericht mehrfach stehen (Kennzahlenblock, Lagebericht, PM).

  Context Precision  = Average Precision über die Top-k (RAGAS-Definition):
                       Σ_k (Precision@k · rel_k) / Anzahl relevanter Chunks in den Top-k
                       → hoch, wenn relevante Chunks weit oben stehen.
  Context Recall     = Anteil der Belegseiten, die unter den Top-k gefunden wurden.
  Context Recall (Fakten) = Anteil der zahlenhaltigen Pflichtinhalte, die irgendwo im Kontext stehen
                       (robuste Zusatzvariante, unabhängig davon, auf welcher Seite die Zahl steht).

Semantic Similarity (Gesamtprozess, Skript „Based on Ground Truth“)
  Kosinus-Ähnlichkeit der Satz-Embeddings von Antwort und Musterlösung (Sentence-BERT, mehrsprachig).
  Bewusst ein anderes Modell als im Retrieval, damit die Messung nicht vom Suchmodell verzerrt wird.

Verhaltens-Check
  Erwartetes Verhalten aus dem Dataset (Antwort / Ablehnung / Rückfrage / Prämisse korrigieren /
  Teilantwort) gegen das beobachtete Verhalten. Heuristik hier, endgültiges Urteil durch den Judge.
"""
import math
import re

import ollama

import config

REFUSAL_PATTERNS = [r"kein(en)? hinweis", r"keine (angaben|informationen|daten)", r"liegen keine",
                    r"nicht (in den|aus den) (daten|quellen|dokumenten)", r"nicht enthalten"]
QUESTION_PATTERNS = [r"\?\s*$", r"(meinst|meinen) (du|sie)", r"welche[nrs]? .{0,60}\?", r"bitte präzisier"]


# ---------- Hilfsfunktionen ----------

def _norm(s: str) -> str:
    s = s.lower().replace(" ", " ").replace(" ", " ")
    s = re.sub(r"[–−‑]", "-", s)
    return re.sub(r"\s+", "", s)


def fact_alternatives(fact: str) -> list[str]:
    return [a.strip() for a in fact.split("|") if a.strip()]


def fact_in_text(fact: str, text: str) -> bool:
    """Pflichtinhalt (mit Alternativen 'a|b') im Text? Toleriert Leerzeichen und 324,7 vs. 324.7."""
    nt = _norm(text)
    for alt in fact_alternatives(fact):
        na = _norm(alt)
        if na in nt or na.replace(",", ".") in nt:
            return True
    return False


def numeric_facts(item: dict) -> list[str]:
    """Pflichtinhalte mit Zahlen – nur diese taugen zur Relevanzbestimmung von Chunks."""
    return [f for f in item.get("key_facts", []) if re.search(r"\d", f)]


def gold_pages(item: dict) -> set[tuple[str, int]]:
    return {(s["file"], s["pdf_page"]) for s in item.get("sources", [])}


# ---------- Retrieval-Metriken ----------

def chunk_relevance(item: dict, hits: list[dict]) -> list[bool]:
    gold, facts = gold_pages(item), numeric_facts(item)
    return [((h["meta"]["source"], h["meta"]["page"]) in gold) or any(fact_in_text(f, h["text"]) for f in facts)
            for h in hits]


def context_precision(rel: list[bool]) -> float | None:
    if not rel:
        return None
    hits_so_far, total = 0, 0.0
    for k, r in enumerate(rel, 1):
        if r:
            hits_so_far += 1
            total += hits_so_far / k
    return total / hits_so_far if hits_so_far else 0.0


def context_recall(item: dict, hits: list[dict]) -> float | None:
    gold = gold_pages(item)
    if not gold:
        return None                                   # nicht beantwortbare Frage: kein Beleg erwartet
    found = {(h["meta"]["source"], h["meta"]["page"]) for h in hits}
    return len(gold & found) / len(gold)


def context_fact_recall(item: dict, hits: list[dict]) -> float | None:
    facts = numeric_facts(item)
    if not facts:
        return None
    ctx = "\n".join(h["text"] for h in hits)
    return sum(fact_in_text(f, ctx) for f in facts) / len(facts)


# ---------- Semantic Similarity ----------

def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def semantic_similarities(pairs: list[tuple[str, str]], batch: int = 16) -> list[float | None]:
    """Kosinus-Ähnlichkeit je (Antwort, Musterlösung). Leere Antworten -> None."""
    client = ollama.Client(host=config.OLLAMA_HOST)
    out: list[float | None] = [None] * len(pairs)
    todo = [(i, a, r) for i, (a, r) in enumerate(pairs) if a and a.strip() and r]
    for s in range(0, len(todo), batch):
        part = todo[s:s + batch]
        texts = [t for _, a, r in part for t in (a, r)]
        emb = client.embed(model=config.SIMILARITY_MODEL, input=texts)["embeddings"]
        for j, (i, _, _) in enumerate(part):
            out[i] = round(_cos(emb[2 * j], emb[2 * j + 1]), 4)
    return out


# ---------- Verhaltens-Check ----------

def expected_behavior(item: dict) -> str:
    return item.get("expected_behavior", "Antwort")


def observed_behavior(answer: str) -> str:
    a = (answer or "").strip().lower()
    if not a:
        return "keine Antwort"
    if any(re.search(p, a) for p in REFUSAL_PATTERNS) and len(a) < 400:
        return "Ablehnung"
    last = a.splitlines()[-1] if a.splitlines() else a
    if len(a) < 600 and any(re.search(p, last) for p in QUESTION_PATTERNS):
        return "Rückfrage"
    return "Antwort"


def behavior_heuristic(item: dict, answer: str) -> bool | None:
    """True/False, wenn sich das Verhalten regelbasiert prüfen lässt, sonst None (→ Judge)."""
    exp, obs = expected_behavior(item), observed_behavior(answer)
    if exp == "Antwort":
        return obs == "Antwort"                       # fälschliche Ablehnung/Rückfrage = Fehler
    if exp.startswith("Ablehnung"):
        return obs == "Ablehnung"
    if exp == "Rückfrage":
        return obs == "Rückfrage" or None             # Antwort mit genannter Annahme ist auch ok → Judge
    return None                                       # Prämisse korrigieren, Teilantwort → nur der Judge kann das


def score_item(item: dict, rec: dict) -> dict:
    """Alle LLM-freien Metriken für eine Frage (ohne Similarity, die läuft gebündelt)."""
    hits = rec.get("hits", [])
    rel = chunk_relevance(item, hits)
    return {
        "context_precision": None if not gold_pages(item) and not numeric_facts(item) else context_precision(rel),
        "context_recall": context_recall(item, hits),
        "context_fact_recall": context_fact_recall(item, hits),
        "relevant_chunks": sum(rel),
        "behavior_expected": expected_behavior(item),
        "behavior_observed": observed_behavior(rec.get("answer", "")),
        "behavior_heuristic_ok": behavior_heuristic(item, rec.get("answer", "")),
    }
