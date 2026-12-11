# Knowledge Assistant (RAG)

## Current state (December 2026)

- **Search is hybrid.** Passages are split by markdown section and indexed for meaning (local `BAAI/bge-small-en-v1.5` embeddings through fastembed, no API key, vectors cached per passage) and for keywords (TF-IDF with stemming and two-word phrases). Ranking is 75% meaning, 25% keywords.
- **Off-topic questions are refused.** A passage counts if its meaning is close (similarity at least 0.55) or it passes the keyword-coverage check; otherwise the answer is `no_context`.
- **Business records are searchable.** A document generated from the live database (departments, staff, clients, projects, campaigns, KPIs) is indexed alongside the docs.
- **Claude writes the answer** from the retrieved passages when `ANTHROPIC_API_KEY` is set; otherwise the best-matching lines are quoted.
- Code: `pipeline.py`, `retriever.py`, `semantic.py`, `generator.py`, `business_data.py`. See `docs/architecture.md`.

The notes below are the original phase write-up, kept for history.

---

## RAG Phase 1 — Retrieval Foundation

This documents the decisions made while building the RAG (Retrieval-
Augmented Generation) knowledge base, per the actual documents, models,
and dependencies that exist in the repo (checked 2026-09-08) -- not an
assumed architecture.

## What real document data actually exists

Checked directly, not assumed:

| File | Status |
|---|---|
| `README.md` | Real, substantial (project overview, architecture, roadmap) |
| `datasets/raw/SOURCES.md` | Real, substantial (data provenance documentation) |
| `backend/app/ml/README.md` | Real, substantial (ML phase write-up) |
| `docs/architecture.md` | Exists, **0 bytes** -- excluded |
| `docs/setup.md` | Exists, **0 bytes** -- excluded |
| `docs/project_vision.md` | Exists, **0 bytes** -- excluded |
| `docs/roadmap.md` | Exists, **0 bytes** -- excluded |

`datasets/raw/*.csv` (companies, departments, employees, clients,
projects, campaigns, business_kpis) is structured business data, not
document/text data -- it is already served by the ETL and Analytics
layers, not by this RAG phase. No CSV row was turned into synthetic
"document" text for this phase: that would mean generating new text
that reads like a source document without actually being one, which
this project's own conventions (see `datasets/raw/SOURCES.md` on
`employees.csv`/`clients.csv`/etc.) treat as something to avoid or, at
minimum, be explicit about. Real per-record document ingestion (e.g.
one document per client or project) is a reasonable future extension,
not something built here.

**Production knowledge base = 3 real documents** (`config.py::PRODUCTION_DOCUMENT_FILES`).
This is a small corpus. It is enough to demonstrate the retrieval
mechanism works end-to-end against real content, not enough to claim
meaningful retrieval *quality* or coverage. See "Known limitations".

## Dependency/provider decisions

