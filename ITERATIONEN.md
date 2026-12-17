# Iterationsprotokoll: Optimierung der RAG-Pipeline

Ziel: Die Pipeline Runde für Runde nachvollziehbar verbessern und jede Änderung mit Daten aus dem
Benchmark gegen das Golden Dataset (v1.3, 30 Fragen) begründen. Geplant waren zunächst 10 Iterationen;
die Serie wurde danach auf 20 Runden erweitert (siehe Rundenplan).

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
| 5 | + Tool `vergleich` | Teilsuchen je Zeitraum/Quelle | gemäß Schwachstellen |
| 6–7 | + Tool `periode` | Zeitbezüge auflösen | gemäß Schwachstellen |
| 8 | + Tool `glossar` | Fachbegriffe übersetzen | Fachjargon/Abkürzung besser |
| 9 | + Tool `rechner` | exakte Arithmetik | Berechnung besser |
| 10 | + Tool `rueckfrage` | Nachfragen bei Mehrdeutigkeit | Verhalten besser |
| 11 | Hybrid-Suche (BM25 + Vektor) | Retrieval | exakte Begriffe und Zahlen finden |
| 12 | Reranker (Top 50 → 10) | Retrieval | Goldseiten knapp außerhalb der Top 10 |
| 13 | Reranker ohne Hybrid-Suche | BM25 aus | Braucht der Reranker die BM25-Kandidaten? |
| 14 | Anzahl Chunks k | nur k | mehr Kontext |
| 15 | Chatverlauf | Folgefragen mit Kontext | Folgefrage beantwortbar |
| 16 | `periode` als Metadatenfilter | gefilterte Teilsuche im passenden Bericht | richtiger Bericht bei Zeitbezug |
| 17 | Chunk-Überschriften | Bericht, Jahr, Abschnitt vor jedem Chunk (neu indexieren) | Kennzahlentabellen auffindbar |
| 18 | Auflistungs-Tool | alle Dokumente eines Typs/Jahres | Aufzählungsfragen |
| 19 | Contextual Retrieval | LLM-Kontextsatz je zahlenlastigem Chunk (≥ 15 % Ziffern, neu indexieren) | Kennzahlentabellen auffindbar |
| 20 | Modellwechsel: `gpt-oss-120b` über die Cerebras-API | nur Modell | Antwortqualität |
| 21 | + RePrompter (nur Vortest) | – | – | – | – | – | – | – | verworfen ohne Benchmark (Vortests: Goldseiten 37 → 34–38, Fakten-Recall 0,68 → 0,57–0,64) |
| (22a) | Wiederholung Endkonfiguration 1/2 | 0,45 | 0,55 | 0,73 | 2,79 | 2,63 | 77 % | 15 s | Schwankungsmessung |
| (22b) | Wiederholung Endkonfiguration 2/2 | 0,45 | 0,55 | 0,78 | 2,73 | 2,80 | 80 % | 15 s | Schwankungsmessung |
| 21 | RePrompter (Anfrage für die Suche umformulieren) | Suchanfrage | mehr Goldseiten bei unscharfen Fragen |
| 22 | Wiederholung der Endkonfiguration (2 Läufe) | nichts | Absicherung gegen Rauschen |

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
| 4 | spacy_bge-m3_k10 | 0,26 | 0,25 | 0,59 | 1,99 | 1,77 | 53 % | 89 s | verworfen (Fakten-Recall −0,11) → Basis ab Runde 5: Fixed + bge-m3 |
| 5 | + Tool vergleich | 0,32 | 0,27 | 0,65 | 2,14 | 1,97 | 60 % | 100 s | behalten (Retrieval +0,05, Prognoseverlauf +0,75) |
| 6 | + Tool periode (Hinweis + Suchzusatz) | 0,31 | 0,28 | 0,64 | 2,21 | 2,17 | 63 % | 102 s | zurückgenommen (Fakten-Recall −0,10) |
| 7 | + Tool periode (nur Hinweis) | 0,32 | 0,26 | 0,64 | 2,18 | 2,10 | 60 % | 95 s | behalten (Korrektheit-Tendenz, kein Schaden) |
| 8 | + Tool glossar (Definitionen + 3 Zusatz-Chunks) | 0,31 | 0,31 | 0,56 | 2,08 | 2,00 | 33 % | 114 s | nach Daten kein Gewinn (Verhalten −27 pp), bleibt auf Nutzerentscheid an |
| 9 | + Tool rechner (glossar an) | 0,31 | 0,31 | 0,55 | 1,96 | 1,83 | 27 % | 120 s | vorläufig zurückgenommen (kein Gewinn, Zielkategorie −0,25) |
| 10 | + Tool rueckfrage (glossar an, rechner aus) | 0,31 | 0,31 | 0,58 | 2,08 | 1,97 | 30 % | 98 s | behalten (Zielfrage 1,75 → 3,00, kein Schaden) |
| 11 | Hybrid-Suche (Basis Runde 7 + rueckfrage) | 0,36 | 0,24 | 0,63 | 2,36 | 2,30 | 53 % | 90 s | vorläufig behalten (höchste Judge-Note, aber Fakten-Recall −0,08; Ausnahme, siehe Details) |
| 12 | + Reranker bge-reranker-v2-m3 | 0,45 | 0,50 | 0,62 | 2,46 | 2,47 | 67 % | 88 s | behalten (Recall +0,26, Fakten-Recall +0,18, nichts schlechter) |
| 13 | Reranker ohne Hybrid-Suche | 0,43 | 0,49 | 0,66 | 2,39 | 2,40 | 57 % | 100 s | Hybrid-Suche aus (im Rauschen, einfachere Pipeline) |
| 14 | k = 15 (Basis Runde 12) | 0,43 | 0,52 | 0,68 | 2,43 | 2,47 | 63 % | 117 s | verworfen (Antworten gleich, 29 s langsamer) → k bleibt 10 |
| 15 | + Chatverlauf | 0,46 | 0,50 | 0,63 | 2,48 | 2,47 | 57 % | 95 s | behalten (M08 1,25 → 4,00, Rest unberührt) |
| 16 | + `periode` als Metadatenfilter | 0,48 | 0,51 | 0,68 | 2,47 | 2,53 | 63 % | 104 s | behalten (Goldseiten 29 → 32, kein Rückschritt) |
| 17 | + Chunk-Überschriften | 0,46 | 0,52 | 0,67 | 2,53 | 2,47 | 73 % | 100 s | behalten (Fakten-Recall +0,06, kein Rückschritt) |
| 18 | + Auflistungs-Tool | 0,45 | 0,55 | 0,71 | 2,59 | 2,57 | 73 % | 104 s | behalten (K06 2,25 → 3,25, Goldseiten 30 → 37) |
| 19 | + Contextual Retrieval (Kontextsatz je Zahlen-Chunk) | 0,44 | 0,53 | 0,73 | 2,68 | 2,57 | 70 % | 116 s | verworfen (Fakten-Recall −0,06, über 2 SE; Goldseiten 37 → 37) |
| 20 | Modellwechsel `gpt-oss-120b` (Cerebras, Basis Runde 18) | 0,46 | 0,55 | 0,74 | 2,66 | 2,57 | 73 % | 14 s | behalten (Vollständigkeit +0,33, Antwortzeit 104 → 14 s, sonst im Rauschen) |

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
- **Lauf:** `runs/2026-12-10_203101_spacy_bge-m3_k10`
- **Ergebnis (Runde 2 → 4):** Context Precision 0,26 → 0,26 · Recall 0,21 → 0,25 (+0,04) · Recall Fakten 0,45 → 0,35
  (−0,11, über der Schwelle) · Semantic Similarity 0,63 → 0,59 · Judge gesamt 2,18 → 1,99 (−0,18; gegenüber dem Mittel
  aus Runde 2 und Wiederholung −0,11) · Korrektheit 2,03 → 1,77 (−0,27, knapp unter der Schwelle) · Verhalten 60 % → 53 % · Ø 96 → 89 s.
  Wie bei Recursive: Die exakte Belegseite wird etwas öfter getroffen, die Chunks mit den Pflichtzahlen aber seltener
  (E01, E12, E15, K02 verlieren ihre Zahlen-Chunks). Satzbasiertes Chunking zerlegt Kennzahlentabellen, die im extrahierten
  PDF-Text ohne Satzzeichen stehen. Das bestätigt den Verdacht aus der Hypothese.
  Das bessere MRR im Vortest beruhte auf nur 6 Fragen und maß Seitentreffer, nicht Zahlentreffer.
- **Entscheidung:** nicht übernommen. **Konfigurationsvergleich Runden 1–4:** Fixed + bge-m3 ist die beste Kombination
  (höchster Fakten-Recall 0,45, höchste Judge-Note). Recursive und spaCy liegen beim Judge im Rauschen, verlieren aber
  beim Fakten-Recall über der Schwelle. Ab Runde 5 geht es mit **Fixed + bge-m3, k = 10** weiter.

### Hebelanalyse vor Runde 5 (Basis: Runde 2 + Wiederholung, Fixed + bge-m3)
Hebel = Summe der fehlenden Judge-Punkte bis zur Note 4 über alle betroffenen Fragen (Mittel beider Läufe).

| Erwartetes Tool | Fragen | Ø Judge | Fakten-Recall | Hebel |
|---|---|---|---|---|
| vergleich | 8 | 1,45 | 0,31 | **20,4** |
| rechner | 7 | 1,84 | 0,41 | 15,1 |
| periode | 4 | 1,47 | 0,00 | 10,1 |
| glossar | 4 | 2,03 | 0,25 | 7,9 |
| rueckfrage | 1 | 1,88 | 0,00 | 2,1 |

