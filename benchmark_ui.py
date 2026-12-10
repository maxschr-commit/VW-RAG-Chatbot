"""Admin-Bereich „Benchmark“ im Frontend: Golden Dataset laden, Lauf starten, Ergebnisse ansehen und herunterladen.

Wird von app.py als eigener Tab eingebunden. Die eigentliche Logik liegt im Paket eval/.
"""
import threading
from pathlib import Path

import gradio as gr
import pandas as pd

import config
import rag
from eval import judge, models, report, runner

_stop = threading.Event()          # Stopp-Signal für den laufenden Benchmark
LEVELS = ["Gesamt", "Schwierigkeit", "Prüfdimensionen", "Quellentypen", "Erwartete Tools"]
QUESTION_COLS = ["id", "schwierigkeit", "context_precision", "context_recall", "semantic_similarity",
                 "judge_korrektheit", "judge_vollstaendigkeit", "judge_belegtreue", "judge_struktur",
                 "verhalten_ok", "total_s", "judge_fazit"]


# ---------- Dataset ----------

def load_dataset(upload_path: str | None):
    path = upload_path or str(config.GOLDEN_DATASET)
    try:
        g = runner.load_dataset(path)
    except Exception as e:
        return None, f"⚠️ Dataset konnte nicht geladen werden: {e}", gr.update(choices=[], value=[])
    items = g["items"]
    dist = pd.Series([i.get("difficulty", "?") for i in items]).value_counts().to_dict()
    info = (f"✅ **{g['meta'].get('name', Path(path).name)}** · Version {g['meta'].get('version', '?')} · "
            f"{len(items)} Fragen ({', '.join(f'{v} {k}' for k, v in dist.items())}) · "
            f"Bezugsdatum {g['meta'].get('erstellt', '–')}")
    choices = [(f"{i['id']} · {i.get('difficulty', '')} · {i['question'][:70]}", i["id"]) for i in items]
    return path, info, gr.update(choices=choices, value=[])


# ---------- Lauf ----------

def _judge_status() -> str:
    ok, info = judge.available()
    return ("✅ " if ok else "⚠️ ") + "Judge: " + info

def _run_choices():
    return [p.name for p in runner.list_runs()]


def start_run(dataset_path, ids, strategy, embedding, k, use_judge, note):
    if not dataset_path:
        yield "⚠️ Bitte zuerst ein Dataset laden.", models.status_text(), gr.update()
        return
    if rag.collection_index().get((strategy, embedding)) is None:
        yield f"⚠️ Keine Collection für {strategy} + {embedding}.", models.status_text(), gr.update()
        return
    if use_judge and not judge.available()[0]:
        yield f"⚠️ {_judge_status()} – Lauf nicht gestartet (oder Judge abwählen).", models.status_text(), gr.update()
        return
    _stop.clear()
    cfg = runner.RunConfig(strategy=strategy, embedding=embedding, k=int(k), question_ids=list(ids or []),
                           use_judge=bool(use_judge), dataset_path=dataset_path, note=note or "")
    log: list[str] = []
    try:
        for ev in runner.run_benchmark(cfg, _stop):
            if isinstance(ev, tuple) and ev[0] == "FERTIG":
                log.append(f"✅ Fertig: {ev[1].name}")
                yield "\n".join(log[-40:]), models.status_text(), gr.update(choices=_run_choices(), value=ev[1].name)
                return
            log.append(str(ev))
            yield "\n".join(log[-40:]), models.status_text(), gr.update()
    except Exception as e:
        log.append(f"❌ Fehler: {e}")
        yield "\n".join(log[-40:]), models.status_text(), gr.update(choices=_run_choices())


def stop_run():
    _stop.set()
    return "⏹️ Stopp angefordert – die aktuelle Frage wird abgebrochen, danach werden alle Modelle entladen."


def rescore_run(run_id, use_judge):
    if not run_id:
        yield "⚠️ Bitte einen Lauf auswählen.", models.status_text(), gr.update()
        return
    _stop.clear()
    log = [f"Neu bewerten: {run_id}"]
    try:
        for msg in runner.rescore(config.RUNS_PATH / run_id, use_judge=bool(use_judge), stop=_stop):
            log.append(str(msg))
            yield "\n".join(log[-40:]), models.status_text(), gr.update()
        log.append("✅ Fertig")
    except Exception as e:
        log.append(f"❌ Fehler: {e}")
    # Wert neu setzen, damit die Ergebnisansicht aktualisiert wird
    yield "\n".join(log[-40:]), models.status_text(), gr.update(choices=_run_choices(), value=run_id)


def release_gpu():
    removed = models.release_all()
    return f"Entladen: {', '.join(removed) or '–'} · {models.status_text()}"


# ---------- Ergebnisse ----------

def show_run(run_id):
    empty = pd.DataFrame()
    if not run_id:
        return "_Kein Lauf ausgewählt._", empty, empty, empty, empty, empty, None
    d = config.RUNS_PATH / run_id
    if not (d / "manifest.json").exists():
        return "_Lauf nicht gefunden._", empty, empty, empty, empty, empty, None
    df = report.question_table(d)
    aggs = report.aggregates(df)
    if not df.empty and not (d / "report.xlsx").exists():
        report.write_report(d)
    if not df.empty and not (d / "kennzahlen_gesamt.csv").exists():
        report.write_csvs(d)                     # ältere Läufe ohne CSV nachträglich ergänzen
    candidates = [d / "report.xlsx", *sorted(d.glob("kennzahlen_*.csv")), config.RUNS_PATH / "kennzahlen_alle_laeufe.csv",
                  d / "answers.jsonl", d / "scores.jsonl", d / "manifest.json"]
    files = [str(p) for p in candidates if p.exists()]
    qt = df[[c for c in QUESTION_COLS if c in df.columns]] if not df.empty else empty
    return (report.summary_markdown(d), aggs.get("Schwierigkeit", empty), aggs.get("Prüfdimensionen", empty),
            aggs.get("Quellentypen", empty), aggs.get("Erwartete Tools", empty), qt, files or None)