No LLM or embedding-model dependency exists anywhere in this project
yet: `pyproject.toml` has no LangChain, Gemini, ChromaDB, FAISS, or
OpenAI dependency (those are listed only under the README's "Planned
AI Stack" -- aspirational, not installed), and `config/settings.py` has
no API key field for any of them. Per instruction, this phase does not
assume a provider that doesn't exist. Instead:

- **Embeddings (`embeddings.py`):** `TfidfEmbedder`, built on
  `sklearn.feature_extraction.text.TfidfVectorizer` -- scikit-learn is
  already a project dependency (added in the ML phase). TF-IDF vectors
  are real, deterministic, and computed entirely locally; no API key,
  network call, or new dependency is required.
- **Vector storage (`vector_store.py`):** `InMemoryVectorStore`, plain
  Python + `sklearn.metrics.pairwise.cosine_similarity`. No vector
  database (Chroma/FAISS/pgvector/etc.) is introduced. The corpus is
  small enough that rebuilding the index per call is cheap -- the same
  per-call recomputation pattern `ml/pipeline.py` already uses for the
  campaign-revenue baseline.
- **Answer generation (`generator.py`):** `ExtractiveAnswerGenerator`
  -- no LLM call. It assembles an answer strictly from the retrieved
  chunks' own text and cites each source, so it can never fabricate a
  claim beyond what the indexed documents actually say.

Both `Embedder` (`embeddings.py`) and the generator's
`generate(retrieval_result)` shape are the seams for swapping in a real
embedding model or LLM later: a new class conforming to the same
interface, with no change required to `retriever.py` or `pipeline.py`.

## Why no database migration

Chunks and vectors are recomputed in memory on each `build_knowledge_base()`
call, exactly like the ML phase recomputes its dataset extraction and
training on each `run_campaign_revenue_baseline(db)` call. There is no
persistent RAG-specific metadata (document versions, chunk history,
query logs, etc.) that the existing schema needs to support yet, so no
migration was added. If persistent indexing/caching is needed later,
that is a deliberate follow-on decision, not an assumption made here.

## Pipeline

```
loaders.load_documents          -> Document (doc_id, source_path, title, text)
chunker.chunk_document          -> Chunk (chunk_id, doc_id, source_path, title, chunk_index, text)
embeddings.TfidfEmbedder         -> fit/embed (chunk vectors)
vector_store.InMemoryVectorStore -> index/search (cosine similarity)
retriever.retrieve               -> RetrievalResult ("ok" | "empty_knowledge_base" | "no_context")
generator.ExtractiveAnswerGenerator -> GroundedAnswer (+ Citation per source chunk)
pipeline.run_rag_query           -> the real entrypoint (RAGResult)
```

`run_rag_query(query)` with no arguments builds and queries the real
production knowledge base (the 3 documents above). It accepts a
prebuilt `KnowledgeBase` for testing against isolated fixtures without
touching the real files.

### Status semantics (mirrors the ML phase's honesty pattern)

- `empty_knowledge_base` -- nothing is indexed at all (e.g. every
  configured document is missing or empty). No answer, no citations.
- `no_context` -- the knowledge base has content, but nothing in it is
  lexically relevant to the query (cosine similarity below
  `MIN_SIMILARITY_SCORE`). No answer, no citations -- the generator
  refuses to force an answer out of an irrelevant match.
- `answered` -- relevant chunks were found; the answer is built only
  from their text, with a `Citation` (source file, title, chunk index,
  similarity score) per chunk used.

## Test fixtures vs. production knowledge

Tests use short, generic, clearly non-business fixture text (e.g. about
maple trees, about octopuses) written specifically to exercise
chunking/embedding/retrieval mechanics, and are never presented as real
project or business documents. The one exception is
`test_run_rag_query_against_real_production_documents` in
`tests/test_rag_pipeline.py`, which runs the real entrypoint against
the actual `PRODUCTION_DOCUMENT_FILES` with no mocking -- the equivalent
of the ML phase's real-database test -- to verify the live pipeline
behaves correctly against whatever real content currently exists.

## Known limitations

1. The production corpus is 3 documents. This demonstrates the
   mechanism works against real content; it is not a claim about
   retrieval quality or coverage at any meaningful scale.
2. TF-IDF is a lexical (term-overlap) similarity measure, not a
   semantic one -- a query using different wording than the source
   text for the same concept may not retrieve it. A real embedding
   model would generalize better; none is configured in this project
   yet (see "Dependency/provider decisions").
3. Answer generation is purely extractive (retrieved text + citations,
   verbatim). There is no abstractive summarization or synthesis
   across chunks -- that would require an LLM, which is not part of
   this phase.
4. The index is rebuilt in memory on every call. This is fine at the
   current corpus size; it is not a caching or persistence strategy
   and isn't intended to be one yet.
5. Exposed since 2026-10-20 as `POST /api/v1/ai/knowledge/query`
   (authenticated) and the frontend Knowledge Assistant page. Each
   citation now also carries its verbatim `excerpt`. The corpus was
   extended with `docs/architecture.md` and the RAG/agents write-ups
   (see `config.py::PRODUCTION_DOCUMENT_FILES`).