| Prüfdimension (Top 6) | Fragen | Ø Judge | Hebel |
|---|---|---|---|
| Multi-Hop | 9 | 1,85 | 19,4 |
| Berechnung | 8 | 2,05 | 15,6 |
| Fachjargon/Abkürzung | 6 | 2,04 | 11,8 |
| Prognoseverlauf | 4 | 1,44 | 10,3 |
| Mehrdeutigkeit | 6 | 2,31 | 10,1 |
| Zeitbezug relativ | 3 | 1,46 | 7,6 |

### Runde 5: Tool `vergleich` (Teilsuchen je Zeitraum/Quelle mit Metadatenfilter)
- **Adressierte Schwachstelle:** größter Hebel bei Tool `vergleich` (20,4) und Prüfdimension Multi-Hop (19,4).
  Eine einzige Vektorsuche mit k = 10 findet bei Fragen über mehrere Zeiträume oder Dokumente meist nur eine Seite
  des Vergleichs. Bei K01, K02, K03 und K05 fehlen Ursprungsprognose oder Ist-Wert ganz.
- **Hypothese:** Teilsuchen je Zeitraum (Filter auf das Berichtsjahr) bzw. entlang der Prognosekette (Geschäftsbericht
  Vorjahr → Ad-hoc/Zwischenbericht → Geschäftsbericht) bringen beide Seiten des Vergleichs in den Kontext.
  Erwartet werden ein höherer Fakten-Recall und bessere Korrektheit/Vollständigkeit bei Vergleich, Prognoseverlauf und
  Multi-Hop. Fragen ohne Vergleich bleiben unverändert, weil das Tool dort nicht auslöst.
- **Änderung:** `config.FEATURES["vergleich"] = True`. Das Tool (`tools.vergleich`) erkennt drei Modi
  (Prognose / Zeitraum / Quelle) und plant Teilsuchen mit ChromaDB-Filtern (`year`, `doc_type`).
  `rag.retrieve_multi` mischt Originalsuche und Teilsuchen im Reißverschluss, k bleibt 10.
- **Lauf:** `runs/2026-12-10_211648_fixed_bge-m3_k10` (E03-Judge per `eval.fill_judge` nachgeholt)
- **Ergebnis (Basis = Mittel Runde 2 + Wiederholung → Runde 5):** Context Precision 0,27 → 0,32 (+0,055) ·
  Recall 0,22 → 0,27 (+0,05), beides über der Schwelle ± 0,03 · Fakten-Recall 0,45 → 0,46 · Semantic Similarity 0,63 → 0,65 ·
  Judge gesamt 2,10 → 2,14 (+0,04, im Rauschen) · Korrektheit 1,97 → 1,97 · Belegtreue 2,37 → 2,47 · Verhalten 55 % → 60 % · Ø 98 → 100 s.
  Das Tool löste bei 9 Fragen aus (5 × Zeitraum, 3 × Prognose, 1 × Quelle), nur bei Fragen mit Vergleichsbezug.
  Bei diesen 9 Fragen stieg die Judge-Note im Mittel von 1,54 auf 1,89 (+0,35).
  Je Prüfdimension: Prognoseverlauf +0,75 (2,19, K03 1,25 → 3,00, K05 1,50 → 2,25), Vorläufig vs. final +0,62,
  Multi-Hop +0,21. Bei K02 verdrängen die gefilterten Teilsuchen allerdings Chunks mit Pflichtzahlen (Fakten-Recall 0,71 → 0,14),
  weil die Prognosekette 4 Teilsuchen auf k = 10 Plätze verteilt.
- **Entscheidung:** behalten. Retrieval-Precision und -Recall steigen über der Schwelle, die Zielkategorien (Prognoseverlauf,
  Vorläufig vs. final) verbessern sich deutlich, und kein Gesamtwert wird über der Schwelle schlechter.
  Die Gesamtnote bewegt sich kaum, weil das Tool nur bei 9 von 30 Fragen greift.

### Runde 6: Tool `periode` (Zeitbezüge auflösen)
- **Ursachenanalyse statt reinem Hebel:** Nach Hebel wäre `rechner` dran (13,5). Die Judge-Begründungen der Basisläufe und
  von Runde 5 zeigen bei den Berechnungsfragen aber keinen einzigen Rechenfehler. Falsch sind die Eingangszahlen:
  falscher Zeitraum (E07: 9M statt Geschäftsjahr), Prognose als Ist ausgegeben (K02), Segment- statt Konzernwerte (K01),
  Einheitenfehler (M06). Ein Rechner würde daran nichts ändern. Der häufigste Fehler ist der falsche oder nicht aufgelöste
  Zeitraum. Dazu kommt die Prüfdimension „Zeitbezug relativ“ (Fakten-Recall 0,00, Judge 1,83), deren Fragen
  („dieses Jahr“, „im Januar“, „laufendes Jahr“) ohne Datum gar nicht auflösbar sind. Tool `periode` hat einen Hebel von 9,0,
  wirkt aber über die Prüfdimensionen Zeitbezug, Zeitbezug relativ und Vergleich auf mehr Fragen.
- **Hypothese:** Ein deterministischer Zeitbezug-Parser löst relative und unscharfe Angaben bezogen auf das heutige Datum auf
  („Ende 22“ → Stichtag 31.12.2022, „Mitte 2024“ → H1 2024, „dieses Jahr“ → GJ 2026, „im Januar“ → Januar 2026,
  Q4 = GJ − 9M) und nennt den passenden Bericht. Die Suchanfrage wird um den Zeitraum ergänzt, dem Modell gehen die
  Auflösungen als Hinweise zu. Erwartet werden ein höherer Fakten-Recall und bessere Korrektheit bei Zeitbezug relativ und
  Zeitbezug. Weniger Verwechslungen von Teil- und Gesamtjahr sollten auch Berechnung und Vergleich zugutekommen.
- **Änderung:** `config.FEATURES["periode"] = True` (`tools.periode`): Suchanfrage = Originalfrage + erweiterte Frage
  (Zeitraum-Zusatz), Reißverschluss-Mischung. Im Prompt steht ein Block „Hinweise zur Frage“. Der Systemprompt bleibt unverändert.
  Die Auflösung „heute“ nutzt im Benchmark das Dataset-Datum (10.12.2026), im Chat das Tagesdatum.
- **Lauf:** `runs/2026-12-10_220938_fixed_bge-m3_k10` (E10-Judge nachgeholt)
- **Ergebnis (Runde 5 → 6):** Judge gesamt 2,14 → 2,21 (+0,07, im Rauschen) · Korrektheit 1,97 → 2,17 (+0,20, Tendenz:
  über 1 SE, unter der Schwelle 0,30) · Vollständigkeit 1,80 → 1,93 · Context Recall 0,27 → 0,28 ·
  **Fakten-Recall 0,46 → 0,36 (−0,10, über der Schwelle)** · Verhalten 60 % → 63 % · Ø 100 → 102 s.
  Die Prompt-Hinweise wirken: Zeitbezug relativ +0,33 (Korrektheit +0,67, E05 1,50 → 2,50), Mehrere Teilfragen +0,33,
  Fachjargon +0,38. Der Zeitraum-Zusatz in der Suchanfrage schadet dagegen. Die zweite, erweiterte Suchanfrage teilt sich
  die k = 10 Plätze mit der Originalfrage und verdrängt deren Treffer auf den Rängen 7–10. Bei E01 (GB 2021 S. 346) und
  E12 sind das genau die Chunks mit den Pflichtzahlen. Folge: Tabellenwert −0,58, Berechnung −0,53 (E12 3,50 → 1,50).
- **Entscheidung:** zurückgenommen (Circle Back). Der Fakten-Recall sinkt über der Schwelle, der Korrektheitsgewinn bleibt
  unter der Schwelle. Die Daten trennen aber zwei Effekte: Die Hinweise helfen, der Suchzusatz schadet.

### Runde 7: Tool `periode` nur als Prompt-Hinweis (Circle Back zu Runde 6)
- **Adressierte Schwachstelle:** wie Runde 6 (falsch oder nicht aufgelöster Zeitraum, Zeitbezug relativ). Der in Runde 6
  gemessene Schaden kam aber vom Suchzusatz.
- **Hypothese:** Ohne Zeitraum-Zusatz in der Suche bleibt das Retrieval identisch zu Runde 5 (Fakten-Recall ≈ 0,46).
  Die aufgelösten Zeitbezüge im Prompt behalten den Korrektheitsgewinn aus Runde 6 (Ziel: Korrektheit ≥ +0,2 gegenüber Runde 5,
  keine Kennzahl über der Schwelle schlechter).
- **Änderung:** gegenüber Runde 5: `FEATURES["periode"] = True` mit `PERIODE_SUCHZUSATZ = False`. Das Tool liefert nur noch
  den Block „Hinweise zur Frage“; die Suchanfragen sind dieselben wie in Runde 5. (`vergleich` nutzte die Jahreserkennung
  von `periode` schon vorher intern.)
