"""Benchmark-Lauf: Golden Dataset durch die RAG-Pipeline schicken, bewerten, speichern.

Die Pipeline (rag.py) wird nur aufgerufen, nicht verändert. Ein Lauf besteht aus drei Phasen,
vor jeder Phase entlädt eval.models alle Modelle, die diese Phase nicht braucht:

  Phase 1  Generierung   GPU: LLM + Retrieval-Embedding     -> answers.jsonl
  Phase 2  Metriken      GPU: nur Similarity-Modell          -> scores.jsonl
  Phase 3  Judge         keine GPU (Claude Code CLI)         -> scores.jsonl (ergänzt)
  danach   Report        alle Modelle entladen               -> report.xlsx

run_benchmark() ist ein Generator, der Fortschrittsmeldungen liefert (fürs Frontend).
rescore() wiederholt Phase 2 + 3 auf gespeicherten Antworten, ohne neu zu generieren.

Baseline-Eigenschaften (alle Schalter in config.FEATURES aus, so wie der Chat im Frontend):
  - kein Chatverlauf: Folgefragen erhalten nur die letzte Nachricht
  - kein Datumskontext: relative Zeitangaben („dieses Jahr“) muss das Modell selbst auflösen
Ab Runde 5 werden Werkzeuge/Verlauf/Datum über config.FEATURES zugeschaltet; der Runner übergibt immer
item["history"] und das Dataset-Datum, rag.run() nutzt sie nur bei aktivem Schalter.
Die Tool-Aufrufe landen in answers.jsonl (tool_calls) und im Manifest (pipeline.tools/features).
"""
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import ollama

import config
import rag
from eval import judge, metrics, models, report


@dataclass
class RunConfig:
    strategy: str
    embedding: str
    k: int = config.N_RESULTS
    question_ids: list[str] = field(default_factory=list)   # leer = alle
    use_judge: bool = True
    judge_model: str = config.JUDGE_MODEL
    dataset_path: str = str(config.GOLDEN_DATASET)
    note: str = ""                                          # freie Notiz zur Iteration


# ---------- Dateien ----------

def load_dataset(path: str | Path) -> dict:
    g = json.loads(Path(path).read_text(encoding="utf-8"))
    if "items" not in g or not isinstance(g["items"], list):
        raise ValueError("Ungültiges Dataset: Feld 'items' fehlt.")
    for i in g["items"]:
        for f in ("id", "question", "reference_answer"):
            if f not in i:
                raise ValueError(f"Ungültiges Item {i.get('id', '?')}: Feld '{f}' fehlt.")
    return g


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def list_runs() -> list[Path]:
    if not config.RUNS_PATH.exists():
        return []
    return sorted((p for p in config.RUNS_PATH.iterdir() if (p / "manifest.json").exists()), reverse=True)


def load_run(run_dir: str | Path) -> dict:
    d = Path(run_dir)
    return {"dir": d,
            "manifest": json.loads((d / "manifest.json").read_text(encoding="utf-8")),
            "answers": _read_jsonl(d / "answers.jsonl"),
            "scores": _read_jsonl(d / "scores.jsonl")}


