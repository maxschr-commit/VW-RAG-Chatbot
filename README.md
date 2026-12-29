# RAG-Chatbot Volkswagen AG

Ein agentischer RAG-Chatbot beantwortet Fragen zu den Finanzberichten der Volkswagen AG aus den Jahren 2021 bis 2026.
Die Quellen sind Geschäftsberichte, Zwischenberichte, Ad-hoc-Mitteilungen und Ergebnis-Pressemitteilungen.
Die Pipeline wurde in 22 Runden gegen ein Golden Dataset mit 30 Fragen verbessert und gemessen.
Alle Läufe liegen unter `runs/`, die Übersicht steht in [`runs/kennzahlen_alle_laeufe.csv`](runs/kennzahlen_alle_laeufe.csv).

## Pipeline

```
Frage (+ Chatverlauf)
  → Tools vor der Suche:  periode (Zeitbezug → Berichtszeitraum + Metadatenfilter)
                          vergleich (eine Teilsuche je Zeitraum)  ·  auflistung (Dokumente per Metadaten)
  → Hybrid-Suche:         bge-m3-Vektoren + BM25, per RRF fusioniert (je 50 Kandidaten)
  → Reranker:             bge-reranker-v2-m3 → Top 10 Chunks
  → Antwortmodell:        gpt-oss-120b über Cerebras  (alternativ lokal qwen3:4b über Ollama)
                          mit Tool rueckfrage bei nicht auflösbarer Mehrdeutigkeit
  → Antwort mit nummerierten Quellenangaben [n]
```

**Chunking:** Fixed-Size mit 1000 Zeichen und 250 Zeichen Überlappung. Vor jedem Chunk steht eine Kopfzeile mit Herkunft
(Bericht, Zeitraum, Seite, Abschnitt).

**Ergebnis gegenüber der Baseline:**

| Kennzahl | Baseline (Runde 1) | Endstand (Mittel aus 3 Läufen) |
|---|---|---|
| Judge-Gesamtnote (1–4) | 1,73 | 2,73 |
| Korrektheit (1–4) | 1,37 | 2,67 |
| Gefordertes Verhalten erfüllt | 20 % | 77 % |
| Ø Antwortzeit | 63 s | 15 s |

Getestet, aber ohne messbaren Gewinn und deshalb nicht enthalten: Glossar- und Rechner-Tool, Contextual Retrieval und
Umformulierung der Suchanfrage.

## Dateien

| Datei | Aufgabe |
|---|---|
| `app.py` | Gradio-Frontend mit Chat, Quellenanzeige und Benchmark-Tab |
| `rag.py` | Pipeline: Retrieval, Prompt mit nummerierten Quellen, Generierung über Cerebras oder Ollama |
| `tools.py` | Tools des Agenten: periode, vergleich, auflistung, rueckfrage |
| `hybrid.py`, `rerank.py`, `embeddings.py` | BM25-Suche mit RRF-Fusion, Reranker, Embedding-Funktionen |
| `ingest.py` | PDFs laden, chunken und in ChromaDB speichern |
| `config.py` | Zentrale Einstellungen |
| `benchmark_ui.py`, `run_benchmark.py`, `eval/` | Evaluation im Frontend oder über die Kommandozeile |
| `golden_dataset.json`, `GOLDEN_DATASET.md` | Testfragen mit Musterlösungen und Belegstellen, Markdown als Lesefassung |
| `runs/` | Alle Benchmark-Läufe mit Kennzahlen als CSV |
| `References/QUELLEN.md` | Quellenverzeichnis der 67 PDFs. Die PDFs selbst sind nicht versioniert. |

## Einrichtung