- **Lauf:** `runs/2026-12-10_230212_fixed_bge-m3_k10`
- **Ergebnis (Runde 5 → 7):** Retrieval wie erwartet unverändert (Precision 0,32, Recall 0,26, Fakten-Recall 0,46 → 0,46) ·
  Judge gesamt 2,14 → 2,18 (+0,03) · Korrektheit 1,97 → 2,10 (+0,13) · Vollständigkeit 1,80 → 1,87 · Belegtreue 2,47 → 2,40 ·
  Verhalten 60 % → 60 % · Ø 100 → 95 s. Je Prüfdimension: Fachjargon +0,46 (Korrektheit +0,50), Zeitbezug relativ +0,25
  (E05 1,50 → 2,50, zum zweiten Mal nach Runde 6), Vergleich +0,17. Gefallen sind Vorläufig vs. final −0,67 und
  Falsche Prämisse −1,25 (M07, K03), jeweils mit 2–3 Fragen. K03 lag schon in Runde 2 bei 1,25, die 3,00 aus Runde 5 war ein Ausreißer.
  Auffällig ist M09 („Dividende fürs GJ 26“), in Runde 6 und 7 jeweils 2,75 → 1,75. Der Hinweis „Quelle Geschäftsbericht 2026“
  verweist auf einen Bericht, der noch nicht existiert (Folgearbeit: Hinweis nur für abgeschlossene Perioden).
- **Entscheidung:** behalten, mit schwacher Evidenz. Keine Kennzahl über der Schwelle schlechter, der Fakten-Recall-Schaden aus
  Runde 6 ist beseitigt. Die Korrektheit steigt in zwei unabhängigen Läufen gleichgerichtet (+0,20 / +0,13, Mittel +0,17,
  über 1 SE), die Zielkategorie Zeitbezug relativ verbessert sich beide Male. Ohne aufgelöstes Datum sind diese Fragen
  grundsätzlich nicht beantwortbar, das Tool ist dafür die Voraussetzung.

### Runde 8: Tool `glossar` (Fachbegriffe und Synonyme)
- **Adressierte Schwachstelle:** Fachjargon/Abkürzung. Nutzer schreiben „Marge“, „NCF“, „Headcount“ oder „Cash netto“, die Berichte
  „operative Umsatzrendite“, „Netto-Cashflow“, „Belegschaft“ oder „Nettoliquidität“. Die Suche trifft dann die falschen Seiten,
  und das Modell kennt die VW-Abgrenzung des Begriffs nicht.
- **Hypothese:** Die Fachbegriffe in einer Zusatzsuche heben den Fakten-Recall, die Definitionen im Prompt die Korrektheit bei
  Fachjargon/Abkürzung und Definition. Erwartet wird ein Plus bei Fragen mit erwartetem Tool `glossar`, sonst keine Veränderung über
  der Schwelle.
- **Änderung:** gegenüber Runde 7 nur `FEATURES["glossar"] = True` (`tools.glossar`): Definitionen im Block „Hinweise zur Frage“ und
  bis zu 3 zusätzliche Chunks aus der Suche „Frage + Fachbegriffe“. Die Chunks kommen zu den k = 10 hinzu und verdrängen nichts
  (Lehre aus Runde 6). Das Glossar ist allgemein gehalten: Vor dem Lauf wurden drei Muster entfernt, die auf Formulierungen einzelner
  Testfragen zugeschnitten waren (ein Tippfehler, eine Redewendung, eine Wortschöpfung). „Cash“ löst nur noch als eigenes Wort aus.
- **Einschränkung:** Mit den Zusatz-Chunks sieht das Modell bis zu 13 statt 10 Chunks. Ein Teil des Effekts kann aus der
  größeren Kontextmenge kommen.
- **Lauf:** `runs/2026-12-13_112257_fixed_bge-m3_k10`
- **Ergebnis (Runde 7 → 8):** Judge gesamt 2,18 → 2,08 (−0,09, im Rauschen) · Korrektheit 2,10 → 2,00 · Vollständigkeit 1,87 → 1,63 ·
  Belegtreue 2,40 → 2,23 · **Verhalten 60 % → 33 % (−27 pp, über der Schwelle)** · Semantic Similarity 0,64 → 0,56 (knapp unter der
  Schwelle) · **Context Recall 0,26 → 0,31 (+0,05, über der Schwelle)** · Fakten-Recall 0,46 → 0,47 · Ø 95 → 114 s (über der Schwelle).
- **Zielkategorie verfehlt:** Fachjargon/Abkürzung −0,38, Fragen mit erwartetem Tool `glossar` −0,44. Keine der vier `glossar`-Fragen
  gewinnt beim Fakten-Recall.
- **Ursache, soweit erkennbar:** Die Zusatzsuche trifft das Thema, aber oft das falsche Jahr (E05 fragt nach 9M 2026 und erhält Berichte
  aus 2024, E04 fragt nach H1 2024 und erhält 2023 und 2025). Goldseiten im Kontext: 17 → 19 von 68, bei bis zu 3 Chunks mehr je Frage.
  Das Modell zitiert die Zusatz-Chunks nur in 5 von 24 Fällen, denkt länger und antwortet knapper oder lehnt ab (M03). Ob die
  Definitionen allein helfen oder schaden, trennt diese Runde nicht. Ein Teil der Differenz ist Streuung: E12 verliert 1,00 Punkte,
  obwohl das Glossar dort gar nicht ausgelöst hat.
- **Kontrolle des Judges:** Weil zwischen Runde 7 und 8 drei Tage lagen und `sonnet` ein Alias ohne feste Version ist, hat der Judge die
  Antworten aus Runde 7 erneut bewertet und die aus Runde 8 ein zweites Mal (nur zur Diagnose, die Tabelle zeigt die Originalwerte).
  Runde 7: gesamt 2,18 → 2,17, Verhalten 60 % → 53 %. Runde 8: 2,08 → 2,10, 33 % → 37 %. Der Judge ist stabil. Mit gleichem
  Bewertungstag beträgt der Rückgang beim Verhalten 17 bis 20 pp statt 27 pp und liegt damit an der Schwelle, nicht klar darüber.
- **Entscheidung:** Nach den Daten wäre das Tool zurückzunehmen: kein Gewinn in der Zielkategorie, schlechteres Verhalten, längere
  Antwortzeit. **Auf Entscheidung des Nutzers bleibt es trotzdem aktiv**, weil am Ende alle Tools eingebaut sein sollen. Basis für
  Runde 9 ist damit Runde 8. Der Nachteil wird mitgeführt. Nach dem Retrieval-Block (Runde 11–12) wird eine Variante nur mit
  Definitionen (`GLOSSAR_EXTRA = 0`) getestet, also ohne Zusatz-Chunks aus falschen Jahren.

### Runde 9: Tool `rechner` (exakte Arithmetik per Function Calling)
- **Adressierte Schwachstelle:** Prüfdimension Berechnung (Judge 1,78, Hebel 17,8) und die 7 Fragen mit erwartetem Tool `rechner`
  (Judge 1,61, Hebel 16,8).
- **Hypothese:** Das Modell gibt Rechnungen an das Tool ab, statt im Denkmodus zu rechnen. Erwartet werden exakte Ergebnisse und etwas
  bessere Korrektheit bei Berechnung. Der Effekt dürfte klein sein: Die Analyse vor Runde 6 fand keinen Rechenfehler, sondern falsche
  Eingangszahlen, und die behebt ein Rechner nicht. Das Retrieval bleibt gegenüber Runde 8 unverändert.
- **Änderung:** gegenüber Runde 8 nur `FEATURES["rechner"] = True`: Function Calling mit `tools.rechner` und ein Satz im Systemprompt
  („Für jede Berechnung … rufst du das Tool auf“). Vor dem Lauf korrigiert: `0.125` wurde als Tausenderzahl gelesen, große
  Ergebnisse wurden auf 6 Stellen gekürzt. Außerdem stand in der Tool-Beschreibung ein Rechenbeispiel mit echten Konzernumsätzen aus
  dem Dataset; es wurde durch neutrale Zahlen ersetzt, damit das Modell keine Antworten vorgesagt bekommt.
- **Lauf:** `runs/2026-12-13_124343_fixed_bge-m3_k10`
- **Ergebnis (Runde 8 → 9):** Judge gesamt 2,08 → 1,96 (−0,13) · Korrektheit 2,00 → 1,83 (−0,17) · Vollständigkeit 1,63 → 1,43 (−0,20) ·
  Belegtreue 2,23 → 2,17 · Verhalten 33 % → 27 % · Semantic Similarity 0,56 → 0,55 · Ø 114 → 120 s. Alle Änderungen liegen im
  Rauschen, zeigen aber alle in dieselbe Richtung. Die Retrieval-Kennzahlen sind gleich, bei 3 Fragen (E12, M01, M03) unterscheiden
  sich hintere Treffer.
- **Zielkategorie verfehlt:** Fragen mit erwartetem Tool `rechner` −0,25 (Korrektheit −0,43), Berechnung −0,16.
- **Ursache:** Das Modell ruft den Rechner nur bei 3 Fragen auf, davon bei 2 der 7 erwarteten. Nur ein Aufruf ist sinnvoll
  (M06: 6153 / 87377 = 7,04 %, schon ohne Tool richtig). Bei E07 liest es „23“ als Wert statt als Jahr und rechnet (23 − 22,9) / 23,
  bei M01 setzt es Vorstandsvergütungen ein. Die Hypothese bestätigt sich: Der Rechner rechnet exakt, aber mit falschen
  Eingangszahlen. Die richtigen fehlen meist im Kontext.
- **Summe beider Tools (Runde 7 → 9):** Judge gesamt 2,18 → 1,96 (−0,22), Vollständigkeit −0,43 und Verhalten −33 pp (60 % → 27 %)
  liegen über der Schwelle, Korrektheit −0,27 und Semantic Similarity −0,10 knapp darunter. Antworten mit „kein Hinweis in den
  Daten“ nehmen von 7 auf 12 zu (Runde 2 bis 7: 7 bis 8). Einzeln wirkte jede Runde wie Rauschen, zusammen ist es ein Rückschritt. Das 4B-Modell
  verkraftet mehr Hinweise, Chunks und Tool-Regeln schlecht, solange das Retrieval die richtigen Seiten nicht liefert.
