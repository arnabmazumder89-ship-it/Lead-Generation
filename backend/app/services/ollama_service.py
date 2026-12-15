import json
import re
from typing import Any, Dict, Optional

from openai import OpenAI

from ..core.config import settings
from .openai_service import OpenAIService

# Reasoning models (nemotron, deepseek-r1, qwq, …) wrap their chain of thought
# in <think>…</think> before the answer. Strip it so JSON parsing sees only the
# result.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


class OllamaService(OpenAIService):
    """Local (or self-hosted) model via Ollama's OpenAI-compatible API.

    Inherits every prompt method from OpenAIService — Ollama speaks the same
    `/v1/chat/completions` wire format — and overrides only construction, the
    request timeout, and JSON extraction (local models are chattier and often
    reasoning-based, so the output needs more forgiving parsing).
    """

    def __init__(self):
        base_url = settings.OLLAMA_BASE_URL
        self.model_name = settings.OLLAMA_MODEL
        try:
            # api_key is required by the SDK but ignored by Ollama.
            self.client = OpenAI(
                base_url=base_url,
                api_key="ollama",
                timeout=float(settings.OLLAMA_TIMEOUT),
            )
            # A cheap reachability probe, so a stopped Ollama disables the
            # provider cleanly instead of failing on the first real request.
            self.client.models.list()
            self.enabled = True
            print(f"✅ Ollama service enabled: {self.model_name} @ {base_url}")
        except Exception as exc:
            self.enabled = False
            self.client = None
            print(
                f"⚠️  Ollama not reachable at {base_url} "
                f"({exc.__class__.__name__}). Is `ollama serve` running and "
                f"the model pulled? Provider disabled."
            )

    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """Pull a JSON object out of a local model's reply.

        Handles three things the base parser doesn't: a <think> preamble,
        prose wrapped around the JSON, and the model answering with the object
        on its own. Falls back to the base implementation (markdown fences)
        first so the common case stays fast.
        """
        if not text:
            return None

        cleaned = _THINK_BLOCK.sub("", text).strip()

        base = super()._parse_json_response(cleaned)
        if base is not None:
            return base

        # Last resort: the outermost {...} or [...] in the text.
        for opener, closer in (("{", "}"), ("[", "]")):
            start = cleaned.find(opener)
            end = cleaned.rfind(closer)
            if start != -1 and end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    continue
        return None
