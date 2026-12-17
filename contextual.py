"""Contextual Retrieval (Runde 19): je zahlenlastigem Chunk ein Kontextsatz, der beim Indexieren vor den Chunk kommt.

Idee nach Anthropic, „Contextual Retrieval“: Ein LLM liest die Seite und den Chunk und beschreibt in 1–2 Sätzen, wo der Chunk
steht und was er enthält. Bei Zahlentabellen fehlt diese Einordnung im Text selbst (Spaltenköpfe und Titel stehen oft in einem
anderen Chunk), deshalb nur für Chunks ab CONTEXT_MIN_DIGITS Ziffernanteil.

Ablauf:
  1. python contextual.py export        → data/kontext_aufgaben.jsonl (je Seite: Seitentext + ihre zahlenlastigen Chunks)
  2a. python contextual.py api          → data/kontexte.jsonl über die Cerebras-API (OpenAI-kompatibel, Key in .env)
  2b. oder einmalig von Hand/anderem LLM mit demselben PROMPT und Format erzeugen (so für die Demo, aus Kosten-/Zeitgründen)
  3. python ingest.py --strategy fixed --embedding bge-m3 --reuse-chunks --headers --context data/kontexte.jsonl

Format data/kontexte.jsonl: eine Zeile je Chunk {"chunk_id": int, "kontext": str, "modell": str}
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

import config

AUFGABEN = Path("data/kontext_aufgaben.jsonl")
KONTEXTE = Path("data/kontexte.jsonl")

PROMPT = """Du bekommst eine Seite aus einem Finanzbericht der Volkswagen AG und einen Ausschnitt (Chunk) dieser Seite.
Schreibe 1–2 Sätze (höchstens 50 Wörter) auf Deutsch, die den Chunk für eine Suche einordnen:
- aus welchem Bericht und Abschnitt er stammt und um welche Tabelle oder Darstellung es sich handelt,
- welche Kennzahlen, Konzernbereiche, Marken oder Regionen er enthält,
- welche Zeiträume die Spalten zeigen (z. B. „Geschäftsjahr 2021 und Vorjahr 2020“, „Q1 2026“).
Wiederhole keine Zahlenwerte. Schreibe nichts, was nicht aus Seite oder Chunk hervorgeht. Antworte nur mit dem Kontext.

<seite>
{seite}
</seite>

<chunk>
{chunk}
</chunk>"""


def digit_ratio(text: str) -> float:
    return len(re.findall(r"\d", text)) / max(len(text), 1)


def export(collection: str, min_ratio: float = config.CONTEXT_MIN_DIGITS, out: Path = AUFGABEN) -> None:
    """Aufgaben je Seite: Seitentext einmal, dazu alle zahlenlastigen Chunks der Seite (spart Lesen bei mehreren Chunks)."""
    import chromadb
    from pypdf import PdfReader

    import ingest
    d = chromadb.PersistentClient(path=str(config.CHROMA_PATH)).get_collection(collection).get(include=["documents", "metadatas"])
    files = {p.name: str(p) for p in config.DATA_PATH.rglob("*.pdf")}
    pages: dict[tuple[str, int], dict] = {}
    for text, meta in sorted(zip(d["documents"], d["metadatas"]), key=lambda x: x[1]["chunk_id"]):
        if digit_ratio(text) < min_ratio:
            continue
        key = (meta["source"], meta["page"])
        if key not in pages:
            pages[key] = {"source": meta["source"], "page": meta["page"],
                          "kopfzeile": ingest.header(files[meta["source"]], meta).strip(), "chunks": []}
        pages[key]["chunks"].append({"chunk_id": meta["chunk_id"], "text": text})
    readers: dict[str, PdfReader] = {}
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for (src, page), p in sorted(pages.items()):
            readers.setdefault(src, PdfReader(files[src]))
            p["seite"] = readers[src].pages[page - 1].extract_text() or ""
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    n = sum(len(p["chunks"]) for p in pages.values())
    print(f"{n} Chunks auf {len(pages)} Seiten (Ziffernanteil ≥ {min_ratio:.0%}) → {out}")


def _cerebras(prompt: str, model: str) -> str:
    """Ein Aufruf der Cerebras-API (OpenAI-kompatibles Chat-Completions-Format)."""
    key = os.environ.get("CEREBRAS_API_KEY")
    if not key:
        raise SystemExit("CEREBRAS_API_KEY fehlt (in .env eintragen)")
    req = urllib.request.Request(
        f"{config.CEREBRAS_BASE_URL}/chat/completions",
        data=json.dumps({"model": model, "temperature": 0, "max_tokens": 200,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"].strip()


def generate_api(model: str | None = None, tasks: Path = AUFGABEN, out: Path = KONTEXTE, limit: int | None = None) -> None:
    """Erzeugt fehlende Kontexte über die API; fortsetzbar (bereits vorhandene chunk_ids werden übersprungen)."""
    model = model or config.CONTEXT_API_MODEL
    if not model:
        raise SystemExit("Modell fehlt: config.CONTEXT_API_MODEL setzen oder --model angeben")
    done = set(load(out)) if out.exists() else set()
    n = 0
    with out.open("a", encoding="utf-8") as f:
        for line in tasks.open(encoding="utf-8"):
            p = json.loads(line)
            for c in p["chunks"]:
                if c["chunk_id"] in done or (limit and n >= limit):
                    continue
                k = _cerebras(PROMPT.format(seite=f"{p['kopfzeile']}\n{p['seite']}", chunk=c["text"]), model)
                f.write(json.dumps({"chunk_id": c["chunk_id"], "kontext": k, "modell": model}, ensure_ascii=False) + "\n")
                f.flush()
                n += 1
                time.sleep(60 / config.CONTEXT_API_RPM)      # Ratenlimit des Gratis-Kontingents
    print(f"{n} Kontexte erzeugt → {out}")


def load(path: Path = KONTEXTE) -> dict[int, str]:
    out = {}
    for line in Path(path).open(encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            out[int(r["chunk_id"])] = r["kontext"].strip()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("schritt", choices=["export", "api"])
    ap.add_argument("--collection", default=config.collection_name("fixed", "bge-m3", headers=False, context=False))
    ap.add_argument("--min-ratio", type=float, default=config.CONTEXT_MIN_DIGITS)
    ap.add_argument("--model")
    ap.add_argument("--limit", type=int, help="höchstens so viele Kontexte (Test)")
    a = ap.parse_args()
    if a.schritt == "export":
        export(a.collection, a.min_ratio)
    else:
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
        generate_api(a.model, limit=a.limit)
    sys.exit(0)
