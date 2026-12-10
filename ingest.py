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
        if c.name.startswith(prefix) and c.name != target:
            data = client.get_collection(c.name).get(include=["documents", "metadatas"])
            pairs = sorted(zip(data["documents"], data["metadatas"]), key=lambda p: p[1]["chunk_id"])
            print(f"{len(pairs)} Chunks aus '{c.name}' übernommen")
            return [p[0] for p in pairs], [p[1] for p in pairs]
    return None


def ingest(strategy: str, embedding: str, reuse_chunks: bool = False) -> int:
    t0 = time.time()
    client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
    name = config.collection_name(strategy, embedding)

    loaded = chunks_from_existing(client, strategy, name) if reuse_chunks else None
    texts, metas = loaded or chunk_documents(strategy, t0)

    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)          # sauberer Neuaufbau, keine Altlasten
    collection = client.create_collection(
        name=name,
        embedding_function=get_embedding_function(embedding),
        metadata={"embedding": embedding, "strategy": strategy, "hnsw:space": "cosine"},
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
    args = ap.parse_args()
    for s in args.strategy:
        ingest(s, args.embedding, args.reuse_chunks)
