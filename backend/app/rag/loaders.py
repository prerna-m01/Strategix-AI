from dataclasses import dataclass
from pathlib import Path

from backend.app.rag.config import BASE_DIR


@dataclass
class Document:
    doc_id: str
    source_path: str
    title: str
    text: str


def _relative_source_path(path: Path) -> str:
    try:
        # POSIX separators so citations look the same on every OS.
        return path.resolve().relative_to(BASE_DIR).as_posix()
    except ValueError:
        # Test fixtures typically live under a pytest tmp_path, which
        # is not under BASE_DIR -- fall back to the given path as-is
        # rather than raising.
        return str(path)


def load_documents(paths: list[Path]) -> list[Document]:
    """Loads each given file path as one Document.

    Missing files and files with no content (e.g. docs/architecture.md,
    docs/setup.md, and docs/project_vision.md, which currently exist in
    the repo but are empty) are silently skipped rather than raising --
    an incomplete real document set is the actual, expected state of
    this project right now, not an error condition.
    """
    documents = []
    for raw_path in paths:
        path = Path(raw_path)
        if not path.is_file():
            continue

        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue

        source_path = _relative_source_path(path)
        documents.append(
            Document(
                doc_id=source_path,
                source_path=source_path,
                title=path.name,
                text=text,
            )
        )

    return documents
