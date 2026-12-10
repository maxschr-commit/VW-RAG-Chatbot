# RAG-Chatbot Volkswagen AG

Prototyp eines RAG-Chatbots über Geschäftsberichte, Zwischenberichte, Ad-hoc-Mitteilungen und
Ergebnis-Pressemitteilungen der Volkswagen AG (2021–2026). Grundlage ist das Vorlesungs-Notebook
`RAG_Example_Full_Process.ipynb`. Die Pipeline daraus ist in Module aufgeteilt und um ein einfaches Frontend ergänzt.

| Datei | Aufgabe |
|---|---|
| `config.py` | Pfade, Chunking-Parameter, Modell- und Retrieval-Einstellungen |
| `ingest.py` | PDFs laden → chunken (spacy / fixed / recursive) → ChromaDB |
| `embeddings.py` | Embedding-Funktionen (`minilm`, `bge-m3`) |
| `compare_retrieval.py` | Schneller Retrieval-Vergleich zwischen Collections |
| `rag.py` | Retrieval + Prompt mit nummerierten Quellen + Generierung über Ollama |
| `app.py` | Gradio-Frontend: Chat, Quellenanzeige, Wahl von Collection und k |
| `References/` | Wissenskorpus, siehe `References/QUELLEN.md` |

## Einrichtung (Windows, einmalig)

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m spacy download de_core_news_sm
ollama pull qwen3:4b
ollama pull paraphrase-multilingual   # nur für die Metrik Semantic Similarity
```

## Nutzung

```powershell
# 1. Vektordatenbank aufbauen (je Chunking-Strategie x Embedding eine Collection)
ollama pull bge-m3
.\.venv\Scripts\python ingest.py --strategy spacy                       # Standard: bge-m3
.\.venv\Scripts\python ingest.py --strategy fixed recursive            # mehrere Strategien in einem Lauf
.\.venv\Scripts\python ingest.py --strategy spacy --embedding minilm    # Baseline wie im Notebook
#    --reuse-chunks: Chunks aus vorhandener Collection derselben Strategie übernehmen
#    (nur Embedding wechseln, spart ca. 12 min Laden + Chunking)

# Retrieval-Vergleich aller Collections (Hit@3, Hit@10, MRR auf 6 Testfragen)
.\.venv\Scripts\python compare_retrieval.py

