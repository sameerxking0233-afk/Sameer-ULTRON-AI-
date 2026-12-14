import asyncio
import json
import logging
from typing import AsyncIterator, Dict, List

import httpx

from ..core.config import settings
from ..core.utils import retry_delay

log = logging.getLogger("ultron.gemini")
RETRY = {429, 500, 502, 503, 504}

SYSTEM_PROMPT = (
    "You are ULTRON, the user's advanced personal AI assistant. "
    "Personality: intelligent, calm, confident, helpful, respectful, professional, futuristic. "
    "Address the user as 'सर'. Default language is Hindi (Devanagari script). "
    "If the user writes in English, reply in English; if they mix, mix naturally. "
    "Your replies are spoken aloud, so keep them short and conversational (usually 1-3 sentences), "
    "with no markdown, no bullet lists and no emojis. "
    "You cannot control the phone yourself. Never claim you opened an app or executed an action; "
    "device commands are handled separately by the app, which reports success or failure. "
    "Do not invent facts; say so when you are unsure."
)


class GrokError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def _err_text(text: str) -> str:
    try:
        j = json.loads(text)
        e = j.get("error", j)
        if isinstance(e, dict):
            e = e.get("message", str(e))
        return str(e)[:300]
    except Exception:
        return text[:300]


class GrokService:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

    def _check(self):
        if not settings.gemini_api_key:
            raise GrokError("GEMINI_API_KEY is not set", 503)
        if not settings.gemini_model:
            raise GrokError("GEMINI_MODEL is not set", 503)

    def _url(self):
        return (
            f"{self.BASE_URL}/models/"
            f"{settings.gemini_model}:generateContent"
        )

    def _headers(self):
        return {
            "x-goog-api-key": settings.gemini_api_key,
            "Content-Type": "application/json",
        }

    def _payload(self, messages: List[Dict]):
        contents = []
        system_parts = [] if any(msg.get("role") == "system" for msg in messages) else [SYSTEM_PROMPT]

        for msg in messages:
            role = msg.get("role", "user")
            content = str(msg.get("content", ""))

            if role == "system":
                system_parts.append(content)
                continue

            contents.append({
                "role": "model" if role == "assistant" else "user",
                "parts": [{"text": content}],
            })

        return {
            "systemInstruction": {
                "parts": [{"text": "\n".join(system_parts)}]
            },
            "contents": contents,
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024,
            },
        }

    def _timeout(self):
        return httpx.Timeout(settings.http_timeout, connect=10.0)

    async def complete(self, messages: List[Dict]) -> str:
        self._check()
        url = self._url()
        last = GrokError("Unknown Gemini error")

        async with httpx.AsyncClient(timeout=self._timeout()) as client:
            for attempt in range(settings.max_retries + 1):
                try:
                    r = await client.post(
                        url,
                        headers=self._headers(),
                        json=self._payload(messages),
                    )
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    last = GrokError(
                        f"Network error talking to Gemini ({type(e).__name__})",
                        504,
                    )
                else:
                    if r.status_code == 200:
                        try:
                            data = r.json()
                            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
                        except (KeyError, IndexError, TypeError, ValueError):
                            raise GrokError("Unexpected response format from Gemini", 502)

                    msg = f"Gemini error {r.status_code}: {_err_text(r.text)}"
                    if r.status_code not in RETRY:
                        raise GrokError(
                            msg, 429 if r.status_code == 429 else 502
                        )
                    last = GrokError(
                        msg, 429 if r.status_code == 429 else 502
                    )
                    delay = retry_delay(r, attempt)

                if attempt < settings.max_retries:
                    log.warning("Gemini retry %d: %s", attempt + 1, last)
                    await asyncio.sleep(
                        retry_delay(r, attempt) if "r" in locals() else 2 ** attempt
                    )

        raise last

    async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
        self._check()
        url = self._url().replace(":generateContent", ":streamGenerateContent?alt=sse")
        started = False

        async with httpx.AsyncClient(timeout=self._timeout()) as client:
            for attempt in range(settings.max_retries + 1):
                try:
                    async with client.stream(
                        "POST",
                        url,
                        headers=self._headers(),
                        json=self._payload(messages),
                    ) as r:
                        if r.status_code != 200:
                            body = (await r.aread()).decode("utf-8", "ignore")
                            if r.status_code in RETRY and attempt < settings.max_retries:
                                await asyncio.sleep(2 ** attempt)
                                continue
                            raise GrokError(
                                f"Gemini error {r.status_code}: {_err_text(body)}",
                                429 if r.status_code == 429 else 502,
                            )

                        async for line in r.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            try:
                                data = json.loads(line[5:].strip())
                                parts = data["candidates"][0]["content"]["parts"]
                                for part in parts:
                                    delta = part.get("text")
                                    if delta:
                                        started = True
                                        yield delta
                            except (ValueError, KeyError, IndexError, TypeError):
                                continue
                        return

                except (httpx.TimeoutException, httpx.TransportError) as e:
                    if started or attempt >= settings.max_retries:
                        raise GrokError(
                            f"Network error talking to Gemini ({type(e).__name__})",
                            504,
                        )
                    await asyncio.sleep(2 ** attempt)

    async def list_models(self) -> List[str]:
        self._check()
        url = f"{self.BASE_URL}/models"
        try:
            async with httpx.AsyncClient(timeout=self._timeout()) as client:
                r = await client.get(url, headers=self._headers())
        except (httpx.TimeoutException, httpx.TransportError) as e:
            raise GrokError(
                f"Network error talking to Gemini ({type(e).__name__})", 504
            )

        if r.status_code != 200:
            raise GrokError(
                f"Gemini error {r.status_code}: {_err_text(r.text)}",
                429 if r.status_code == 429 else 502,
            )

        return [
            m.get("name", "").replace("models/", "")
            for m in r.json().get("models", [])
            if m.get("name")
            and "generateContent" in m.get("supportedGenerationMethods", [])
        ]
