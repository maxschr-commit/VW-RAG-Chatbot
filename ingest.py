"""Ingest: PDFs laden -> chunken -> in ChromaDB speichern.

Basiert auf dem Vorlesungs-Notebook (RAG_Example_Full_Process.ipynb), erweitert um
- rekursives Laden aller Unterordner von References/
- wählbare Chunking-Strategie (spacy | fixed | recursive), je eine eigene Collection
- Metadaten für belegbare Antworten (Datei, Seite, Dokumenttyp, Jahr)

Aufruf:  python ingest.py --strategy spacy
"""
import argparse
import re
import time
from datetime import datetime
from pathlib import Path

import chromadb
from langchain_core.documents import Document
from pypdf import PdfReader

import config
from embeddings import get_embedding_function

DOC_TYPES = {
    "01_Geschaeftsberichte": "Geschäftsbericht",
    "02_Zwischenberichte": "Zwischenbericht",
    "03_Boersennachrichten_AdHoc": "Ad-hoc-Mitteilung",
    "04_Ergebnis-Pressemitteilungen": "Pressemitteilung",
}


def load_documents() -> list[Document]:
    """Lädt alle PDFs seitenweise (wie PyPDFDirectoryLoader: ein Document pro Seite).

    Eigene Schleife statt PyPDFDirectoryLoader, damit einzelne defekte/zu komplexe Seiten
    (pypdf LimitReachedError bei Grafikseiten) übersprungen werden statt den Lauf abzubrechen.
    PDFs sind teils AES-verschlüsselt -> Paket "cryptography" muss installiert sein.
    """
    docs, skipped = [], []
    for pdf in sorted(config.DATA_PATH.rglob("*.pdf")):
        reader = PdfReader(str(pdf))
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
            except Exception as e:
                skipped.append(f"{pdf.name} S. {i + 1}: {type(e).__name__}")
                continue
            docs.append(Document(page_content=text, metadata={"source": str(pdf), "page": i}))
    if skipped:
        print(f"{len(skipped)} Seite(n) übersprungen:", *skipped, sep="\n  ")
    return docs


def make_splitter(strategy: str):
    if strategy == "spacy":
        from langchain_text_splitters import SpacyTextSplitter
        # be careful to use the right dictionary, see: https://spacy.io/models
        return SpacyTextSplitter(pipeline=config.SPACY_MODEL,
                                 chunk_size=config.CHUNK_SIZE,
                                 chunk_overlap=config.CHUNK_OVERLAP)
    if strategy == "fixed":
        from langchain_text_splitters import CharacterTextSplitter
        # separator="" -> harte Schnitte nach Zeichenanzahl (Fixed-Size)
        return CharacterTextSplitter(separator="",
                                     chunk_size=config.CHUNK_SIZE,
                                     chunk_overlap=config.CHUNK_OVERLAP)
    if strategy == "recursive":
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        return RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE,
                                              chunk_overlap=config.CHUNK_OVERLAP)
    raise ValueError(f"Unbekannte Strategie: {strategy}")


def build_metadata(i: int, chunk: Document, strategy: str) -> dict:
    src = Path(chunk.metadata.get("source", ""))
    year = re.search(r"(20\d{2})", src.name)
    meta = {
        "chunk_id": i,
        "source": src.name,
        "doc_type": DOC_TYPES.get(src.parent.name, src.parent.name),
        "year": int(year.group(1)) if year else 0,
        "page": int(chunk.metadata.get("page", 0)) + 1,   # 1-basiert wie im PDF-Viewer
        "mandant": "Volkswagen AG",
        "language": "de",
        "chunking": strategy,
        "last_updated": datetime.now().isoformat(),
    }
    return meta


# ---------------------------------------------------------------- Kopfzeilen (Runde 17)
PERIODEN = {"Q1": "1. Quartal (Januar–März)", "H1": "1. Halbjahr (Januar–Juni)",
            "9M": "9 Monate (Januar–September)", "GJ": "Geschäftsjahr"}
_sections_cache: dict[str, list[tuple[int, str]]] = {}


def sections(source: str) -> list[tuple[int, str]]:
    """(Startseite, Abschnitt) aus den PDF-Lesezeichen; leer, wenn das PDF keine hat (nur die Geschäftsberichte haben welche)."""
    if source not in _sections_cache:
        out = []
        try:
            reader = PdfReader(source)

            def walk(items, parents):
                last = None
                for it in items:
                    if isinstance(it, list):
                        walk(it, parents + ([last] if last else []))
                        continue
                    title = re.sub(r"\s+\d+$", "", " ".join(it.title.split()))   # „Der Vorstand 9“ → „Der Vorstand“
                    last = title
                    try:
                        out.append((reader.get_destination_page_number(it) + 1, " › ".join(parents + [title])))
                    except Exception:
                        pass
            walk(reader.outline, [])
        except Exception:
            pass
        _sections_cache[source] = sorted(out, key=lambda x: x[0])
    return _sections_cache[source]


def header(source: str, meta: dict) -> str:
    """Kopfzeile mit Herkunft, wird dem Chunk-Text vorangestellt – deterministisch, ohne LLM."""
    name, year, dt = Path(source).stem, meta["year"], meta["doc_type"]
    if dt == "Geschäftsbericht":
        what = f"Geschäftsbericht {year} (Geschäftsjahr {year})"
    elif dt in ("Zwischenbericht", "Pressemitteilung"):
        p = re.search(r"(Q1|H1|9M|GJ)", name)
        what = f"{dt} {PERIODEN.get(p.group(1), '') if p else ''} {year}".replace("  ", " ")
    else:
        m = re.match(r"AdHoc_(\d{4})-(\d\d)-(\d\d)_(.*)", name)
        what = f"Ad-hoc-Mitteilung vom {m[3]}.{m[2]}.{m[1]}: {m[4].replace('-', ' ')}" if m else dt
    sec = [s for start, s in sections(source) if start <= meta["page"]]
    return f"[Volkswagen AG · {what} · Seite {meta['page']}" + (f" · Abschnitt: {sec[-1]}" if sec else "") + "]\n"


