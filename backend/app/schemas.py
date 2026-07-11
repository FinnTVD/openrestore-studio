from datetime import datetime
from typing import Literal

from pydantic import BaseModel


JobStatus = Literal["queued", "processing", "completed", "failed"]
JobMode = Literal["restore", "upscale", "restore_upscale"]
TargetResolution = Literal["original", "2k", "4k"]


class Job(BaseModel):
    id: str
    status: JobStatus
    mode: JobMode
    target: TargetResolution
    media_type: Literal["image", "video"]
    original_name: str
    progress: int = 0
    stage: str = "Đang chờ"
    result_name: str | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class JobResponse(Job):
    result_url: str | None = None


class SystemInfo(BaseModel):
    image_engine: str
    video_engine: str
    upscale_engine: str
    ffmpeg: bool
    model_commands: dict[str, bool]

