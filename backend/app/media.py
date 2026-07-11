import json
import shutil
import subprocess
from pathlib import Path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}


def classify_media(filename: str) -> str | None:
    suffix = Path(filename).suffix.lower()
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    if suffix in VIDEO_EXTENSIONS:
        return "video"
    return None


def has_ffmpeg() -> bool:
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def probe_video(path: Path) -> dict:
    result = run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames,duration",
            "-of",
            "json",
            str(path),
        ]
    )
    stream = json.loads(result.stdout)["streams"][0]
    numerator, denominator = stream.get("r_frame_rate", "25/1").split("/")
    stream["fps"] = float(numerator) / max(float(denominator), 1.0)
    return stream


def target_dimensions(width: int, height: int, target: str) -> tuple[int, int]:
    if target == "original":
        return width, height
    target_edge = 2560 if target == "2k" else 3840
    current_edge = max(width, height)
    if current_edge >= target_edge:
        return width, height
    ratio = target_edge / current_edge
    new_width = max(2, int(round(width * ratio / 2) * 2))
    new_height = max(2, int(round(height * ratio / 2) * 2))
    return new_width, new_height