- **Entscheidung:** vorläufig zurückgenommen. Das Tool bleibt im Code und wird nach dem Retrieval-Block erneut getestet. Auf
  Entscheidung des Nutzers bleibt `glossar` an, `rechner` pausiert. Basis für Runde 10 ist damit Runde 8.

### Runde 10: Tool `rueckfrage` (Nachfragen statt raten)
- **Adressierte Schwachstelle:** Mehrdeutigkeit und „Rückfrage nötig“. Fehlt der Zeitraum oder die Kennzahl, antwortet das Modell
  bisher mit „kein Hinweis in den Daten“ oder wählt still eine Auslegung.
- **Hypothese:** Das Tool gibt dem Modell einen ausdrücklichen Weg zur Rückfrage. Erwartet wird erfülltes Verhalten bei der einen Frage
  mit erwarteter Rückfrage und weniger falsche Ablehnungen bei Mehrdeutigkeit. Der mögliche Gewinn im Mittelwert ist klein, weil nur
  eine Frage das Tool verlangt. Risiko: unnötige Rückfragen bei Fragen, die beantwortbar sind.
- **Änderung:** gegenüber Runde 8 nur `FEATURES["rueckfrage"] = True`: Function Calling mit dem Tool `rueckfrage` und ein Satz im
  Systemprompt. Ruft das Modell das Tool auf, ist die Rückfrage die Antwort.
- **Lauf:** `runs/2026-12-13_135350_fixed_bge-m3_k10`
- **Ergebnis (Runde 8 → 10):** Judge gesamt 2,08 → 2,08 · Korrektheit 2,00 → 1,97 · Vollständigkeit 1,63 → 1,50 · Belegtreue 2,23 → 2,23 ·
  Verhalten 33 % → 30 % · Semantic Similarity 0,56 → 0,58 · Ø 114 → 98 s. Alles im Rauschen, Retrieval-Kennzahlen unverändert.
- **Zielfrage erreicht:** E13 („Wie war eigentlich die Marge?“) 1,75 → 3,00, Verhalten erfüllt. Das Modell fragt nach dem Zeitraum,
  allerdings nicht nach der Art der Marge. Das ist eine einzelne Frage in einem Lauf, also ein Hinweis und kein Beleg.
- **Treffsicherheit:** 4 Rückfragen, 1 davon verlangt. Die anderen drei (E07, M03, M08) waren laut Dataset unnötig. Sie ersetzen aber nur
  Ablehnungen: Alle drei Fragen hatten in Runde 8 „kein Hinweis in den Daten“ geliefert. Eine richtige Antwort ging durch das
  Tool nicht verloren. M08 ist eine Folgefrage, deren Chatverlauf die Pipeline noch nicht nutzt (`chatverlauf` ist aus).
- **Entscheidung:** behalten. Die Zielkategorie verbessert sich, keine Kennzahl wird über der Schwelle schlechter.
- **Zwischenbilanz Tool-Block (Runde 5–10):** Aktiv sind `vergleich`, `periode`, `glossar` und `rueckfrage`, `rechner` pausiert. Gegenüber
  Runde 7 bleiben Vollständigkeit (−0,37) und Verhalten (60 % → 30 %) über der Schwelle schlechter. Der Einbruch begann mit `glossar`
  in Runde 8 und zeigt sich in allen drei Läufen mit dem Tool (33 %, 27 %, 30 %). Das spricht gegen eine reine Zufallsschwankung.
  `glossar` bleibt auf Nutzerentscheid aktiv, der Test ohne Zusatz-Chunks ist nach Runde 12 vorgesehen.

### Runde 11: Hybrid-Suche (Vektorsuche + BM25)
- **Basis:** Auf Entscheidung des Nutzers gilt ab hier die Konfiguration aus Runde 7 (`vergleich`, `periode`) plus `rueckfrage` aus
  Runde 10. `glossar` und `rechner` sind pausiert.
- **Adressierte Schwachstelle:** Das Retrieval. 43 von 68 Goldseiten fehlen schon in den Top 50 der Vektorsuche (nur Originalfrage).
- **Hypothese:** BM25 findet exakte Begriffe, Zahlen und Jahrgänge, die das Embedding verwischt. Erwartet werden höherer Context Recall und
  Fakten-Recall und dadurch weniger falsche Ablehnungen.
- **Änderung:** `config.HYBRID = True` (`hybrid.py`). Jede Suchanfrage, auch die Teilsuchen von `vergleich` mit ihren Filtern, holt je
  50 Kandidaten aus Vektorsuche und BM25 und mischt sie per Reciprocal Rank Fusion (Standardwert 60, nicht auf das Dataset abgestimmt).
  BM25 sieht zusätzlich Dokumenttyp und Berichtsjahr, weil beides nicht im Chunk-Text steht.
- **Einschränkung:** Runde 7 plus `rueckfrage` wurde nie allein gemessen. Der Vergleich mit Runde 7 ist beim Retrieval eindeutig, weil
  `rueckfrage` die Suche nicht berührt. Bei den Antworten enthält er auch den Effekt von `rueckfrage`.
- **Vortest (nur Suche, vor dem Lauf):** Goldseiten in den Top 10: 17 → 14 von 68. Das spricht gegen die Hypothese. Die Parameter
  bleiben trotzdem auf den Standardwerten, damit nicht auf das Dataset optimiert wird. Korrigiert wurde nur ein Fehler (Q1 und H1
  wurden in zwei Teile zerlegt).
- **Lauf:** `runs/2026-12-13_150821_fixed_bge-m3_k10`
- **Ergebnis (Runde 7 → 11):** Judge gesamt 2,18 → 2,36 (+0,18, knapp unter der Schwelle 0,20) · Korrektheit 2,10 → 2,30 (+0,20) ·
  Vollständigkeit 1,87 → 1,87 · Belegtreue 2,40 → 2,70 (+0,30) · Verhalten 60 % → 53 % · **Context Precision 0,32 → 0,36 (+0,04, über
  der Schwelle)** · Context Recall 0,26 → 0,24 · **Fakten-Recall 0,46 → 0,38 (−0,08, über der Schwelle)** · Ø 95 → 90 s.
- **Hypothese nur teilweise bestätigt:** Der Recall steigt nicht, die Goldseiten in den Top 10 gehen von 17 auf 14 zurück. Trotzdem werden
  die Antworten tendenziell besser.
- **Wo es hilft:** bei Fragen mit eindeutigen Suchwörtern wie „Ad-hoc“, „Q1“, „Januar“. E08 (1,25 → 3,75) und E11 (1,25 → 3,75)
  erreichen erstmals ihre Goldseite, dazu M03 (+1,25) und K06 (+1,00).
- **Wo es schadet:** bei Fachjargon (−0,42), etwa „Marge“ in E05 (2,50 → 1,25). Diese Wörter stehen so nicht im Bericht, BM25 liefert dann
  unpassende Treffer, die gute Vektortreffer verdrängen. K04 und M09 verlieren so ihre Goldseite.
- **Fakten-Recall mit Vorsicht:** Bei E01 und E12 fällt er von 1,00 auf 0,00, obwohl die Antworten richtig bleiben (3,25 und 3,75). Bei E01 war
  der frühere Treffer eine zufällig gleiche Zahl aus einem anderen Zusammenhang.
- **Technischer Ausfall:** Bei E04 brach Ollama die Generierung ab, weil sich das Modell in einer Wiederholung verfing. Die leere Antwort
  zählt mit 1,00 und wurde nicht wiederholt, weil ein gezielter zweiter Versuch das Ergebnis schönen würde.
- **Ohne E04** (29 Fragen) beträgt der Zuwachs 2,18 → 2,41 (+0,22) und läge über der Schwelle.
- **Entscheidung:** vorläufig behalten, **als bewusste Ausnahme von der eigenen Regel**. Streng genommen wäre die Änderung zurückzunehmen:
  Der Judge-Zuwachs ist nur eine Tendenz, und der Fakten-Recall sinkt über der Schwelle. Runde 3 wurde aus diesem Grund verworfen.
  Für die Ausnahme sprechen zwei Punkte. Der Fakten-Recall misst bei E01 und E12 keinen echten Verlust. Und Runde 12 braucht den
  größeren Kandidatenpool: Unter den je 50 Kandidaten beider Suchen sind 33 Goldseiten, bei der Vektorsuche allein 24. Bringt der
  Reranker die verlorenen Goldseiten nicht zurück, wird die Hybrid-Suche zurückgenommen.

### Runde 12: Reranker (`bge-reranker-v2-m3`)
- **Adressierte Schwachstelle:** Die richtige Seite ist oft unter den Kandidaten, aber nicht in den Top 10. Unter den je 50 Treffern von
  Vektorsuche und BM25 sind 33 Goldseiten, in den Top 10 der Hybrid-Suche nur 14.
- **Hypothese:** Ein Cross-Encoder liest Frage und Chunk gemeinsam und erkennt die passenden Kandidaten besser als die Rangmischung.
  Erwartet werden deutlich höherer Context Recall und Fakten-Recall, bessere Korrektheit und weniger falsche Ablehnungen. Dabei soll er
  auch die Goldseiten zurückholen, die Runde 11 verloren hat (Bedingung dafür, dass die Hybrid-Suche bleibt).
- **Änderung:** gegenüber Runde 11 nur `config.RERANK = True` (`rerank.py`). Je Suchanfrage werden alle Kandidaten (bis zu 100) neu bewertet
  und die besten 10 übernommen, das gilt auch für die Teilsuchen von `vergleich`. k bleibt 10, alle Modellwerte sind Standard.
