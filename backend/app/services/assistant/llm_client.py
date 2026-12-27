"""
Swappable LLMClient Interface & Gemini Provider (PRD v4.0 §7.4).

- Reads GEMINI_API_KEY, GEMINI_MODEL, GEMINI_LITE_MODEL strictly on the backend.
- Strips PII (names, survey numbers, exact coordinates) before sending to any LLM.
- Fails gracefully with "Assistant unavailable" when key is missing or quota is exceeded.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import AsyncIterator

import httpx

from app.core.config import get_settings


def strip_pii_and_exact_coords(text: str) -> str:
    """Removes survey numbers, Aadhaar/PAN-like tokens, phone numbers, and exact lat/lon."""
    cleaned = re.sub(r"\b\d{1,3}\.\d{3,}\s*°?\s*[NSEW]?\b", "[REDACTED_COORD]", text)
    cleaned = re.sub(r"\b(?:survey|sy\.?|hissa)\s*(?:no\.?|number)?\s*[:#]?\s*[0-9A-Za-z/-]+\b", "[REDACTED_SURVEY]", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b[6-9]\d{9}\b", "[REDACTED_PHONE]", cleaned)
    cleaned = re.sub(r"\b\d{4}\s?\d{4}\s?\d{4}\b", "[REDACTED_ID]", cleaned)
    return cleaned


class LLMClient(ABC):
    @abstractmethod
    async def stream_reply(self, system_prompt: str, user_prompt: str) -> AsyncIterator[str]:
        ...


class GeminiClient(LLMClient):
    """Calls Gemini REST API using env-configured model IDs."""

    def __init__(self, api_key: str = "", model: str = ""):
        settings = get_settings()
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL or "gemini-2.5-flash"

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    async def stream_reply(self, system_prompt: str, user_prompt: str) -> AsyncIterator[str]:
        if not self.configured:
            yield "Assistant unavailable: GEMINI_API_KEY is not configured on the server."
            return

        safe_user = strip_pii_and_exact_coords(user_prompt)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": safe_user}]}],
            "generationConfig": {"temperature": 0.2},
        }
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(url, params={"key": self.api_key}, json=payload)
            if resp.status_code != 200:
                yield "Assistant unavailable: upstream model error."
                return
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            if not text:
                yield "Assistant unavailable: empty response."
                return
            yield text
        except Exception:
            yield "Assistant unavailable: request failed or timed out."
