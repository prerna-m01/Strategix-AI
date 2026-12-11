"""Claude as the app's language model.

Implements the LLMProvider interface (backend/app/agents/llm.py) so it
plugs into the decision assistant, and is also used to write knowledge
answers and to route questions to specialists.

Only used when ANTHROPIC_API_KEY is set. Every caller treats LLMError as
"fall back to the deterministic behaviour" (templates, keyword routing,
quoted passages), so the app keeps working without a key or when the API
is unavailable.
"""

import json
import threading

import anthropic

from backend.app.config.settings import settings
from backend.app.core.logger import logger

# Server-side fallback: if Claude's safety classifiers decline a request,
# the API re-runs it on Anthropic's recommended fallback model.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LLMError(Exception):
    """Claude could not produce an answer (API error, refusal, bad output)."""


class ClaudeProvider:
    def __init__(
        self,
        client=None,
        model: str | None = None,
        effort: str | None = None,
        max_tokens: int | None = None,
    ):
        self.client = client or anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_retries=2,
        )
        self.model = model or settings.LLM_MODEL
        self.effort = effort or settings.LLM_EFFORT
        self.max_tokens = max_tokens or settings.LLM_MAX_TOKENS

    @property
    def name(self) -> str:
        return f"Claude ({self.model})"

    def _create(self, system_prompt: str, user_prompt: str, output_format: dict | None = None):
        output_config: dict = {"effort": self.effort}
        if output_format is not None:
            output_config["format"] = output_format
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                output_config=output_config,
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as error:
            raise LLMError("The Anthropic API key was rejected.") from error
        except anthropic.RateLimitError as error:
            raise LLMError("Claude is rate limited right now.") from error
        except anthropic.APIStatusError as error:
            raise LLMError(f"Claude API error ({error.status_code}).") from error
        except anthropic.APIConnectionError as error:
            raise LLMError("Could not reach the Claude API.") from error

        if response.stop_reason == "refusal":
            raise LLMError("Claude declined this request.")
        if response.stop_reason == "max_tokens":
            raise LLMError("Claude's answer was cut off.")
        text = "".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise LLMError("Claude returned an empty answer.")
        return text

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Plain-text answer (the LLMProvider interface)."""
        return self._create(system_prompt, user_prompt)

    def generate_json(self, system_prompt: str, user_prompt: str, schema: dict) -> dict:
        """JSON answer constrained to `schema` (structured outputs)."""
        text = self._create(
            system_prompt,
            user_prompt,
            output_format={"type": "json_schema", "schema": schema},
        )
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise LLMError("Claude returned invalid JSON.") from error


_provider: ClaudeProvider | None = None
_lock = threading.Lock()


def get_llm_provider() -> ClaudeProvider | None:
    """The shared Claude provider, or None when no API key is configured."""
    global _provider
    if not settings.ANTHROPIC_API_KEY:
        return None
    if _provider is None:
        with _lock:
            if _provider is None:
                _provider = ClaudeProvider()
                logger.info("Claude enabled with model %s", _provider.model)
    return _provider