- **Vortest (nur Suche, vor dem Lauf):** Goldseiten in den Top 10: Vektor 17, Hybrid 14, **Hybrid + Reranker 29** von 68. Die Suche dauert
  im Mittel 3,7 statt 0,4 s je Frage.
- **Lauf:** `runs/2026-12-13_161758_fixed_bge-m3_k10`
- **Ergebnis (Runde 11 → 12):** **Context Precision 0,36 → 0,45 (+0,09) · Context Recall 0,24 → 0,50 (+0,26) · Fakten-Recall 0,38 → 0,56
  (+0,18)**, alle drei deutlich über der Schwelle · Judge gesamt 2,36 → 2,46 (+0,10, im Rauschen) · Korrektheit 2,30 → 2,47 (+0,17, Tendenz) ·
  Vollständigkeit 1,87 → 2,00 · Belegtreue 2,70 → 2,63 · Verhalten 53 % → 67 % · Semantic Similarity 0,63 → 0,62 · Ø 90 → 88 s.
  Goldseiten in den Top 10: 14 → 29 von 68.
- **Retrieval-Block zusammen (Runde 7 → 12):** Judge gesamt 2,18 → 2,46 (+0,28) und Korrektheit 2,10 → 2,47 (+0,37) liegen über den
  Schwellen. Streng mit der Streuung genau dieser beiden Läufe gerechnet (± 0,32 und ± 0,43) reicht es knapp nicht für einen Beleg.
  `rueckfrage` ist in diesem Vergleich mit enthalten.
- **Wo es hilft:** Ursachenanalyse (+0,75), Fragen mit erwartetem Tool `rechner` (+0,54), Berechnung (+0,47). M01 nennt jetzt den richtigen
  Rückgang und rechnet den Anteil der zwei größten Posten richtig aus, ganz ohne Rechner. Das stützt die Diagnose aus Runde 9:
  Es fehlten die Zahlen, nicht das Rechnen. Ablehnungen mit „kein Hinweis in den Daten“ gehen von 7 (plus ein Ausfall) auf 5 zurück.
- **Wo es nicht reicht:** Bei K02, K04 und M09 sind die Goldseiten jetzt teilweise da, das Modell nutzt sie aber nicht richtig. K02 hält die
  Ist-Werte 2023 für die Prognose 2024. Die Grenze verschiebt sich damit von der Suche zum Sprachmodell. M05 (−1,25), M03 (−1,25) und
  K06 (−1,00) fallen zurück. M08 scheitert weiter am nicht genutzten Chatverlauf.
- **Braucht es die Hybrid-Suche noch?** Nachtest ohne LLM, Goldseiten in den Top 10: Reranker mit 50 oder 100 Vektor-Kandidaten je 27, mit
  Hybrid-Kandidaten 29 von 68. Den Sprung macht der Reranker, BM25 steuert nur zwei Seiten bei. Die Bedingung aus Runde 11 ist erfüllt:
  Die dort verlorenen Goldseiten (K03, K04, M09) sind zurück. Die Hybrid-Suche bleibt, ihr Beitrag ist aber klein.
- **Entscheidung:** behalten. Stärkste Verbesserung des Retrievals seit dem Wechsel auf bge-m3, kein Wert über der Schwelle schlechter.

### Runde 13: Reranker ohne Hybrid-Suche (Ablation)
- **Anlass:** Auf Wunsch des Nutzers wird geprüft, ob die Hybrid-Suche neben dem Reranker noch nötig ist. Der Rundenplan verschiebt sich
  dadurch um eins (k jetzt Runde 14, Modellwechsel 15, Wiederholung 16).
- **Hypothese:** Den Sprung in Runde 12 macht der Reranker. Im Nachtest ohne LLM kam er mit Vektor-Kandidaten allein auf 27 statt 29
  Goldseiten in den Top 10. Erwartet wird ein Ergebnis wie in Runde 12 im Rauschen. Dann ist die einfachere Pipeline ohne BM25
  vorzuziehen: eine Abhängigkeit weniger, ein Index weniger im Speicher, weniger Fachjargon-Fehltreffer.
- **Änderung:** gegenüber Runde 12 nur `config.HYBRID = False`. Der Reranker sortiert die 50 besten Treffer der Vektorsuche (je Suchanfrage,
  auch in den Teilsuchen von `vergleich`) und übernimmt die besten 10.
- **Lauf:** `runs/2026-12-15_095933_fixed_bge-m3_k10`
- **Ergebnis (Runde 12 → 13):** Context Precision 0,45 → 0,43 · Context Recall 0,50 → 0,49 · Fakten-Recall 0,56 → 0,54 (alle unter der
  Schwelle) · Judge gesamt 2,46 → 2,39 (−0,07) · Korrektheit 2,47 → 2,40 · Vollständigkeit 2,00 → 1,80 (−0,20, unter der Schwelle 0,25) ·
  Belegtreue 2,63 → 2,63 · Verhalten 67 % → 57 % · Semantic Similarity 0,62 → 0,66 · Ø 88 → 100 s (Median 78 s). Goldseiten in den Top 10:
  29 → 27, wie im Nachtest vorhergesagt.
- **Einordnung:** Keine Kennzahl ändert sich über der Schwelle, die Hypothese ist bestätigt. Fast alle Werte zeigen aber leicht in
  Richtung Runde 12. Gemessen an der Streuung genau dieser beiden Läufe ist der Rückgang bei der Vollständigkeit (−0,20 ± 0,18)
  knapp auffällig. Die BM25-Kandidaten bringen also vermutlich einen kleinen Vorteil, der mit 30 Fragen nicht sicher messbar ist.
  Bei den Fragen selbst sind die Unterschiede verstreut (E13 löst diesmal keine Rückfrage aus, 2,75 → 1,75, K03 2,75 → 2,00,
  M03 2,00 → 2,50), ein klares Muster gibt es nicht.
- **Entscheidung:** Hybrid-Suche aus, wie vor dem Lauf festgelegt: Bei gleichem Ergebnis gewinnt die einfachere Pipeline (kein BM25-Index im
  Speicher, keine zusätzliche Abhängigkeit). `hybrid.py` bleibt im Code und lässt sich mit `config.HYBRID` wieder einschalten.
  Gegenüber Runde 7 liegt der Stand bei Judge +0,22 und Korrektheit +0,30, beides an der Schwelle.
- **Korrektur nach Diskussion mit dem Nutzer: Hybrid-Suche bleibt an.** Die Regel „bei Gleichstand gewinnt die einfachere Pipeline“ setzt einen
  echten Gleichstand voraus, und den gibt es hier nicht. (1) Die Suche ist deterministisch, sie liefert bei gleicher Frage immer dieselben Treffer. Ihr Vorteil von 29 gegenüber 27 Goldseiten in den Top 10 ist klein,
  aber kein Zufall. (2) Fast alle Kennzahlen zeigen in dieselbe Richtung. (3) Die Kosten spürt kein Nutzer: Die Suche dauert gleich lang
  (11,3 s mit, 10,8 s ohne), dazu kommen nur ein Index im Speicher und ein kleines Paket. Die längere Gesamtzeit in Runde 13 kommt vom LLM, das
  unterschiedlich lange denkt. Ziel ist die beste, nicht die kleinste Pipeline. Ein Ergebnis im Rauschen heißt nicht automatisch,
  dass beide Varianten gleich gut sind. Basis für Runde 14 ist damit Runde 12.

### Runde 14: Anzahl Chunks k = 15 statt 10
- **Adressierte Schwachstelle:** Multi-Hop- und Prognosefragen brauchen bis zu 8 Quellseiten. Mit k = 10 und den Teilsuchen von `vergleich`
  bleibt für jede Seite wenig Platz (K06: 0 von 8, K02: 3 von 5).
- **Hypothese:** Nach dem Reranker sind auch die Plätze 11–15 meist relevant. Mehr Kontext sollte Vollständigkeit und Fakten-Recall heben.
  Risiko: Das 4B-Modell verarbeitet längeren Kontext schlechter und denkt länger.
- **Änderung:** gegenüber Runde 12 nur k = 15 (`--k 15`). Alles andere ist gleich, auch Hybrid-Suche und Reranker.
- **Vortest (nur Suche):** Goldseiten im Kontext 29 → 31 von 68 (E02, K04). 50 % mehr Kontext bringt also nur 2 Goldseiten mehr.
  Erwartet wird deshalb ein kleiner Effekt.
- **Lauf:** `runs/2026-12-15_112805_fixed_bge-m3_k15`
- **Ergebnis (Runde 12 → 14):** **Fakten-Recall 0,56 → 0,62 (+0,06, über der Schwelle)** · Context Recall 0,50 → 0,52 · Context Precision
  0,45 → 0,43 · Semantic Similarity 0,62 → 0,68 · Judge gesamt 2,46 → 2,43 (−0,03) · Korrektheit 2,47 → 2,47 · Vollständigkeit 2,00 → 1,87 ·
  Verhalten 67 % → 63 % · **Ø 88 → 117 s (+29 s, über der Schwelle)**. Goldseiten im Kontext 29 → 31. Das Modell denkt im Mittel 29 % länger.
- **Einordnung:** Mehr Fakten kommen im Kontext an, aber nicht in den Antworten. Die Judge-Noten der einzelnen Fragen schwanken stark in
  beide Richtungen (M03 +1,50, K01 +0,75 gegen E12 −2,25 mit einer unnötigen Rückfrage, M04 −1,75), im Mittel bleibt nichts übrig.
  Wie in Runde 9 ist das 4B-Modell der Engpass: Es verwertet zusätzlichen Kontext nicht.