def _manifest(cfg: RunConfig, g: dict, collection: str, n: int) -> dict:
    return {
        "run_id": None, "status": "läuft", "gestartet": datetime.now().isoformat(timespec="seconds"),
        "notiz": cfg.note,
        "dataset": {"pfad": cfg.dataset_path, "name": g["meta"].get("name"), "version": g["meta"].get("version"),
                    "bezugsdatum": g["meta"].get("erstellt"), "fragen": n},
        "pipeline": {"chunking": cfg.strategy, "embedding": cfg.embedding, "collection": collection, "k": cfg.k,
                     "chunk_size": config.CHUNK_SIZE, "chunk_overlap": config.CHUNK_OVERLAP,
                     "llm": config.llm_name(), "llm_provider": config.LLM_PROVIDER,
                     "num_ctx": config.NUM_CTX if config.LLM_PROVIDER == "ollama" else None,
                     **config.llm_sampling(),
                     "system_prompt_hash": rag.prompt_hash(),
                     "chatverlauf_genutzt": bool(config.FEATURES.get("chatverlauf")),
                     "datum_im_prompt": bool(config.FEATURES.get("datum")),
                     "tools": ["retrieval", *rag.active_tools()], "features": dict(config.FEATURES),
                     "periode_suchzusatz": getattr(config, "PERIODE_SUCHZUSATZ", None),
                     "periode_filter": getattr(config, "PERIODE_FILTER", None),
                     "chunk_headers": getattr(config, "CHUNK_HEADERS", None),
                     "chunk_context": getattr(config, "CHUNK_CONTEXT", None),
                     "glossar_extra": getattr(config, "GLOSSAR_EXTRA", None),
                     "hybrid": config.HYBRID, "hybrid_pool": config.HYBRID_POOL, "rrf_k": config.RRF_K,
                     "reranker": config.RERANK_MODEL if config.RERANK else None},
        "evaluation": {"similarity_model": config.SIMILARITY_MODEL,
                       "judge": f"claude-cli/{cfg.judge_model}" if cfg.use_judge else None},
        "question_ids": cfg.question_ids,
    }


# ---------- Phase 1: Generierung ----------

def _dataset_date(g: dict) -> date | None:
    try:
        return date.fromisoformat(str(g["meta"].get("erstellt", ""))[:10])
    except ValueError:
        return None


def _warmup(embedding: str) -> None:
    """Lädt die Modelle vorab, damit die erste Frage keine Ladezeit in der Antwortzeit hat."""
    client = ollama.Client(host=config.OLLAMA_HOST)
    if config.LLM_PROVIDER == "ollama":
        client.generate(model=config.LLM_MODEL, prompt="", options={"num_ctx": config.NUM_CTX})
    if (m := models.retrieval_model(embedding)):
        client.embed(model=m, input=["warmup"])


def _answer_one(item: dict, collection: str, k: int, stop: threading.Event, today: date | None = None) -> dict:
    """Eine Frage durch rag.run(). Verlauf (item["history"]) und Datum nutzt die Pipeline nur, wenn
    die entsprechenden Schalter in config.FEATURES an sind."""
    t0 = time.perf_counter()
    hits, tool_calls = [], []
    t_ret = None
    answer, thinking_chars, t_first, aborted = "", 0, None, False
    t1 = t0
    for kind, val in rag.run(item["question"], collection, k, history=item.get("history"), today=today):
        if stop.is_set():
            aborted = True
            break
        if kind == "hits":
            hits = val
            t_ret = time.perf_counter() - t0
            t1 = time.perf_counter()
        elif kind == "tool":
            tool_calls.append(val)
        elif kind == "thinking":
            thinking_chars += len(val)
        else:
            if t_first is None:
                t_first = time.perf_counter()
            answer += val
    t_end = time.perf_counter()
    t_ret = t_ret if t_ret is not None else t_end - t0
    t_first = t_first or t_end
    return {
        "id": item["id"], "question": item["question"], "answer": answer.strip(), "aborted": aborted,
        "hits": [{"text": h["text"], "meta": h["meta"], "distance": None if h["distance"] is None else round(h["distance"], 4)} for h in hits],
        "timing": {"retrieval_s": round(t_ret, 2), "thinking_s": round(t_first - t1, 2),
                   "answer_s": round(t_end - t_first, 2), "total_s": round(t_end - t0, 2)},
        "thinking_chars": thinking_chars, "tool_calls": tool_calls,
        **({"usage": dict(rag.last_usage)} if rag.last_usage else {}),
    }


# ---------- Phase 2 + 3: Bewertung ----------