Voraussetzungen: Windows, Python 3.13 (mindestens 3.12) und [Ollama](https://ollama.com).

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu126   # nur mit NVIDIA-GPU
.\.venv\Scripts\python -m pip install -r requirements.txt
ollama pull bge-m3
```

Die zweite Zeile installiert PyTorch mit CUDA für den Reranker. Ohne GPU weglassen, der Reranker läuft dann langsamer auf der CPU.

**API-Key:** Auf [cloud.cerebras.ai](https://cloud.cerebras.ai) einen Key erzeugen und im Projektordner eine Datei `.env` anlegen:

```
CEREBRAS_API_KEY=<dein-key>
```

**Vektordatenbank aufbauen:** Die PDFs laut `References/QUELLEN.md` in die vier Unterordner von `References/` legen, dann einmalig
(rund 15 Minuten):

```powershell
.\.venv\Scripts\python ingest.py
```

## Nutzung

```powershell
.\.venv\Scripts\python app.py        # → http://localhost:7860
```

Ollama muss laufen, weil die Embeddings immer lokal berechnet werden.

- **Chat:** Fragen stellen, auch Folgefragen wie „und im Vorjahr?“. Rechts stehen die Quellen der letzten Antwort.
  Chunking, Embedding und k lassen sich umschalten, voreingestellt ist der Endstand.
- **Benchmark (Admin):** Automatisierte Auswertung, siehe unten.

## Antwortmodell: API oder lokal

Umgeschaltet wird mit `LLM_PROVIDER` in `config.py`. Retrieval, Tools und Prompt bleiben gleich.

| | `"cerebras"` (Standard) | `"ollama"` |
|---|---|---|
| Modell | `gpt-oss-120b` | `qwen3:4b` (vorher `ollama pull qwen3:4b`) |
| Ø Antwortzeit im Benchmark | 15 s | 104 s |
| Judge gesamt / Korrektheit | 2,73 / 2,67 | 2,59 / 2,57 |
| Kosten | ca. 0,002 $ je Frage | keine |
| Daten | Fragen und gefundene Textstellen gehen an Cerebras | bleiben auf dem Rechner |

## Weitere Einstellungen in `config.py`

| Einstellung | Bedeutung |
|---|---|
| `FEATURES` | Schaltet Chatverlauf und die vier Tools einzeln an oder aus, z. B. für Vergleichsläufe im Benchmark |
| `HYBRID`, `RERANK`, `N_RESULTS` | Hybrid-Suche, Reranker, Anzahl Chunks im Kontext |
| `CHUNK_HEADERS` | Kopfzeilen vor den Chunks (eigene Collection, danach `ingest.py` ausführen) |

Weitere Collections für Vergleiche entstehen mit `python ingest.py --strategy spacy recursive` oder `--embedding minilm`.
Die Strategie `spacy` braucht zusätzlich `python -m spacy download de_core_news_sm`.

## Golden Dataset

- 30 Fragen aus Controller-Sicht: 15 einfache, 9 mittlere und 6 komplexe, realistisch formuliert mit Abkürzungen, Tippfehlern
  und bewusst mehrdeutigen Fällen.
- Zu jeder Frage gehören eine Musterlösung, Pflichtinhalte (`key_facts`) und Belegstellen mit Datei, Seite und wörtlichem Zitat.
- `test_focus` ordnet jede Frage Prüfdimensionen zu, etwa Tabellenwert, Zeitbezug, Multi-Hop oder falsche Prämisse.
  So zeigt die Auswertung, wo die Pipeline schwächelt.

## Evaluation

Zusätzlich nötig: `ollama pull paraphrase-multilingual` und für den Judge die [Claude Code CLI](https://claude.com/claude-code)
mit Anmeldung. Ohne Judge laufen alle anderen Metriken trotzdem.

**Im Tab „Benchmark (Admin)“:** Dataset laden, Fragen auswählen (leer = alle), Konfiguration setzen, **Benchmark starten**.
Unter „Ergebnisse“ lässt sich jeder Lauf ansehen und herunterladen, „Läufe vergleichen“ zeigt die Unterschiede zweier Läufe.

**Über die Kommandozeile:**

```powershell
.\.venv\Scripts\python run_benchmark.py --note "Notiz zum Lauf"
.\.venv\Scripts\python run_benchmark.py --ids E01 E02 --no-judge
.\.venv\Scripts\python run_benchmark.py --rescore runs/<lauf>
.\.venv\Scripts\python run_benchmark.py --compare runs/<A> runs/<B> --level Prüfdimensionen
```

| Metrik | Ebene | Messung |
|---|---|---|
| Context Precision | Retrieval | Average Precision über die Top-k: Stehen relevante Chunks oben? |
| Context Recall | Retrieval | Anteil der Belegseiten unter den Top-k, zusätzlich Anteil der Pflichtinhalte im Kontext |
| Semantic Similarity | Gesamtprozess | Kosinus-Ähnlichkeit zwischen Antwort und Musterlösung |
| LLM-as-a-Judge | Gesamtprozess | Claude Sonnet, referenzgeleitet, Skala 1–4 für Korrektheit, Vollständigkeit, Belegtreue und Struktur |
| Verhaltens-Check | Gesamtprozess | Gefordertes Verhalten gezeigt (Antwort, Ablehnung, Rückfrage, Prämisse korrigieren)? |
| Antwortzeit | Gesamtprozess | Gesamt und getrennt nach Retrieval, Denkphase und Antwort |

**Ablage je Lauf** unter `runs/<datum>_<chunking>_<embedding>_k<k>/`:
- `manifest.json`: komplette Konfiguration des Laufs
- `dataset_snapshot.json`, `answers.jsonl`, `scores.jsonl`: Rohdaten
- `kennzahlen_*.csv`, `report.xlsx`: Auswertung gesamt, je Schwierigkeit, Prüfdimension, Quellentyp, Tool und Frage

Die CSV-Dateien nutzen Semikolon, Dezimalkomma und UTF-8 mit BOM, damit deutsches Excel sie direkt öffnet.
