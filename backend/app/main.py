import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .config import settings
from .media import classify_media, has_ffmpeg
from .processor import Processor
from .schemas import Job, JobResponse, SystemInfo
from .store import JobStore


app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = JobStore(settings.jobs_dir)
processor = Processor(store)


def save_upload(upload: UploadFile, destination: Path) -> None:
    limit = settings.max_upload_mb * 1024 * 1024
    written = 0
    with destination.open("wb") as output:
        while chunk := upload.file.read(1024 * 1024):
            written += len(chunk)
            if written > limit:
                output.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(413, f"File vượt quá giới hạn {settings.max_upload_mb} MB")
            output.write(chunk)


def response_for(job: Job) -> JobResponse:
    payload = job.model_dump()
    payload["result_url"] = f"/api/jobs/{job.id}/result" if job.result_name else None
    return JobResponse(**payload)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}


@app.get("/api/system", response_model=SystemInfo)
def system_info() -> SystemInfo:
    return SystemInfo(
        image_engine=settings.image_inpaint_engine,
        video_engine=settings.video_inpaint_engine,
        upscale_engine=settings.upscale_engine,
        ffmpeg=has_ffmpeg(),
        model_commands={
            "lama": bool(settings.lama_command.strip()),
            "sttn": bool(settings.sttn_command.strip()),
            "realesrgan": bool(settings.realesrgan_command.strip()),
        },
    )


@app.post("/api/jobs", response_model=JobResponse, status_code=202)
def create_job(
    background_tasks: BackgroundTasks,
    source: UploadFile = File(...),
    mask: UploadFile | None = File(default=None),
    mode: str = Form(default="restore_upscale"),
    target: str = Form(default="original"),
    confirm_rights: bool = Form(default=False),
) -> JobResponse:
    if not confirm_rights:
        raise HTTPException(400, "Bạn cần xác nhận có quyền chỉnh sửa nội dung")
    if mode not in {"restore", "upscale", "restore_upscale"}:
        raise HTTPException(400, "Chế độ xử lý không hợp lệ")
    if target not in {"original", "2k", "4k"}:
        raise HTTPException(400, "Độ phân giải không hợp lệ")

    original_name = Path(source.filename or "upload").name
    media_type = classify_media(original_name)
    if not media_type:
        raise HTTPException(415, "Định dạng file chưa được hỗ trợ")
    if mode in {"restore", "restore_upscale"} and not mask:
        raise HTTPException(400, "Cần vẽ mask cho vùng cần phục hồi")
    if media_type == "video" and not has_ffmpeg():
        raise HTTPException(503, "Máy chủ chưa cài FFmpeg")

    job_id = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    job = Job(
        id=job_id,
        status="queued",
        mode=mode,  # type: ignore[arg-type]
        target=target,  # type: ignore[arg-type]
        media_type=media_type,  # type: ignore[arg-type]
        original_name=original_name,
        created_at=now,
        updated_at=now,
    )
    store.create(job)
    job_dir = settings.jobs_dir / job_id
    suffix = Path(original_name).suffix.lower()
    source_path = job_dir / f"source{suffix}"
    try:
        save_upload(source, source_path)
    except HTTPException:
        store.delete(job_id)
        raise

    mask_path: Path | None = None
    if mask:
        mask_path = job_dir / "mask.png"
        save_upload(mask, mask_path)

    background_tasks.add_task(processor.process, job_id, source_path, mask_path)
    return response_for(job)


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    job = store.get(job_id)
    if not job:
        raise HTTPException(404, "Không tìm thấy tác vụ")
    return response_for(job)


@app.get("/api/jobs/{job_id}/result")
def download_result(job_id: str) -> FileResponse:
    job = store.get(job_id)
    if not job or not job.result_name:
        raise HTTPException(404, "Kết quả chưa sẵn sàng")
    path = settings.jobs_dir / job_id / job.result_name
    if not path.exists():
        raise HTTPException(404, "File kết quả không còn tồn tại")
    return FileResponse(path, filename=f"openrestore-{job.original_name.rsplit('.', 1)[0]}{path.suffix}")


@app.delete("/api/jobs/{job_id}", status_code=204)
def delete_job(job_id: str) -> None:
    if not store.delete(job_id):
        raise HTTPException(404, "Không tìm thấy tác vụ")
