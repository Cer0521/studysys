"""
core/ai.py

AI provider abstraction layer.

OOP — ALL FOUR PILLARS converge here
------------------------------------
* ABSTRACTION : ``BaseAIService`` is an ``abc.ABC`` with ``@abstractmethod``s.
                It defines *what* an AI provider must do (build a request,
                read a response) without saying *how*. You cannot instantiate
                it directly — it is a pure contract.
* INHERITANCE : ``GeminiService`` and ``AnthropicService`` inherit the shared
                HTTP/JSON-parsing machinery from the base and only add what is
                unique to each vendor.
* POLYMORPHISM: callers hold a ``BaseAIService`` reference and call
                ``.complete(...)``; the correct subclass behaviour runs at
                runtime. Swapping Gemini for Claude requires no caller change.
* ENCAPSULATION: the network call, fence-stripping and error mapping are
                private helpers (``_request``, ``_strip_fences``) hidden behind
                the public ``complete``/``complete_json`` methods.
"""

import abc
import json
import os
import re

import httpx


class AIServiceError(RuntimeError):
    """Raised when an AI provider call fails or returns unusable data."""


# OOP — ABSTRACTION: abstract base class. The @abstractmethod decorators force
# every concrete provider to supply the vendor-specific pieces.
class BaseAIService(abc.ABC):
    """Abstract contract every AI provider implementation must fulfil."""

    timeout: float = 120.0
    env_key: str = ""  # name of the env var holding the API key

    # ---- abstract interface (the "what") --------------------------------- #
    @property
    @abc.abstractmethod
    def url(self) -> str:
        """Full endpoint URL for the chat/generate call."""

    @abc.abstractmethod
    def _headers(self) -> dict:
        """Provider-specific request headers."""

    @abc.abstractmethod
    def _build_payload(self, prompt: str, **kwargs) -> dict:
        """Translate a prompt into the provider's request body."""

    @abc.abstractmethod
    def _extract_text(self, data: dict) -> str:
        """Pull the assistant's text out of the provider's response JSON."""

    # ---- shared concrete behaviour (the "how") --------------------------- #
    # OOP — ENCAPSULATION: API-key resolution is a protected helper; callers
    # never touch os.environ directly.
    def _get_api_key(self) -> str:
        key = os.getenv(self.env_key)
        if not key:
            raise AIServiceError(
                f"{self.env_key} is not set. Add it to your .env file."
            )
        return key

    # OOP — ENCAPSULATION: the raw network round-trip is hidden here and reused
    # by both subclasses (INHERITANCE of behaviour).
    async def _request(self, prompt: str, **kwargs) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                self.url,
                headers=self._headers(),
                json=self._build_payload(prompt, **kwargs),
            )
        if not resp.is_success:
            body = resp.json() if resp.content else {}
            msg = (body.get("error") or {}).get("message", "")
            if resp.status_code in (401, 403):
                raise AIServiceError("Invalid or missing AI API key.")
            if resp.status_code == 429:
                raise AIServiceError("AI rate limit hit. Please try again shortly.")
            raise AIServiceError(f"AI service error ({resp.status_code}): {msg}")
        return resp.json()

    @staticmethod
    def _strip_fences(text: str) -> str:
        """Remove ```json ... ``` markdown fences some models add."""
        trimmed = (text or "").strip()
        match = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", trimmed)
        return match.group(1) if match else trimmed

    # Public, provider-agnostic entry points used by the rest of the app.
    async def complete(self, prompt: str, **kwargs) -> str:
        data = await self._request(prompt, **kwargs)
        text = self._extract_text(data)
        if not text:
            raise AIServiceError("The AI returned an empty response.")
        return text

    async def complete_json(self, prompt: str, **kwargs) -> dict:
        text = await self.complete(prompt, **kwargs)
        try:
            return json.loads(self._strip_fences(text))
        except json.JSONDecodeError as exc:
            raise AIServiceError("The AI returned malformed JSON.") from exc


# OOP — INHERITANCE: GeminiService IS-A BaseAIService. It reuses _request,
# _strip_fences, complete, complete_json untouched.
class GeminiService(BaseAIService):
    """Google Gemini provider — used for document-based generation & grading."""

    env_key = "GEMINI_API_KEY"
    _base = (
        "https://generativelanguage.googleapis.com"
        "/v1beta/models/gemini-2.5-flash:generateContent"
    )

    # OOP — POLYMORPHISM: overrides the abstract `url`/`_headers`/`_build_payload`
    # /`_extract_text` with Gemini-specific behaviour.
    @property
    def url(self) -> str:
        return f"{self._base}?key={self._get_api_key()}"

    def _headers(self) -> dict:
        return {"content-type": "application/json"}

    def _build_payload(self, prompt: str, **kwargs) -> dict:
        parts = [{"text": prompt}]
        # Optional inline document (PDF/text) for document-based generation.
        if kwargs.get("mime_type") and kwargs.get("base64_data"):
            parts.append(
                {
                    "inlineData": {
                        "mimeType": kwargs["mime_type"],
                        "data": kwargs["base64_data"],
                    }
                }
            )
        return {
            "generationConfig": {
                "temperature": kwargs.get("temperature", 0.4),
                "responseMimeType": "application/json",
            },
            "contents": [{"parts": parts}],
        }

    def _extract_text(self, data: dict) -> str:
        candidates = data.get("candidates", [])
        if not candidates:
            return ""
        return candidates[0]["content"]["parts"][0].get("text", "")


# OOP — INHERITANCE: AnthropicService IS-A BaseAIService too.
class AnthropicService(BaseAIService):
    """Anthropic Claude provider — used for topic-based generation & flashcards."""

    env_key = "ANTHROPIC_API_KEY"
    url = "https://api.anthropic.com/v1/messages"  # satisfies the abstract prop
    model = "claude-sonnet-4-6"

    # OOP — POLYMORPHISM: same method names, different vendor behaviour.
    def _headers(self) -> dict:
        return {
            "x-api-key": self._get_api_key(),
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _build_payload(self, prompt: str, **kwargs) -> dict:
        return {
            "model": self.model,
            "max_tokens": kwargs.get("max_tokens", 4096),
            "messages": [{"role": "user", "content": prompt}],
        }

    def _extract_text(self, data: dict) -> str:
        content = data.get("content") or []
        return content[0]["text"] if content else ""


# Convenient shared singletons.
gemini = GeminiService()
anthropic = AnthropicService()