def _score(run_dir: Path, g: dict, cfg_judge: tuple[bool, str], stop: threading.Event,
           early: dict | None = None):
    """early = {"executor": ..., "futures": {id: Future}}: Judge-Aufrufe, die schon während der
    Generierung gestartet wurden (Judge läuft in der Cloud, blockiert die GPU nicht)."""
    items = {i["id"]: i for i in g["items"]}
    answers = [a for a in _read_jsonl(run_dir / "answers.jsonl") if a["id"] in items]
    if not answers:
        yield "Keine Antworten zum Bewerten gefunden."
        return

    # Phase 2: nur das Similarity-Modell auf der GPU
    removed = models.ensure_only({config.SIMILARITY_MODEL})
    yield f"Phase 2 · Metriken – entladen: {', '.join(removed) or '–'} · {models.status_text()}"
    scores = []
    for a in answers:
        s = {"id": a["id"], **metrics.score_item(items[a["id"]], a), **a["timing"]}
        scores.append(s)
    sims = metrics.semantic_similarities([(a["answer"], items[a["id"]]["reference_answer"]) for a in answers])
    for s, sim in zip(scores, sims):
        s["semantic_similarity"] = sim
    models.unload(config.SIMILARITY_MODEL)
    _write_jsonl(run_dir / "scores.jsonl", scores)
    yield f"Phase 2 fertig: {len(scores)} Fragen bewertet · {models.status_text()}"

    # Phase 3: Judge über die Claude CLI – keine GPU nötig, also alles entladen
    use_judge, judge_model = cfg_judge
    if use_judge:
        models.release_all()
        ok, info = judge.available()
        if not ok:
            yield f"⚠️ Judge nicht verfügbar ({info}) – übersprungen, später mit „Neu bewerten“ nachholbar."
        else:
            dataset_date = g["meta"].get("erstellt", "")
            by_id = {s["id"]: s for s in scores}
            done = 0
            with ThreadPoolExecutor(max_workers=config.JUDGE_WORKERS) as ex:
                pre = (early or {}).get("futures", {})
                futs = {(pre[a["id"]] if a["id"] in pre
                         else ex.submit(judge.judge_one, items[a["id"]], a, judge_model, dataset_date)): a["id"]
                        for a in answers}
                for f in as_completed(futs):
                    qid = futs[f]
                    by_id[qid]["judge"] = f.result()
                    done += 1
                    err = by_id[qid]["judge"].get("error")
                    yield f"Phase 3 · Judge {done}/{len(answers)} · {qid}" + (f" ⚠️ {err}" if err else "")
                    if stop.is_set():
                        for other in futs:
                            other.cancel()
                        yield "Judge abgebrochen."
                        break
            _write_jsonl(run_dir / "scores.jsonl", scores)

    try:                                       # ein Report-Fehler darf die gespeicherten Ergebnisse nicht gefährden
        report.write_report(run_dir, g)
        yield f"Report geschrieben: {run_dir / 'report.xlsx'}"
    except Exception as e:
        yield f"⚠️ Excel-Report fehlgeschlagen ({e}) – Rohdaten liegen in answers.jsonl / scores.jsonl."


def rescore(run_dir: str | Path, use_judge: bool = True, judge_model: str = config.JUDGE_MODEL,
            stop: threading.Event | None = None):
    """Phase 2 + 3 erneut auf gespeicherten Antworten (z. B. nach Änderung am Judge-Prompt)."""
    run_dir, stop = Path(run_dir), stop or threading.Event()
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    snap = run_dir / "dataset_snapshot.json"                 # exakt das Dataset, mit dem generiert wurde
    g = load_dataset(snap if snap.exists() else man["dataset"]["pfad"])
    man["evaluation"]["judge"] = f"claude-cli/{judge_model}" if use_judge else None
    man["neu_bewertet"] = datetime.now().isoformat(timespec="seconds")
    _write_json(run_dir / "manifest.json", man)
    try:
        yield from _score(run_dir, g, (use_judge, judge_model), stop)
        if not man["status"].startswith("abgebrochen"):
            man["status"] = "fertig"
        _write_json(run_dir / "manifest.json", man)
    finally:
        models.release_all()


# ---------- Gesamtlauf ----------

