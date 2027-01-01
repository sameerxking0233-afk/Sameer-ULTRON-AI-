import math

import httpx

from ..core.config import settings


class AgnesVideoError(Exception):
    pass


class AgnesVideoService:
    def __init__(self):
        self.api_key = settings.agnes_api_key
        self.base_url = settings.agnes_base_url.rstrip("/")
        self.default_model = settings.agnes_video_model

    def _check_config(self):
        if not self.api_key:
            raise AgnesVideoError("Agnes API key is not configured")

        if not self.base_url.startswith("https://"):
            raise AgnesVideoError("Invalid Agnes API base URL")


    @staticmethod
    def _validate_progress(progress):
        if (
            isinstance(progress, bool)
            or not isinstance(progress, (int, float))
            or not math.isfinite(progress)
            or not 0 <= progress <= 100
        ):
            raise AgnesVideoError("Agnes response contained invalid progress")

    async def create_video(
        self,
        prompt,
        mode="text",
        seconds="4",
        size="720P",
        aspect_ratio="9:16",
        model=None,
        first_frame=None,
        last_frame=None,
        images=None,
        audios=None,
        videos=None,
    ):
        self._check_config()

        model = model or self.default_model
        seconds = str(seconds)

        if model not in ("agnes-video-2.5", "agnes-video-2.5-flash"):
            raise AgnesVideoError("Unsupported Agnes video model")

        if not isinstance(prompt, str) or not prompt.strip():
            raise AgnesVideoError("Video prompt is required")

        if mode not in ("text", "keyframe", "reference"):
            raise AgnesVideoError("Unsupported video mode")

        if seconds not in ("4", "5", "6", "7", "8", "9", "10", "11", "12"):
            raise AgnesVideoError("Video duration must be 4 to 12 seconds")

        if size not in ("720P", "1080P", "1K", "2K"):
            raise AgnesVideoError("Unsupported video resolution")

        if model == "agnes-video-2.5-flash" and size != "720P":
            raise AgnesVideoError("Agnes Flash supports 720P only")

        ratios = ("16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
        if aspect_ratio not in ratios:
            raise AgnesVideoError("Unsupported aspect ratio")

        images = images or []
        audios = audios or []
        videos = videos or []

        payload = {
            "model": model,
            "prompt": prompt.strip(),
            "mode": mode,
            "seconds": seconds,
            "size": size,
            "n": 1,
        }

        payload["aspect_ratio"] = aspect_ratio

        if mode == "text":
            if any((first_frame, last_frame, images, audios, videos)):
                raise AgnesVideoError("Text mode cannot include reference media")

        elif mode == "keyframe":
            if not first_frame and not last_frame:
                raise AgnesVideoError("Keyframe mode requires a first or last frame")
            if images or audios or videos:
                raise AgnesVideoError("Keyframe mode cannot include reference arrays")
            if first_frame:
                payload["first_frame"] = first_frame
            if last_frame:
                payload["last_frame"] = last_frame

        elif mode == "reference":
            if not (images or audios or videos):
                raise AgnesVideoError("Reference mode requires reference media")
            if first_frame or last_frame:
                raise AgnesVideoError("Reference mode cannot include keyframes")

            if len(images) > (5 if model.endswith("-flash") else 8):
                raise AgnesVideoError("Too many reference images")
            if len(audios) > 3:
                raise AgnesVideoError("Too many reference audio files")
            if model.endswith("-flash") and videos:
                raise AgnesVideoError("Agnes Flash does not support reference videos")

            if len(videos) > 1:
                raise AgnesVideoError("Agnes Video 2.5 supports one reference video")

            if any(
                not isinstance(video, str) or not video.strip()
                for video in videos
            ):
                raise AgnesVideoError("Reference videos must be non-empty strings")

            if images:
                payload["images"] = images
            if audios:
                payload["audios"] = audios
            if videos:
                payload["videos"] = [
                    {"url": video.strip()} for video in videos
                ]

        url = f"{self.base_url}/videos"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=settings.http_timeout
            ) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                )

            if response.status_code >= 400:
                raise AgnesVideoError(
                    f"Agnes create request failed (HTTP {response.status_code})"
                )

            data = response.json()
            if not isinstance(data, dict):
                raise AgnesVideoError("Agnes create response was invalid")

            video_id = data.get("video_id")
            if not isinstance(video_id, str) or not video_id.strip():
                raise AgnesVideoError("Agnes response did not contain a valid video_id")
            video_id = video_id.strip()

            status = data.get("status", "queued")
            if not isinstance(status, str) or not status.strip():
                raise AgnesVideoError("Agnes create response contained invalid status")

            progress = data.get("progress", 0)
            self._validate_progress(progress)

            return {
                "success": True,
                "video_id": video_id,
                "model": model,
                "status": status,
                "progress": progress,
                "seconds": seconds,
                "size": size,
            }

        except AgnesVideoError:
            raise
        except (httpx.HTTPError, ValueError, TypeError):
            raise AgnesVideoError("Agnes video request could not be completed")

    async def get_video_status(self, video_id, model=None):
        self._check_config()

        if not isinstance(video_id, str) or not video_id.strip():
            raise AgnesVideoError("Video ID is required")
        video_id = video_id.strip()

        model = model or self.default_model

        if model not in ("agnes-video-2.5", "agnes-video-2.5-flash"):
            raise AgnesVideoError("Unsupported Agnes video model")

        root_url = self.base_url
        if root_url.endswith("/v1"):
            root_url = root_url[:-3]

        url = f"{root_url}/agnesapi"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        params = {"video_id": video_id, "model_name": model}

        try:
            async with httpx.AsyncClient(
                timeout=settings.http_timeout
            ) as client:
                response = await client.get(
                    url,
                    headers=headers,
                    params=params,
                )

            if response.status_code >= 400:
                raise AgnesVideoError(
                    f"Agnes status request failed (HTTP {response.status_code})"
                )

            data = response.json()
            if not isinstance(data, dict):
                raise AgnesVideoError("Agnes status response was invalid")

            status = data.get("status")
            if not isinstance(status, str) or not status.strip():
                raise AgnesVideoError("Agnes status response contained invalid status")
            status = status.strip().lower()

            progress = data.get("progress", 0)
            self._validate_progress(progress)

            video_url = data.get("url")
            if video_url is not None:
                if not isinstance(video_url, str) or not video_url.strip():
                    raise AgnesVideoError("Agnes status response contained invalid video URL")
                video_url = video_url.strip()

            error = data.get("error")
            if error is not None and not isinstance(error, str):
                raise AgnesVideoError("Agnes status response contained invalid error")

            return {
                "video_id": video_id,
                "status": status,
                "progress": progress,
                "video_url": video_url,
                "error": error,
            }

        except AgnesVideoError:
            raise
        except (httpx.HTTPError, ValueError, TypeError):
            raise AgnesVideoError("Agnes status request could not be completed")
