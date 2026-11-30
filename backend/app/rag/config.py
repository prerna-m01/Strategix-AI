from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]

# The only real, non-empty project documents available to ingest as of
# this phase (checked 2026-09-08). docs/architecture.md, docs/setup.md,
# and docs/project_vision.md exist in the repo but are currently empty
# (0 bytes) and are intentionally excluded here -- there is nothing in
# them yet to chunk or retrieve. When they are written, add them here.
#
# Updated 2026-10-20: the RAG and agents module write-ups and
# docs/architecture.md are real, non-empty project documentation and
# are now indexed too. Empty or missing files are still skipped by
# loaders.load_documents.
PRODUCTION_DOCUMENT_FILES = [
    BASE_DIR / "README.md",
    BASE_DIR / "docs" / "architecture.md",
    BASE_DIR / "datasets" / "raw" / "SOURCES.md",
    BASE_DIR / "backend" / "app" / "ml" / "README.md",
    BASE_DIR / "backend" / "app" / "rag" / "README.md",
    BASE_DIR / "backend" / "app" / "agents" / "README.md",
]

# Word-count based chunking (see chunker.py for why word count, not
# tokens or sentences).
CHUNK_SIZE_WORDS = 180
CHUNK_OVERLAP_WORDS = 40

TOP_K = 3

# TF-IDF cosine similarity is exactly 0 for a query that shares no
# vocabulary at all with the corpus, and only edges up from there with
# real lexical overlap. Anything at or below this floor is treated as
# "no relevant context" rather than being force-matched to the nearest
# (still irrelevant) chunk.
MIN_SIMILARITY_SCORE = 0.05

# Share of the question's distinct content words (after stop-word
# removal and stemming) that must appear somewhere in the retrieved
# passages. Stops one shared word from passing off an unrelated
# passage as an answer (e.g. "capital of France ... Jupiter" matching
# only the company headquarters line that mentions France).
MIN_QUERY_COVERAGE = 0.5
