import base64
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse

from ..core.config import settings
from ..core.security import require_auth
from ..models.schemas import ChatRequest, IntentRequest, TTSRequest, VoiceRequest
from ..services.command_service import CommandService
from ..services.elevenlabs_service import ElevenLabsService, TTSError
from ..services.grok_service import GrokError, GrokService
from ..services.memory_service import MemoryService

log = logging.getLogger("ultron.api")
router = APIRouter(prefix="/api")

grok = GrokService()
eleven = ElevenLabsService()
memory = MemoryService()
commands = CommandService()
auth = [Depends(require_auth)]


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "gemini_configured": bool(settings.gemini_api_key),
        "gemini_model_set": bool(settings.gemini_model),
        "elevenlabs_configured": eleven.configured(),
        "auth_configured": bool(settings.app_token),
    }


@router.get("/status", dependencies=auth)
async def status():
    out = {}
    try:
        ids = await grok.list_models()
        out["gemini"] = {"ok": True,
                         "model_available": (settings.gemini_model in ids) if settings.gemini_model else None}
    except GrokError as e:
        out["gemini"] = {"ok": False, "error": str(e)}
    out["elevenlabs"] = await eleven.ping()
    return out


@router.get("/models", dependencies=auth)
async def models():
    try:
        return {"models": await grok.list_models()}
    except GrokError as e:
        raise HTTPException(e.status, str(e))


async def _turn(session_id: str, text: str) -> str:
    history = memory.recent(session_id, settings.history_limit)
    try:
        reply = await grok.complete(history + [{"role": "user", "content": text}])
    except GrokError as e:
        raise HTTPException(e.status, str(e))
    memory.add(session_id, "user", text)
    memory.add(session_id, "assistant", reply)
    return reply


@router.post("/chat", dependencies=auth)
async def chat(req: ChatRequest):
    return {"reply": await _turn(req.session_id, req.text), "session_id": req.session_id}


@router.post("/chat/stream", dependencies=auth)
async def chat_stream(req: ChatRequest):
    history = memory.recent(req.session_id, settings.history_limit)

    async def gen():
        parts = []
        try:
            async for delta in grok.stream(history + [{"role": "user", "content": req.text}]):
                parts.append(delta)
                yield "data: " + json.dumps({"delta": delta}, ensure_ascii=False) + "\n\n"
            full = "".join(parts).strip()
            if full:
                memory.add(req.session_id, "user", req.text)
                memory.add(req.session_id, "assistant", full)
            yield "data: [DONE]\n\n"
        except GrokError as e:
            yield "data: " + json.dumps({"error": str(e)}, ensure_ascii=False) + "\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/tts", dependencies=auth)
async def tts(req: TTSRequest):
    try:
        audio = await eleven.synthesize(req.text, req.stability, req.similarity, req.speed)
    except TTSError as e:
        raise HTTPException(e.status, str(e))
    return Response(content=audio, media_type="audio/mpeg")


@router.post("/voice", dependencies=auth)
async def voice(req: VoiceRequest):
    reply = await _turn(req.session_id, req.text)
    audio_b64, tts_error = None, None
    if req.speak:
        try:
            audio = await eleven.synthesize(reply, req.stability, req.similarity, req.speed)
            audio_b64 = base64.b64encode(audio).decode("ascii")
        except TTSError as e:
            tts_error = str(e)
            log.warning("TTS failed, client should use fallback: %s", e)
    return {
        "reply": reply,
        "audio_base64": audio_b64,
        "audio_mime": "audio/mpeg",
        "tts_error": tts_error,
        "use_fallback_tts": req.speak and audio_b64 is None,
    }


@router.post("/intent", dependencies=auth)
async def intent(req: IntentRequest):
    return commands.parse(req.text)


@router.get("/memory", dependencies=auth)
async def get_memory(session_id: str = Query(default=None, max_length=64),
                     q: str = Query(default=None, max_length=100),
                     limit: int = Query(default=50, ge=1, le=200)):
    return {"items": memory.list(session_id, q, limit)}


@router.delete("/memory", dependencies=auth)
async def clear_memory(confirm: bool = Query(default=False)):
    if not confirm:
        raise HTTPException(400, "Add ?confirm=true to delete ALL memory")
    return {"deleted": memory.clear()}


@router.delete("/memory/{session_id}", dependencies=auth)
async def delete_session(session_id: str):
    return {"deleted": memory.delete_session(session_id)}
