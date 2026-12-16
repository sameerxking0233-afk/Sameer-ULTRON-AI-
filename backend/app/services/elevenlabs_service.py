import asyncio
import hashlib
import json
import logging
import re

import httpx

from ..core.config import settings
from ..core.utils import retry_delay

log = logging.getLogger("ultron.elevenlabs")
RETRY = {429, 500, 502, 503, 504}


class TTSError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def clean_for_speech(text: str) -> str:
    text = re.sub(r"[*_`#>~]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    limit = settings.tts_max_chars
    if len(text) > limit:
        cut = text[:limit]
        idx = max(cut.rfind("।"), cut.rfind("."), cut.rfind("?"), cut.rfind("!"))
        text = cut[: idx + 1] if idx > limit * 0.5 else cut
    return text


def _detail(text: str) -> str:
    try:
        j = json.loads(text)
        d = j.get("detail", j)
        if isinstance(d, dict):
            d = d.get("message", str(d))
        return str(d)[:300]
    except Exception:
        return text[:300]


class ElevenLabsService:
    def configured(self) -> bool:
        return bool(settings.el_api_key and settings.el_voice_id)

    def _voice_id_for(self, agent_id):
        voices = {
            "ultron": settings.el_voice_id,
            "venom": settings.el_venom_voice_id,
            "thor": settings.el_thor_voice_id,
            "sunday": settings.el_sunday_voice_id,
            "jarvis": settings.el_jarvis_voice_id,
        }
        voice_id = voices.get(agent_id)
        if not voice_id:
            raise TTSError(f"Voice ID is not configured for agent: {agent_id}", 503)
        return voice_id

    def _check(self, voice_id):
        if not settings.el_api_key:
            raise TTSError("ELEVENLABS_API_KEY is not set", 503)
        if not voice_id:
            raise TTSError("Voice ID is not configured", 503)

    def _cache_path(self, text, st, sim, sp, voice_id):
        key = "|".join([voice_id, settings.el_model_id, settings.el_output_format,
                        str(st), str(sim), str(sp), text])
        return settings.cache_dir / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".mp3")

    def _prune(self):
        files = sorted(settings.cache_dir.glob("*.mp3"), key=lambda p: p.stat().st_mtime)
        for p in files[: max(0, len(files) - settings.max_cache_files)]:
            p.unlink(missing_ok=True)

    async def synthesize(self, text, stability=None, similarity=None, speed=None,
                         agent_id="ultron") -> bytes:
        voice_id = self._voice_id_for(agent_id)
        self._check(voice_id)
        text = clean_for_speech(text)
        if not text:
            raise TTSError("Nothing to speak", 400)
        st = settings.el_stability if stability is None else stability
        sim = settings.el_similarity if similarity is None else similarity
        sp = settings.el_speed if speed is None else speed

        path = self._cache_path(text, st, sim, sp, voice_id)
        if path.exists():
            return path.read_bytes()

        url = f"{settings.el_base_url}/text-to-speech/{voice_id}"
        headers = {"xi-api-key": settings.el_api_key, "Content-Type": "application/json",
                   "Accept": "audio/mpeg"}
        body = {
            "text": text,
            "model_id": settings.el_model_id,
            "voice_settings": {"stability": st, "similarity_boost": sim, "speed": sp},
        }
        params = {"output_format": settings.el_output_format}
        last = TTSError("Unknown error")
        timeout = httpx.Timeout(settings.http_timeout, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            for attempt in range(settings.max_retries + 1):
                delay = float(2 ** attempt)
                try:
                    r = await client.post(url, headers=headers, params=params, json=body)
                except (httpx.TimeoutException, httpx.TransportError) as e:
                    last = TTSError(f"Network error talking to ElevenLabs ({type(e).__name__})", 504)
                else:
                    if r.status_code == 200 and r.content:
                        settings.cache_dir.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(r.content)
                        self._prune()
                        return r.content
                    msg = f"ElevenLabs error {r.status_code}: {_detail(r.text)}"
                    if r.status_code not in RETRY:
                        raise TTSError(msg, 429 if r.status_code == 429 else 502)
                    last = TTSError(msg, 429 if r.status_code == 429 else 502)
                    delay = retry_delay(r, attempt)
                if attempt < settings.max_retries:
                    log.warning("ElevenLabs retry %d: %s", attempt + 1, last)
                    await asyncio.sleep(delay)
        raise last

    async def ping(self) -> dict:
        """Checks that the configured voice id is reachable with this API key."""
        if not self.configured():
            return {"ok": False, "error": "API key or voice id not set"}
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
                r = await client.get(f"{settings.el_base_url}/voices/{settings.el_voice_id}",
                                     headers={"xi-api-key": settings.el_api_key})
        except (httpx.TimeoutException, httpx.TransportError) as e:
            return {"ok": False, "error": f"Network error ({type(e).__name__})"}
        if r.status_code == 200:
            return {"ok": True}

        detail = _detail(r.text)
        if r.status_code == 401 and "voices_read" in detail.lower():
            return {
                "ok": False,
                "error": "Voice status unavailable: API key lacks voices_read permission. TTS generation uses a separate endpoint.",
                "reason": "missing_voices_read",
            }

        return {"ok": False, "error": f"HTTP {r.status_code}: {detail}"}
