"""Stichwortsuche (BM25) und Zusammenführung mit der Vektorsuche (Runde 11).

Die Vektorsuche findet sinngemäße Passagen, verwischt aber exakte Begriffe, Zahlen und Jahrgänge. BM25 bewertet
wörtliche Treffer, seltene Wörter zählen mehr. Beide Ranglisten werden per Reciprocal Rank Fusion (RRF) gemischt:
Punkte = Summe aus 1 / (RRF_K + Rang). Das braucht keine Normierung der unterschiedlichen Score-Skalen.
"""
import re

import numpy as np
from rank_bm25 import BM25Okapi
from spacy.lang.de.stop_words import STOP_WORDS

_TOKEN = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+")       # Zahlen mit Trennzeichen am Stück; Q1, H1, 9M bleiben ganz
_index: dict[str, dict] = {}


def tokenize(text: str) -> list[str]:
    text = re.sub(r"(?<=[a-zäöüß])-\s*\n\s*(?=[a-zäöüß])", "", text)      # Silbentrennung am Zeilenende aus dem PDF auflösen
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP_WORDS]


def _get_index(collection) -> dict:
    """BM25-Index über alle Chunks der Collection, einmal je Prozess im Speicher aufgebaut."""
    if collection.name not in _index:
        d = collection.get(include=["documents", "metadatas"])
        # Dokumenttyp und Berichtsjahr stehen nicht im Chunk-Text, sind aber für die Jahrgänge entscheidend
        corpus = [tokenize(f"{m.get('doc_type', '')} {m.get('year', '')} {t}")
                  for t, m in zip(d["documents"], d["metadatas"])]
        _index[collection.name] = {"ids": d["ids"], "docs": d["documents"], "metas": d["metadatas"],
                                   "bm25": BM25Okapi(corpus)}
    return _index[collection.name]


def _matches(meta: dict, where: dict | None) -> bool:
    """Wertet die in tools.py verwendeten Chroma-Filter aus ({feld: wert} und $and)."""
    if not where:
        return True
    if "$and" in where:
        return all(_matches(meta, w) for w in where["$and"])
    return all(meta.get(k) == v for k, v in where.items())


def bm25_search(collection, query: str, n: int, where: dict | None = None) -> list[tuple[str, dict]]:
    """Beste n Chunks nach BM25 als (id, Treffer). Chunks ohne gemeinsames Wort zählen nicht als Treffer."""
    idx = _get_index(collection)
    scores = idx["bm25"].get_scores(tokenize(query))
    out = []
    for i in np.argsort(-scores, kind="stable"):
        if scores[i] <= 0 or len(out) >= n:
            break
        if _matches(idx["metas"][i], where):
            out.append((idx["ids"][i], {"text": idx["docs"][i], "meta": idx["metas"][i], "distance": None}))
    return out


def fuse(rankings: list[list[tuple[str, dict]]], n: int, k: int) -> list[dict]:
    """Reciprocal Rank Fusion. Bei doppelten Treffern gewinnt der erste Eintrag (Vektorsuche, mit Distanz)."""
    points, hits = {}, {}
    for ranking in rankings:
        for rank, (cid, hit) in enumerate(ranking, 1):
            points[cid] = points.get(cid, 0) + 1 / (k + rank)
            hits.setdefault(cid, hit)
    return [hits[c] for c in sorted(points, key=points.get, reverse=True)[:n]]