def compare(run_a, run_b, level):
    if not run_a or not run_b:
        return pd.DataFrame({"Hinweis": ["Bitte zwei Läufe auswählen."]})
    return report.compare_runs(config.RUNS_PATH / run_a, config.RUNS_PATH / run_b, level)


def refresh_runs():
    ch = _run_choices()
    return (gr.update(choices=ch, value=ch[0] if ch else None), gr.update(choices=ch), gr.update(choices=ch),
            models.status_text())


# ---------- UI ----------

def build_tab(embedding_labels: dict) -> None:
    dataset_path = gr.State(None)
    gr.Markdown("### Benchmark (Admin)\nGolden Dataset durch die Pipeline schicken und automatisch bewerten: "
                "Context Precision/Recall, Semantic Similarity, LLM-as-a-Judge (Claude Sonnet über die CLI), "
                "Verhaltens-Check, Antwortzeit. Es ist immer nur das Modell geladen, das die aktuelle Phase braucht.")
    with gr.Row():
        with gr.Column(scale=3):
            with gr.Group():
                gr.Markdown("**1 · Golden Dataset**")
                with gr.Row():
                    upload = gr.File(label="Eigenes Dataset (JSON, optional)", file_types=[".json"], type="filepath")
                    load_default = gr.Button("Standard-Dataset laden")
                ds_info = gr.Markdown("_Noch kein Dataset geladen._")
                ids = gr.Dropdown(label="Fragen (leer = alle)", multiselect=True, choices=[])
        with gr.Column(scale=2):
            with gr.Group():
                gr.Markdown("**2 · Konfiguration**")
                strategy = gr.Radio([(l, k) for k, l in config.STRATEGIES.items()], value=config.DEFAULT_STRATEGY,
                                    label="Chunking-Strategie")
                embedding = gr.Radio([(embedding_labels[e], e) for e in config.EMBEDDINGS],
                                     value=config.DEFAULT_EMBEDDING, label="Embedding-Modell")
                k = gr.Slider(1, 20, value=config.N_RESULTS, step=1, label="Anzahl Treffer (k)")
                use_judge = gr.Checkbox(value=True, label=f"LLM-as-a-Judge (Claude {config.JUDGE_MODEL}, zählt aufs Abo-Kontingent)")
                judge_info = gr.Markdown(_judge_status())
                note = gr.Textbox(label="Notiz zur Iteration (optional)", placeholder="z. B. Baseline ohne Tools")
    with gr.Row():
        start = gr.Button("▶ Benchmark starten", variant="primary")
        stop = gr.Button("⏹ Stopp")
        free = gr.Button("GPU freigeben")
    gpu = gr.Markdown(models.status_text())
    log = gr.Textbox(label="Fortschritt", lines=10, max_lines=10, autoscroll=True, interactive=False)

    gr.Markdown("---\n**3 · Ergebnisse**")
    with gr.Row():
        run_dd = gr.Dropdown(label="Lauf", choices=_run_choices(), scale=4)
        refresh = gr.Button("↻ Läufe aktualisieren", scale=1)
        rescore = gr.Button("Neu bewerten (ohne neu zu generieren)", scale=2)
    summary = gr.Markdown()
    with gr.Tabs():
        with gr.Tab("Schwierigkeit"):
            t_diff = gr.Dataframe(wrap=True)
        with gr.Tab("Prüfdimensionen"):
            t_dim = gr.Dataframe(wrap=True)
        with gr.Tab("Quellentypen"):
            t_src = gr.Dataframe(wrap=True)
        with gr.Tab("Erwartete Tools"):
            t_tools = gr.Dataframe(wrap=True)
        with gr.Tab("Je Frage"):
            t_q = gr.Dataframe(wrap=True)
    downloads = gr.File(label="Download (Excel-Report, Kennzahlen als CSV, Rohdaten)", file_count="multiple", interactive=False)

    gr.Markdown("---\n**4 · Läufe vergleichen** (Δ = B − A, z. B. Baseline gegen neue Iteration)")
    with gr.Row():
        run_a = gr.Dropdown(label="Lauf A", choices=_run_choices())
        run_b = gr.Dropdown(label="Lauf B", choices=_run_choices())
        level = gr.Radio(LEVELS, value="Gesamt", label="Ebene")
        cmp_btn = gr.Button("Vergleichen")
    cmp_out = gr.Dataframe(wrap=True)

    # Verdrahtung
    load_default.click(lambda: load_dataset(None), None, [dataset_path, ds_info, ids])
    upload.upload(load_dataset, upload, [dataset_path, ds_info, ids])
    start.click(start_run, [dataset_path, ids, strategy, embedding, k, use_judge, note], [log, gpu, run_dd],
                concurrency_limit=1, concurrency_id="benchmark")
    stop.click(stop_run, None, log)
    free.click(release_gpu, None, gpu)
    results = [summary, t_diff, t_dim, t_src, t_tools, t_q, downloads]
    rescore.click(rescore_run, [run_dd, use_judge], [log, gpu, run_dd],
                  concurrency_limit=1, concurrency_id="benchmark").then(show_run, run_dd, results)
    run_dd.change(show_run, run_dd, results)
    refresh.click(refresh_runs, None, [run_dd, run_a, run_b, gpu]).then(show_run, run_dd, results)
    cmp_btn.click(compare, [run_a, run_b, level], cmp_out)
