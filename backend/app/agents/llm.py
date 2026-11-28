"""Thin LLM wrapper around Google Gemini. If GEMINI_API_KEY is set the agents
call Gemini for personalization; otherwise deterministic fallbacks keep every
endpoint working."""
from typing import Optional

import httpx

from ..config import settings


def llm_available() -> bool:
    return bool(settings.gemini_api_key)


def complete(system: str, user_msg: str, max_tokens: int = 1024) -> Optional[str]:
    """Returns the model text, or None when no key / on any failure."""
    if not llm_available():
        return None
    try:
        resp = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent",
            headers={
                "x-goog-api-key": settings.gemini_api_key,
                "content-type": "application/json",
            },
            json={
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
                "generationConfig": {"maxOutputTokens": max_tokens},
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