- **Entscheidung:** verworfen, k bleibt 10. Die Antwortqualität ändert sich nicht, die Antwortzeit steigt über der Schwelle. Mit einem
  stärkeren Modell (Runde 15) kann sich das umkehren, k = 15 wird dann erneut geprüft.

### Zwischenanalyse nach Runde 14: Wo fehlen die Goldseiten?
Mit Runde 12 liegen 29 von 68 Goldseiten im Kontext, bei 19 von 30 Fragen mindestens eine. 35 der 68 Goldseiten gehören zu nur 6 komplexen
Fragen (K06 allein 8). Die fehlenden Seiten fallen in fünf Gruppen, daraus ergeben sich die Runden 15–18 (auf Entscheidung des Nutzers vor
dem Modellwechsel):

| Ursache | Fragen | Runde |
|---|---|---|
| Folgefrage ohne Verlauf | M08 | 15 Chatverlauf |
| richtiger Zeitraum, falscher Bericht | E04, E05, E07, E13, M05, K05 | 16 `periode` als Metadatenfilter |
| Kennzahlenübersicht (S. 2) als reine Zahlentabelle | E01, K01, M07 | 17 Chunk-Überschriften |
| Aufzählung über viele Dokumente | K06, Teile von K04 | 18 Auflistungs-Tool |
| Umgangssprache, Tippfehler | E09, E04 | nach dem Modellwechsel (Frage umformulieren) |

Unabhängig davon nutzt das Modell vorhandene Goldseiten oft falsch (K02, K04, M09) und verwertet zusätzlichen Kontext nicht (Runde 9, 14).
Das adressiert erst der Modellwechsel.

### Runde 15: Chatverlauf
- **Adressierte Schwachstelle:** Folgefragen. M08 („Und im Jahr davor?“) ist ohne den vorherigen Dialog nicht verständlich. Die Pipeline
  ignoriert den Verlauf bisher, das Modell fragt zurück oder lehnt ab.
- **Hypothese:** Mit dem Verlauf versteht die Pipeline die Folgefrage, in der Suche wie in der Antwort. Erwartet wird eine richtige Antwort
  bei M08. Die anderen 29 Fragen haben keinen Verlauf und bleiben unberührt, der Gesamteffekt ist also klein (höchstens etwa +0,1).
  Für den Chat in `app.py` ist der Effekt größer, weil Nutzer dort ständig nachfragen.
- **Änderung:** gegenüber Runde 12 nur `FEATURES["chatverlauf"] = True`. Die letzte Nutzerfrage wird der Suchanfrage vorangestellt, und der
  Verlauf geht als Dialog an das Modell. Vortest M08: Die Pipeline erkennt 2023 und antwortet „322,3 Mrd. €“ mit Beleg.
- **Lauf:** `runs/2026-12-15_123510_fixed_bge-m3_k10`
- **Ergebnis (Runde 12 → 15):** Judge gesamt 2,46 → 2,48 · Korrektheit 2,47 → 2,47 · Vollständigkeit 2,00 → 1,90 · Belegtreue 2,63 → 2,73 ·
  Verhalten 67 % → 57 % · Fakten-Recall 0,56 → 0,59 · Ø 88 → 95 s. Alles im Rauschen, wie erwartet.
- **Zielfrage erreicht:** M08 („Und im Jahr davor?“) 1,25 → 4,00 mit „322,3 Mrd. € [7]“, laut Judge voll erfüllt.
- **Nebenbefund zur Streuung des LLM:** Bei den anderen 29 Fragen sind die Treffer identisch mit Runde 12, und trotzdem schwanken einzelne
  Noten stark (E12 3,75 → 1,50 mit einer unnötigen Rückfrage, M04 3,75 → 2,00, dafür E13 +1,00). Das ist allein die Zufallsstreuung von
  `qwen3:4b` bei Temperatur 0,6. Sie erklärt, warum sich Effekte unter etwa ±0,2 mit 30 Fragen nicht sicher messen lassen.
- **Entscheidung:** behalten. Die Zielfrage ist gelöst, sonst ändert sich nichts. Im Chat (`app.py`) ist das die wichtigste Verbesserung
  für Folgefragen.

### Runde 16: `periode` als Metadatenfilter
- **Adressierte Schwachstelle:** richtiger Zeitraum, falscher Bericht. Bei „Marge nach 9 Monaten dieses Jahr?“ (E05) oder „Mitte 2024“ (E04)
  findet die Suche ähnliche Passagen aus anderen Jahrgängen.
- **Hypothese:** Eine zusätzliche Suche nur im passenden Bericht bringt dessen Seiten in die Auswahl des Rerankers. In Runde 6 hat der
  Zeitraum als Textzusatz Treffer verdrängt. Diesmal kommen die gefilterten Treffer nur als weitere Kandidaten in denselben Pool, der
  Reranker entscheidet. Erwartet werden mehr Goldseiten bei Fragen mit genau einem Zeitraum, ohne Verlust bei den übrigen.
- **Änderung:** gegenüber Runde 15 nur `config.PERIODE_FILTER = True` (`tools.berichtsfilter`). Für jede Frage, die `periode` erkennt und
  `vergleich` nicht übernimmt, gilt folgende Zuordnung: Geschäftsjahr → Geschäftsbericht des Jahres, Q1/H1/9M → Zwischenberichte des Jahres,
  Q4 → beides, Monat → alle Dokumente des Jahres. Nennt die Frage einen Dokumenttyp („Ad-hoc“, „Zwischenbericht“), gilt dieser. Je Filter
  kommen 50 Vektor- und 50 BM25-Kandidaten hinzu. Betroffen sind 18 Fragen.
- **Nebenkorrektur:** Bei Folgefragen ohne `vergleich` suchte die Pipeline bisher mit der Originalfrage statt mit der um den Verlauf
  ergänzten Frage. In Runde 15 betraf das keine Frage (M08 läuft über `vergleich`), es ist jetzt behoben.
- **Vortest (nur Suche):** Goldseiten in den Top 10: 29 → 32 von 68, alle drei neu bei K06 („alle Ad-hocs 2022“). Bei E04 und E05 ist der
  passende Bericht jetzt unter den Kandidaten, der Reranker wählt die Goldseite aber trotzdem nicht. Erwartet wird ein kleiner Effekt.
- **Lauf:** `runs/2026-12-15_132940_fixed_bge-m3_k10`
- **Ergebnis (Runde 15 → 16):** Context Precision 0,46 → 0,48 · Context Recall 0,50 → 0,51 · Fakten-Recall 0,59 → 0,62 · Semantic Similarity
  0,63 → 0,68 · Judge gesamt 2,48 → 2,47 · Korrektheit 2,47 → 2,53 · Vollständigkeit 1,90 → 1,93 · Verhalten 57 % → 63 % · Ø 95 → 104 s
  (+9 s, innerhalb der Schwelle). Goldseiten im Kontext 29 → 32, wie im Vortest. Alle Unterschiede bei den Antworten liegen im Rauschen.
- **Einordnung:** Der Effekt sitzt fast ganz bei K06 („alle Ad-hocs 2022“): 3 statt 0 Goldseiten, Fakten-Recall 0 → 0,38, Judge 1,50 → 2,00.
  Bei E04 und E05 bleibt die Goldseite draußen, obwohl der richtige Bericht jetzt unter den Kandidaten ist. Der Reranker hält andere Seiten
  für passender, das zielt auf Runde 17 (Kopfzeilen). Anders als der Textzusatz in Runde 6 verdrängt der Filter nichts.
- **Entscheidung:** behalten. Kleiner, aber gezielter Gewinn ohne Rückschritt; die Mehrzeit liegt innerhalb der Schwelle.

### Runde 17: Chunk-Überschriften
- **Adressierte Schwachstelle:** Chunks wissen nicht, woher sie stammen. Die Kennzahlenübersicht (S. 2) ist eine reine Zahlentabelle; Jahr,
  Bericht und Titel stehen oft in einem anderen Chunk. Fünf Geschäftsberichte haben fast dieselbe Tabelle und sind am Text nicht unterscheidbar.
  Bei E04 und E05 lag der richtige Bericht in Runde 16 unter den Kandidaten, der Reranker wählte trotzdem andere Seiten.
- **Hypothese:** Eine Kopfzeile mit Herkunft vor jedem Chunk gibt Embedding, BM25 und Reranker die fehlende Information. Erwartet werden
  mehr Goldseiten bei Fragen mit Jahres- oder Berichtsbezug (Kennzahlentabellen, E01, K01, M07, E04, E05), ohne Verlust bei den übrigen.
- **Änderung:** gegenüber Runde 16 nur `config.CHUNK_HEADERS = True`, also die neue Collection `vw_fixed_1000_250_bge-m3_hdr`
  (`python ingest.py --strategy fixed --embedding bge-m3 --reuse-chunks --headers`, 8 Minuten). Gleiche 17.757 Chunks, davor z. B.
  `[Volkswagen AG · Geschäftsbericht 2021 (Geschäftsjahr 2021) · Seite 2 · Abschnitt: Wesentliche Zahlen]`. Die Kopfzeile entsteht ohne LLM
  aus Dateiname, Metadaten und – nur bei den Geschäftsberichten – den PDF-Lesezeichen. Sie geht auch an das Modell mit.
  Eine LLM-generierte Variante (Contextual Retrieval) ist als optionale Runde vorgemerkt.