_docs_cache: list[Document] | None = None


def chunk_documents(strategy: str, t0: float) -> tuple[list[str], list[dict]]:
    global _docs_cache
    if _docs_cache is None:                       # PDFs nur einmal pro Lauf laden
        _docs_cache = load_documents()
        print(f"{len(_docs_cache)} Seiten geladen ({time.time() - t0:.0f}s)")
    raw_chunks = make_splitter(strategy).split_documents(_docs_cache)
    chunks = [c for c in raw_chunks if len(c.page_content.strip()) >= 50]
    print(f"{len(chunks)} Chunks mit Strategie '{strategy}' ({time.time() - t0:.0f}s)")
    return [c.page_content for c in chunks], [build_metadata(i, c, strategy) for i, c in enumerate(chunks)]


def chunks_from_existing(client, strategy: str, target: str) -> tuple[list[str], list[dict]] | None:
    """Übernimmt Chunks + Metadaten aus einer vorhandenen Collection derselben Strategie
    (spart Laden und Chunking, wenn nur das Embedding-Modell gewechselt wird)."""
    prefix = f"vw_{strategy}_{config.CHUNK_SIZE}_{config.CHUNK_OVERLAP}_"
    for c in client.list_collections():
        meta = c.metadata or {}
        if meta.get("headers") or meta.get("context"):   # nur Rohchunks übernehmen, sonst doppelte Kopfzeilen
            continue
        if c.name.startswith(prefix) and c.name != target:
            data = client.get_collection(c.name).get(include=["documents", "metadatas"])
            pairs = sorted(zip(data["documents"], data["metadatas"]), key=lambda p: p[1]["chunk_id"])
            print(f"{len(pairs)} Chunks aus '{c.name}' übernommen")
            return [p[0] for p in pairs], [p[1] for p in pairs]
    return None


def ingest(strategy: str, embedding: str, reuse_chunks: bool = False, headers: bool = False,
           context: str | None = None) -> int:
    t0 = time.time()
    client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
    name = config.collection_name(strategy, embedding, headers, bool(context))

    loaded = chunks_from_existing(client, strategy, name) if reuse_chunks else None
    texts, metas = loaded or chunk_documents(strategy, t0)
    if headers:                                   # gleiche Chunks wie ohne Kopfzeile, nur mit Herkunft davor
        files = {p.name: str(p) for p in config.DATA_PATH.rglob("*.pdf")}
        texts = [header(files[m["source"]], m) + t for t, m in zip(texts, metas)]
        metas = [{**m, "headers": True} for m in metas]
        print(f"Kopfzeilen ergänzt, Beispiel:\n  {texts[0][:200]!r} ({time.time() - t0:.0f}s)")
    if context:                                   # Contextual Retrieval: Kontextsatz zwischen Kopfzeile und Text
        import contextual
        ctx = contextual.load(context)
        def with_ctx(t, k):
            head, sep, rest = t.partition("]\n") if headers else ("", "", t)
            return f"{head}{sep}Kontext: {k}\n{rest}"
        texts = [with_ctx(t, ctx[m["chunk_id"]]) if m["chunk_id"] in ctx else t for t, m in zip(texts, metas)]
        metas = [{**m, "context": m["chunk_id"] in ctx} for m in metas]
        print(f"{sum(m['context'] for m in metas)} Kontextsätze ergänzt ({time.time() - t0:.0f}s)")

    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)          # sauberer Neuaufbau, keine Altlasten
    collection = client.create_collection(
        name=name,
        embedding_function=get_embedding_function(embedding),
        metadata={"embedding": embedding, "strategy": strategy, "hnsw:space": "cosine", "headers": headers,
                  "context": bool(context)},
    )

    batch = 500
    for start in range(0, len(texts), batch):
        collection.add(
            ids=[f"{strategy}-{start + j}" for j in range(len(texts[start:start + batch]))],
            documents=texts[start:start + batch],
            metadatas=metas[start:start + batch],
        )
        print(f"  {min(start + batch, len(texts))}/{len(texts)} eingefügt ({time.time() - t0:.0f}s)")

    print(f"Fertig: Collection '{name}' mit {collection.count()} Chunks ({time.time() - t0:.0f}s)")
    return collection.count()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", nargs="+", default=[config.DEFAULT_STRATEGY],
                    choices=list(config.STRATEGIES), help="eine oder mehrere Strategien")
    ap.add_argument("--embedding", default=config.DEFAULT_EMBEDDING, choices=config.EMBEDDINGS)
    ap.add_argument("--reuse-chunks", action="store_true",
                    help="Chunks aus vorhandener Collection derselben Strategie übernehmen")
    ap.add_argument("--headers", action="store_true",
                    help="Kopfzeile mit Herkunft vor jeden Chunk (eigene Collection mit Suffix _hdr)")
    ap.add_argument("--context", metavar="DATEI",
                    help="Kontextsätze aus contextual.py (JSONL) vor die Chunks (eigene Collection mit Suffix _ctx)")
    args = ap.parse_args()
    for s in args.strategy:
        ingest(s, args.embedding, args.reuse_chunks, args.headers, args.context)
