from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]

# The only real, non-empty project documents available to ingest as of
# this phase (checked 2026-09-08). docs/architecture.md, docs/setup.md,
# and docs/project_vision.md exist in the repo but are currently empty
# (0 bytes) and are intentionally excluded here -- there is nothing in
# them yet to chunk or retrieve. When they are written, add them here.
PRODUCTION_DOCUMENT_FILES = [
    BASE_DIR / "README.md",
    BASE_DIR / "datasets" / "raw" / "SOURCES.md",
    BASE_DIR / "backend" / "app" / "ml" / "README.md",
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
