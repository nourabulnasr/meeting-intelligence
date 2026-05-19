from pydantic import BaseModel
from typing import Optional


class ProcessResponse(BaseModel):
    session_id: str
    status: str
    duration_s: float
    audio_path: str
    message: str


class HealthResponse(BaseModel):
    status: str
    db: str
