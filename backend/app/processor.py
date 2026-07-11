import shutil
from pathlib import Path
from typing import Callable

from .config import settings
from .engines import inpaint_frame, inpaint_image, upscale_frame, upscale_image
from .media import probe_video, run, target_dimensions
from .store import JobStore


Progress = Callable[[int, str], None]


class Processor:
    def __init__(self, store: JobStore):
        self.store = store

    def process(self, job_id: str, source: Path, mask: Path | None) -> None:
        def progress(value: int, stage: str) -> None:
            self.store.update(job_id, progress=max(0, min(100, value)), stage=stage)

        job = self.store.get(job_id)
        if not job:
            return
        try:
            self.store.update(job_id, status="processing", progress=2, stage="Đang chuẩn bị")
            if job.media_type == "image":
                result = self._process_image(job.mode, job.target, source, mask, progress)
            else:
                result = self._process_video(job.mode, job.target, source, mask, progress)
            self.store.update(
                job_id,
                status="completed",
                progress=100,
                stage="Hoàn tất",
                result_name=result.name,
            )
        except Exception as exc:
            self.store.update(
                job_id,
                status="failed",
                stage="Xử lý thất bại",
                error=str(exc)[-1200:],
            )

    def _process_image(
        self, mode: str, target: str, source: Path, mask: Path | None, progress: Progress
    ) -> Path:
        job_dir = source.parent
        suffix = source.suffix.lower() if source.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} else ".png"
        restored = job_dir / f"restored{suffix}"
        output = job_dir / f"result{suffix}"

        current = source
        if mode in {"restore", "restore_upscale"}:
            if not mask:
                raise RuntimeError("Cần có mask cho chế độ phục hồi")
            progress(20, "Đang phục hồi vùng được chọn")
            inpaint_image(source, mask, restored)
            current = restored

        if mode in {"upscale", "restore_upscale"} and target != "original":
            progress(70, f"Đang nâng độ phân giải {target.upper()}")
            upscale_image(current, output, target)
        else:
            shutil.copy2(current, output)
        progress(95, "Đang hoàn thiện ảnh")
        return output

    def _process_video(
        self, mode: str, target: str, source: Path, mask: Path | None, progress: Progress
    ) -> Path:
        if mode in {"restore", "restore_upscale"} and not mask:
            raise RuntimeError("Cần có mask cho chế độ phục hồi")

        job_dir = source.parent
        frames_dir = job_dir / "frames"
        output_frames = job_dir / "output_frames"
        frames_dir.mkdir(exist_ok=True)
        output_frames.mkdir(exist_ok=True)

        info = probe_video(source)
        width, height = int(info["width"]), int(info["height"])
        fps = float(info["fps"])
        output_size = target_dimensions(width, height, target) if target != "original" else (width, height)

        progress(8, "Đang tách khung hình")
        run(["ffmpeg", "-y", "-i", str(source), "-vsync", "0", str(frames_dir / "%08d.png")])
        frames = sorted(frames_dir.glob("*.png"))
        if not frames:
            raise RuntimeError("Không tách được frame từ video")

        for index, frame in enumerate(frames, start=1):
            output_frame = output_frames / frame.name
            should_upscale = output_size != (width, height)
            if mode in {"restore", "restore_upscale"}:
                inpaint_frame(frame, mask, output_frame, output_size if should_upscale else None)  # type: ignore[arg-type]
            elif should_upscale:
                upscale_frame(frame, output_frame, output_size)
            else:
                shutil.copy2(frame, output_frame)
            value = 18 + int(index / len(frames) * 67)
            progress(value, f"Đang xử lý frame {index}/{len(frames)}")

        progress(90, "Đang ghép video và âm thanh")
        output = job_dir / "result.mp4"
        run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                f"{fps:.6f}",
                "-i",
                str(output_frames / "%08d.png"),
                "-i",
                str(source),
                "-map",
                "0:v:0",
                "-map",
                "1:a?",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(output),
            ]
        )
        shutil.rmtree(frames_dir, ignore_errors=True)
        shutil.rmtree(output_frames, ignore_errors=True)
        return output

