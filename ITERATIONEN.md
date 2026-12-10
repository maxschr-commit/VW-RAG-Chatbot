# Iterationsprotokoll: Optimierung der RAG-Pipeline

Ziel: Die Pipeline Runde für Runde nachvollziehbar verbessern und jede Änderung mit Daten aus dem
Benchmark gegen das Golden Dataset (v1.3, 30 Fragen) begründen. Ende nach 10 Iterationen oder wenn das
Dataset vollständig korrekt beantwortet wird.

## Spielregeln

1. **Eine Änderung pro Runde.** Nur so lässt sich eine Veränderung der Kennzahlen eindeutig zuordnen.
   Auch kleine Stellschrauben (Temperatur, k, Prompt) zählen als eigene Runde.
2. **Hypothese vor der Messung.** Jede Runde nennt vorab, welche Schwachstelle sie adressiert und welche
   Kennzahl/Prüfdimension sich verbessern soll.
3. **Begründung über Schwachstellen-Kategorien, nicht über Einzelfragen.** Keine frage-spezifischen
   Prompt-Tricks; Änderungen müssen allgemein wirken (Schutz vor Overfitting auf das Golden Dataset).
4. **Die Daten entscheiden.** Verschlechtert eine Änderung das Ergebnis, wird sie dokumentiert und
   zurückgenommen (Circle Back). Rückschritte sind ausdrücklich Teil der Dokumentation.
5. **Messinstrument bleibt fix.** Golden Dataset, Metriken und Judge (Claude Sonnet über die Claude Code CLI)
   werden während der Serie nicht verändert, sonst sind die Runden nicht vergleichbar.
6. **Zufallsschwankung beachten.** Das LLM läuft mit Temperatur > 0. Eine Wiederholung derselben
   Konfiguration zeigt, ab welchem Unterschied eine Veränderung als echt gilt.
7. **Versionierung.** Jede Runde = ein Commit; der Lauf-Ordner `runs/<…>` mit Manifest, Antworten und
   Excel-Report wird mit committet.

## Metriken (Kurzfassung, Details in README)

Context Precision · Context Recall (+ Fakten-Variante) · Semantic Similarity · LLM-as-a-Judge 1–4
(Korrektheit, Vollständigkeit, Belegtreue, Struktur) · Verhaltens-Check · Antwortzeit.
Auswertung jeweils gesamt, je Schwierigkeit, je Prüfdimension, je Quellentyp und je erwartetem Tool.

## Rundenplan

| Runde | Konfiguration / Änderung | Was sich ändert | Erwartung |
|---|---|---|---|
| 1 | Fixed + MiniLM, k = 10 | Baseline (Notebook-Embedding) | Retrieval scheitert auf deutschen Texten |
| 2 | Fixed + bge-m3 | nur Embedding | starker Sprung im Retrieval |
| 3 | Recursive + bge-m3 | nur Chunking | offen |
| 4 | spaCy + bge-m3 | nur Chunking | im Vortest (6 Fragen) bestes MRR |
| 5 | erstes agentisches Tool | gemäß Schwachstellen | gemäß Daten |
| 6–10 | weitere Optimierungen | je Runde eine | gemäß Daten |

Kandidaten ab Runde 5 (Priorität nach Datenlage): Tools (Rechner, Vergleich, Periode, Glossar, Rückfrage),
Datum/Chatverlauf in den Prompt, Temperatur/Sampling, Systemprompt, k, hybride Suche (BM25 + Vektor),
Reranking, Chunkgröße.

## Ergebnisübersicht

Maschinenlesbar: `runs/kennzahlen_alle_laeufe.csv` (wird nach jedem Lauf automatisch aktualisiert).

| Runde | Lauf | Ctx Precision | Ctx Recall | Sem. Sim. | Judge gesamt | Korrektheit | Verhalten | Ø Zeit | Entscheidung |
|---|---|---|---|---|---|---|---|---|---|

## Runden im Detail

<!-- Vorlage je Runde:
### Runde N: <Titel>
- **Hypothese:** …
- **Änderung:** … (Commit …)
- **Lauf:** runs/…
- **Ergebnis:** Kennzahlen vorher → nachher, auffällige Prüfdimensionen
- **Entscheidung:** behalten / zurückgenommen, Begründung
-->
