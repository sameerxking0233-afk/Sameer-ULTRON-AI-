from typing import Optional
from pydantic import BaseModel, Field

SESSION = dict(default="default", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ChatRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(**SESSION)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    stability: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    similarity: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    speed: Optional[float] = Field(default=None, ge=0.7, le=1.2)


class VoiceRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(**SESSION)
    speak: bool = True
    stability: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    similarity: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    speed: Optional[float] = Field(default=None, ge=0.7, le=1.2)


class IntentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
