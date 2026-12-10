"""Aggregation der Benchmark-Ergebnisse und Excel-Export.

Jede Metrik wird gesamt, je Schwierigkeit, je Prüfdimension, je Quellentyp und je erwartetem Tool
ausgewertet – so wird sichtbar, WO die Pipeline schwächelt, nicht nur WIE GUT sie insgesamt ist.
"""
import json
from pathlib import Path

import pandas as pd

from eval.judge import CRITERIA

# Spalte -> (Anzeigename, Erklärung) – Reihenfolge = Reihenfolge in Übersicht und Excel
METRICS = {
    "context_precision": ("Context Precision", "Retrieval: Stehen relevante Chunks oben? Average Precision über Top-k (0–1)."),
    "context_recall": ("Context Recall", "Retrieval: Anteil der Belegseiten des Golden Datasets unter den Top-k (0–1)."),
    "context_fact_recall": ("Context Recall (Fakten)", "Retrieval, Zusatzvariante: Anteil der zahlenhaltigen Pflichtinhalte im Kontext (0–1)."),
    "semantic_similarity": ("Semantic Similarity", "Kosinus-Ähnlichkeit Antwort ↔ Musterlösung, Sentence-BERT mehrsprachig (0–1)."),
    "judge_korrektheit": ("Judge: Korrektheit", "LLM-as-a-Judge (1–4): Zahlen und Aussagen stimmen mit der Musterlösung überein."),
    "judge_vollstaendigkeit": ("Judge: Vollständigkeit", "LLM-as-a-Judge (1–4): Pflichtinhalte und Teilfragen abgedeckt."),
    "judge_belegtreue": ("Judge: Belegtreue", "LLM-as-a-Judge (1–4): Aussagen durch zitierte Quellen [n] gedeckt."),
    "judge_struktur": ("Judge: Struktur/Prägnanz", "LLM-as-a-Judge (1–4): Struktur, Grammatik, Prägnanz."),
    "judge_gesamt": ("Judge: Gesamt", "Mittelwert der vier Judge-Kriterien (1–4)."),
    "verhalten_ok": ("Verhalten erfüllt", "Anteil Fragen mit gefordertem Verhalten (Antwort/Ablehnung/Rückfrage/Prämisse). Judge, sonst Heuristik."),
    "total_s": ("Antwortzeit gesamt [s]", "Retrieval + Denkphase + Antwort, je Frage."),
    "retrieval_s": ("davon Retrieval [s]", "Embedding der Frage + Vektorsuche."),
    "thinking_s": ("davon Denkphase [s]", "Zeit bis zum ersten Antwort-Token (qwen3 Thinking)."),
    "answer_s": ("davon Antwort [s]", "Zeit vom ersten bis zum letzten Antwort-Token."),
}
SUMMARY_COLS = ["context_precision", "context_recall", "semantic_similarity", "judge_korrektheit",
                "judge_vollstaendigkeit", "judge_belegtreue", "judge_gesamt", "verhalten_ok", "total_s"]


def _read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def _dataset(run_dir: Path) -> dict:
    snap = run_dir / "dataset_snapshot.json"
    if snap.exists():
        return json.loads(snap.read_text(encoding="utf-8"))
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    return json.loads(Path(man["dataset"]["pfad"]).read_text(encoding="utf-8"))


