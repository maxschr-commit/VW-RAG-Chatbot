"""Schneller Retrieval-Vergleich zwischen Collections (Hit@k und MRR).

Ein Treffer zählt, wenn ein Chunk aus der erwarteten Quelldatei stammt und, falls angegeben,
den erwarteten Text enthält. Das ist ein Vorläufer der Evaluation mit dem Golden Dataset.

Aufruf:  python compare_retrieval.py [collection ...]
"""
import sys

import rag

TESTS = [
    # (Frage, erwartete Quelldatei (Teilstring), erwarteter Text im Chunk oder None)
    ("Wie hoch waren die Umsatzerlöse des Volkswagen Konzerns im Geschäftsjahr 2024?",
     "Geschaeftsbericht_2024", "324,7"),
    ("Zu welchem Preis wurden die Porsche-Vorzugsaktien beim Börsengang platziert?",
     "AdHoc_2022-09-28", None),
    ("Wie viel investiert Volkswagen in Rivian?",
     "AdHoc_2024-06-25", None),
    ("Wie hat Volkswagen die Prognose für das Geschäftsjahr 2025 im September 2025 angepasst?",
     "AdHoc_2025-09-19", None),
    ("Wie hoch war das Operative Ergebnis des Volkswagen Konzerns im Geschäftsjahr 2023?",
     "Geschaeftsbericht_2023", "22,6 (22,5)"),
    ("Warum ist Herbert Diess als Vorstandsvorsitzender ausgeschieden?",
     "AdHoc_2022-07-22", None),
]
K = 10


def rank_of_hit(hits: list[dict], source: str, text: str | None) -> int | None:
    for rank, h in enumerate(hits, 1):
        if source in h["meta"]["source"] and (text is None or text in h["text"]):
            return rank
    return None


def evaluate(collection: str) -> None:
    ranks = []
    print(f"\n=== {collection} ===")
    for q, src, txt in TESTS:
        r = rank_of_hit(rag.retrieve(q, collection, K), src, txt)
        ranks.append(r)
        print(f"  Rang {str(r) if r else '–':>2}  {q[:75]}")
    found = [r for r in ranks if r]
    print(f"  Hit@3:  {sum(r <= 3 for r in found)}/{len(TESTS)}   Hit@{K}: {len(found)}/{len(TESTS)}"
          f"   MRR: {sum(1 / r for r in found) / len(TESTS):.3f}")


if __name__ == "__main__":
    for name in sys.argv[1:] or rag.available_collections():
        evaluate(name)