def run_benchmark(cfg: RunConfig, stop: threading.Event | None = None):
    """Generator: liefert Fortschrittstexte, am Ende ("FERTIG", run_dir)."""
    stop = stop or threading.Event()
    g = load_dataset(cfg.dataset_path)
    items = [i for i in g["items"] if not cfg.question_ids or i["id"] in cfg.question_ids]
    coll = rag.collection_index().get((cfg.strategy, cfg.embedding))
    if coll is None:
        raise ValueError(f"Keine Collection für {cfg.strategy} + {cfg.embedding}.")

    run_id = f"{datetime.now():%Y-%m-%d_%H%M%S}_{cfg.strategy}_{cfg.embedding}_k{cfg.k}"
    run_dir = config.RUNS_PATH / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    man = _manifest(cfg, g, coll["name"], len(items))
    man["run_id"] = run_id
    _write_json(run_dir / "manifest.json", man)
    _write_json(run_dir / "dataset_snapshot.json", g)          # exakt das Dataset dieses Laufs

    try:
        # Phase 1: nur LLM + Retrieval-Embedding auf der GPU
        needed = ({config.LLM_MODEL} if config.LLM_PROVIDER == "ollama" else set()) | ({m} if (m := models.retrieval_model(cfg.embedding)) else set())
        removed = models.ensure_only(needed)
        yield f"Phase 1 · Generierung – entladen: {', '.join(removed) or '–'} · Modelle werden geladen …"
        _warmup(cfg.embedding)
        yield f"Lauf {run_id} · {len(items)} Fragen · {models.status_text()}"

        answers = []
        # Judge parallel zur Generierung: jede fertige Antwort geht sofort an den Judge (Cloud, keine GPU)
        early = None
        if cfg.use_judge and judge.available()[0]:
            early = {"executor": ThreadPoolExecutor(max_workers=config.JUDGE_WORKERS), "futures": {}}
        today = _dataset_date(g)                               # relative Zeitangaben beziehen sich aufs Dataset-Datum
        t_start = time.time()
        for n, item in enumerate(items, 1):
            if stop.is_set():
                break
            yield f"Phase 1 · Frage {n}/{len(items)} · {item['id']} …"
            try:
                rec = _answer_one(item, coll["name"], cfg.k, stop, today)
            except Exception as e:
                rec = {"id": item["id"], "question": item["question"], "answer": "", "aborted": False, "hits": [],
                       "timing": {"retrieval_s": None, "thinking_s": None, "answer_s": None, "total_s": None},
                       "thinking_chars": 0, "tool_calls": [], "error": str(e)}
            if rec.get("aborted"):
                break
            answers.append(rec)
            if early is not None and not rec.get("error"):
                early["futures"][rec["id"]] = early["executor"].submit(
                    judge.judge_one, item, rec, cfg.judge_model, g["meta"].get("erstellt", ""))
            with open(run_dir / "answers.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            eta = (time.time() - t_start) / n * (len(items) - n)
            yield (f"Phase 1 · Frage {n}/{len(items)} · {item['id']} fertig in {rec['timing']['total_s']} s"
                   + (f" ⚠️ {rec['error']}" if rec.get("error") else "") + f" · Rest ca. {eta / 60:.0f} min")

        if stop.is_set():
            if early is not None:
                early["executor"].shutdown(wait=False, cancel_futures=True)
            man["status"] = f"abgebrochen nach {len(answers)}/{len(items)} Fragen"
            _write_json(run_dir / "manifest.json", man)
            yield f"⏹️ {man['status']} – mit „Neu bewerten“ lassen sich die vorhandenen Antworten auswerten."
            yield ("FERTIG", run_dir)
            return

        try:
            yield from _score(run_dir, g, (cfg.use_judge, cfg.judge_model), stop, early)
        finally:
            if early is not None:
                early["executor"].shutdown(wait=False, cancel_futures=True)
        man["status"] = "fertig"
        man["beendet"] = datetime.now().isoformat(timespec="seconds")
        _write_json(run_dir / "manifest.json", man)
        yield ("FERTIG", run_dir)
    except Exception as e:
        man["status"] = f"Fehler: {e}"
        _write_json(run_dir / "manifest.json", man)
        raise
    finally:
        models.release_all()                                   # GPU nach jedem Lauf komplett freigeben
