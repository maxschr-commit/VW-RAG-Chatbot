"""RAG-Kern: Retrieval aus ChromaDB + Antwortgenerierung mit qwen3:4b über Ollama oder einem API-Modell (Cerebras).

Ab Runde 5 der Optimierung kommen Werkzeuge (tools.py) und Prompt-Erweiterungen hinzu. Jede Erweiterung
hat einen Schalter in config.FEATURES; sind alle aus, verhält sich run() exakt wie die Baseline
(retrieve → build_prompt → generate_stream).

Ablauf von run() und Priorität der Werkzeuge:
  1. chatverlauf  – Folgefragen: letzte Nutzerfrage fließt in die Suche ein, Verlauf geht an das Modell
  2. periode      – Zeitbezug auflösen (braucht das Datum); Ergebnis nutzen glossar/vergleich mit
  3. glossar      – Fachbegriffe/Synonyme ergänzen
  4. vergleich    – mehrere Zeiträume/Prognoseverlauf → Teilsuchen, Treffer werden gemischt
  5. Retrieval    – Originalfrage + erweiterte Suchanfrage(n), Round-Robin-Zusammenführung ohne Dubletten
  6. Generierung  – LLM-Tools rechner/rueckfrage per Function Calling (Schleife, max. MAX_TOOL_ROUNDS)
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

# Zusätze zum Systemprompt je Feature (nur aktiv, wenn der Schalter an ist)
PROMPT_DATUM = "\nHeutiges Datum: {heute}. Beziehe relative Zeitangaben („dieses Jahr“, „im Januar“) auf dieses Datum."
PROMPT_RECHNER = ("\nFür jede Berechnung (Differenz, Prozent, Anteil, Durchschnitt, Wachstumsrate) rufst du das Tool "
                  "„rechner“ auf und übernimmst dessen Ergebnis. Nenne den Rechenweg kurz.")
PROMPT_RUECKFRAGE = ("\nIst die Frage ohne Klärung nicht sinnvoll beantwortbar, rufe das Tool „rueckfrage“ auf. "
                     "Ist eine naheliegende Annahme möglich, antworte und nenne die Annahme.")

MAX_TOOL_ROUNDS = 4

_client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
_llm = ollama.Client(host=config.OLLAMA_HOST)

# Token-Verbrauch der API-Aufrufe der letzten Frage (nur LLM_PROVIDER = "cerebras"); run() setzt zurück
last_usage: dict = {}


def available_collections() -> list[str]:
    return sorted(c.name for c in _client.list_collections())


def collection_index() -> dict[tuple[str, str], dict]:
    """(strategie, embedding) -> {"name": ..., "count": ...} für alle vorhandenen Collections."""
    index = {}
    for c in _client.list_collections():
        meta = c.metadata or {}
        if "strategy" in meta and "embedding" in meta and bool(meta.get("headers")) == config.CHUNK_HEADERS \
                and bool(meta.get("context")) == config.CHUNK_CONTEXT:
            index[(meta["strategy"], meta["embedding"])] = {"name": c.name, "count": c.count()}
    return index


_collections: dict = {}


def _get_collection(name: str):
    """Öffnet die Collection mit dem Embedding-Modell, mit dem sie gebaut wurde."""
    if name not in _collections:
        meta = _client.get_collection(name).metadata or {}
        ef = get_embedding_function(meta.get("embedding", "minilm"))
        _collections[name] = _client.get_collection(name, embedding_function=ef)
    return _collections[name]


def _search(collection, query: str, n_results: int, where: dict | None = None,
            extra_wheres: list[dict] | tuple = (), alt_queries: list[str] | tuple = ()) -> list[dict]:
    """Eine Suchanfrage: Vektorsuche, mit config.HYBRID zusätzlich BM25 (Fusion per RRF), mit config.RERANK neu sortiert.

    extra_wheres (nur mit Reranker): dieselbe Anfrage zusätzlich in gefilterten Teilmengen suchen, z. B. im Bericht des
    gefragten Zeitraums. Alle Kandidaten landen in einem Pool, der Reranker wählt daraus – keine festen Plätze je Filter.

    alt_queries: Kandidaten zusätzlich mit diesen Formulierungen suchen (nur mit Reranker; z. B. die Originalfrage neben der
    RePrompter-Fassung). Der Reranker bewertet alle Kandidaten mit `query`.
    """
    pool = max(config.HYBRID_POOL, n_results) if config.HYBRID or config.RERANK else n_results
    rankings = []
    for q in [query, *(alt_queries if config.RERANK else ())]:
        for w in [where, *(extra_wheres if config.RERANK else ())]:
            try:
                res = collection.query(query_texts=[q], n_results=pool, **({"where": w} if w else {}))
            except Exception:                               # Filter ohne Treffer
                continue
            # res enthält je Liste einen Eintrag pro Anfrage -> [0] = Treffer unserer einen Anfrage
            rankings.append([(cid, {"text": doc, "meta": meta, "distance": dist}) for cid, doc, meta, dist
                             in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])])
            if config.HYBRID:
                rankings.append(hybrid.bm25_search(collection, q, pool, w))
    if config.RERANK:
        return rerank.rerank(query, hybrid.fuse(rankings, len(rankings) * pool, config.RRF_K), n_results)
    return hybrid.fuse(rankings, n_results, config.RRF_K)


def retrieve(query: str, collection_name: str, n_results: int = config.N_RESULTS,
             extra_wheres: list[dict] | tuple = (), alt_queries: list[str] | tuple = ()) -> list[dict]:
    return _search(_get_collection(collection_name), query, n_results, extra_wheres=extra_wheres, alt_queries=alt_queries)


def auflisten(collection_name: str, filters: list[dict]) -> list[dict]:
    """Alle Dokumente zu den Metadatenfiltern, je Dokument der erste Chunk (Seite 1: Titel, Datum, Kernaussage), nach Datei sortiert."""
    col = _get_collection(collection_name)
    first: dict[str, tuple] = {}
    for w in filters:
        d = col.get(where=w, include=["documents", "metadatas"])
        for doc, meta in zip(d["documents"], d["metadatas"]):
            key = (meta["page"], meta["chunk_id"])
            if meta["source"] not in first or key < first[meta["source"]][0]:
                first[meta["source"]] = (key, doc, meta)
    return [{"text": doc, "meta": meta, "distance": None} for _, (_, doc, meta) in sorted(first.items())][:config.AUFLISTUNG_MAX]


def retrieve_multi(queries: list[str | tuple[str, dict | None]], collection_name: str, n_results: int,
                   alt_queries: list[str] | tuple = ()) -> list[dict]:
    """Mehrere Suchanfragen (optional je mit Metadatenfilter); Treffer im Reißverschluss gemischt, ohne Dubletten.
    alt_queries gelten nur für die erste Anfrage (Hauptsuche)."""
    collection = _get_collection(collection_name)
    lists = []
    for i, q in enumerate(queries):
        text, where = (q, None) if isinstance(q, str) else q
        try:
            lists.append(_search(collection, text, n_results, where, alt_queries=alt_queries if i == 0 else ()))
        except Exception:                                   # z. B. Filter ohne Treffer → Teilsuche auslassen
            continue
    out, seen = [], set()
    for rank in range(n_results):
        for lst in lists:
            if rank < len(lst):
                h = lst[rank]
                key = (h["meta"].get("source"), h["meta"].get("page"), h["meta"].get("chunk_id"), h["text"][:80])
                if key not in seen:
                    seen.add(key)
                    out.append(h)
    return out[:n_results]


def build_prompt(query: str, hits: list[dict], hinweise: list[str] | None = None) -> str:
    blocks = []
    for i, h in enumerate(hits, 1):
        m = h["meta"]
        blocks.append(f"[{i}] {m['doc_type']} · {m['source']} · Seite {m['page']}\n{h['text']}")
    extra = ("\n\n====\nHinweise zur Frage (aus Werkzeugen, keine Quellen):\n- " + "\n- ".join(hinweise)) if hinweise else ""
    return "Quellen:\n\n" + "\n\n---\n\n".join(blocks) + extra + f"\n\n====\nFrage: {query}"


# ---------------------------------------------------------------- Konfiguration / Doku

def active_tools() -> list[str]:
    """Aktive Werkzeuge in Prioritätsreihenfolge (fürs Manifest)."""
    order = ["periode", "glossar", "vergleich", "reprompter", "auflistung", "rechner", "rueckfrage"]
    return [t for t in order if config.FEATURES.get(t)]


def system_prompt(today: date | None = None) -> str:
    p = SYSTEM_PROMPT
    if config.FEATURES.get("datum"):
        p += PROMPT_DATUM.format(heute=f"{(today or date.today()):%d.%m.%Y}")
    if config.FEATURES.get("rechner"):
        p += PROMPT_RECHNER
    if config.FEATURES.get("rueckfrage"):
        p += PROMPT_RUECKFRAGE
    return p


def prompt_hash() -> str:
    """Hash über Systemprompt (ohne konkretes Datum) + Feature-Schalter → Iterationsdoku."""
    if not any(config.FEATURES.values()):                 # Baseline: gleicher Hash wie vor den Schaltern
        return hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:10]
    sig = system_prompt(date(2000, 1, 1)) + json.dumps(config.FEATURES, sort_keys=True)
    return hashlib.sha256(sig.encode()).hexdigest()[:10]


# ---------------------------------------------------------------- Generierung

def _options() -> dict:
    return {"temperature": config.TEMPERATURE, "top_p": config.TOP_P, "top_k": config.TOP_K, "num_ctx": config.NUM_CTX}


def generate_stream(query: str, hits: list[dict]) -> Iterator[tuple[str, str]]:
    """Streamt (art, text)-Paare mit art = "thinking" oder "answer" (Baseline ohne Tools/Verlauf).

    qwen3:4b ist die Thinking-Variante. Mit think=True trennt Ollama den Denkprozess
    (message.thinking) sauber von der eigentlichen Antwort (message.content).
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(query, hits)}]
    for kind, val in _chat_loop(messages, []):
        if kind in ("thinking", "answer"):
            yield kind, val


