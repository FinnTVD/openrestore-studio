from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "OpenRestore Studio"
    data_dir: Path = Path("./data")
    models_dir: Path = Path("./models")
    max_upload_mb: int = 2048
    frontend_origin: str = "http://localhost:3000"

    image_inpaint_engine: str = "opencv"
    video_inpaint_engine: str = "opencv"
    upscale_engine: str = "lanczos"

    lama_command: str = ""
    sttn_command: str = ""
    realesrgan_command: str = ""

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"


settings = Settings()
settings.jobs_dir.mkdir(parents=True, exist_ok=True)
settings.models_dir.mkdir(parents=True, exist_ok=True)