def question_table(run_dir: Path, g: dict | None = None) -> pd.DataFrame:
    """Eine Zeile je Frage mit allen Metriken, Antwort und Judge-Begründungen."""
    run_dir = Path(run_dir)
    g = g or _dataset(run_dir)
    items = {i["id"]: i for i in g["items"]}
    answers = {a["id"]: a for a in _read_jsonl(run_dir / "answers.jsonl")}
    rows = []
    for s in _read_jsonl(run_dir / "scores.jsonl"):
        it, a, j = items.get(s["id"], {}), answers.get(s["id"], {}), s.get("judge") or {}
        r = {"id": s["id"], "schwierigkeit": it.get("difficulty"), "thema": it.get("topic"),
             "pruefdimensionen": it.get("test_focus", []),
             "quellentypen": sorted({x["doc_type"] for x in it.get("sources", [])}),
             "erwartete_tools": it.get("expected_tools", []),
             **{k: s.get(k) for k in ("context_precision", "context_recall", "context_fact_recall",
                                      "semantic_similarity", "total_s", "retrieval_s", "thinking_s", "answer_s")}}
        ok_scores = []
        for c in CRITERIA:
            v = (j.get(c) or {}).get("score") if not j.get("error") else None
            r[f"judge_{c}"] = v
            if v is not None:
                ok_scores.append(v)
        r["judge_gesamt"] = round(sum(ok_scores) / len(ok_scores), 2) if len(ok_scores) == len(CRITERIA) else None
        jv = j.get("verhalten_erfuellt") if not j.get("error") else None
        r["verhalten_ok"] = jv if jv is not None else s.get("behavior_heuristic_ok")
        r["verhalten_quelle"] = "Judge" if jv is not None else ("Heuristik" if s.get("behavior_heuristic_ok") is not None else "–")
        r.update({"verhalten_erwartet": s.get("behavior_expected"), "verhalten_beobachtet": s.get("behavior_observed"),
                  "frage": it.get("question"), "antwort": a.get("answer"), "musterloesung": it.get("reference_answer"),
                  "judge_fazit": j.get("fazit") or j.get("error"),
                  **{f"begruendung_{c}": (j.get(c) or {}).get("begruendung") for c in CRITERIA},
                  "begruendung_verhalten": j.get("verhalten_begruendung"),
                  "relevante_chunks": s.get("relevant_chunks"),
                  "top_quellen": " | ".join(f"{h['meta'].get('source')} S.{h['meta'].get('page')}" for h in a.get("hits", [])[:5])})
        rows.append(r)
    df = pd.DataFrame(rows)
    if not df.empty:
        df["verhalten_ok"] = df["verhalten_ok"].map(lambda v: None if v is None else float(bool(v)))
        for c in METRICS:                     # auch komplett leere Metrikspalten als Zahl führen (NaN)
            if c in df.columns:
                df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def _agg(df: pd.DataFrame, by: str | None, explode: bool = False) -> pd.DataFrame:
    cols = [c for c in METRICS if c in df.columns]
    d = df.explode(by) if explode else df
    if by is None:
        out = d[cols].mean(numeric_only=True).to_frame().T
        out.insert(0, "fragen", len(d))
    else:
        g = d.groupby(by, dropna=True)
        out = g[cols].mean(numeric_only=True)
        out.insert(0, "fragen", g.size())
        out.insert(1, "ids", g["id"].apply(lambda s: ", ".join(sorted(s))))
        out = out.reset_index()
    return out.round(3).rename(columns={k: v[0] for k, v in METRICS.items()})