def _ollama_stream(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    """Ein Chat-Aufruf über Ollama: ("thinking"|"answer", text) und am Ende ("calls", [{id, name, args}])."""
    kwargs = {"tools": llm_tools} if llm_tools else {}
    calls = []
    for part in _llm.chat(model=config.LLM_MODEL, messages=messages, think=True, stream=True,
                          options=_options(), **kwargs):
        msg = part["message"]
        if msg.get("thinking"):
            yield "thinking", msg["thinking"]
        if msg.get("content"):
            yield "answer", msg["content"]
        for c in msg.get("tool_calls") or []:
            calls.append({"id": None, "name": c["function"]["name"], "args": dict(c["function"]["arguments"] or {})})
    yield "calls", calls


def _cerebras_request(body: dict):
    """POST an die Cerebras-API mit Wiederholung bei Ratenlimit/Serverfehlern."""
    key = os.environ.get("CEREBRAS_API_KEY")
    if not key:
        try:
            from dotenv import load_dotenv
            load_dotenv(config.BASE_DIR / ".env")
            key = os.environ.get("CEREBRAS_API_KEY")
        except ImportError:
            pass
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
    """Ein Chat-Aufruf über die Cerebras-API (OpenAI-Format, Server-Sent Events), gleiche Ausgabe wie _ollama_stream."""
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
                last_usage["aufrufe"] = last_usage.get("aufrufe", 0) + 1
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
                for tc in d.get("tool_calls") or []:
                    c = calls.setdefault(tc.get("index", 0), {"id": None, "name": "", "arguments": ""})
                    c["id"] = tc.get("id") or c["id"]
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
        out.append({"id": c["id"], "name": c["name"], "args": args if isinstance(args, dict) else {}})
    yield "calls", out


def _llm_stream(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    if config.LLM_PROVIDER == "cerebras":
        return _cerebras_stream(messages, llm_tools)
    return _ollama_stream(messages, llm_tools)


def _assistant_msg(content: str, calls: list[dict]) -> dict:
    if config.LLM_PROVIDER == "cerebras":
        return {"role": "assistant", "content": content,
                "tool_calls": [{"id": c["id"], "type": "function",
                                "function": {"name": c["name"], "arguments": json.dumps(c["args"], ensure_ascii=False)}}
                               for c in calls]}
    return {"role": "assistant", "content": content,
            "tool_calls": [{"function": {"name": c["name"], "arguments": c["args"]}} for c in calls]}


def _tool_msg(call: dict, result: str) -> dict:
    if config.LLM_PROVIDER == "cerebras":
        return {"role": "tool", "tool_call_id": call["id"], "content": result}
    return {"role": "tool", "tool_name": call["name"], "content": result}


def _chat_loop(messages: list[dict], llm_tools: list[dict]) -> Iterator[tuple[str, object]]:
    """Chat mit optionalem Function Calling. Liefert ("thinking"|"answer", text) und ("tool", call-dict)."""
    for _ in range(MAX_TOOL_ROUNDS + 1):
        content, calls = "", []
        for kind, val in _llm_stream(messages, llm_tools):
            if kind == "calls":
                calls = val
                continue
            if kind == "answer":
                content += val
            yield kind, val
        if not calls:
            return
        messages.append(_assistant_msg(content, calls))
        for c in calls:
            name, args = c["name"], c["args"]
            if name == "rueckfrage":
                frage = str(args.get("frage", "")).strip() or "Können Sie die Frage präzisieren?"
                yield "tool", {"tool": "rueckfrage", "eingabe": args, "ergebnis": frage}
                yield "answer", ("\n\n" if content else "") + frage
                return
            if name == "rechner":
                result = tools.rechner(args.get("ausdruck", ""))
            else:
                result = f"Fehler: unbekanntes Tool {name}"
            yield "tool", {"tool": name, "eingabe": args, "ergebnis": result}
            messages.append(_tool_msg(c, result))
    # Tool-Budget erschöpft: letzte Runde ohne Tools erzwingen
    for kind, val in _llm_stream(messages, []):
        if kind != "calls":
            yield kind, val


def _history_text(history: list[dict] | None) -> list[dict]:
    out = []
    for m in history or []:
        c = m.get("content")
        if isinstance(c, list):                       # Gradio kann Inhalte als Teile-Liste liefern
            c = " ".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in c)
        if m.get("role") in ("user", "assistant") and isinstance(c, str) and c.strip():
            out.append({"role": m["role"], "content": c.strip()})
    return out


REPROMPT = """Du ergänzt Suchanfragen für eine Dokumentensuche über Berichte der Volkswagen AG (Geschäftsberichte,
Zwischenberichte, Pressemitteilungen, Ad-hoc-Mitteilungen 2021–2026). Die Suche vergleicht die Anfrage mit Textabschnitten dieser
Berichte. Die Nutzerfrage bleibt in der Suche erhalten; du lieferst die Begriffe, mit denen die gesuchte Stelle im Bericht formuliert ist.
Regeln:
1. Übernimm jeden Namen, jede Marke, Person, Gesellschaft, Zahl und Jahreszahl aus Frage und Verlauf wörtlich (Tippfehler korrigieren).
2. Übersetze Umgangssprache und Abkürzungen in die Fachbegriffe der Finanzberichterstattung und nenne bei Bedarf die übliche
   Bezeichnung der Kennzahl in den Berichten (z. B. „Gewinn vor Steuern“ → „Ergebnis vor Steuern“, „Mitarbeiter“ → „Belegschaft“).
3. Zeitraum: Nur ausdrücklich genannte Zeiträume ausschreiben (z. B. „Q1 24“ → „erstes Quartal 2024“) und relative Angaben
   („letztes Jahr“, „im Vorjahr“) auf das heutige Datum {heute} beziehen. Steht kein Zeitraum in Frage oder Verlauf, nenne keinen.
4. Folgefragen mit dem Verlauf zu einer vollständigen Frage machen.
5. Keine Zahlenwerte erfinden, keine Antwort geben, keine Annahmen über Ergebnisse. Höchstens 30 Wörter, Deutsch.
Antworte nur mit JSON: {{"suchanfrage": "..."}}"""


def reprompt(query: str, hist: list[dict], today: date) -> str | None:
    """RePrompter (Runde 21): Frage → Suchanfrage in Berichtssprache. None bei Fehler (dann sucht die Pipeline wie bisher)."""
    verlauf = "\n".join(f"{m['role']}: {m['content'][:300]}" for m in hist[-4:])
    messages = [{"role": "system", "content": REPROMPT.format(heute=today.strftime("%d.%m.%Y"))},
                {"role": "user", "content": (f"Bisheriger Verlauf:\n{verlauf}\n\n" if verlauf else "") + f"Frage: {query}"}]
    try:
        if config.LLM_PROVIDER == "cerebras":
            body = {"model": config.CEREBRAS_MODEL, "messages": messages, "stream": False,
                    "reasoning_effort": config.REPROMPT_REASONING, "temperature": config.REPROMPT_TEMPERATURE,
                    "response_format": {"type": "json_object"}}
            with _cerebras_request(body) as resp:
                data = json.loads(resp.read())
            u = data.get("usage") or {}
            for k in ("prompt_tokens", "completion_tokens"):
                last_usage[k] = last_usage.get(k, 0) + (u.get(k) or 0)
            last_usage["aufrufe"] = last_usage.get("aufrufe", 0) + 1
            text = data["choices"][0]["message"].get("content") or ""
        else:
            text = _llm.chat(model=config.LLM_MODEL, messages=messages, think=True, format="json",
                             options=_options())["message"]["content"]
        q = str(json.loads(text).get("suchanfrage", "")).strip()
        return q or None
    except Exception:
        return None


def run(query: str, collection_name: str, n_results: int = config.N_RESULTS,
        history: list[dict] | None = None, today: date | None = None) -> Iterator[tuple[str, object]]:
    """Komplette Pipeline. Liefert Ereignisse:
       ("tool", call-dict) · ("hits", list[dict]) · ("thinking", text) · ("answer", text)
    """
    f = config.FEATURES
    last_usage.clear()
    today = today or date.today()
    hist = _history_text(history) if f.get("chatverlauf") else []
    hinweise: list[str] = []

    # 1. Folgefrage: Suche mit der vorherigen Nutzerfrage anreichern
    context_q = query
    if hist:
        last_user = next((m["content"] for m in reversed(hist) if m["role"] == "user"), "")
        context_q = f"{last_user} {query}".strip()

    # 2.–4. Vorverarbeitende Werkzeuge
    per = None
    if f.get("periode"):
        per = tools.periode(context_q, today)
        yield "tool", {"tool": "periode", "eingabe": context_q, "ergebnis": per}
        if per:
            hinweise += per["hinweise"]
    glo = None
    if f.get("glossar"):
        glo = tools.glossar(context_q)
        yield "tool", {"tool": "glossar", "eingabe": context_q, "ergebnis": glo}
        if glo:
            hinweise += glo["definitionen"]
    vgl = None
    if f.get("vergleich"):
        # vergleich braucht die Jahreszahlen; ohne aktives periode-Tool parst es sie intern (ohne Prompt-Hinweise)
        vgl = tools.vergleich(context_q, per if f.get("periode") else tools.periode(context_q, today))
        yield "tool", {"tool": "vergleich", "eingabe": context_q, "ergebnis": vgl}

    # Runde 21: RePrompter – Begriffe in Berichtssprache ergänzen die Nutzerfrage in der Suche
    rp = None
    if f.get("reprompter"):
        rp = reprompt(query, hist, today)
        yield "tool", {"tool": "reprompter", "eingabe": query, "ergebnis": rp}

    # 5. Retrieval
    # Runde 6: Zeitraum-Zusatz in der Suche verdrängte Chunks mit Pflichtzahlen → periode wirkt nur über die Prompt-Hinweise
    per_zusatz = (per or {}).get("suchzusatz") if config.PERIODE_SUCHZUSATZ else None
    expanded = " ".join(x for x in (context_q, per_zusatz) if x)
    queries = [query] if expanded == query else [context_q, expanded]
    queries = list(dict.fromkeys(queries))
    if vgl:
        queries += [(s["suche"], s["filter"]) for s in vgl["teilsuchen"]]
    # Runde 16: ohne Vergleich zusätzlich im Bericht des erkannten Zeitraums suchen (Filter statt Textzusatz, vgl. Runde 6)
    wheres = tools.berichtsfilter(per, context_q) if per and not vgl and config.PERIODE_FILTER else []
    if wheres:
        yield "tool", {"tool": "periode", "eingabe": "Berichtsfilter", "ergebnis": wheres}
    alt = ()
    if rp:
        # Die Nutzerfrage bleibt immer Teil der Suche (nichts geht verloren), die Umformulierung ergänzt Fachbegriffe/Zeitraum
        combined = f"{context_q} {rp}"
        if config.REPROMPT_RERANK:
            alt, queries = (queries[0],), [combined, *queries[1:]]
        else:
            alt = (combined,)
    hits = (retrieve(queries[0], collection_name, n_results, extra_wheres=wheres, alt_queries=alt) if len(queries) == 1
            else retrieve_multi(queries, collection_name, n_results, alt_queries=alt))
    # glossar: Suche mit Fachbegriffen ERGÄNZT die Treffer (bis GLOSSAR_EXTRA zusätzliche Chunks), statt Plätze der
    # Originalsuche zu belegen – Lehre aus Runde 6 (Verdrängung von Pflichtzahlen-Chunks)
    if glo and glo.get("suchzusatz") and config.GLOSSAR_EXTRA > 0:
        seen = {(h["meta"].get("source"), h["meta"].get("page"), h["text"][:80]) for h in hits}
        extra = []
        for h in retrieve(f"{context_q} {glo['suchzusatz']}", collection_name, n_results):
            key = (h["meta"].get("source"), h["meta"].get("page"), h["text"][:80])
            if key not in seen:
                seen.add(key)
                extra.append(h)
            if len(extra) >= config.GLOSSAR_EXTRA:
                break
        hits = hits + extra
    # Runde 18: Aufzählungsfragen – alle passenden Dokumente per Metadaten, vor den Suchtreffern
    if f.get("auflistung"):
        auf = tools.auflistung(context_q, per if f.get("periode") else tools.periode(context_q, today))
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
    messages = [{"role": "system", "content": system_prompt(today)}, *hist,
                {"role": "user", "content": build_prompt(query, hits, hinweise)}]
    llm_tools = [tools.LLM_TOOLS[t] for t in ("rechner", "rueckfrage") if f.get(t)]
    yield from _chat_loop(messages, llm_tools)


def answer(query: str, collection_name: str, n_results: int = config.N_RESULTS) -> tuple[str, list[dict]]:
    """Nicht-streamende Variante, z. B. für die automatisierte Evaluation."""
    hits, text = [], ""
    for kind, val in run(query, collection_name, n_results):
        if kind == "hits":
            hits = val
        elif kind == "answer":
            text += val
    return text.strip(), hits
