"""RAG-Kern: Retrieval aus ChromaDB und Antwortgenerierung über Cerebras (API) oder Ollama (lokal).

Ablauf von run():
  1. chatverlauf  – Folgefragen: die vorherige Nutzerfrage fließt in die Suche ein, der Verlauf geht an das Modell
  2. periode      – Zeitbezug auflösen: Hinweise für den Prompt und zusätzliche Suche im passenden Bericht
  3. vergleich    – mehrere Zeiträume oder Prognoseverlauf: je Zeitraum eine Teilsuche
  4. Retrieval    – Hybrid-Suche und Reranker
  5. auflistung   – Aufzählungsfragen: passende Dokumente per Metadaten vor die Suchtreffer
  6. Generierung  – Antwort mit Quellenangaben oder Rückfrage (Tool rueckfrage per Function Calling)
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from datetime import date

import chromadb
import ollama

import config
import hybrid
import rerank
import tools
from embeddings import get_embedding_function

SYSTEM_PROMPT = """Du bist ein hilfreicher Recherche-Assistent für Informationen zur Volkswagen AG.
Du gibst so umfassende Antworten wie möglich. Deine Antworten basieren jedoch nur auf den Quellen,
die dir in dieser Nachricht mitgeschickt werden. Belege jede Aussage mit der Nummer der Quelle in
eckigen Klammern, z. B. [1] oder [2][4]. Wenn du aufgrund der Quellen nicht antworten kannst,
antworte mit "In den Daten liegt kein Hinweis vor." Antworte auf Deutsch."""

PROMPT_RUECKFRAGE = ("\nIst die Frage ohne Klärung nicht sinnvoll beantwortbar, rufe das Tool „rueckfrage“ auf. "
                     "Ist eine naheliegende Annahme möglich, antworte und nenne die Annahme.")

_client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
_llm = ollama.Client(host=config.OLLAMA_HOST)
_collections: dict = {}

# Token-Verbrauch der letzten Frage (nur Cerebras), wird von run() zurückgesetzt
last_usage: dict = {}


# ---------------------------------------------------------------- Retrieval

def collection_index() -> dict[tuple[str, str], dict]:
    """(strategie, embedding) -> {"name", "count"} für alle vorhandenen Collections der aktuellen Konfiguration."""
    existing = {c.name: c for c in _client.list_collections()}
    index = {}
    for strategy in config.STRATEGIES:
        for embedding in config.EMBEDDINGS:
            name = config.collection_name(strategy, embedding)
            if name in existing:
                index[(strategy, embedding)] = {"name": name, "count": existing[name].count()}
    return index


def _get_collection(name: str):
    """Öffnet die Collection mit dem Embedding-Modell, mit dem sie gebaut wurde."""
    if name not in _collections:
        embedding = _client.get_collection(name).metadata["embedding"]
        _collections[name] = _client.get_collection(name, embedding_function=get_embedding_function(embedding))
    return _collections[name]


def _search(collection, query: str, n_results: int, where: dict | None, extra_wheres: list[dict]) -> list[dict]:
    """Eine Suchanfrage: Vektorsuche, mit HYBRID zusätzlich BM25 (Fusion per RRF), mit RERANK neu sortiert.

    extra_wheres (nur mit Reranker): dieselbe Anfrage zusätzlich in gefilterten Teilmengen suchen, z. B. im Bericht
    des gefragten Zeitraums. Alle Kandidaten landen in einem Pool, aus dem der Reranker auswählt.
    """
    pool = max(config.HYBRID_POOL, n_results) if config.HYBRID or config.RERANK else n_results
    rankings = []
    for w in [where, *(extra_wheres if config.RERANK else [])]:
        res = collection.query(query_texts=[query], n_results=pool, where=w)
        rankings.append([(cid, {"text": doc, "meta": meta, "distance": dist}) for cid, doc, meta, dist
                         in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])])
        if config.HYBRID:
            rankings.append(hybrid.bm25_search(collection, query, pool, w))
    if config.RERANK:
        return rerank.rerank(query, hybrid.fuse(rankings, len(rankings) * pool, config.RRF_K), n_results)
    return hybrid.fuse(rankings, n_results, config.RRF_K)


def retrieve(queries: list[tuple[str, dict | None]], collection_name: str, n_results: int,
             extra_wheres: list[dict]) -> list[dict]:
    """Sucht mit jeder Anfrage (Text, Metadatenfilter) und mischt die Treffer im Reißverschluss ohne Dubletten."""
    collection = _get_collection(collection_name)
    results = [_search(collection, text, n_results, where, extra_wheres) for text, where in queries]
    out, seen = [], set()
    for rank in range(n_results):
        for hits in results:
            if rank < len(hits) and hits[rank]["meta"]["chunk_id"] not in seen:
                seen.add(hits[rank]["meta"]["chunk_id"])
                out.append(hits[rank])
    return out[:n_results]


def auflisten(collection_name: str, filters: list[dict]) -> list[dict]:
    """Alle Dokumente zu den Metadatenfiltern, je Dokument der erste Chunk (Titel, Datum, Kernaussage)."""
    collection = _get_collection(collection_name)
    first: dict[str, tuple] = {}
    for w in filters:
        d = collection.get(where=w, include=["documents", "metadatas"])
        for doc, meta in zip(d["documents"], d["metadatas"]):
            key = (meta["page"], meta["chunk_id"])
            if meta["source"] not in first or key < first[meta["source"]][0]:
                first[meta["source"]] = (key, doc, meta)
    docs = [{"text": doc, "meta": meta, "distance": None} for _, (_, doc, meta) in sorted(first.items())]
    return docs[:config.AUFLISTUNG_MAX]


# ---------------------------------------------------------------- Prompt

def system_prompt() -> str:
    return SYSTEM_PROMPT + (PROMPT_RUECKFRAGE if config.FEATURES["rueckfrage"] else "")


def prompt_hash() -> str:
    """Kennung aus Systemprompt und Schaltern, macht Benchmark-Läufe vergleichbar."""
    return hashlib.sha256((system_prompt() + json.dumps(config.FEATURES, sort_keys=True)).encode()).hexdigest()[:10]


def build_prompt(query: str, hits: list[dict], hinweise: list[str]) -> str:
    blocks = [f"[{i}] {h['meta']['doc_type']} · {h['meta']['source']} · Seite {h['meta']['page']}\n{h['text']}"
              for i, h in enumerate(hits, 1)]
    extra = ("\n\n====\nHinweise zur Frage (aus Werkzeugen, keine Quellen):\n- " + "\n- ".join(hinweise)) if hinweise else ""
    return "Quellen:\n\n" + "\n\n---\n\n".join(blocks) + extra + f"\n\n====\nFrage: {query}"


def _history_messages(history: list[dict] | None) -> list[dict]:
    out = []
    for m in history or []:
        c = m.get("content")
        if isinstance(c, list):                       # Gradio kann Inhalte als Teile-Liste liefern
            c = " ".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in c)
        if m.get("role") in ("user", "assistant") and isinstance(c, str) and c.strip():
            out.append({"role": m["role"], "content": c.strip()})
    return out


# ---------------------------------------------------------------- Generierung
# Beide Anbieter liefern dieselben Ereignisse: ("thinking"|"answer", text) und am Ende ("calls", [{name, args}])

def _ollama_stream(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    options = {"temperature": config.TEMPERATURE, "top_p": config.TOP_P, "top_k": config.TOP_K, "num_ctx": config.NUM_CTX}
    calls = []
    # think=True trennt den Denkprozess (message.thinking) von der Antwort (message.content)
    for part in _llm.chat(model=config.LLM_MODEL, messages=messages, tools=llm_tools, think=True, stream=True, options=options):
        msg = part["message"]
        if msg.get("thinking"):
            yield "thinking", msg["thinking"]
        if msg.get("content"):
            yield "answer", msg["content"]
        for c in msg.get("tool_calls") or []:
            calls.append({"name": c["function"]["name"], "args": dict(c["function"]["arguments"] or {})})
    yield "calls", calls


def _cerebras_request(body: dict):
    """POST an die Cerebras-API mit Wiederholung bei Ratenlimit und Serverfehlern."""
    key = os.environ.get("CEREBRAS_API_KEY")
    if not key:
        raise RuntimeError("CEREBRAS_API_KEY fehlt (in .env eintragen)")
    req = urllib.request.Request(f"{config.CEREBRAS_BASE_URL}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "vw-rag"})
    for attempt in range(6):
        try:
            return urllib.request.urlopen(req, timeout=300)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503) or attempt == 5:
                raise RuntimeError(f"Cerebras-API {e.code}: {e.read()[:300]!r}") from e
            time.sleep(min(60, 5 * 2 ** attempt))


_CITE = re.compile(r"【(\d+)(?:†[^】]*)?】")


def _norm_citations(text: str) -> str:
    """gpt-oss zitiert im eigenen Format 【2†L1-L4】 – auf das geforderte [2] vereinheitlichen."""
    return _CITE.sub(r"[\1]", text)


def _cerebras_stream(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    """Chat über die Cerebras-API (OpenAI-Format, Server-Sent Events)."""
    body = {"model": config.CEREBRAS_MODEL, "messages": messages, "stream": True,
            "temperature": config.CEREBRAS_TEMPERATURE, "top_p": config.CEREBRAS_TOP_P,
            "reasoning_effort": config.CEREBRAS_REASONING}
    if llm_tools:
        body["tools"] = llm_tools
    calls: dict[int, dict] = {}
    pending = ""                                       # angefangenes 【…】 zurückhalten, bis es geschlossen ist
    with _cerebras_request(body) as resp:
        for raw in resp:
            line = raw.decode("utf-8").strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            if chunk.get("usage"):
                for k in ("prompt_tokens", "completion_tokens"):
                    last_usage[k] = last_usage.get(k, 0) + (chunk["usage"].get(k) or 0)
            for ch in chunk.get("choices") or []:
                d = ch.get("delta") or {}
                if d.get("reasoning"):
                    yield "thinking", d["reasoning"]
                if d.get("content"):
                    pending += d["content"]
                    cut = pending.rfind("【")
                    if cut == -1 or "】" in pending[cut:] or len(pending) - cut > 40:
                        yield "answer", _norm_citations(pending)
                        pending = ""
                    elif cut > 0:
                        yield "answer", _norm_citations(pending[:cut])
                        pending = pending[cut:]
                for tc in d.get("tool_calls") or []:   # Tool-Aufrufe kommen in Bruchstücken
                    c = calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                    c["name"] += (tc.get("function") or {}).get("name") or ""
                    c["arguments"] += (tc.get("function") or {}).get("arguments") or ""
    if pending:
        yield "answer", _norm_citations(pending)
    out = []
    for c in calls.values():
        try:
            args = json.loads(c["arguments"] or "{}")
        except json.JSONDecodeError:
            args = {}
        out.append({"name": c["name"], "args": args if isinstance(args, dict) else {}})
    yield "calls", out


def _llm_stream(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    stream = _cerebras_stream if config.LLM_PROVIDER == "cerebras" else _ollama_stream
    return stream(messages, llm_tools)


def _generate(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    """Streamt die Antwort. Ruft das Modell das Tool rueckfrage auf, wird dessen Frage zur Antwort."""
    answered = False
    for kind, val in _llm_stream(messages, llm_tools):
        if kind != "calls":
            answered = answered or kind == "answer"
            yield kind, val
            continue
        call = next((c for c in val if c["name"] == "rueckfrage"), None)
        if call:
            frage = str(call["args"].get("frage", "")).strip() or "Können Sie die Frage präzisieren?"
            yield "tool", {"tool": "rueckfrage", "eingabe": call["args"], "ergebnis": frage}
            yield "answer", ("\n\n" if answered else "") + frage


# ---------------------------------------------------------------- Pipeline

def run(query: str, collection_name: str, n_results: int = config.N_RESULTS,
        history: list[dict] | None = None, today: date | None = None) -> Iterator[tuple[str, object]]:
    """Komplette Pipeline. Liefert Ereignisse:
       ("tool", call-dict) · ("hits", list[dict]) · ("thinking", text) · ("answer", text)
    """
    f = config.FEATURES
    last_usage.clear()
    today = today or date.today()
    hist = _history_messages(history) if f["chatverlauf"] else []
    hinweise: list[str] = []

    # 1. Folgefrage: Suche mit der vorherigen Nutzerfrage anreichern
    last_user = next((m["content"] for m in reversed(hist) if m["role"] == "user"), "")
    context_q = f"{last_user} {query}".strip()

    # 2. Zeitbezug: vergleich und auflistung brauchen die Zeiträume auch bei abgeschaltetem periode-Tool
    zeitraum = tools.periode(context_q, today)
    if f["periode"]:
        yield "tool", {"tool": "periode", "eingabe": context_q, "ergebnis": zeitraum}
        if zeitraum:
            hinweise += zeitraum["hinweise"]

    # 3. Vergleich: zusätzliche Teilsuchen
    vgl = None
    if f["vergleich"]:
        vgl = tools.vergleich(context_q, zeitraum)
        yield "tool", {"tool": "vergleich", "eingabe": context_q, "ergebnis": vgl}

    # 4. Retrieval, ohne Vergleich zusätzlich im Bericht des erkannten Zeitraums
    queries = [(context_q, None)]
    wheres: list[dict] = []
    if vgl:
        queries += [(s["suche"], s["filter"]) for s in vgl["teilsuchen"]]
    elif f["periode"]:
        wheres = tools.berichtsfilter(zeitraum, context_q)
        if wheres:
            yield "tool", {"tool": "periode", "eingabe": "Berichtsfilter", "ergebnis": wheres}
    hits = retrieve(queries, collection_name, n_results, wheres)

    # 5. Aufzählungsfragen: alle passenden Dokumente vor die Suchtreffer
    if f["auflistung"]:
        auf = tools.auflistung(context_q, zeitraum)
        yield "tool", {"tool": "auflistung", "eingabe": context_q, "ergebnis": auf}
        if auf:
            docs = auflisten(collection_name, auf["filter"])
            seen = {(h["meta"]["source"], h["meta"]["page"], h["text"][:80]) for h in docs}
            hits = docs + [h for h in hits if (h["meta"]["source"], h["meta"]["page"], h["text"][:80]) not in seen]
            hinweise.append(f"Auflistung: {len(docs)} Dokumente vom Typ {auf['doc_type']}"
                            + (f" ({', '.join(map(str, auf['jahre']))})" if auf["jahre"] else "")
                            + f" laut Dokumentenverzeichnis, je eines als Quelle [1]–[{len(docs)}]. Nenne jedes davon.")
    yield "hits", hits

    # 6. Generierung
    messages = [{"role": "system", "content": system_prompt()}, *hist,
                {"role": "user", "content": build_prompt(query, hits, hinweise)}]
    yield from _generate(messages, [tools.RUECKFRAGE] if f["rueckfrage"] else [])
