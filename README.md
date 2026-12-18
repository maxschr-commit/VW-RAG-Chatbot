# RAG-Chatbot Volkswagen AG

Ein agentischer RAG-Chatbot beantwortet Fragen zu den Finanzberichten der Volkswagen AG aus den Jahren 2021 bis 2026.
Die Quellen sind Geschäftsberichte, Zwischenberichte, Ad-hoc-Mitteilungen und Ergebnis-Pressemitteilungen.
Ausgangspunkt war das Vorlesungs-Notebook `RAG_Example_Full_Process.ipynb`. Die Pipeline daraus wurde in 22 Runden
gegen ein Golden Dataset mit 30 Fragen verbessert und jede Runde gemessen. Das Protokoll steht in [ITERATIONEN.md](ITERATIONEN.md).

## Pipeline im Endstand

```
Frage (+ Chatverlauf)
  → Tools vor der Suche:  periode (Zeitbezug → Berichtszeitraum + Metadatenfilter)
                          vergleich (eine Teilsuche je Zeitraum)  ·  auflistung (Dokumente per Metadaten)
  → Hybrid-Suche:         bge-m3-Vektoren + BM25, per RRF fusioniert (Pool 50)
  → Reranker:             bge-reranker-v2-m3 → Top 10 Chunks
  → Antwortmodell:        gpt-oss-120b über Cerebras  (alternativ lokal qwen3:4b über Ollama)
                          mit LLM-Tool rueckfrage bei nicht auflösbarer Mehrdeutigkeit
  → Antwort mit nummerierten Quellenangaben [n]
```

- **Chunking:** Fixed-Size mit 1000 Zeichen und 250 Zeichen Überlappung.
  Vor jedem Chunk steht eine Kopfzeile mit Herkunft: Bericht, Zeitraum, Seite und Abschnitt.
  Die Collection heißt `vw_fixed_1000_250_bge-m3_hdr`.
- **Ergebnis gegenüber der Baseline (Runde 1):**
  - Judge-Gesamtnote: 1,73 → 2,73 (Skala 1–4, Mittel aus 3 Läufen)
  - Korrektheit: 1,37 → 2,67
  - Verhaltens-Check: 20 % → 77 %
  - Antwortzeit: 63 s → 15 s

## Dateien

| Datei | Aufgabe |
|---|---|
| `config.py` | Zentrale Einstellungen: Pfade, Chunking, Antwortmodell (lokal oder API), Tools, Retrieval |
| `ingest.py` | PDFs laden und chunken (spaCy, Fixed oder Recursive), optional mit Kopfzeilen, dann in ChromaDB speichern |
| `embeddings.py` | Embedding-Funktionen `minilm` und `bge-m3` |
| `hybrid.py` / `rerank.py` | BM25-Stichwortsuche mit RRF-Fusion / Reranker |
| `tools.py` | Tools des Agenten: periode, vergleich, auflistung, rueckfrage (außerdem glossar und rechner, beide abgeschaltet) |
| `rag.py` | Retrieval, Prompt mit nummerierten Quellen, Tool-Schleife und Generierung über Ollama oder Cerebras |
| `app.py` | Gradio-Frontend mit Chat, Quellenanzeige und Benchmark-Tab |
| `eval/`, `benchmark_ui.py`, `run_benchmark.py` | Evaluation gegen das Golden Dataset (`python -m eval.fill_judge runs/<lauf>` holt einzelne fehlende Judge-Bewertungen nach) |
| `contextual.py`, `data/kontexte.jsonl` | Contextual Retrieval: in Runde 19 getestet, nicht im Endstand, bleibt als Option (`CHUNK_CONTEXT`) |
| `compare_retrieval.py` | Schneller Retrieval-Vergleich zwischen Collections (frühe Vortests) |
| `golden_dataset.json`, `GOLDEN_DATASET.md` | Testfragen mit Musterlösungen und Belegstellen |
| `ITERATIONEN.md`, `runs/` | Iterationsprotokoll und alle Benchmark-Läufe |
| `References/` | Wissenskorpus, siehe `References/QUELLEN.md`. Die PDFs sind nicht versioniert. |

