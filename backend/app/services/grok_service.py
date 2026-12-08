import asyncio
import json
import logging
from typing import AsyncIterator, Dict, List

import httpx

from ..core.config import settings
from ..core.utils import retry_delay

log = logging.getLogger("ultron.grok")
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
    def _check(self):
        if not settings.xai_api_key:
            raise GrokError("XAI_API_KEY is not set", 503)
        if not settings.grok_model:
            raise GrokError("GROK_MODEL is not set. Call GET /api/models and put a model id in .env", 503)

    def _headers(self):
        return {"Authorization": f"Bearer {settings.xai_api_key}", "Content-Type": "application/json"}

    def _payload(self, messages: List[Dict], stream: bool):
        return {
            "model": settings.grok_model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            "stream": stream,
        }

    def _timeout(self):
        return httpx.Timeout(settings.http_timeout, connect=10.0)

    async def complete(self, messages: List[Dict]) -> str:
        self._check()
        url = f"{settings.xai_base_url}/chat/completions"
        last = GrokError("Unknown error")
        async with httpx.AsyncClient(timeout=self._timeout()) as client:
            for attempt in range(settings.max_retries + 1):
                delay = float(2 ** attempt)
                try:
                    r = await client.post(url, headers=self._headers(), json=self._payload(messages, False))
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    last = GrokError(f"Network error talking to xAI ({type(e).__name__})", 504)
                else:
                    if r.status_code == 200:
                        try:
                            return r.json()["choices"][0]["message"]["content"].strip()
                        except (KeyError, IndexError, TypeError, ValueError):
                            raise GrokError("Unexpected response format from xAI", 502)
                    msg = f"xAI error {r.status_code}: {_err_text(r.text)}"
                    if r.status_code not in RETRY:
                        raise GrokError(msg, 429 if r.status_code == 429 else 502)
                    last = GrokError(msg, 429 if r.status_code == 429 else 502)
                    delay = retry_delay(r, attempt)
                if attempt < settings.max_retries:
                    log.warning("xAI retry %d: %s", attempt + 1, last)
                    await asyncio.sleep(delay)
        raise last

    async def stream(self, messages: List[Dict]) -> AsyncIterator[str]:
        self._check()
        url = f"{settings.xai_base_url}/chat/completions"
        started = False
        async with httpx.AsyncClient(timeout=self._timeout()) as client:
            for attempt in range(settings.max_retries + 1):
                try:
                    async with client.stream("POST", url, headers=self._headers(),
                                             json=self._payload(messages, True)) as r:
                        if r.status_code != 200:
                            body = (await r.aread()).decode("utf-8", "ignore")
                            if r.status_code in RETRY and attempt < settings.max_retries:
                                await asyncio.sleep(retry_delay(r, attempt))
                                continue
                            raise GrokError(f"xAI error {r.status_code}: {_err_text(body)}",
                                            429 if r.status_code == 429 else 502)
                        async for line in r.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            chunk = line[5:].strip()
                            if chunk == "[DONE]":
                                return
                            try:
                                delta = json.loads(chunk)["choices"][0]["delta"].get("content")
                            except (ValueError, KeyError, IndexError, TypeError):
                                continue
                            if delta:
                                started = True
                                yield delta
                        return
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    if started or attempt >= settings.max_retries:
                        raise GrokError(f"Network error talking to xAI ({type(e).__name__})", 504)
                    await asyncio.sleep(2 ** attempt)

    async def list_models(self) -> List[str]:
        if not settings.xai_api_key:
            raise GrokError("XAI_API_KEY is not set", 503)
        try:
            async with httpx.AsyncClient(timeout=self._timeout()) as client:
                r = await client.get(f"{settings.xai_base_url}/models", headers=self._headers())
        except (httpx.TimeoutException, httpx.TransportError) as e:
            raise GrokError(f"Network error talking to xAI ({type(e).__name__})", 504)
        if r.status_code != 200:
            raise GrokError(f"xAI error {r.status_code}: {_err_text(r.text)}", 502)
        return [m.get("id") for m in r.json().get("data", []) if m.get("id")]
