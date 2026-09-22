from dataclasses import dataclass

from backend.app.rag.config import CHUNK_OVERLAP_WORDS, CHUNK_SIZE_WORDS
from backend.app.rag.loaders import Document


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    source_path: str
    title: str
    chunk_index: int
    text: str


def chunk_document(
    document: Document,
    chunk_size: int = CHUNK_SIZE_WORDS,
    chunk_overlap: int = CHUNK_OVERLAP_WORDS,
) -> list[Chunk]:
    """Splits a document into overlapping word-count windows.

    Word-count based splitting (not sentence- or token-based) is used
    because no sentence-splitting or tokenizer library is a project
    dependency; splitting on whitespace needs nothing beyond the
    standard library and keeps chunk boundaries deterministic and
    trivially testable. Overlap preserves context that would otherwise
    be cut across a chunk boundary.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    words = document.text.split()
    if not words:
        return []

    step = chunk_size - chunk_overlap
    chunks = []
    start = 0
    index = 0

    while start < len(words):
        window = words[start : start + chunk_size]
        chunks.append(
            Chunk(
                chunk_id=f"{document.doc_id}::{index}",
                doc_id=document.doc_id,
                source_path=document.source_path,
                title=document.title,
                chunk_index=index,
                text=" ".join(window),
            )
        )
        index += 1

        if start + chunk_size >= len(words):
            break
        start += step

    return chunks