## Einrichtung (Windows, einmalig)

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m spacy download de_core_news_sm
ollama pull bge-m3                    # Embeddings, in beiden Modi nötig
ollama pull paraphrase-multilingual   # nur für die Metrik Semantic Similarity
```

**Für den Reranker auf der GPU:** PyTorch mit CUDA installieren, zum Beispiel mit
`pip install torch --index-url https://download.pytorch.org/whl/cu126`. Ohne GPU läuft der Reranker auf der CPU, nur langsamer.

**Vektordatenbank aufbauen:** Die PDFs liegen dafür unter `References/`.
Der Aufbau dauert rund 15 Minuten.

```powershell
.\.venv\Scripts\python ingest.py --strategy fixed --headers
```

Danach das Antwortmodell einrichten, siehe nächster Abschnitt.

## Antwortmodell: API oder lokal

Für das Antwortmodell gibt es zwei Varianten. Umgeschaltet wird mit **einer Zeile in `config.py`**:

```python
LLM_PROVIDER = "cerebras"   # "cerebras" = API (Standard)  |  "ollama" = lokal
```

Alles andere bleibt in beiden Varianten gleich: Retrieval, Tools, Prompt und Quellenangaben.
Embeddings und Reranker laufen immer lokal. Ollama muss deshalb in beiden Fällen laufen.

| | **API: Cerebras (Standard)** | **Lokal: Ollama** |
|---|---|---|
| Modell | `gpt-oss-120b` (`CEREBRAS_MODEL`) | `qwen3:4b` (`LLM_MODEL`) |
| Ø Antwortzeit im Benchmark | 15 s | 104 s |
| Judge gesamt / Korrektheit | 2,73 / 2,67 (Mittel aus 3 Läufen) | 2,59 / 2,57 (Runde 18) |
| Kosten | ca. 0,002 $ je Frage, 0,06 $ je Benchmark-Lauf (0,35 $ / 0,75 $ je 1 Mio. Input/Output-Tokens) | keine |
| Voraussetzung | API-Key in `.env` | GPU mit mind. 6 GB VRAM empfohlen |
| Daten | Fragen und gefundene Textstellen gehen an Cerebras | bleiben auf dem Rechner |

