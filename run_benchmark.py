"""Benchmark-Lauf ohne Frontend (für die Iterationen).

Beispiele:
  python run_benchmark.py --strategy fixed --embedding minilm --note "Iteration 1: Baseline"
  python run_benchmark.py --strategy spacy --embedding bge-m3 --ids E01 E02 --no-judge
  python run_benchmark.py --rescore runs/<lauf>          # Metriken + Judge neu, ohne neu zu generieren
  python run_benchmark.py --compare runs/<A> runs/<B> --level Prüfdimensionen

Am Ende wird die Kurzfassung ausgegeben; der Excel-Report liegt im Lauf-Ordner.
"""
import argparse
import sys
from pathlib import Path

import config
from eval import report, runner


def main() -> int:
    # Ausgabe in Datei/Pipe: unter Windows sonst cp1252 -> Absturz bei ⚠️/⏹️ in Fortschrittsmeldungen
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strategy", choices=list(config.STRATEGIES), default=config.DEFAULT_STRATEGY)
    ap.add_argument("--embedding", choices=config.EMBEDDINGS, default=config.DEFAULT_EMBEDDING)
    ap.add_argument("--k", type=int, default=config.N_RESULTS)
    ap.add_argument("--ids", nargs="*", default=[], help="nur diese Fragen (leer = alle)")
    ap.add_argument("--note", default="", help="Notiz zur Iteration (landet im Manifest)")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--rescore", metavar="RUN_DIR", help="vorhandenen Lauf neu bewerten")
    ap.add_argument("--compare", nargs=2, metavar=("RUN_A", "RUN_B"), help="zwei Läufe vergleichen (B − A)")
    ap.add_argument("--level", default="Gesamt",
                    choices=["Gesamt", "Schwierigkeit", "Prüfdimensionen", "Quellentypen", "Erwartete Tools"])
    a = ap.parse_args()

    if a.compare:
        print(report.compare_runs(Path(a.compare[0]), Path(a.compare[1]), a.level).to_string(index=False))
        return 0
    if a.rescore:
        run_dir = Path(a.rescore)
        for msg in runner.rescore(run_dir, use_judge=not a.no_judge):
            print(msg, flush=True)
    else:
        cfg = runner.RunConfig(strategy=a.strategy, embedding=a.embedding, k=a.k, question_ids=a.ids,
                               use_judge=not a.no_judge, note=a.note)
        run_dir = None
        for ev in runner.run_benchmark(cfg):
            if isinstance(ev, tuple) and ev[0] == "FERTIG":
                run_dir = ev[1]
            else:
                print(ev, flush=True)
        if run_dir is None:
            return 1
    print("\n" + report.summary_markdown(run_dir))
    print(f"\nLauf-Ordner: {run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
