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
| 2 | fixed_bge-m3_k10 | 0,26 | 0,21 | 0,63 | 2,18 | 2,03 | 60 % | 96 s | behalten |
| (2W) | fixed_bge-m3_k10 (Wiederholung) | 0,27 | 0,22 | 0,64 | 2,03 | 1,90 | 50 % | 99 s | Schwankungsmessung |
| 3 | recursive_bge-m3_k10 | 0,26 | 0,24 | 0,63 | 2,03 | 1,93 | 57 % | 101 s | verworfen (im Rauschen, Fakten-Recall −0,09) |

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
- **Lauf:** `runs/2026-12-10_175412_fixed_bge-m3_k10` (ein Judge-Aufruf, E04, scheiterte sporadisch an der CLI
  und wurde mit `python -m eval.fill_judge` einzeln nachgeholt)
- **Ergebnis (Runde 1 → 2):** Context Precision 0,11 → 0,26 · Recall 0,06 → 0,21 (Fakten 0,16 → 0,45) ·
  Semantic Similarity 0,38 → 0,63 · Judge gesamt 1,73 → 2,18 (Korrektheit 1,37 → 2,03, Vollständigkeit 1,23 → 1,87) ·
  Verhalten 20 % → 60 %. Die Antwortzeit stieg von 63 s auf 96 s: `bge-m3` läuft auf der GPU, deshalb tauscht Ollama
  je Frage Embedding-Modell und LLM aus (Retrieval 0,3 → 5,6 s, Denkphase inkl. Neuladen 60 → 86 s).
  Einfache Faktenfragen werden jetzt oft korrekt beantwortet (E01, E03, E12, E14, E15 mit Korrektheit 4).
  Weiter schwach sind Folgefrage (M08), relative Zeitangaben (E05, E11, K05), Prognoseverlauf (K02, K03, K05, M05),
  Zeitreihe/Aggregation (K01, K06) und die Rückfrage (E13). Recall 0 bei 17 von 29 Fragen: Das Retrieval bleibt der Engpass.
- **Entscheidung:** behalten. Der Sprung liegt bei allen Kennzahlen weit über der Zufallsschwankung, siehe Zusatzlauf.

### Zusatzlauf: Wiederholung von Runde 2 (Zufallsschwankung)
- **Zweck:** dieselbe Konfiguration (Fixed + bge-m3, identischer Code und Prompt-Hash) ein zweites Mal messen.
  Daraus folgt, ab welchem Unterschied eine Veränderung als echt gilt. Keine eigene Runde.
- **Lauf:** `runs/2026-12-10_184628_fixed_bge-m3_k10` (E07-Judge per `eval.fill_judge` nachgeholt)
- **Ergebnis (Lauf A → Wiederholung B):** Judge gesamt 2,18 → 2,03 (Δ −0,15) · Korrektheit 2,03 → 1,90 ·
  Vollständigkeit 1,87 → 1,63 · Verhalten 60 % → 50 % · Semantic Similarity 0,63 → 0,64 · Context Recall 0,21 → 0,22 ·
  Ø Zeit 96 → 99 s. Bei 16 von 30 Fragen ändert sich die Judge-Gesamtnote, einzelne Fragen springen um bis zu 2,5 Punkte
  (E15: einmal richtig, einmal abgelehnt). Das Retrieval ist praktisch deterministisch (1 von 29 Fragen abweichend).
- **Schwelle für „echte“ Veränderung:** zweifacher Standardfehler der gepaarten Differenzen je Frage (Δ B−A über 30 Fragen):

  | Kennzahl | Streuung Δ je Frage (SD) | Schwelle (≈ 2 SE) |
  |---|---|---|
  | Judge gesamt | 0,59 | **± 0,20** |
  | Judge Korrektheit | 0,78 | **± 0,30** |
  | Judge Vollständigkeit | 0,68 | **± 0,25** |
  | Verhalten erfüllt | 0,55 | **± 20 Prozentpunkte** |
  | Semantic Similarity | 0,27 | **± 0,10** |
  | Context Recall / Precision | 0,09 | **± 0,03** |
  | Antwortzeit | 48 s | **± 18 s** |

  Je Prüfdimension (1–9 Fragen) ist die Schwankung deutlich größer. Dimensionen werten wir daher nur als Hinweis,
  entschieden wird über die Gesamtwerte und über Dimensionen mit mindestens 4 Fragen. Liegt Δ zwischen 1 SE und 2 SE,
  zählt es als Tendenz. Behalten wird eine Änderung dann nur, wenn kein anderer Wert über der Schwelle schlechter wird.

### Runde 3: Recursive + bge-m3 (nur Chunking)
- **Hypothese:** Der Recursive-Splitter trennt an Absätzen und Sätzen statt mitten im Wort oder in der Tabellenzeile.
  Kennzahl und Bezeichnung sollten dadurch häufiger im selben Chunk landen. Erwartet werden ein höherer Context Recall
  und eine höhere Precision, vor allem bei Tabellenwert und Faktenabruf. Im Vortest (6 Fragen) lag das MRR mit 0,37 über Fixed (0,29).
- **Änderung:** Chunking `fixed` → `recursive` (1000/250, Collection `vw_recursive_1000_250_bge-m3`), sonst identisch.
  Ab dieser Runde bewertet der Judge jede Antwort parallel zur Generierung (nur Ablauf, Bewertung unverändert).
- **Lauf:** `runs/2026-12-10_193948_recursive_bge-m3_k10`
- **Ergebnis (Runde 2 → 3):** Context Precision 0,26 → 0,26 · Recall 0,21 → 0,24 (+0,03, an der Schwelle) ·
  Recall Fakten 0,45 → 0,37 (−0,09, über der Schwelle) · Semantic Similarity 0,63 → 0,63 · Judge gesamt 2,18 → 2,03
  (−0,15; gegenüber dem Mittel aus Runde 2 und Wiederholung −0,08, also im Rauschen) · Korrektheit 2,03 → 1,93 ·
  Verhalten 60 % → 57 % · Ø 96 → 101 s.
  Recursive trifft öfter die exakte Belegseite (M03, M04), verliert aber Chunks mit den Pflichtzahlen (E01, E15, M01, K02).
  Ein plausibler Grund: Der Splitter trennt an Zeilenumbrüchen und reißt so Tabellen auseinander, die im PDF-Text zeilenweise stehen.
- **Entscheidung:** nicht übernommen. Keine Verbesserung über der Schwelle, dafür ein Rückgang beim Fakten-Recall.
  Fixed bleibt bis zum Ergebnis von Runde 4 der Favorit.

### Runde 4: spaCy + bge-m3 (nur Chunking)
- **Hypothese:** Der satzbasierte spaCy-Splitter erzeugt inhaltlich geschlossene Chunks. Im Vortest hatte er das beste MRR (0,42).
  Erwartet wird ein höherer Context Recall und eine höhere Precision als bei Fixed und Recursive, vor allem bei Fließtext-Fragen
  (Ursachenanalyse, Ad-hoc-Inhalte). Bei Tabellenwerten ist ein Nachteil möglich, weil spaCy Tabellenzeilen schlecht als Sätze erkennt.
- **Änderung:** Chunking `recursive` → `spacy` (1000/250, Collection `vw_spacy_1000_250_bge-m3`), sonst identisch.
