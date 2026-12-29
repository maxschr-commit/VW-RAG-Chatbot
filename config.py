"""Zentrale Einstellungen des VW-RAG-Chatbots."""
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")            # CEREBRAS_API_KEY

# --- Daten ---
DATA_PATH = BASE_DIR / "References"       # PDFs (rekursiv, inkl. Unterordner)
CHROMA_PATH = BASE_DIR / "chroma_db"      # persistente Vektordatenbank

# --- Chunking ---
SPACY_MODEL = "de_core_news_sm"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 250
CHUNK_HEADERS = True                      # Kopfzeile mit Herkunft (Bericht, Zeitraum, Seite, Abschnitt) vor jedem Chunk
STRATEGIES = {
    "spacy": "spaCy (satzbasiert)",
    "fixed": "Fixed-Size (feste Zeichenanzahl)",
    "recursive": "Recursive (Absätze → Sätze → Wörter)",
}
DEFAULT_STRATEGY = "fixed"

# --- Embedding ---
#  minilm : ChromaDB-Standard all-MiniLM-L6-v2 (englisch trainiert, Baseline), läuft per ONNX auf der CPU
#  bge-m3 : mehrsprachiges Modell, läuft lokal über Ollama
EMBEDDINGS = {"bge-m3": "bge-m3 (mehrsprachig)", "minilm": "all-MiniLM-L6-v2 (Baseline, englisch)"}
OLLAMA_EMBED_MODELS = {"bge-m3": "bge-m3"}        # Embedding-Name -> Ollama-Modell
DEFAULT_EMBEDDING = "bge-m3"

# --- Retrieval ---
N_RESULTS = 10                            # Chunks im Kontext
HYBRID = True                             # Vektorsuche + BM25, gemischt per Reciprocal Rank Fusion
HYBRID_POOL = 50                          # Kandidaten je Suchverfahren
RRF_K = 60                                # Standardwert aus der Literatur
RERANK = True                             # Cross-Encoder sortiert die Kandidaten neu
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"
RERANK_BATCH = 16
RERANK_MAX_TOKENS = 512

# --- Tools und Verlauf (Beschreibung in tools.py) ---
FEATURES = {
    "chatverlauf": True,                  # Verlauf an das Modell, Vorfrage in die Suche
    "periode": True,
    "vergleich": True,
    "auflistung": True,
    "rueckfrage": True,
}
AUFLISTUNG_MAX = 15                       # höchstens so viele Dokumente zusätzlich in den Kontext

# --- Antwortmodell ---
LLM_PROVIDER = "cerebras"                 # "cerebras" (API) oder "ollama" (lokal)

CEREBRAS_BASE_URL = "https://api.cerebras.ai/v1"
CEREBRAS_MODEL = "gpt-oss-120b"
CEREBRAS_REASONING = "medium"             # low | medium | high
CEREBRAS_TEMPERATURE = 1.0                # von OpenAI empfohlene Werte für gpt-oss
CEREBRAS_TOP_P = 1.0

OLLAMA_HOST = "http://localhost:11434"
LLM_MODEL = "qwen3:4b"
NUM_CTX = 16384                           # Ollama-Standard (4096) reicht nicht für 10 Quellen + Denkprozess + Antwort
TEMPERATURE = 0.6                         # empfohlene Werte für Qwen3 im Denkmodus
TOP_P = 0.95
TOP_K = 20

# --- Evaluation ---
GOLDEN_DATASET = BASE_DIR / "golden_dataset.json"
RUNS_PATH = BASE_DIR / "runs"                     # ein Unterordner je Benchmark-Lauf
SIMILARITY_MODEL = "paraphrase-multilingual"      # Sentence-BERT über Ollama, nur für die Metrik
JUDGE_CLI = "claude"                              # Claude Code CLI für LLM-as-a-Judge
JUDGE_MODEL = "sonnet"                            # fest, damit alle Läufe vergleichbar bleiben
JUDGE_TIMEOUT_S = 300
JUDGE_WORKERS = 3                                 # parallele Judge-Aufrufe


def collection_name(strategy: str, embedding: str) -> str:
    """Eigene Collection je Chunking-Strategie, Embedding und Kopfzeilen-Variante."""
    return f"vw_{strategy}_{CHUNK_SIZE}_{CHUNK_OVERLAP}_{embedding}" + ("_hdr" if CHUNK_HEADERS else "")


def llm_name() -> str:
    """Name des aktiven Antwortmodells."""
    return f"cerebras/{CEREBRAS_MODEL}" if LLM_PROVIDER == "cerebras" else LLM_MODEL


def llm_sampling() -> dict:
    """Sampling-Werte des aktiven Antwortmodells."""
    if LLM_PROVIDER == "cerebras":
        return {"temperature": CEREBRAS_TEMPERATURE, "top_p": CEREBRAS_TOP_P, "top_k": None,
                "reasoning_effort": CEREBRAS_REASONING}
    return {"temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K}
