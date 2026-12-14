import json
import os
import secrets
import time
from pathlib import Path
from urllib.parse import urlencode

import httpx

from ..core.config import settings


DATA_DIR = Path(__file__).resolve().parents[2] / "data"
TOKEN_FILE = DATA_DIR / "youtube_token.json"
STATE_FILE = DATA_DIR / "youtube_oauth_state.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


class YouTubeError(Exception):
    pass


def _credentials():
    if not settings.google_client_id or not settings.google_client_secret:
        raise YouTubeError("Google OAuth credentials are not configured")
    if not settings.youtube_redirect_uri:
        raise YouTubeError("YouTube redirect URI is not configured")


def _save_json(path: Path, data: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(temp, 0o600)
    temp.replace(path)
    os.chmod(path, 0o600)


def _read_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def start_oauth():
    _credentials()
    state = secrets.token_urlsafe(32)
    _save_json(STATE_FILE, {"state": state, "created_at": time.time()})

    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.youtube_redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)


async def finish_oauth(code: str, state: str):
    _credentials()
    saved = _read_json(STATE_FILE)

    if not saved or not secrets.compare_digest(
        str(saved.get("state", "")), str(state)
    ):
        raise YouTubeError("Invalid or expired OAuth state")

    if time.time() - float(saved.get("created_at", 0)) > 600:
        STATE_FILE.unlink(missing_ok=True)
        raise YouTubeError("OAuth session expired. Start again.")

    STATE_FILE.unlink(missing_ok=True)

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.youtube_redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    if response.status_code != 200:
        raise YouTubeError("Google token exchange failed")

    token = response.json()
    token["expires_at"] = time.time() + int(token.get("expires_in", 3600))
    _save_json(TOKEN_FILE, token)
    return True


async def get_access_token():
    token = _read_json(TOKEN_FILE)
    if not token:
        raise YouTubeError("YouTube account is not connected")

    if float(token.get("expires_at", 0)) > time.time() + 60:
        return token["access_token"]

    refresh_token = token.get("refresh_token")
    if not refresh_token:
        raise YouTubeError("Reconnect your YouTube account")

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
        )

    if response.status_code != 200:
        raise YouTubeError("Google token refresh failed. Reconnect YouTube.")

    updated = response.json()
    token.update(updated)
    token["expires_at"] = time.time() + int(updated.get("expires_in", 3600))
    _save_json(TOKEN_FILE, token)
    return token["access_token"]


def connection_status():
    token = _read_json(TOKEN_FILE)
    return {
        "connected": bool(token and token.get("refresh_token")),
        "token_saved": bool(token),
    }
