"""Tries several LLM providers in order, using the first one that answers."""
import logging

from llm.base import LLMError, LLMProvider

log = logging.getLogger(__name__)


class AutoProvider(LLMProvider):
    name = "auto"

    def __init__(self, providers: list[LLMProvider]):
        self.providers = providers
        self.failed = set()     # providers that were reachable but failed to answer last time

    def generate(self, prompt: str, json_schema: dict | None = None) -> str:
        for provider in self.providers:
            try:
                reply = provider.generate(prompt, json_schema=json_schema)
            except LLMError as e:
                log.warning("%s unavailable: %s", provider.name, e)
                self.failed.add(provider)
            else:
                log.info("Answered by %s", provider.name)
                self.failed.discard(provider)
                return reply
        raise LLMError("AI is unavailable. Connect to the campus network/VPN or start Ollama, then try again.")

    def active(self) -> LLMProvider | None:
        for provider in self.providers:
            if not provider.active():
                self.failed.discard(provider)   # it was only offline, so trust it once it's back
            elif provider not in self.failed:
                return provider
        return None
