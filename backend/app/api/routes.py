import base64
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse

from ..core.config import settings
from ..core.security import require_auth
from ..models.schemas import AgentRequest, ChatRequest, IntentRequest, TTSRequest, VoiceRequest, VideoCreateRequest, CloudCreditRequest, CloudUsageRequest, CloudBudgetRequest, AgnesVideoCreateRequest
from ..services.command_service import CommandService
from ..services.agents_service import AgentsService
from ..services.elevenlabs_service import ElevenLabsService, TTSError
from ..services.grok_service import GrokError, GrokService
from ..services.memory_service import MemoryService
from ..services.youtube_service import YouTubeError, start_oauth, finish_oauth, connection_status
from ..services.video_service import VideoService, VideoError
from ..services.agnes_video_service import AgnesVideoError, AgnesVideoService
from ..services.cloud_resource_service import (
    list_providers, list_credits, add_credit,
    record_usage, set_budget_limit, get_summary
)

from .coding_room_routes import router as coding_room_router
log = logging.getLogger("ultron.api")
router = APIRouter(prefix="/api")
router.include_router(coding_room_router)

grok = GrokService()
eleven = ElevenLabsService()
memory = MemoryService()
commands = CommandService()
agents = AgentsService()
video = VideoService(grok, eleven)
agnes_video = AgnesVideoService()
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
        audio = await eleven.synthesize(req.text, req.stability, req.similarity, req.speed, agent_id=req.agent_id)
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


@router.get("/agents", dependencies=auth)
async def list_agents():
    return {"agents": agents.list_agents()}


@router.post("/agents/ask", dependencies=auth)
async def ask_agent(req: AgentRequest):
    session = f"{req.session_id}_{req.agent_id}"
    history = memory.recent(session, settings.history_limit)
    try:
        reply = await agents.ask(req.agent_id, req.text, grok, history)
    except ValueError:
        raise HTTPException(404, "Unknown AI agent")
    except GrokError as e:
        raise HTTPException(e.status, str(e))

    memory.add(session, "user", req.text)
    memory.add(session, "assistant", reply)
    return {
        "agent_id": req.agent_id,
        "reply": reply,
        "session_id": req.session_id,
    }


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



@router.get("/youtube/status", dependencies=auth)
async def youtube_status():
    return connection_status()


@router.get("/youtube/oauth/start", dependencies=auth)
async def youtube_oauth_start():
    try:
        return {"authorization_url": start_oauth()}
    except YouTubeError as e:
        raise HTTPException(400, str(e))


@router.get("/youtube/oauth/callback")
async def youtube_oauth_callback(code: str = Query(...), state: str = Query(...),
                                 error: str = Query(default=None)):
    if error:
        raise HTTPException(400, "Google authorization was not completed")
    try:
        await finish_oauth(code, state)
        return {"connected": True, "message": "YouTube account connected successfully"}
    except YouTubeError as e:
        raise HTTPException(400, str(e))


@router.post("/video/create", dependencies=auth)
async def create_video(request: VideoCreateRequest):
    try:
        return await video.create_video(request.topic)
    except VideoError as e:
        raise HTTPException(400, str(e))


# Agnes video generation - separate from the existing video service.
@router.post("/agnes/video/create", dependencies=auth)
async def create_agnes_video(request: AgnesVideoCreateRequest):
    try:
        return await agnes_video.create_video(
            prompt=request.prompt,
            mode=request.mode,
            seconds=request.seconds,
            size=request.size,
            aspect_ratio=request.aspect_ratio,
            model=request.model,
            first_frame=request.first_frame,
            last_frame=request.last_frame,
            images=request.images,
            audios=request.audios,
            videos=request.videos,
        )
    except AgnesVideoError as e:
        raise HTTPException(400, str(e))


@router.get("/agnes/video/status", dependencies=auth)
async def agnes_video_status(
    video_id: str = Query(..., min_length=1, max_length=200),
    model: str = Query(default=None, max_length=64),
):
    try:
        return await agnes_video.get_video_status(video_id, model)
    except AgnesVideoError as e:
        raise HTTPException(400, str(e))


# Cloud Resource Manager - all endpoints require ULTRON authentication.

@router.get("/cloud/providers", dependencies=auth)
async def cloud_providers(use_case: str = Query(default=None)):
    try:
        return list_providers(use_case)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/cloud/credits", dependencies=auth)
async def cloud_credits():
    try:
        return list_credits()
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@router.post("/cloud/credits", dependencies=auth)
async def cloud_add_credit(req: CloudCreditRequest):
    try:
        return add_credit(
            req.provider, req.amount, req.currency,
            req.expires_on, req.notes
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@router.post("/cloud/usage", dependencies=auth)
async def cloud_record_usage(req: CloudUsageRequest):
    try:
        return record_usage(
            req.provider, req.amount, req.currency, req.description
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@router.put("/cloud/budget", dependencies=auth)
async def cloud_set_budget(req: CloudBudgetRequest):
    try:
        return set_budget_limit(req.amount, req.currency)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(500, str(e))


@router.get("/cloud/summary", dependencies=auth)
async def cloud_summary():
    try:
        return get_summary()
    except RuntimeError as e:
        raise HTTPException(500, str(e))
