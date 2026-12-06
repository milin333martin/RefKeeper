"""Minimal client for OpenAI-compatible chat APIs.

Uses the Chat Completions endpoint over plain HTTPS, so there is no SDK
dependency and the same code talks to OpenAI or to a local server that
implements the same interface (Ollama, LM Studio, llama.cpp).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from refkeeper import __version__
from refkeeper.net import open_url

OPENAI_BASE_URL = "https://api.openai.com/v1"
#: Long documents and reasoning models can take a while to answer.
TIMEOUT_SECONDS = 240

_HINTS = {
    401: "The API key was rejected. Check it in AI settings.",
    403: "This API key is not allowed to use the selected model.",
    404: "The model or address was not found. Check the model name in AI settings.",
    429: "The service refused the request: rate limit reached or no credit left on the account.",
}


class LLMError(Exception):
    """A request to the model service failed; the message is fit to show the user."""


@dataclass
class ChatClient:
    api_key: str
    model: str
    base_url: str = OPENAI_BASE_URL
    timeout: float = TIMEOUT_SECONDS

    def _request(self, path: str, payload: dict | None = None) -> dict:
        headers = {"User-Agent": f"RefKeeper/{__version__}", "Content-Type": "application/json"}
        if self.api_key:  # local servers usually need none
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            self.base_url.rstrip("/") + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers=headers,
        )
        try:
            with open_url(request, self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise LLMError(self._describe(error)) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            reason = getattr(error, "reason", error)
            raise LLMError(f"Could not reach {self.base_url} ({reason}).") from error
        except ValueError as error:
            raise LLMError("The service sent a reply that could not be read.") from error

    @staticmethod
    def _describe(error: urllib.error.HTTPError) -> str:
        try:
            detail = json.load(error)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            detail = ""
        hint = _HINTS.get(error.code, f"The service returned error {error.code}.")
        return f"{hint} {detail}".strip()

    def complete(self, system: str, user: str) -> str:
        """Send one system and one user message; return the reply text."""
        # Only the two universally supported fields are sent. Sampling options
        # such as temperature are rejected by some models.
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        reply = self._request("/chat/completions", payload)
        try:
            content = reply["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError("The service sent a reply without any text.") from error
        if not content:
            raise LLMError("The model returned an empty answer.")
        return content.strip()

    def list_models(self) -> list[str]:
        """Model names the account can use, for the settings dialog."""
        reply = self._request("/models")
        names = [item.get("id", "") for item in reply.get("data", []) if isinstance(item, dict)]
        return sorted(name for name in names if name)
