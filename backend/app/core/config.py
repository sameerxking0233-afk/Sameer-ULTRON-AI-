import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _num(name, default, cast=float):
    try:
        return cast(os.getenv(name, str(default)))
    except ValueError:
        return cast(default)


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _s(name, default=""):
    return os.getenv(name, default).strip()


class Settings:
    def __init__(self):
        self.xai_api_key = _s("XAI_API_KEY")
        self.grok_model = _s("GROK_MODEL")
        self.gemini_api_key = _s("GEMINI_API_KEY")
        self.gemini_model = _s("GEMINI_MODEL", "gemini-2.5-flash")
        self.xai_base_url = _s("XAI_BASE_URL", "https://api.x.ai/v1").rstrip("/")

        self.el_api_key = _s("ELEVENLABS_API_KEY")
        self.el_voice_id = _s("ELEVENLABS_VOICE_ID")
        self.el_venom_voice_id = _s("ELEVENLABS_VENOM_VOICE_ID")
        self.el_thor_voice_id = _s("ELEVENLABS_THOR_VOICE_ID")
        self.el_sunday_voice_id = _s("ELEVENLABS_SUNDAY_VOICE_ID")
        self.el_jarvis_voice_id = _s("ELEVENLABS_JARVIS_VOICE_ID")
        self.el_model_id = _s("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
        self.el_output_format = _s("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128")
        self.el_stability = _num("ELEVENLABS_STABILITY", 0.5)
        self.el_similarity = _num("ELEVENLABS_SIMILARITY", 0.75)
        self.el_speed = _num("ELEVENLABS_SPEED", 1.0)
        self.el_base_url = "https://api.elevenlabs.io/v1"

        self.google_client_id = _s("GOOGLE_CLIENT_ID")
        self.google_client_secret = _s("GOOGLE_CLIENT_SECRET")
        self.youtube_redirect_uri = _s("YOUTUBE_REDIRECT_URI")

        self.cloudflare_account_id = _s("CLOUDFLARE_ACCOUNT_ID")
        self.cloudflare_api_token = _s("CLOUDFLARE_API_TOKEN")
        self.agnes_api_key = _s("AGNES_API_KEY")
        self.agnes_base_url = _s(
            "AGNES_BASE_URL", "https://apihub.agnes-ai.com/v1"
        ).rstrip("/")
        self.agnes_video_model = _s(
            "AGNES_VIDEO_MODEL", "agnes-video-2.5"
        )

        self.app_token = _s("ULTRON_APP_TOKEN")
        self.rate_limit_per_min = min(600, max(1, _num("RATE_LIMIT_PER_MIN", 30, int)))
        self.http_timeout = min(180.0, max(5.0, _num("HTTP_TIMEOUT", 60, float)))
        self.max_retries = min(5, max(0, _num("MAX_RETRIES", 2, int)))
        self.history_limit = min(100, max(1, _num("HISTORY_LIMIT", 20, int)))
        self.store_history = _bool("STORE_HISTORY", True)
        self.tts_max_chars = min(10000, max(100, _num("TTS_MAX_CHARS", 2500, int)))
        self.log_level = _s("LOG_LEVEL", "INFO").upper()

        self.cache_dir = BASE_DIR / "data" / "tts_cache"
        self.max_cache_files = 200
        self.db_path = BASE_DIR / "data" / "ultron.db"


settings = Settings()
