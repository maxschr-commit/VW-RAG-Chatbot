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
| 1 | fixed_minilm_k10 | 0,11 | 0,06 | 0,38 | 1,73 | 1,37 | 20 % | 63 s | Baseline |

## Runden im Detail

<!-- Vorlage je Runde:
### Runde N: <Titel>
- **Hypothese:** …
- **Änderung:** … (Commit …)
- **Lauf:** runs/…
- **Ergebnis:** Kennzahlen vorher → nachher, auffällige Prüfdimensionen
- **Entscheidung:** behalten / zurückgenommen, Begründung
-->

### Runde 1: Baseline Fixed + MiniLM
- **Hypothese:** Das englisch trainierte Embedding `all-MiniLM-L6-v2` findet auf den deutschen Berichten kaum die Belegseiten.
  Erwartet werden sehr niedrige Werte für Context Precision und Recall. Damit fällt auch die Antwortqualität (Judge) gering aus.
- **Änderung:** keine (Ausgangskonfiguration wie im Vorlesungs-Notebook, Fixed-Size 1000/250, k = 10)
- **Lauf:** `runs/2026-12-10_171514_fixed_minilm_k10` (Judge per `--rescore` nachgeholt, weil der erste Durchlauf
  an einem Ausgabe-Encoding-Fehler im CLI-Runner abbrach. Die Antworten sind unverändert.)
- **Ergebnis:** Context Precision 0,11 · Recall 0,06 (Fakten 0,16) · Semantic Similarity 0,38 · Judge gesamt 1,73
  (Korrektheit 1,37, Vollständigkeit 1,23, Belegtreue 2,30, Struktur 2,03) · Verhalten erfüllt 20 % · Ø 63 s.
  Nur bei 3 von 29 Fragen mit Belegseiten landet überhaupt eine Belegseite in den Top 10 (E10, E11, K04).
  Korrektheit erreicht nur bei E14 (BMW-Umsatz, Ablehnung) die Note 4: Das Modell sagt korrekt „kein Hinweis“,
  weil es nichts Relevantes findet. In fast allen anderen Fällen lehnt es ebenfalls ab oder rät.
  Die Semantic Similarity überschätzt die Qualität: Lange Ablehnungstexte oder allgemeine Sätze erreichen 0,6–0,8, obwohl keine Zahl stimmt.
- **Entscheidung:** Hypothese bestätigt, die Baseline ist gesetzt. Das englische Embedding ist der Flaschenhals,
  ohne passende Chunks kann das LLM nichts beitragen.

### Runde 2: Fixed + bge-m3 (nur Embedding)
- **Hypothese:** Das mehrsprachige Embedding `bge-m3` versteht deutsche Fachbegriffe und Abkürzungen.
  Context Recall und Precision sollten deutlich steigen, in der Folge auch Korrektheit und Vollständigkeit beim Judge.
  Am stärksten sollten Tabellenwert, Fachjargon und Berechnung profitieren, die in Runde 1 bei Recall 0 lagen.
- **Änderung:** Embedding `minilm` → `bge-m3` (Collection `vw_fixed_1000_250_bge-m3`), sonst identisch.