def aggregates(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    if df.empty:
        return {}
    order = {"einfach": 0, "mittel": 1, "komplex": 2}
    diff = _agg(df, "schwierigkeit").sort_values("schwierigkeit", key=lambda s: s.map(order))
    # schwächste Dimensionen zuerst
    dims = _agg(df, "pruefdimensionen", explode=True).sort_values(
        [METRICS["judge_gesamt"][0], METRICS["context_recall"][0]], na_position="last")
    return {"Gesamt": _agg(df, None), "Schwierigkeit": diff,
            "Prüfdimensionen": dims.rename(columns={"pruefdimensionen": "Prüfdimension"}),
            "Quellentypen": _agg(df, "quellentypen", explode=True).rename(columns={"quellentypen": "Quellentyp"}),
            "Erwartete Tools": _agg(df, "erwartete_tools", explode=True).rename(columns={"erwartete_tools": "Tool"})}


def summary_markdown(run_dir: Path) -> str:
    """Kurzfassung für das Frontend."""
    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    df = question_table(run_dir)
    p = man["pipeline"]
    head = (f"**Lauf** `{man['run_id']}` · Status: {man['status']}  \n"
            f"Chunking **{p['chunking']}** · Embedding **{p['embedding']}** · k = {p['k']} · LLM `{p['llm']}` · "
            f"Prompt `{p['system_prompt_hash']}` · Dataset v{man['dataset']['version']} · "
            f"Judge: {man['evaluation']['judge'] or 'aus'}" + (f"  \nNotiz: {man['notiz']}" if man.get("notiz") else ""))
    if df.empty:
        return head + "\n\n_Noch keine Bewertungen (Metriken fehlen – ggf. „Neu bewerten“)._"
    tot = df.mean(numeric_only=True)
    def f(c, pct=False, sec=False):
        v = tot.get(c)
        if v is None or pd.isna(v):
            return "–"
        return f"{v:.0%}" if pct else (f"{v:.1f} s" if sec else f"{v:.2f}")
    lines = ["| Metrik | Wert |", "|---|---|",
             f"| Context Precision | {f('context_precision')} |", f"| Context Recall | {f('context_recall')} |",
             f"| Context Recall (Fakten) | {f('context_fact_recall')} |",
             f"| Semantic Similarity | {f('semantic_similarity')} |",
             f"| Judge Korrektheit / Vollständigkeit / Belegtreue / Struktur (1–4) | "
             f"{f('judge_korrektheit')} / {f('judge_vollstaendigkeit')} / {f('judge_belegtreue')} / {f('judge_struktur')} |",
             f"| Judge gesamt (1–4) | {f('judge_gesamt')} |",
             f"| Verhalten erfüllt | {f('verhalten_ok', pct=True)} |",
             f"| Antwortzeit Ø (Median) | {f('total_s', sec=True)} ({df['total_s'].median():.1f} s) |"]
    return head + f"\n\n{len(df)} Fragen bewertet\n\n" + "\n".join(lines)


def compare_runs(run_a: Path, run_b: Path, by: str = "Gesamt") -> pd.DataFrame:
    """Delta B − A je Metrik, gesamt oder je Prüfdimension/Schwierigkeit (Regression Testing)."""
    aa, bb = aggregates(question_table(Path(run_a))), aggregates(question_table(Path(run_b)))
    if by not in aa or by not in bb:
        return pd.DataFrame()
    a, b = aa[by], bb[by]
    key = a.columns[0] if by != "Gesamt" else None
    metric_cols = [v[0] for v in METRICS.values() if v[0] in a.columns and v[0] in b.columns]
    if key is None:
        rows = [{"Metrik": m, "A": a[m].iloc[0], "B": b[m].iloc[0], "Δ (B−A)": round(b[m].iloc[0] - a[m].iloc[0], 3)}
                for m in metric_cols]
        return pd.DataFrame(rows)
    m = a.set_index(key)[metric_cols].join(b.set_index(key)[metric_cols], lsuffix=" A", rsuffix=" B", how="outer")
    for c in metric_cols:
        m[f"Δ {c}"] = (m[f"{c} B"] - m[f"{c} A"]).round(3)
    return m[[f"Δ {c}" for c in metric_cols]].reset_index()


# ---------- CSV ----------
# Semikolon + Dezimalkomma + UTF-8 mit BOM: öffnet sich in deutschem Excel direkt korrekt.
CSV_OPTS = {"sep": ";", "decimal": ",", "encoding": "utf-8-sig", "index": False}
CSV_FILES = {"Gesamt": "kennzahlen_gesamt.csv", "Schwierigkeit": "kennzahlen_schwierigkeit.csv",
             "Prüfdimensionen": "kennzahlen_pruefdimensionen.csv", "Quellentypen": "kennzahlen_quellentypen.csv",
             "Erwartete Tools": "kennzahlen_tools.csv"}


def _flat(v):
    return ", ".join(map(str, v)) if isinstance(v, list) else v


def write_csvs(run_dir: Path, df: pd.DataFrame | None = None, aggs: dict | None = None) -> list[Path]:
    """Kennzahlen eines Laufs als CSV: gesamt, je Ebene und je Frage."""
    run_dir = Path(run_dir)
    df = question_table(run_dir) if df is None else df
    aggs = aggregates(df) if aggs is None else aggs
    out = []
    for name, fname in CSV_FILES.items():
        if name in aggs:
            aggs[name].to_csv(run_dir / fname, **CSV_OPTS)
            out.append(run_dir / fname)
    if not df.empty:
        q = df.map(_flat).rename(columns={k: v[0] for k, v in METRICS.items()})
        q.to_csv(run_dir / "kennzahlen_fragen.csv", **CSV_OPTS)
        out.append(run_dir / "kennzahlen_fragen.csv")
    return out


def write_runs_overview(runs_path: Path) -> Path | None:
    """Eine Zeile je Lauf mit Konfiguration und Gesamt-Kennzahlen (Iterationsreihe) -> runs/kennzahlen_alle_laeufe.csv"""
    rows = []
    for d in sorted(p for p in Path(runs_path).iterdir() if (p / "manifest.json").exists()):
        man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        df = question_table(d)
        if df.empty:
            continue
        p = man["pipeline"]
        row = {"lauf": man["run_id"], "gestartet": man.get("gestartet"), "status": man.get("status"),
               "notiz": man.get("notiz", ""), "chunking": p["chunking"], "embedding": p["embedding"], "k": p["k"],
               "llm": p["llm"], "temperature": p.get("temperature"), "system_prompt_hash": p.get("system_prompt_hash"),
               "tools": _flat(p.get("tools", [])), "dataset_version": man["dataset"].get("version"),
               "judge": man["evaluation"].get("judge"), "fragen": len(df)}
        means = df.mean(numeric_only=True)
        row.update({METRICS[c][0]: (round(means[c], 3) if c in means and pd.notna(means[c]) else None) for c in METRICS})
        rows.append(row)
    if not rows:
        return None
    out = Path(runs_path) / "kennzahlen_alle_laeufe.csv"
    pd.DataFrame(rows).to_csv(out, **CSV_OPTS)
    return out


# ---------- Excel ----------

def write_report(run_dir: Path, g: dict | None = None) -> Path:
    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    df = question_table(run_dir, g)
    aggs = aggregates(df)
    out = run_dir / "report.xlsx"

    flat = _flat
    cfg_rows = [("Lauf", man["run_id"]), ("Status", man["status"]), ("Gestartet", man["gestartet"]),
                ("Notiz", man.get("notiz", ""))]
    cfg_rows += [(f"Dataset: {k}", v) for k, v in man["dataset"].items()]
    cfg_rows += [(f"Pipeline: {k}", flat(v)) for k, v in man["pipeline"].items()]
    cfg_rows += [(f"Evaluation: {k}", v) for k, v in man["evaluation"].items()]
    metric_rows = [(v[0], v[1]) for v in METRICS.values()]

    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        pd.DataFrame(cfg_rows, columns=["Parameter", "Wert"]).to_excel(xw, sheet_name="Konfiguration", index=False)
        for name, t in aggs.items():
            t.to_excel(xw, sheet_name=name, index=False)
        if not df.empty:
            df.map(flat).rename(columns={k: v[0] for k, v in METRICS.items()}).to_excel(xw, sheet_name="Fragen", index=False)
        pd.DataFrame(metric_rows, columns=["Metrik", "Definition"]).to_excel(xw, sheet_name="Metriken", index=False)
        _format(xw.book)
    write_csvs(run_dir, df, aggs)
    write_runs_overview(run_dir.parent)
    return out


def _format(wb) -> None:
    from openpyxl.formatting.rule import ColorScaleRule
    from openpyxl.styles import Alignment, Font, PatternFill
    head = PatternFill("solid", fgColor="DCE6F1")
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font, c.fill = Font(bold=True), head
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
        for col in ws.columns:
            name = str(col[0].value or "")
            long = name in ("frage", "antwort", "musterloesung", "judge_fazit", "Wert", "Definition", "ids", "top_quellen") \
                or name.startswith("begruendung")
            ws.column_dimensions[col[0].column_letter].width = 60 if long else max(12, min(28, len(name) + 2))
            if long:
                for c in col[1:]:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
            # Farbskala: 0–1-Metriken und 1–4-Judge-Noten (rot = schwach, grün = gut)
            if name.startswith(("Context", "Semantic", "Verhalten")):
                lo, hi = 0, 1
            elif name.startswith("Judge"):
                lo, hi = 1, 4
            else:
                continue
            if ws.max_row < 2:                    # Blatt ohne Datenzeilen
                continue
            rng = f"{col[0].column_letter}2:{col[0].column_letter}{ws.max_row}"
            ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=lo, start_color="F8696B",
                                                              mid_type="num", mid_value=(lo + hi) / 2, mid_color="FFEB84",
                                                              end_type="num", end_value=hi, end_color="63BE7B"))