**API einrichten (Cerebras):**
1. Ein Konto auf [cloud.cerebras.ai](https://cloud.cerebras.ai) anlegen und dort einen API-Key erzeugen.
2. Im Projektordner eine Datei `.env` mit dieser Zeile anlegen:

   ```
   CEREBRAS_API_KEY=<dein-key>
   ```

   `.env` steht in `.gitignore` und wird nie committet.
3. Weitere Einstellungen stehen in `config.py`:
   - `CEREBRAS_REASONING` steuert die Denktiefe: `low`, `medium` (Standard) oder `high`.
   - `CEREBRAS_TEMPERATURE` und `CEREBRAS_TOP_P` stehen auf den von OpenAI empfohlenen Werten 1,0 / 1,0.

Bei Ratenlimits (HTTP 429) oder Serverfehlern wiederholt `rag.py` die Anfrage automatisch.

**Lokal einrichten (Ollama):**
1. Das Modell laden:

   ```powershell
   ollama pull qwen3:4b
   ```

2. In `config.py` die Zeile `LLM_PROVIDER = "ollama"` setzen.

`qwen3:4b` ist die Thinking-Variante, deren Denkmodus sich nicht abschalten lässt. Der Denkprozess wird getrennt empfangen
und nicht angezeigt. Weitere Einstellungen:
- Das Kontextfenster ist auf 16k Tokens gesetzt (`NUM_CTX`).
- Das Sampling nutzt die Qwen-Empfehlung: `TEMPERATURE` 0,6, `TOP_P` 0,95, `TOP_K` 20.

Bei 6 GB VRAM tauscht Ollama Antwortmodell und `bge-m3` je Frage. Diese Ladezeit steckt in der Antwortzeit.

Welches Modell gerade aktiv ist, zeigt der Titel des Frontends, zum Beispiel `cerebras/gpt-oss-120b` oder `qwen3:4b`.
Im Benchmark steht es außerdem im `manifest.json` jedes Laufs.

## Nutzung

```powershell
# Ollama muss laufen (Embeddings, ggf. lokales LLM)
.\.venv\Scripts\python app.py        # → http://localhost:7860
```

Das Frontend hat zwei Tabs:
- **Chat:** Chunking-Strategie, Embedding und k lassen sich umschalten. Voreingestellt ist der Endstand: Fixed, bge-m3, k = 10.
  Fehlt eine Collection, zeigt die App den passenden `ingest`-Befehl.
  Der Chat merkt sich den Verlauf, sodass Folgefragen wie „und im Vorjahr?“ funktionieren.
- **Benchmark (Admin):** Automatisierte Auswertung, siehe unten.

### Schalter in `config.py`

| Einstellung | Endstand | Bedeutung |
|---|---|---|
| `FEATURES["periode"]` | an | Löst Zeitangaben wie „letztes Quartal“ oder „H1 23“ in Berichtszeiträume auf (`PERIODE_FILTER`: zusätzlich als Metadatenfilter) |
| `FEATURES["vergleich"]` | an | Führt bei Vergleichen und Prognoseverläufen je Zeitraum eine eigene Suche aus |
| `FEATURES["auflistung"]` | an | Beantwortet Aufzählungsfragen über Dokumente („welche Ad-hoc-Mitteilungen …“) über Metadaten |
| `FEATURES["rueckfrage"]` | an | Das Modell darf bei echter Mehrdeutigkeit gezielt nachfragen |
| `FEATURES["chatverlauf"]` | an | Gibt den Verlauf an das Modell und die Folgefrage an die Suche |
| `FEATURES["glossar"]`, `["rechner"]`, `["reprompter"]` | aus | Getestet, ohne messbaren Gewinn; bleiben als Option (siehe ITERATIONEN.md) |
| `HYBRID`, `RERANK`, `N_RESULTS` | an, an, 10 | Hybrid-Suche, Reranker, Anzahl Chunks im Kontext |
| `CHUNK_HEADERS` / `CHUNK_CONTEXT` | an / aus | Kopfzeilen vor den Chunks / Contextual Retrieval |

## Hinweise

- **PDFs:** Die VW-Berichte sind AES-verschlüsselt. Das Paket `cryptography` ist deshalb Pflicht.
  Einzelne Seiten, an denen pypdf scheitert, werden beim Ingest übersprungen und im Log aufgeführt.
- **Weitere Collections:** `ingest.py` erzeugt weitere Collections für Vergleiche:
  - Chunking-Strategien: `--strategy spacy recursive`
  - Notebook-Embedding: `--embedding minilm`
  - Nur das Embedding wechseln: `--reuse-chunks` übernimmt vorhandene Chunks.
  - Mit Kontextsätzen: `--context data/kontexte.jsonl`

  Ohne `--headers` entstehen Collections ohne Kopfzeilen. Welche gerade genutzt wird, legt `CHUNK_HEADERS` fest.
- **Retrieval-Embedding:** Es steht in den Collection-Metadaten. `rag.py` wählt beim Abfragen automatisch das passende.

## Golden Dataset

- `golden_dataset.json` enthält 30 Fragen aus Controller-Sicht: 15 einfache, 9 mittlere und 6 komplexe.
  - Zu jeder Frage gehören eine Musterlösung und Pflichtinhalte (`key_facts`).
  - Die Belegstellen nennen Datei, PDF-Seite, gedruckte Seite, Abschnitt und ein wörtliches Zitat.
  - Alle vier Quellentypen kommen vor.
- Die Fragen sind realistisch formuliert: mit Abkürzungen, Tippfehlern, fehlendem Kontext und bewusst mehrdeutigen Fällen.
  `question_formal` enthält jeweils die saubere Fassung.
- `GOLDEN_DATASET.md` ist die Lesefassung. Sie wird mit `python golden_to_md.py` erzeugt und muss nach Änderungen am JSON neu erzeugt werden.
- Prüfdimensionen (`test_focus`): Jede Frage deckt Dimensionen ab, etwa Tabellenwert, Zeitbezug, Multi-Hop, Berechnung,
  nicht beantwortbar, falsche Prämisse oder Folgefrage. Jede Dimension gehört zu einer Komponente der Pipeline.
- Tools: `expected_tools` und `optional_tools` geben an, welche Tools eine Frage erfordert.

## Evaluation (Tab „Benchmark (Admin)“)

**Ablauf im Tab:**
1. Dataset laden (Standard oder eigenes JSON).
2. Fragen auswählen. Ohne Auswahl laufen alle.
3. Chunking, Embedding, k und eine Notiz zur Iteration setzen.
4. **Benchmark starten.**

Die Ergebnisse erscheinen unter „Ergebnisse“. Sie lassen sich als Excel-Report mit Rohdaten herunterladen.
„Läufe vergleichen“ zeigt die Unterschiede zwischen zwei Iterationen, gesamt oder aufgeschlüsselt
nach Schwierigkeit, Prüfdimension, Quellentyp oder erwartetem Tool.

| Metrik | Ebene | Messung |
|---|---|---|
| Context Precision | Retrieval | Average Precision über die Top-k: Stehen relevante Chunks oben? Relevant = Belegseite oder Chunk mit zahlenhaltigem Pflichtinhalt |
| Context Recall | Retrieval | Anteil der Belegseiten unter den Top-k. Zusatz: Anteil der Pflichtinhalte im Kontext (Fakten-Recall) |
| Semantic Similarity | Gesamtprozess | Kosinus-Ähnlichkeit zwischen Antwort und Musterlösung mit `paraphrase-multilingual` |
| LLM-as-a-Judge | Gesamtprozess | Claude Sonnet über die Claude Code CLI (`claude -p`), referenzgeleitet, Skala 1–4 für Korrektheit, Vollständigkeit, Belegtreue und Struktur |
| Verhaltens-Check | Gesamtprozess | Gefordertes Verhalten (Antwort, Ablehnung, Rückfrage, Prämisse korrigieren, Teilantwort): Judge-Urteil, sonst Heuristik |
| Antwortzeit | Gesamtprozess | Gesamt und getrennt nach Retrieval, Denkphase und Antwort |

**Ohne Frontend:**

```powershell
.\.venv\Scripts\python run_benchmark.py --strategy fixed --embedding bge-m3 --note "…"
```

Weitere Optionen:
- `--ids`: nur bestimmte Fragen
- `--no-judge`: ohne Judge
- `--rescore RUN_DIR`: Metriken und Judge auf gespeicherten Antworten neu rechnen
- `--compare RUN_A RUN_B`: zwei Läufe vergleichen

**Ablage:** Jeder Lauf bekommt einen Ordner `runs/<datum>_<chunking>_<embedding>_k<k>/` mit diesen Dateien:
- `manifest.json`: die komplette Konfiguration, darunter Antwortmodell, Sampling und Hash des Systemprompts
- `dataset_snapshot.json`
- `answers.jsonl`: Antworten, Kontexte, Tool-Aufrufe, Zeiten und bei der API die Token-Nutzung
- `scores.jsonl`
- `report.xlsx`
- `kennzahlen_*.csv`

`runs/kennzahlen_alle_laeufe.csv` enthält eine Zeile je Lauf. Die CSV-Dateien nutzen Semikolon, Dezimalkomma und UTF-8 mit BOM,
damit deutsches Excel sie direkt öffnet.

**Phasen:**
1. Generierung
2. Metriken, nur mit `paraphrase-multilingual`
3. Judge in der Cloud, ohne GPU

Vor jeder Phase wird alles aus dem Speicher entladen, was nicht gebraucht wird.

**Judge-Kosten:** Der Judge läuft über das Claude-Abo und zählt aufs Nutzungskontingent.
Ein voller Lauf braucht etwa 200–300 Tsd. Tokens. Ist das Kontingent erschöpft, holt `--rescore` bzw. „Neu bewerten“ den Judge nach.
Der Judge ist für alle Iterationen fest (Sonnet), damit die Läufe vergleichbar bleiben.
