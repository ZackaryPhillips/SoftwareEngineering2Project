"""Common interface every LLM provider implements."""
import socket
from urllib.parse import urlsplit


class LLMError(RuntimeError):
    """Raised when a provider can't produce a response (network error, bad reply, etc.)."""


class LLMProvider:
    name = "base"
    kind = "remote"     # shown to the user: "remote", "local" or "mock"
    url = None          # address to check in active(); None if there is nothing to connect to

    def generate(self, prompt: str, json_schema: dict | None = None) -> str:
        """Send the prompt to the model and return its text reply.

        json_schema is a hint for providers that can enforce JSON output;
        providers that can't should ignore it.
        """
        raise NotImplementedError

    def active(self) -> "LLMProvider | None":
        """The provider that would answer right now, or None if it can't be reached."""
        if self.url is None:
            return self
        address = urlsplit(self.url)
        port = address.port or (443 if address.scheme == "https" else 80)
        try:
            socket.create_connection((address.hostname, port), timeout=2).close()
            return self
        except OSError:
            return None
