# OpenRestore Studio

Ứng dụng self-hosted phục hồi vùng ảnh/video và nâng độ phân giải 2K/4K. Toàn bộ xử lý diễn ra trên máy local hoặc VPS của bạn, không gọi API AI trả phí.

> Chỉ sử dụng với nội dung bạn sở hữu hoặc được phép chỉnh sửa. Kết quả AI là nội dung tái tạo gần đúng, không phải pixel gốc đã bị che.

## Tính năng MVP

- Upload ảnh hoặc video.
- Vẽ/tẩy mask trực tiếp trên trình duyệt.
- Phục hồi ảnh và từng frame video bằng OpenCV để chạy ngay.
- Nâng độ phân giải 2K/4K bằng Lanczos để chạy ngay.
- Giữ lại âm thanh khi xuất video MP4.
- Theo dõi tiến độ và tải kết quả.
- Adapter để chuyển sang LaMa, STTN và Real-ESRGAN cài local.
- Không database, không cloud storage, không telemetry.

## Chạy nhanh bằng Docker

Yêu cầu: Docker Engine CE hoặc Podman Compose, RAM tối thiểu 8 GB.

```bash
cp .env.example .env
docker compose up --build
```

Mở:

- Giao diện: `http://localhost:3000`
- API docs: `http://localhost:8000/docs`

Frontend mặc định proxy các request `/api` sang backend. Chỉ khai báo
`NEXT_PUBLIC_API_URL` khi frontend và backend được public ở hai domain khác nhau.

File đầu vào và kết quả nằm trong `data/jobs`. Xóa chúng bằng:

```bash
make clean
```

## Chạy không dùng Docker

Yêu cầu Python 3.11+, Node.js 22+, FFmpeg và Git:

```bash
cp .env.example .env
bash scripts/dev-local.sh
```

## Các engine

Mặc định app dùng:

- `opencv`: phục hồi nhanh, không cần checkpoint; phù hợp vùng nhỏ, nền đơn giản.
- `lanczos`: resize chất lượng cao nhưng không tự tạo thêm chi tiết.

Để dùng model AI, chạy:

```bash
bash scripts/bootstrap-models.sh
```

Sau đó cài dependency/checkpoint theo README chính thức của từng model và khai báo `.env`:

```dotenv
IMAGE_INPAINT_ENGINE=lama
VIDEO_INPAINT_ENGINE=sttn
UPSCALE_ENGINE=realesrgan

LAMA_COMMAND=python /app/models/lama/bin/predict.py model.path=/app/models/lama/big-lama indir={input} outdir={output}
STTN_COMMAND=python /app/models/STTN/test.py --video {input} --mask {mask} --ckpt /app/models/STTN/checkpoints/sttn.pth
REALESRGAN_COMMAND=python /app/models/Real-ESRGAN/inference_realesrgan.py -n RealESRGAN_x4plus -i {input} -o {output} --outscale {scale}
```

Các command trên là adapter và có thể cần điều chỉnh đường dẫn đầu ra theo phiên bản model. Bản MVP đã chạy độc lập bằng OpenCV/Lanczos ngay cả khi chưa cài model.

## Giấy phép thành phần

- LaMa: Apache-2.0.
- SAM 2: Apache-2.0.
- STTN: MIT.
- Real-ESRGAN: BSD-3-Clause.
- FastAPI: MIT; Next.js: MIT; OpenCV: Apache-2.0; FFmpeg: LGPL/GPL tùy bản build.

Không tích hợp ProPainter hoặc E2FGVI vì model chính thức của chúng giới hạn mục đích phi thương mại.

## Giới hạn hiện tại

- Video MVP dùng một mask cố định cho toàn bộ video. Giai đoạn tiếp theo sẽ thêm keyframe và SAM 2 để theo dõi mask chuyển động.
- OpenCV xử lý từng frame độc lập nên vùng phức tạp có thể nhấp nháy. STTN sẽ cải thiện độ nhất quán theo thời gian.
- Với video dài/4K, nên dùng GPU và chia video thành đoạn để kiểm soát VRAM/dung lượng tạm.

## Cấu trúc

```text
frontend/   Next.js UI và canvas mask
backend/    FastAPI, job store và media pipeline
models/     Source/checkpoint model local, không commit Git
data/jobs/  File tạm và kết quả
scripts/    Bộ cài và lệnh phát triển
```

Source của ứng dụng được phát hành theo Apache-2.0. Bạn cần giữ lại thông báo giấy phép của các thành phần bên thứ ba khi phân phối.