- **Vortest (nur Suche):** Goldseiten in den Top 10: 32 → 29 von 68, also zunächst ein Rückgang.
- **Lauf:** `runs/2026-12-15_153837_fixed_bge-m3_k10`
- **Ergebnis (Runde 16 → 17):** **Fakten-Recall 0,62 → 0,68 (+0,06, über der Schwelle)** · Context Precision 0,48 → 0,46 · Context Recall
  0,51 → 0,52 · Semantic Similarity 0,68 → 0,67 · **Judge gesamt 2,47 → 2,53** (bester Wert der Serie) · Korrektheit 2,53 → 2,47 ·
  Vollständigkeit 1,93 → 2,07 (Tendenz, zwischen 1 und 2 SE) · Belegtreue 2,70 → 2,77 · Verhalten 63 % → 73 % · Ø 104 → 100 s.
  Goldseiten im Kontext 32 → 30. Kein Wert verschlechtert sich über seiner Schwelle.
- **Einordnung:** Die Goldseiten-Kennzahl und der Fakten-Recall laufen hier auseinander. Bei K06 („alle Ad-hocs 2022“) liegen nur noch 1 statt
  3 Goldseiten im Kontext, der Fakten-Recall steigt aber von 0,38 auf 0,88: Die Kopfzeile trägt Datum und Titel jeder Ad-hoc, damit finden
  sich andere Seiten mit denselben Fakten. Ähnlich E09 („Dies“, Tippfehler): 0 → 1 Goldseite, Judge 1,25 → 3,25. Die Kopfzeile allein löst
  aber das Tabellenproblem nicht: Bei E01 und M07 bleibt die Kennzahlenübersicht (S. 2) draußen. Statt anderer Jahrgänge kommen jetzt
  andere Seiten des richtigen Geschäftsberichts, weil alle Chunks eines Berichts dieselbe Kopfzeile tragen.
- **Entscheidung:** behalten. Fakten-Recall steigt über der Schwelle, die Antwortwerte liegen alle gleich oder besser, nichts verschlechtert
  sich über der Schwelle. Für das Tabellenproblem bleibt Contextual Retrieval (LLM-Kontext je Tabellenseite) die vorgemerkte Option.

### Runde 18: Auflistungs-Tool
- **Adressierte Schwachstelle:** Aufzählungsfragen über Dokumente („alle Ad-hocs aus 2022“). Ähnlichkeitssuche liefert die ähnlichsten
  Chunks, nicht die vollständige Menge der Dokumente; in Runde 17 lag nur 1 von 8 Goldseiten bei K06 im Kontext.
- **Hypothese:** Fragt der Nutzer nach allen Dokumenten eines Typs (und Jahres), holt ein Tool sie vollständig über die Metadaten, wie ein
  Dokumentenverzeichnis. Erwartet: K06 mit allen 8 Ad-hocs vollständig, sonst keine Veränderung (das Tool greift nur bei Aufzählungswort
  plus genau einem genannten Dokumenttyp).
- **Änderung:** gegenüber Runde 17 nur `FEATURES["auflistung"] = True` (`tools.auflistung`, `rag.auflisten`). Je Dokument kommt der erste
  Chunk (Seite 1: Titel, Datum, Kernaussage) vor die Suchtreffer, höchstens 15 Dokumente, dazu ein Hinweis an das Modell mit der Anzahl.
- **Vortest:** Im Dataset greift das Tool nur bei K06, dort 8 Dokumente und 8 von 8 Goldseiten (vorher 1).
- **Lauf:** `runs/2026-12-17_110629_fixed_bge-m3_k10`
- **Ergebnis (Runde 17 → 18):** Judge gesamt 2,53 → **2,59** (bester Wert der Serie) · Korrektheit 2,47 → 2,57 · Vollständigkeit 2,07 → 2,07 ·
  Belegtreue 2,77 → 2,83 · Verhalten 73 % → 73 % · Context Recall 0,52 → 0,55 · Context Precision 0,46 → 0,45 · Semantic Similarity
  0,67 → 0,71 · Ø 100 → 104 s. **Goldseiten im Kontext 30 → 37.** Kein Wert verschlechtert sich über seiner Schwelle.
- **Zielfrage:** K06 nennt alle 8 Ad-hocs 2022 mit Datum und Quelle (Goldseiten 1 → 8, Fakten-Recall 1,0), Judge 2,25 → 3,25. Abzug gibt
  es noch für Details, die nicht auf Seite 1 stehen (Nachfolger von Diess, Preisspanne), und für Sätze, die Titel kopieren.
- **Entscheidung:** behalten. Gezielter Gewinn bei der Aufzählungsfrage, ohne Wirkung auf die übrigen 29 Fragen.

### Runde 19: Contextual Retrieval (Kontextsatz je Zahlen-Chunk)
- **Adressierte Schwachstelle:** Kennzahlentabellen. Ein Tabellen-Chunk besteht fast nur aus Zahlen und Zeilenresten; Kopfzeile und
  Abschnittstitel (Runde 17) sagen nur, *wo* er steht, nicht *was* er enthält. Fragen nach einer Kennzahl finden diese Seiten deshalb
  schlecht (E01, M07 fehlen weiterhin, Goldseiten 37 von 68).
- **Hypothese:** Ein kurzer Satz, der beschreibt, welche Kennzahlen, Konzernbereiche und Zeiträume der Chunk enthält (ohne Zahlenwerte),
  gibt Embedding, BM25 und Reranker die fehlenden Begriffe. Erwartet: mehr Goldseiten und höherer Fakten-Recall bei Kennzahlenfragen,
  keine Wirkung auf Text-Chunks.
- **Änderung:** gegenüber Runde 18 nur `config.CHUNK_CONTEXT = True`, also die neue Collection `vw_fixed_1000_250_bge-m3_hdr_ctx`
  (`python ingest.py --strategy fixed --embedding bge-m3 --reuse-chunks --headers --context data/kontexte.jsonl`). Gleiche 17.757 Chunks;
  bei den 1.414 Chunks mit mindestens 15 % Ziffern (812 Seiten) steht nach der Kopfzeile eine Zeile `Kontext: …`.
- **Erzeugung der Kontexte:** `contextual.py` (Prompt `PROMPT`: 1–2 Sätze, höchstens 50 Wörter, keine Zahlenwerte; das Modell sieht die
  ganze Seite und den Chunk). Für diese Arbeit einmalig von einer Claude-Code-Session (Claude Opus 5.5) geschrieben, aus Kosten- und
  Zeitgründen; im Mittel 21,5 Wörter, höchstens 36. Im Code ist derselbe Schritt auch über die Cerebras-API angelegt
  (`python contextual.py api --model …`), geschätzt rund 0,40 $ für alle 1.414 Chunks; dieser Weg ist noch nicht gelaufen.
- **Lauf:** `runs/2026-12-17_175507_fixed_bge-m3_k10`
- **Ergebnis (Runde 18 → 19):** **Fakten-Recall 0,68 → 0,62 (−0,06, Standardfehler 0,026, also über 2 SE)** · Context Recall 0,55 → 0,53 ·
  Context Precision 0,45 → 0,44 · Semantic Similarity 0,71 → 0,73 · Judge gesamt 2,59 → 2,68 (im Rauschen, Schwelle ±0,20) ·
  Korrektheit 2,57 → 2,57 · Vollständigkeit 2,07 → 2,20 · Belegtreue 2,83 → 2,93 · Verhalten 73 % → 70 % · Ø 104 → 116 s.
  **Goldseiten im Kontext 37 → 37.** 34 der 300 Treffer tragen eine Kontextzeile.
- **Einordnung:** Die Zielschwäche bleibt: Bei E01 und M07 kommt die Kennzahlenübersicht weiterhin nicht in den Kontext. Stattdessen
  verdrängen Chunks mit Kontextzeile ihre Nachbarn ohne Kontextzeile. Bei K02 liegt dieselbe Seite (Geschäftsbericht 2024, S. 136) im
  Kontext, aber der Chunk mit Kontextzeile statt des Nachbar-Chunks, der die Prognosewerte enthält (Fakten 4 → 1 von 7). Bei E08 schieben
  sich Tabellen-Chunks aus Zwischenberichten vor die Pressemitteilung mit der gesuchten Rendite. Weil nur zahlenlastige Chunks einen Satz
  bekommen, entsteht ein Ungleichgewicht zugunsten der Tabellen, auch wo der Fließtext die Antwort trägt.
- **Entscheidung:** verworfen, `CHUNK_CONTEXT = False`. Der Fakten-Recall fällt über der Schwelle, die Goldseiten steigen nicht, die
  Antwortwerte liegen im Rauschen. Code (`contextual.py`, `ingest.py --context`) und die Kontexte (`data/kontexte.jsonl`) bleiben im Repo.

### Runde 20: Modellwechsel auf `gpt-oss-120b` (Cerebras-API)
- **Adressierte Schwachstelle:** Antwortqualität bei gefundenem Kontext. In Runde 18 lagen bei vielen Fragen die Belege im Kontext, das
  4B-Modell hat sie aber falsch gelesen, unvollständig wiedergegeben oder falsch verrechnet (z. B. Einheiten, Multi-Hop, Prognoseverlauf).
- **Hypothese:** Ein deutlich größeres Modell (120 Mrd. Parameter, Mixture of Experts) liest Tabellen und verknüpft mehrere Quellen
  zuverlässiger. Erwartet: Korrektheit und Vollständigkeit steigen deutlich, vor allem bei Multi-Hop, Berechnung und Prognoseverlauf. Das
  Retrieval bleibt identisch (gleiche Treffer, gleiche Retrieval-Kennzahlen). Die Antwortzeit sinkt, weil Cerebras sehr schnell generiert.
