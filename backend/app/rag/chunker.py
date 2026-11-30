from dataclasses import dataclass

from backend.app.rag.config import CHUNK_OVERLAP_WORDS, CHUNK_SIZE_WORDS
from backend.app.rag.loaders import Document
from backend.app.rag.markdown import split_sections


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    source_path: str
    title: str
    chunk_index: int
    text: str
    # Heading path of the section the chunk came from ("" for plain
    # text). Indexed alongside the text so a question that names a
    # section ("known limitations", "revenue prediction") finds it.
    section: str = ""

    @property
    def index_text(self) -> str:
        # The heading is repeated so its words weigh more than a single
        # passing mention in body text.
        return f"{self.section}\n{self.section}\n{self.text}" if self.section else self.text


def _word_windows(words: list[str], size: int, overlap: int) -> list[list[str]]:
    step = size - overlap
    windows = []
    start = 0
    while start < len(words):
        windows.append(words[start : start + size])
        if start + size >= len(words):
            break
        start += step
    return windows


def _pack_lines(text: str, size: int, overlap: int) -> list[str]:
    """Groups whole lines into passages of at most `size` words, carrying
    up to `overlap` words of trailing lines into the next passage. A
    single line longer than `size` is split into word windows."""
    units: list[str] = []
    for line in text.split("\n"):
        words = line.split()
        if len(words) <= size:
            if words:
                units.append(" ".join(words))
        else:
            units.extend(" ".join(w) for w in _word_windows(words, size, overlap))

    passages: list[str] = []
    current: list[str] = []
    count = 0
    for unit in units:
        n = len(unit.split())
        if current and count + n > size:
            passages.append("\n".join(current))
            carried: list[str] = []
            carried_count = 0
            for previous in reversed(current):
                m = len(previous.split())
                if carried_count + m + n > size or carried_count + m > overlap:
                    break
                carried.insert(0, previous)
                carried_count += m
            current, count = carried, carried_count
        current.append(unit)
        count += n
    if current:
        passages.append("\n".join(current))
    return passages


def chunk_document(
    document: Document,
    chunk_size: int = CHUNK_SIZE_WORDS,
    chunk_overlap: int = CHUNK_OVERLAP_WORDS,
) -> list[Chunk]:
    """Splits a document into passages that respect its structure.

    Markdown is first split by heading, so a passage never mixes two
    unrelated sections, and cleaned of formatting noise (emoji, table
    pipes, emphasis markers, ASCII diagrams). Each section is then
    packed line by line into passages of at most `chunk_size` words
    with up to `chunk_overlap` words of overlap. Word counts are used
    because no tokenizer is a project dependency.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    chunks = []
    for section in split_sections(document.text):
        for passage in _pack_lines(section.text, chunk_size, chunk_overlap):
            index = len(chunks)
            chunks.append(
                Chunk(
                    chunk_id=f"{document.doc_id}::{index}",
                    doc_id=document.doc_id,
                    source_path=document.source_path,
                    title=document.title,
                    chunk_index=index,
                    text=passage,
                    section=section.heading,
                )
            )
    return chunks
