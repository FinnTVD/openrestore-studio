"use client";

import { ChangeEvent, DragEvent, useCallback, useEffect, useRef, useState } from "react";
import MaskEditor, { MaskEditorHandle } from "../components/MaskEditor";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "";
type Mode = "restore" | "upscale" | "restore_upscale";
type Target = "original" | "2k" | "4k";
type Job = {
  id: string;
  status: "queued" | "processing" | "completed" | "failed";
  progress: number;
  stage: string;
  result_url?: string;
  error?: string;
};

function UploadIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M5 14v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4" />
    </svg>
  );
}

export default function Home() {
  const inputRef = useRef<HTMLInputElement>(null);
  const editorRef = useRef<MaskEditorHandle>(null);
  const [file, setFile] = useState<File | null>(null);
  const [mode, setMode] = useState<Mode>("restore_upscale");
  const [target, setTarget] = useState<Target>("2k");
  const [confirmed, setConfirmed] = useState(false);
  const [hasMask, setHasMask] = useState(false);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const needsMask = mode !== "upscale";

  const acceptFile = useCallback((nextFile?: File) => {
    if (!nextFile) return;
    if (!nextFile.type.startsWith("image/") && !nextFile.type.startsWith("video/")) {
      setError("Vui lòng chọn file ảnh hoặc video.");
      return;
    }
    setError("");
    setJob(null);
    setFile(nextFile);
  }, []);

  useEffect(() => {
    if (!job || !job.id || !["queued", "processing"].includes(job.status)) return;
    const timer = window.setInterval(async () => {
      try {
        const response = await fetch(`${API_URL}/api/jobs/${job.id}`);
        if (!response.ok) throw new Error("Không đọc được trạng thái xử lý");
        setJob(await response.json());
      } catch (requestError) {
        setError(requestError instanceof Error ? requestError.message : "Mất kết nối máy chủ");
      }
    }, 1200);
    return () => window.clearInterval(timer);
  }, [job]);

  const submit = async () => {
    if (!file) return setError("Bạn chưa chọn file.");
    if (needsMask && !hasMask) return setError("Hãy tô vùng cần phục hồi trên ảnh/video.");
    if (!confirmed) return setError("Bạn cần xác nhận quyền chỉnh sửa nội dung.");

    setError("");
    const form = new FormData();
    form.append("source", file);
    form.append("mode", mode);
    form.append("target", target);
    form.append("confirm_rights", "true");
    if (needsMask) {
      const mask = await editorRef.current?.exportMask();
      if (!mask) return setError("Không tạo được mask.");
      form.append("mask", mask, "mask.png");
    }

    try {
      setJob({ id: "", status: "queued", progress: 0, stage: "Đang tải file lên" });
      const response = await fetch(`${API_URL}/api/jobs`, { method: "POST", body: form });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "Không tạo được tác vụ");
      setJob(body);
    } catch (requestError) {
      setJob(null);
      setError(requestError instanceof Error ? requestError.message : "Không kết nối được máy chủ");
    }
  };

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    acceptFile(event.dataTransfer.files[0]);
  };

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="#">
          <span className="brand-mark">OR</span>
          <span>OpenRestore <b>Studio</b></span>
        </a>
        <div className="local-badge"><i /> Local processing</div>
      </header>

      <section className="hero">
        <span className="eyebrow">OPEN-SOURCE MEDIA RESTORATION</span>
        <h1>Phục hồi vùng ảnh.<br /><em>Nâng cấp từng khung hình.</em></h1>
        <p>Ảnh và video được xử lý trên chính máy của bạn. Không API trả phí, không gửi dữ liệu sang dịch vụ bên ngoài.</p>
      </section>

      <section className="workspace">
        {!file ? (
          <div
            className={dragging ? "dropzone dragging" : "dropzone"}
            onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => inputRef.current?.click()}
          >
            <span className="upload-icon"><UploadIcon /></span>
            <h2>Thả ảnh hoặc video vào đây</h2>
            <p>PNG, JPG, WebP, MP4, MOV, MKV · tối đa theo cấu hình máy chủ</p>
            <button>Chọn file</button>
            <input
              ref={inputRef}
              hidden
              type="file"
              accept="image/*,video/*"
              onChange={(event: ChangeEvent<HTMLInputElement>) => acceptFile(event.target.files?.[0])}
            />
          </div>
        ) : (
          <div className="editor-layout">
            <div>
              <div className="file-row">
                <div>
                  <span className="file-type">{file.type.startsWith("video/") ? "VIDEO" : "IMAGE"}</span>
                  <strong>{file.name}</strong>
                  <small>{(file.size / 1024 / 1024).toFixed(1)} MB</small>
                </div>
                <button className="text-button" onClick={() => { setFile(null); setJob(null); }}>
                  Đổi file
                </button>
              </div>
              <MaskEditor ref={editorRef} file={file} enabled={needsMask} onMaskChange={setHasMask} />
            </div>

            <aside className="settings-card">
              <span className="step">01 / Chế độ</span>
              <h3>Bạn muốn xử lý gì?</h3>
              <div className="mode-list">
                {[
                  ["restore_upscale", "Phục hồi + Upscale", "Xóa vùng đã chọn rồi tăng độ nét"],
                  ["restore", "Chỉ phục hồi", "Giữ nguyên độ phân giải đầu vào"],
                  ["upscale", "Chỉ upscale", "Không cần vẽ vùng xử lý"],
                ].map(([value, title, description]) => (
                  <button
                    key={value}
                    className={mode === value ? "mode-card selected" : "mode-card"}
                    onClick={() => {
                      setMode(value as Mode);
                      if (value === "restore") setTarget("original");
                    }}
                  >
                    <i />
                    <span><b>{title}</b><small>{description}</small></span>
                  </button>
                ))}
              </div>

              <span className="step second">02 / Đầu ra</span>
              <h3>Độ phân giải</h3>
              <div className="resolution-grid">
                {(["original", "2k", "4k"] as Target[]).map((value) => (
                  <button
                    key={value}
                    disabled={mode === "restore" && value !== "original"}
                    className={target === value ? "resolution selected" : "resolution"}
                    onClick={() => setTarget(value)}
                  >
                    {value === "original" ? "Gốc" : value.toUpperCase()}
                  </button>
                ))}
              </div>

              <label className="rights-check">
                <input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} />
                <span>Tôi sở hữu hoặc được phép chỉnh sửa nội dung này.</span>
              </label>

              <button
                className="process-button"
                disabled={Boolean(job && ["queued", "processing"].includes(job.status))}
                onClick={submit}
              >
                Bắt đầu xử lý <span>→</span>
              </button>
            </aside>
          </div>
        )}

        {error && <div className="notice error">{error}</div>}

        {job && (
          <div className={`job-panel ${job.status}`}>
            <div className="job-header">
              <div>
                <span className="job-label">TÁC VỤ</span>
                <strong>{job.stage}</strong>
              </div>
              <b>{job.progress}%</b>
            </div>
            <div className="progress-track"><i style={{ width: `${job.progress}%` }} /></div>
            {job.status === "failed" && <p className="job-error">{job.error}</p>}
            {job.status === "completed" && job.result_url && (
              <a className="download-button" href={`${API_URL}${job.result_url}`}>
                Tải file kết quả
              </a>
            )}
          </div>
        )}
      </section>

      <footer>
        <span>OpenRestore Studio · Self-hosted</span>
        <span>LaMa · SAM 2 · STTN · Real-ESRGAN · FFmpeg</span>
      </footer>
    </main>
  );
}
