import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from .schemas import Job


class JobStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()

    def _meta_path(self, job_id: str) -> Path:
        return self.root / job_id / "job.json"

    def create(self, job: Job) -> Job:
        with self._lock:
            job_dir = self.root / job.id
            job_dir.mkdir(parents=True, exist_ok=False)
            self._write(job)
        return job

    def get(self, job_id: str) -> Job | None:
        path = self._meta_path(job_id)
        if not path.exists():
            return None
        with self._lock:
            return Job.model_validate_json(path.read_text(encoding="utf-8"))

    def update(self, job_id: str, **values) -> Job:
        with self._lock:
            job = self.get(job_id)
            if not job:
                raise KeyError(job_id)
            values["updated_at"] = datetime.now(timezone.utc)
            updated = job.model_copy(update=values)
            self._write(updated)
            return updated

    def delete(self, job_id: str) -> bool:
        import shutil

        path = self.root / job_id
        if not path.exists():
            return False
        with self._lock:
            shutil.rmtree(path)
        return True

    def _write(self, job: Job) -> None:
        path = self._meta_path(job.id)
        temp = path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(job.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp.replace(path)

