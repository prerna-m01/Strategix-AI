from typing import Protocol


class LLMProvider(Protocol):
    """Interface for the text-generation step used by the synthesis
    node. Conforming to this Protocol (not a base class) means a real
    provider can be added later as one new class here, with no change
    required to nodes.py or graph.py -- the same seam pattern already
    used for backend/app/rag/embeddings.py::Embedder."""

    def generate(self, system_prompt: str, user_prompt: str) -> str: ...


class TemplateSynthesizer:
    """The default LLMProvider. This is NOT an LLM: no LLM/chat-model
    API key or dependency is configured anywhere in this project yet
    (pyproject.toml has no such dependency, config/settings.py has no
    API key field -- see the RAG phase's embeddings.py for the same
    finding applied to embeddings). Rather than assume a provider that
    doesn't exist, this returns `user_prompt` unchanged. The synthesis
    node builds that prompt deterministically, entirely from real
    specialist output (see nodes.py::_build_synthesis_prompt), so
    echoing it back verbatim can never add a fact beyond what the
    specialists actually reported.

    Conforms to the same LLMProvider interface a real provider would,
    so run_strategix_agent_query()/build_agent_graph() can accept an
    injected provider (a real one, or a fake for tests) without any
    other change.
    """

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return user_prompt