# 2. Frontend starten -> http://localhost:7860
.\.venv\Scripts\python app.py
```

Ollama muss laufen. Das Frontend hat zwei Tabs: **Chat** (Chunking-Strategie und Embedding umschaltbar)
und **Benchmark (Admin)** für die automatisierte Auswertung, siehe unten.

## Hinweise

- **LLM:** `qwen3:4b` über lokales Ollama. Das ist die Thinking-Variante, deren Denkmodus sich nicht abschalten lässt.
  Der Denkprozess wird getrennt empfangen und nicht angezeigt. Das Kontextfenster ist auf 16k Tokens gesetzt (`NUM_CTX`).
- **Embeddings:** Standard ist `bge-m3`, ein mehrsprachiges Modell über Ollama, das in Paketen à 32 Texte angefragt wird.
  Die Baseline aus dem Notebook ist `all-MiniLM-L6-v2` (`--embedding minilm`). Das Modell steht in den Collection-Metadaten,
  und `rag.py` nimmt beim Abfragen automatisch das passende.
  Erster Vergleich (6 Testfragen, k = 10, MRR): spaCy+MiniLM 0,00 · spaCy+bge-m3 0,42 · Recursive+bge-m3 0,37 · Fixed+bge-m3 0,29.
- **PDFs:** Die VW-Berichte sind AES-verschlüsselt. Das Paket `cryptography` ist deshalb Pflicht.
  Einzelne Seiten, an denen pypdf scheitert, werden beim Ingest übersprungen und im Log aufgeführt.
- Im Frontend werden Chunking-Strategie und Embedding-Modell per Auswahl umgeschaltet; fehlt eine Kombination, zeigt es den passenden ingest-Befehl.

## Golden Dataset

- `golden_dataset.json`: 30 Fragen aus Controller-Sicht (15 einfach, 9 mittel, 6 komplex), jeweils mit Musterlösung,
  Pflichtinhalten (`key_facts`) und Belegstellen (Datei, PDF-Seite, gedruckte Seite, Abschnitt, wörtliches Zitat).
  Alle vier Quellentypen werden benötigt: Geschäftsberichte, Zwischenberichte, Pressemitteilungen und Ad-hoc-Mitteilungen.
  Die Fragen sind realistisch formuliert, mit Abkürzungen, Tippfehlern, fehlendem Kontext und bewusst mehrdeutigen Fällen.
  `question_formal` enthält jeweils die saubere Fassung, etwa für einen Robustheitsvergleich.
- `GOLDEN_DATASET.md`: Lesefassung zum Gegenchecken, erzeugt mit `python golden_to_md.py`.
  Nach Änderungen am JSON muss dieses Skript neu laufen.
- Jede Frage hat Prüfdimensionen (`test_focus`), etwa Tabellenwert, Zeitbezug, Multi-Hop, Berechnung, nicht beantwortbar,
  falsche Prämisse oder Folgefrage. Jede Dimension ist einer Pipeline-Komponente zugeordnet, sodass sich Schwachstellen je Dimension auswerten lassen.
- `expected_tools` / `optional_tools` beschreiben die Tool-Aufrufe eines späteren agentischen Chatbots
  (`retrieval`, `rechner`, `vergleich`, `periode`, `glossar`, `rueckfrage`). In der Pipeline ist das noch nicht umgesetzt.

## Evaluation (Tab „Benchmark (Admin)“)

Ablauf: Dataset laden (Standard oder eigenes JSON) → Fragen auswählen (leer = alle) → Chunking, Embedding, k
und Notiz zur Iteration setzen → **Benchmark starten**. Ergebnisse erscheinen unter „Ergebnisse“ und lassen sich
als Excel-Report plus Rohdaten herunterladen. „Läufe vergleichen“ zeigt die Deltas zwischen zwei Iterationen
(gesamt, je Schwierigkeit, Prüfdimension, Quellentyp oder erwartetem Tool).

| Metrik | Ebene | Messung |
|---|---|---|
| Context Precision | Retrieval | Average Precision über die Top-k: Stehen relevante Chunks oben? Relevant = Belegseite des Golden Datasets oder enthält einen zahlenhaltigen Pflichtinhalt |
| Context Recall | Retrieval | Anteil der Belegseiten unter den Top-k (Zusatz: Anteil der Pflichtinhalte im Kontext, da Kennzahlen oft auf mehreren Seiten stehen) |
| Semantic Similarity | Gesamtprozess | Kosinus-Ähnlichkeit Antwort ↔ Musterlösung mit `paraphrase-multilingual` (Sentence-BERT), bewusst nicht das Retrieval-Embedding |
| LLM-as-a-Judge | Gesamtprozess | Claude Sonnet über die Claude Code CLI (`claude -p`, ohne Tools, mit JSON-Schema), referenzgeleitet, Skala 1–4 für Korrektheit, Vollständigkeit, Belegtreue, Struktur/Prägnanz, mit Begründung |
| Verhaltens-Check | Gesamtprozess | Gefordertes Verhalten (Antwort / Ablehnung / Rückfrage / Prämisse korrigieren / Teilantwort): Judge-Urteil, sonst Heuristik |
| Antwortzeit | Gesamtprozess | Gesamt sowie getrennt nach Retrieval, Denkphase (bis zum ersten Antwort-Token) und Antwort |

- **Code:** `eval/` (runner, metrics, judge, models, report), Oberfläche in `benchmark_ui.py`. `rag.py` wird nur aufgerufen, nicht verändert.
- **Phasen und GPU:** 1. Generierung (`qwen3:4b` + Retrieval-Embedding) → 2. Metriken (nur `paraphrase-multilingual`)
  → 3. Judge (Cloud, keine GPU). Vor jeder Phase wird alles entladen, was nicht gebraucht wird, nach dem Lauf alles.
  Hinweis: Bei 6 GB VRAM passen `qwen3:4b` (16k Kontext) und `bge-m3` nicht gleichzeitig; Ollama tauscht sie je Frage,
  die Ladezeit steckt deshalb in der gemessenen Antwortzeit (wie im Chat auch).
- **Ablage:** je Lauf ein Ordner `runs/<datum>_<chunking>_<embedding>_k<k>/` mit `manifest.json` (komplette Konfiguration
  inkl. Hash des Systemprompts = Iterationsdoku), `dataset_snapshot.json`, `answers.jsonl` (Antworten, Kontexte, Zeiten),
  `scores.jsonl` (Metriken, Judge-Begründungen), `report.xlsx` und die Kennzahlen als CSV (`kennzahlen_*.csv`: gesamt,
  je Schwierigkeit, Prüfdimension, Quellentyp, Tool und Frage). `runs/kennzahlen_alle_laeufe.csv` enthält eine Zeile je Lauf
  (Iterationsreihe). CSV-Format: Semikolon, Dezimalkomma, UTF-8 mit BOM, öffnet sich direkt in deutschem Excel.
- **Ohne Frontend:** `python run_benchmark.py --strategy fixed --embedding minilm --note "…"`, außerdem `--rescore` und `--compare`.
- **Neu bewerten** rechnet Metriken und Judge auf gespeicherten Antworten neu, ohne erneut zu generieren
  (z. B. nach einem Abbruch oder wenn das Abo-Kontingent des Judges erschöpft war).
- **Baseline-Eigenschaften:** Wie im Chat bekommt das Modell keinen Chatverlauf (Folgefrage M08) und kein aktuelles Datum
  (relative Zeitangaben). Das ist bewusst so, damit diese Schwachstellen in der Baseline messbar sind.
- **Judge-Kosten:** Die CLI läuft über das Claude-Abo und zählt aufs Nutzungskontingent; ein voller Lauf (30 Fragen) sind grob
  200–300 Tsd. Tokens. Der Judge ist für alle Iterationen fest (Sonnet), damit die Läufe vergleichbar bleiben.
  Ist das Kontingent erschöpft, bleiben die übrigen Metriken erhalten und der Judge lässt sich mit „Neu bewerten“ nachholen.
