"""Fehlende Judge-Bewertungen eines Laufs nachholen (nur Fragen ohne gültiges Judge-Ergebnis).

Günstiger als ein komplettes --rescore, wenn einzelne CLI-Aufrufe sporadisch scheitern.
Aufruf: python -m eval.fill_judge runs/<lauf>
"""
import json
import sys
from pathlib import Path

import config
from eval import judge, report, runner


def main(run_dir: str) -> int:
    d = Path(run_dir)
    g = runner.load_dataset(d / "dataset_snapshot.json")
    items = {i["id"]: i for i in g["items"]}
    answers = {a["id"]: a for a in runner._read_jsonl(d / "answers.jsonl")}
    scores = runner._read_jsonl(d / "scores.jsonl")
    model = (json.loads((d / "manifest.json").read_text(encoding="utf-8"))["evaluation"]["judge"] or "").split("/")[-1] \
        or config.JUDGE_MODEL
    missing = [s for s in scores if not s.get("judge") or s["judge"].get("error")]
    print(f"{len(missing)} fehlende Judge-Bewertungen: {[s['id'] for s in missing]}")
    for s in missing:
        s["judge"] = judge.judge_one(items[s["id"]], answers[s["id"]], model, g["meta"].get("erstellt", ""))
        print(s["id"], "⚠️ " + s["judge"]["error"] if s["judge"].get("error") else "ok")
    runner._write_jsonl(d / "scores.jsonl", scores)
    report.write_report(d, g)
    return 0


if __name__ == "__main__":
    for st in (sys.stdout, sys.stderr):
        st.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1]))
