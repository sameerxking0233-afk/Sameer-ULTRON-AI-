import re
from datetime import date
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator

SESSION = dict(default="default", min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class ChatRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(**SESSION)


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    agent_id: Literal["ultron", "venom", "thor", "sunday", "jarvis"] = "ultron"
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


class VideoCreateRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=300)


class AgentRequest(BaseModel):
    agent_id: str = Field(
        min_length=1,
        max_length=20,
        pattern=r"^(ultron|venom|thor|sunday|jarvis)$",
    )
    text: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(**SESSION)


class CloudCreditRequest(BaseModel):
    provider: str = Field(min_length=1, max_length=60)
    amount: float = Field(gt=0, le=100000000, allow_inf_nan=False)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern=r"^[A-Za-z]{3}$")
    expires_on: Optional[str] = Field(default=None, max_length=30)
    notes: str = Field(default="", max_length=500)

    @field_validator("expires_on")
    @classmethod
    def validate_expiry_date(cls, value):
        if value is not None:
            if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, flags=re.ASCII):
                raise ValueError("expires_on must use YYYY-MM-DD format")
            try:
                date.fromisoformat(value)
            except ValueError:
                raise ValueError("expires_on must be a real YYYY-MM-DD date")
        return value


class CloudUsageRequest(BaseModel):
    provider: str = Field(min_length=1, max_length=60)
    amount: float = Field(gt=0, le=100000000, allow_inf_nan=False)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern=r"^[A-Za-z]{3}$")
    description: str = Field(default="", max_length=300)


class CloudBudgetRequest(BaseModel):
    amount: float = Field(ge=0, le=100000000, allow_inf_nan=False)
    currency: str = Field(default="USD", min_length=3, max_length=3, pattern=r"^[A-Za-z]{3}$")
