"""Ingest: PDFs laden, chunken und in ChromaDB speichern.

Je Chunking-Strategie (spacy | fixed | recursive) und Embedding entsteht eine eigene Collection.
Metadaten (Datei, Seite, Dokumenttyp, Jahr) machen die Antworten belegbar und die Suche filterbar.

Aufruf:  python ingest.py        (Standardkonfiguration aus config.py)
"""
import argparse
import re
import time
from datetime import datetime
from functools import cache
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


@cache                                        # bei mehreren Strategien nur einmal laden
def load_documents() -> list[Document]:
    """Lädt alle PDFs seitenweise. Seiten, an denen pypdf scheitert (z. B. komplexe Grafiken), werden übersprungen."""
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
    return {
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


PERIODEN = {"Q1": "1. Quartal (Januar–März)", "H1": "1. Halbjahr (Januar–Juni)",
            "9M": "9 Monate (Januar–September)", "GJ": "Geschäftsjahr"}


@cache
def sections(source: str) -> list[tuple[int, str]]:
    """(Startseite, Abschnitt) aus den PDF-Lesezeichen; leer, wenn das PDF keine hat."""
    out = []
    reader = PdfReader(source)

    def walk(items, parents):
        last = None
        for it in items:
            if isinstance(it, list):
                walk(it, parents + ([last] if last else []))
                continue
            last = re.sub(r"\s+\d+$", "", " ".join(it.title.split()))   # „Der Vorstand 9“ → „Der Vorstand“
            page = reader.get_destination_page_number(it)
            if page is not None:
                out.append((page + 1, " › ".join(parents + [last])))

    walk(reader.outline, [])
    return sorted(out, key=lambda x: x[0])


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


def ingest(strategy: str, embedding: str) -> None:
    t0 = time.time()
    chunks = [c for c in make_splitter(strategy).split_documents(load_documents()) if len(c.page_content.strip()) >= 50]
    metas = [build_metadata(i, c, strategy) for i, c in enumerate(chunks)]
    texts = [(header(c.metadata["source"], m) if config.CHUNK_HEADERS else "") + c.page_content
             for c, m in zip(chunks, metas)]
    print(f"{len(texts)} Chunks mit Strategie '{strategy}' ({time.time() - t0:.0f}s)")

    client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
    name = config.collection_name(strategy, embedding)
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)          # sauberer Neuaufbau, keine Altlasten
    collection = client.create_collection(
        name=name,
        embedding_function=get_embedding_function(embedding),
        metadata={"embedding": embedding, "strategy": strategy, "hnsw:space": "cosine"},
    )
    batch = 500
    for start in range(0, len(texts), batch):
        end = min(start + batch, len(texts))
        collection.add(ids=[f"{strategy}-{i}" for i in range(start, end)],
                       documents=texts[start:end], metadatas=metas[start:end])
        print(f"  {end}/{len(texts)} eingefügt ({time.time() - t0:.0f}s)")
    print(f"Fertig: Collection '{name}' mit {collection.count()} Chunks ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", nargs="+", default=[config.DEFAULT_STRATEGY],
                    choices=list(config.STRATEGIES), help="eine oder mehrere Strategien")
    ap.add_argument("--embedding", default=config.DEFAULT_EMBEDDING, choices=list(config.EMBEDDINGS))
    args = ap.parse_args()
    for s in args.strategy:
        ingest(s, args.embedding)