- **Änderung:** gegenüber Runde 18 nur `config.LLM_PROVIDER = "cerebras"` (Modell `gpt-oss-120b`, OpenAI-kompatible API). Systemprompt,
  Tools, Retrieval und Judge bleiben gleich. Modellbedingt anders: Sampling nach Empfehlung für gpt-oss (Temperatur 1,0, top_p 1,0 statt
  der Qwen3-Werte), Denktiefe `reasoning_effort = medium`. gpt-oss zitiert im eigenen Format `【2†L1-L4】`; die Pipeline vereinheitlicht das
  beim Streaming auf `[2]`, damit Quellenangaben und Belegtreue vergleichbar bleiben. Größe und Modellfamilie ändern sich gleichzeitig,
  eine Verbesserung ist also dem Modell insgesamt zuzuschreiben.
- **Kosten:** 0,35 $ je Mio. Eingabe- und 0,75 $ je Mio. Ausgabe-Token. Vortest: rund 3.300–3.900 Eingabe- und 200–2.700 Ausgabe-Token je
  Frage, für 30 Fragen also grob 0,05–0,10 $. Der Verbrauch wird je Antwort in `answers.jsonl` (`usage`) mitgeschrieben.- **Lauf:** `runs/2026-12-17_190456_fixed_bge-m3_k10`
- **Ergebnis (Runde 18 → 20):** Judge gesamt 2,59 → 2,66 (Δ +0,07, SE 0,16, im Rauschen) · Korrektheit 2,57 → 2,57 ·
  **Vollständigkeit 2,07 → 2,40** (+0,33 über der Schwelle, 1,5 SE, also Tendenz) · Belegtreue 2,83 → 2,70 (im Rauschen) · Verhalten
  73 % → 73 % · Semantic Similarity 0,71 → 0,74 · **Ø Antwortzeit 104 → 14 s**. Retrieval unverändert (Treffer bei 29 von 30 Fragen
  identisch, Fakten-Recall 0,68, Goldseiten 37). Verbrauch: 110.558 Eingabe- und 29.247 Ausgabe-Token, also **rund 0,06 $ für den Lauf**.
- **Einordnung:** Die Hypothese bestätigt sich nur teilweise. Das große Modell antwortet ausführlicher und strukturierter, die Gesamtnote
  bleibt aber im Rauschen, weil die Schwankung je Frage groß ist. Deutlich besser: M09 1,50 → 3,75, M06 2,25 → 3,75, K03 1,50 → 2,50,
  E10 2,00 → 3,00, M04 2,50 → 3,25. Deutlich schlechter: M08 (Folgefrage „Und im Jahr davor?“) 4,00 → 1,50, weil das Modell den Wert in
  Quelle [4] übersieht und „kein Hinweis“ antwortet; E13 („Wie war die Marge?“) 3,50 → 2,00, weil es statt einer Rückfrage eine lange
  Tabelle aller Margen liefert. Die Korrektheit stagniert, weil sie vor allem am Retrieval hängt: Wo die Goldseite fehlt, hilft auch das
  größere Modell nicht.
- **Entscheidung:** behalten. Kein Wert verschlechtert sich über seiner Schwelle, die Vollständigkeit steigt über der Schwelle, und die
  Antwortzeit sinkt um den Faktor 7 bei Kosten von wenigen Cent je Lauf. Die lokale Variante bleibt über `LLM_PROVIDER = "ollama"` erhalten.

### Runde 21: RePrompter (Suchanfrage in Berichtssprache, Cloud-Modell)
- **Adressierte Schwachstelle:** Nutzerfragen sind umgangssprachlich, abgekürzt oder unvollständig („NCF Auto 2024“, „Nachsteuerergebnis“,
  Folgefragen). Die Berichte verwenden Fachbegriffe und ausgeschriebene Zeiträume. Diese Lücke verhindert, dass Goldseiten in den Pool kommen.
- **Hypothese:** Das Cloud-Modell (`gpt-oss-120b`) schreibt die Frage vor der Suche so um, wie die Stelle im Bericht formuliert wäre
  (Fachbegriffe, Zeitraum, Folgefrage aufgelöst, Namen unverändert). Die Umformulierung liefert zusätzliche Kandidaten; der Reranker bewertet
  weiter mit der Nutzerfrage. Erwartet: mehr Goldseiten und höherer Fakten-Recall bei Fachjargon und Folgefragen. Allgemeiner Ansatz statt
  des festen Glossars aus Runde 8.
- **Änderung:** gegenüber Runde 20 nur `FEATURES["reprompter"] = True` (`rag.reprompt`, Prompt `REPROMPT`, `reasoning_effort = low`,
  JSON-Ausgabe). Ein zusätzlicher API-Aufruf je Frage.
- **Vortest (nur Suche, 30 Fragen):** Variante A – Umformulierung ersetzt die Suchanfrage und steuert den Reranker: Goldseiten 37 → 38,
  Fakten-Recall 0,68 → 0,63 (Namen gingen verloren, z. B. E09 „Dies“, E11). Variante B – Umformulierung nur als zusätzliche Kandidaten,
  Namen ausdrücklich übernehmen: Goldseiten 37 → 37, Fakten-Recall 0,68 → 0,64 (E01 und K04 verlieren Chunks, weil der größere Pool die
  Reranker-Auswahl verschiebt). Einzelne Umformulierungen erfinden Zeiträume (E10: 2024 → 2026).
- **Nachbesserung (allgemein, nicht fragespezifisch):** Nutzerfrage bleibt immer Teil der Suchanfrage (Frage + Umformulierung), Prompt verlangt
  Namen/Zahlen wörtlich zu übernehmen und keine Zeiträume zu erfinden, `reasoning_effort` low → medium, Temperatur 1,0 → 0.
- **Vortest 2:** Reranker mit Frage + Umformulierung: Goldseiten 37 → 34, Fakten-Recall 0,68 → 0,57. Reranker nur mit der Frage: Goldseiten
  37 → 36, Fakten-Recall 0,68 → 0,61. Die Zeiträume stimmen jetzt, aber die Regel „Tippfehler korrigieren“ macht aus „Dies“ (Diess)
  „Daimler“, und die Fachbegriffe ziehen Kandidaten aus anderen Berichten in den Pool, die der Reranker dann vorzieht.
- **Entscheidung:** verworfen ohne Benchmark-Lauf. Alle drei Varianten liegen im Vortest bei Goldseiten und Fakten-Recall gleich oder
  schlechter. Hybrid-Suche und Reranker gleichen Umgangssprache bereits weitgehend aus; zusätzliche Formulierungen bringen vor allem
  Kandidaten aus anderen Berichten in den Pool (dasselbe Muster wie Runde 6 und 8). Weiteres Nachschärfen des Prompts am Dataset wäre eine
  fragespezifische Optimierung. Der Code bleibt mit `FEATURES["reprompter"] = False` erhalten. Endkonfiguration ist damit Runde 20.

### Runde 22: Wiederholung der Endkonfiguration (2 Bestätigungsläufe)
- **Zweck:** Absicherung gegen Rauschen. Endkonfiguration = Runde 20 (Fixed + bge-m3 mit Kopfzeilen, Hybrid-Suche + Reranker, k = 10,
  Tools periode/vergleich/auflistung/rueckfrage, Chatverlauf, `gpt-oss-120b` über Cerebras). Keine Änderung am Code.
- **Läufe:** `runs/2026-12-17_190456_fixed_bge-m3_k10` (Runde 20), `runs/2026-12-17_201749_fixed_bge-m3_k10`,
  `runs/2026-12-17_202547_fixed_bge-m3_k10`

| Kennzahl | Runde 20 | Wdh. 1 | Wdh. 2 | Mittel | Spanne |
|---|---|---|---|---|---|
| Judge gesamt | 2,66 | 2,79 | 2,73 | **2,73** | 0,13 |
| Korrektheit | 2,57 | 2,63 | 2,80 | 2,67 | 0,23 |
| Vollständigkeit | 2,40 | 2,47 | 2,33 | 2,40 | 0,13 |
| Belegtreue | 2,70 | 3,00 | 2,77 | 2,82 | 0,30 |
| Verhalten erfüllt | 73 % | 77 % | 80 % | 77 % | 7 pp |
| Context Recall / Fakten-Recall | 0,55 / 0,68 | 0,55 / 0,68 | 0,55 / 0,68 | 0,55 / 0,68 | 0 |
| Goldseiten im Kontext (von 68) | 37 | 37 | 37 | 37 | 0 |
| Semantic Similarity | 0,74 | 0,73 | 0,78 | 0,75 | 0,05 |
| Ø Antwortzeit | 14 s | 15 s | 15 s | 15 s | 1 s |
| Kosten Cerebras je Lauf | 0,061 $ | 0,059 $ | 0,058 $ | 0,059 $ | – |

- **Einordnung:** Das Retrieval ist vollständig reproduzierbar (Goldseiten, Recall und Fakten-Recall identisch). Die Antwortwerte schwanken
  innerhalb der bekannten Schwellen (Judge-Spanne 0,13 bei Schwelle ±0,20, Korrektheit 0,23 bei ±0,30). Die Rückschritte aus Runde 20 bei
  M08 (1,50 → 4,00 / 4,00) und E13 (2,00 → 3,75 / 3,75) waren Zufall: In beiden Wiederholungen sind die Antworten wieder richtig. Über drei
  Läufe liegt die Endkonfiguration bei Judge 2,73 und Korrektheit 2,67, gegenüber Runde 18 (lokales qwen3:4b) bei 2,59 und 2,57 und der
  Baseline (Runde 1) bei 1,73 und 1,37.
- **Entscheidung:** Endkonfiguration bestätigt.

