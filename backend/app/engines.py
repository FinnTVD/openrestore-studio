import shlex
from pathlib import Path

from .config import settings
from .media import run, target_dimensions


def _external_command(template: str, **values: str) -> None:
    if not template.strip():
        raise RuntimeError("Chưa cấu hình câu lệnh cho model local")
    command = shlex.split(template.format(**values))
    run(command)


def inpaint_image(source: Path, mask: Path, output: Path) -> None:
    if settings.image_inpaint_engine == "lama":
        _external_command(
            settings.lama_command,
            input=str(source),
            mask=str(mask),
            output=str(output),
            scale="1",
            target="original",
        )
        return

    import cv2

    image = cv2.imread(str(source), cv2.IMREAD_COLOR)
    mask_image = cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE)
    if image is None or mask_image is None:
        raise RuntimeError("Không đọc được ảnh hoặc mask")
    mask_image = cv2.resize(mask_image, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)
    _, mask_image = cv2.threshold(mask_image, 10, 255, cv2.THRESH_BINARY)
    if cv2.countNonZero(mask_image) == 0:
        raise RuntimeError("Mask đang trống")
    restored = cv2.inpaint(image, mask_image, 5, cv2.INPAINT_TELEA)
    if not cv2.imwrite(str(output), restored):
        raise RuntimeError("Không ghi được ảnh kết quả")


def upscale_image(source: Path, output: Path, target: str) -> None:
    import cv2

    image = cv2.imread(str(source), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise RuntimeError("Không đọc được ảnh cần upscale")
    height, width = image.shape[:2]
    out_width, out_height = target_dimensions(width, height, target)
    if (out_width, out_height) == (width, height):
        output.write_bytes(source.read_bytes())
        return

    if settings.upscale_engine == "realesrgan":
        scale = max(out_width / width, out_height / height)
        _external_command(
            settings.realesrgan_command,
            input=str(source),
            mask="",
            output=str(output),
            scale=f"{scale:.4f}",
            target=target,
        )
        return

    resized = cv2.resize(image, (out_width, out_height), interpolation=cv2.INTER_LANCZOS4)
    if not cv2.imwrite(str(output), resized):
        raise RuntimeError("Không ghi được ảnh upscale")


def inpaint_frame(source: Path, mask: Path, output: Path, output_size: tuple[int, int] | None = None) -> None:
    import cv2

    image = cv2.imread(str(source), cv2.IMREAD_COLOR)
    mask_image = cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE)
    if image is None or mask_image is None:
        raise RuntimeError("Không đọc được frame hoặc mask")
    mask_image = cv2.resize(mask_image, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)
    _, mask_image = cv2.threshold(mask_image, 10, 255, cv2.THRESH_BINARY)
    result = cv2.inpaint(image, mask_image, 5, cv2.INPAINT_TELEA)
    if output_size and output_size != (image.shape[1], image.shape[0]):
        result = cv2.resize(result, output_size, interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(str(output), result)


def upscale_frame(source: Path, output: Path, output_size: tuple[int, int]) -> None:
    import cv2

    image = cv2.imread(str(source), cv2.IMREAD_COLOR)
    if image is None:
        raise RuntimeError("Không đọc được frame")
    image = cv2.resize(image, output_size, interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(str(output), image)

