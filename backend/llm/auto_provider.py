"""Tries several LLM providers in order, using the first one that answers."""
import logging

from llm.base import LLMError, LLMProvider

log = logging.getLogger(__name__)


class AutoProvider(LLMProvider):
    name = "auto"

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers

    def generate(self, prompt: str, json_schema: dict | None = None) -> str:
        for provider in self.providers:
            try:
                reply = provider.generate(prompt, json_schema=json_schema)
            except LLMError as e:
                log.warning("%s unavailable: %s", provider.name, e)
            else:
                log.info("Answered by %s", provider.name)
                return reply
        raise LLMError("AI is unavailable. Connect to the campus network/VPN or start Ollama, then try again.")
