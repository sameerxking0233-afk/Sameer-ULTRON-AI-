import httpx
import asyncio
import json
import re
import shutil
import time
from pathlib import Path

from .elevenlabs_service import clean_for_speech, TTSError

BASE_DIR = Path(__file__).resolve().parents[2]
VIDEO_DIR = BASE_DIR / "data" / "videos"


async def generate_scene_image(prompt: str, output_path: Path):
    from ..core.config import settings

    account_id = settings.cloudflare_account_id
    api_token = settings.cloudflare_api_token

    if not account_id or not api_token:
        raise VideoError("Cloudflare credentials are not configured")

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
        "/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )
    headers = {"Authorization": f"Bearer {api_token}"}

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            url,
            headers=headers,
            json={"prompt": prompt}
        )
        response.raise_for_status()
        data = response.json()

    image_data = data.get("result", {}).get("image")
    if not image_data:
        raise VideoError("Cloudflare did not return an image")

    import base64
    output_path.write_bytes(base64.b64decode(image_data))
    return output_path


class VideoError(Exception):
    pass


class VideoService:

    def __init__(self, ai, voice):
        self.ai = ai
        self.voice = voice

    async def create_video(self, topic: str):
        if not shutil.which("ffmpeg"):
            raise VideoError("FFmpeg is not installed")

        if not topic or len(topic.strip()) > 300:
            raise VideoError("Topic must be between 1 and 300 characters")

        prompt = f"""
Create an original Hindi YouTube Shorts video script about:
{topic}

Return ONLY valid JSON with these fields:
{{
"title": "Short catchy Hindi title",
"description": "YouTube description with relevant hashtags",
"narration": "Complete engaging Hindi voiceover script"
}}

Requirements:
- Original content only.
- Strong opening hook.
- Interesting and factually responsible.
- Approximately 30 to 45 seconds narration.
- No unsupported claims.
- Natural Hindi language.
"""

        try:
            result = await self.ai.complete([
                {"role": "system", "content": "For this task, ignore conversational response formatting. Return exactly one valid JSON object with title, description, and narration string fields. No Markdown fences, no explanation, no text outside JSON."},
                {"role": "user", "content": prompt}
            ])
            raw = str(result).strip()
            raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
            raw = re.sub(r"\s*```$", "", raw)
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if not match:
                raise ValueError("Gemini response contains no JSON object")
            data = json.loads(match.group(0))
        except Exception as e:
            raise VideoError(f"Script generation failed: {type(e).__name__}")

        title = str(data.get("title", "")).strip()[:100]
        description = str(data.get("description", "")).strip()[:3000]
        narration = clean_for_speech(str(data.get("narration", "")))

        if not title or not narration:
            raise VideoError("Gemini returned incomplete video content")

        VIDEO_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"ultron_{int(time.time())}"
        audio_path = VIDEO_DIR / f"{filename}.mp3"
        image_path = VIDEO_DIR / f"{filename}.jpg"
        video_path = VIDEO_DIR / f"{filename}.mp4"

        try:
            await generate_scene_image(
                f"Create a cinematic vertical 9:16 YouTube Shorts background image about {topic}. "
                "High quality, dramatic lighting, detailed composition, no text, no watermark.",
                image_path
            )

            audio = await self.voice.synthesize(narration)
            audio_path.write_bytes(audio)

            cmd = [
                "ffmpeg", "-y",
                "-loop", "1",
                "-framerate", "30",
                "-i", str(image_path),
                "-i", str(audio_path),
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,"
                "drawbox=x=0:y=0:w=iw:h=18:color=0xff2020:t=fill,"
                "drawbox=x=0:y=ih-18:w=iw:h=18:color=0xff2020:t=fill",
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-tune", "stillimage",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "128k",
                "-shortest",
                "-movflags", "+faststart",
                str(video_path)
            ]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()

            if process.returncode != 0:
                raise VideoError(
                    "FFmpeg failed: " +
                    stderr.decode("utf-8", "ignore")[-1000:]
                )

            if not video_path.exists() or video_path.stat().st_size == 0:
                raise VideoError("Video file was not created")

            return {
                "success": True,
                "title": title,
                "description": description,
                "video_file": str(video_path),
                "audio_file": str(audio_path),
                "image_file": str(image_path),
                "size_bytes": video_path.stat().st_size,
                "upload_status": "not_uploaded",
                "approval_required": True
            }

        except VideoError:
            raise
        except TTSError as e:
            raise VideoError(str(e))
        except Exception as e:
            raise VideoError(f"Video creation failed: {type(e).__name__}")
