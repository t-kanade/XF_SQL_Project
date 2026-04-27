"""Minimal OpenAI-compatible client for Kimi chat completions."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass


class KimiError(RuntimeError):
    """Raised when the Kimi API call fails or returns an unexpected payload."""


@dataclass(frozen=True)
class KimiClient:
    api_key: str
    base_url: str
    model: str
    timeout: int = 60

    def chat(self, messages: list[dict[str, str]], *, temperature: float = 0.1) -> str:
        if not self.api_key:
            raise KimiError("KIMI_API_KEY is missing. Put it in .env before querying.")

        endpoint = f"{self.base_url.rstrip('/')}/chat/completions"
        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise KimiError(f"Kimi API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise KimiError(f"Kimi API request failed: {exc.reason}") from exc
        except json.JSONDecodeError as exc:
            raise KimiError("Kimi API returned invalid JSON") from exc

        try:
            content = payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise KimiError(f"Unexpected Kimi API response: {payload}") from exc

        if not isinstance(content, str) or not content.strip():
            raise KimiError("Kimi API returned an empty message")
        return content
