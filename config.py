"""Zentrale Einstellungen der RAG-Pipeline (Volkswagen AG Wissenskorpus)."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Daten
DATA_PATH = BASE_DIR / "References"       # PDFs (rekursiv, inkl. Unterordner)
CHROMA_PATH = BASE_DIR / "chroma_db"      # persistente Vektordatenbank

# Chunking (wie im Vorlesungs-Notebook: SpacyTextSplitter, 1000 / 250)
SPACY_MODEL = "de_core_news_sm"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 250
DEFAULT_STRATEGY = "fixed"     # Endstand (Runde 4: Fixed vor spaCy/Recursive)
# Chunking-Strategien mit Anzeigenamen fürs Frontend
STRATEGIES = {
    "spacy": "spaCy (satzbasiert)",
    "fixed": "Fixed-Size (feste Zeichenanzahl)",
    "recursive": "Recursive (Absätze → Sätze → Wörter)",
}

# Embedding-Modelle
#  minilm : ChromaDB-Standard all-MiniLM-L6-v2 (englisch trainiert, Baseline aus dem Notebook)
#  bge-m3 : mehrsprachiges Modell (u. a. Deutsch), läuft lokal über Ollama
EMBEDDINGS = ["minilm", "bge-m3"]
DEFAULT_EMBEDDING = "bge-m3"

# Je Chunking-Strategie und Embedding eine eigene Collection, damit sich Experimente nicht vermischen
def collection_name(strategy: str, embedding: str = DEFAULT_EMBEDDING, headers: bool | None = None,
                    context: bool | None = None) -> str:
    headers = CHUNK_HEADERS if headers is None else headers
    context = CHUNK_CONTEXT if context is None else context
    return f"vw_{strategy}_{CHUNK_SIZE}_{CHUNK_OVERLAP}_{embedding}" + ("_hdr" if headers else "") + ("_ctx" if context else "")

# Kopfzeile mit Herkunft (Bericht, Zeitraum, Seite, Abschnitt) vor jedem Chunk; eigene Collection mit Suffix _hdr (Runde 17)
CHUNK_HEADERS = True
# Contextual Retrieval: LLM-Kontextsatz vor zahlenlastigen Chunks (contextual.py), eigene Collection mit Suffix _ctx (Runde 19)
CHUNK_CONTEXT = False
CONTEXT_MIN_DIGITS = 0.15                 # nur Chunks ab 15 % Ziffernanteil (Tabellen, Kennzahlenübersichten)
CEREBRAS_BASE_URL = "https://api.cerebras.ai/v1"
CONTEXT_API_MODEL = "gpt-oss-120b"        # über /v1/models geprüft
CONTEXT_API_RPM = 30                      # Anfragen pro Minute (Gratis-Kontingent)

# Retrieval
N_RESULTS = 10

# LLM: "ollama" (lokal, qwen3:4b) oder "cerebras" (API, OpenAI-kompatibel, Key CEREBRAS_API_KEY in .env) – Runde 20
LLM_PROVIDER = "cerebras"
CEREBRAS_MODEL = "gpt-oss-120b"
CEREBRAS_REASONING = "medium"             # reasoning_effort von gpt-oss: low | medium | high
CEREBRAS_TEMPERATURE = 1.0                # von OpenAI empfohlene Sampling-Werte für gpt-oss
CEREBRAS_TOP_P = 1.0

# LLM über lokales Ollama
OLLAMA_HOST = "http://localhost:11434"
LLM_MODEL = "qwen3:4b"   # Thinking-Variante: Denkmodus lässt sich nicht abschalten
# Ollama-Standard ist nur 4096 Tokens -> reicht nicht für 10 Quellen + Denkprozess + Antwort
NUM_CTX = 16384
# Empfohlene Sampling-Werte für Qwen3 im Denkmodus
TEMPERATURE = 0.6
TOP_P = 0.95
TOP_K = 20

# --- Evaluation ---
GOLDEN_DATASET = BASE_DIR / "golden_dataset.json"
RUNS_PATH = BASE_DIR / "runs"                     # ein Unterordner je Benchmark-Lauf
SIMILARITY_MODEL = "paraphrase-multilingual"     # Sentence-BERT (mehrsprachig) über Ollama, nur für die Metrik
JUDGE_CLI = "claude"                              # Claude Code CLI für LLM-as-a-Judge
JUDGE_MODEL = "sonnet"                            # fest für alle Iterationen (Vergleichbarkeit); zählt aufs Claude-Abo
JUDGE_TIMEOUT_S = 300
JUDGE_WORKERS = 3                                 # parallele Judge-Aufrufe (laufen in der Cloud, keine GPU)
OLLAMA_EMBED_MODELS = {"bge-m3": "bge-m3"}        # Embedding-Name -> Ollama-Modell (minilm läuft per ONNX auf der CPU)

# --- Erweiterungen der Pipeline (Optimierungsrunden ab Runde 5, je Runde ein Schalter) ---
# Alle aus = Baseline. Reihenfolge = Priorität in rag.run(); Begründung je Runde in ITERATIONEN.md.
FEATURES = {
    "datum": False,        # heutiges Datum im Systemprompt
    "chatverlauf": True,   # Verlauf an das Modell + Folgefrage in die Suche
    "periode": True,       # Tool: Zeitbezüge auflösen (Runde 6)
    "glossar": False,      # Tool: Fachbegriffe/Synonyme → Suchanfrage + Definitionen (Runde 8–10 an, ab Runde 11 pausiert)
    "vergleich": True,     # Tool: Teilsuchen je Zeitraum / Prognoseverlauf (Runde 5)
    "rechner": False,      # LLM-Tool: exakte Arithmetik (Function Calling) (Runde 9: vorläufig zurückgenommen, Retest nach Runde 12)
    "auflistung": True,    # Tool: Aufzählungsfragen über Dokumente per Metadaten (Runde 18)
    "rueckfrage": True,    # LLM-Tool: Rückfrage bei nicht auflösbarer Mehrdeutigkeit (Runde 10)
    "reprompter": False,   # LLM formuliert die Frage vor der Suche in Berichtssprache um (Runde 21)
}
# reprompter: Denktiefe des Umformulierungs-Aufrufs (kurze Aufgabe → niedrig, spart Zeit)
REPROMPT_REASONING = "medium"
REPROMPT_TEMPERATURE = 0.0                # Umformulierung soll stabil/reproduzierbar sein
# reprompter: Reranker bewertet mit Nutzerfrage + Umformulierung (True) oder nur mit der Nutzerfrage (False)
REPROMPT_RERANK = False
# periode: Zeitraum auch an die Suchanfrage anhängen? Runde 6 (ja) senkte den Fakten-Recall → ab Runde 7 nur Prompt-Hinweise
PERIODE_SUCHZUSATZ = False
# periode: Kandidaten zusätzlich gefiltert im passenden Bericht suchen; der Reranker wählt aus allen (Runde 16)
PERIODE_FILTER = True
# auflistung: höchstens so viele Dokumente (je eines mit seinem ersten Chunk) zusätzlich in den Kontext
AUFLISTUNG_MAX = 15
# glossar: so viele zusätzliche Chunks aus der Fachbegriff-Suche werden an die k Treffer angehängt
GLOSSAR_EXTRA = 3
# Hybrid-Suche (Runde 11): Vektorsuche + BM25, je HYBRID_POOL Kandidaten, gemischt per Reciprocal Rank Fusion
HYBRID = True               # Runde 11 an; Runde 13 ohne getestet: Suche 27 statt 29 Goldseiten → bleibt an
HYBRID_POOL = 50
RRF_K = 60                  # Standardwert aus der Literatur, nicht auf das Dataset abgestimmt
# Reranker (Runde 12): sortiert alle Kandidaten einer Suchanfrage (bis 2 × HYBRID_POOL) neu, statt sie per RRF zu mischen
RERANK = True
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"
RERANK_BATCH = 16
RERANK_MAX_TOKENS = 512


def llm_name() -> str:
    """Name des aktiven Antwortmodells (für Manifest und Oberfläche)."""
    return f"cerebras/{CEREBRAS_MODEL}" if LLM_PROVIDER == "cerebras" else LLM_MODEL


def llm_sampling() -> dict:
    """Sampling-Werte des aktiven Antwortmodells (für das Manifest)."""
    if LLM_PROVIDER == "cerebras":
        return {"temperature": CEREBRAS_TEMPERATURE, "top_p": CEREBRAS_TOP_P, "top_k": None,
                "reasoning_effort": CEREBRAS_REASONING}
    return {"temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K}
