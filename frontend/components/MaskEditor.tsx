"use client";

import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";

export type MaskEditorHandle = {
  exportMask: () => Promise<Blob | null>;
  clear: () => void;
};

type Props = {
  file: File;
  enabled: boolean;
  onMaskChange?: (hasMask: boolean) => void;
};

const MaskEditor = forwardRef<MaskEditorHandle, Props>(function MaskEditor(
  { file, enabled, onMaskChange },
  ref,
) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawingRef = useRef(false);
  const lastPoint = useRef<{ x: number; y: number } | null>(null);
  const [url, setUrl] = useState("");
  const [dimensions, setDimensions] = useState({ width: 16, height: 9 });
  const [brush, setBrush] = useState(42);
  const [eraser, setEraser] = useState(false);
  const isVideo = file.type.startsWith("video/");

  useEffect(() => {
    const objectUrl = URL.createObjectURL(file);
    setUrl(objectUrl);
    onMaskChange?.(false);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file, onMaskChange]);

  const setupCanvas = (width: number, height: number) => {
    setDimensions({ width, height });
    const canvas = canvasRef.current;
    if (!canvas) return;
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d")?.clearRect(0, 0, width, height);
  };

  const pointFromEvent = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    return {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height),
    };
  };

  const draw = (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current || !enabled) return;
    const canvas = canvasRef.current!;
    const context = canvas.getContext("2d")!;
    const point = pointFromEvent(event);
    const previous = lastPoint.current ?? point;
    const rect = canvas.getBoundingClientRect();
    const scale = canvas.width / Math.max(rect.width, 1);

    context.save();
    context.globalCompositeOperation = eraser ? "destination-out" : "source-over";
    context.strokeStyle = "#ffffff";
    context.lineCap = "round";
    context.lineJoin = "round";
    context.lineWidth = brush * scale;
    context.beginPath();
    context.moveTo(previous.x, previous.y);
    context.lineTo(point.x, point.y);
    context.stroke();
    context.restore();
    lastPoint.current = point;
    if (!eraser) onMaskChange?.(true);
  };

  const clear = () => {
    const canvas = canvasRef.current;
    if (canvas) canvas.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);
    onMaskChange?.(false);
  };

  useImperativeHandle(ref, () => ({
    clear,
    exportMask: () =>
      new Promise((resolve) => {
        canvasRef.current?.toBlob((blob) => resolve(blob), "image/png");
      }),
  }));

  return (
    <section className="editor-card">
      <div
        className="media-stage"
        style={{ aspectRatio: `${dimensions.width} / ${dimensions.height}` }}
      >
        {isVideo ? (
          <video
            src={url}
            controls
            muted
            playsInline
            onLoadedMetadata={(event) =>
              setupCanvas(event.currentTarget.videoWidth, event.currentTarget.videoHeight)
            }
          />
        ) : (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={url}
            alt="Nội dung cần chỉnh sửa"
            onLoad={(event) =>
              setupCanvas(event.currentTarget.naturalWidth, event.currentTarget.naturalHeight)
            }
          />
        )}
        <canvas
          ref={canvasRef}
          className={enabled ? "mask-canvas active" : "mask-canvas"}
          onPointerDown={(event) => {
            if (!enabled) return;
            drawingRef.current = true;
            lastPoint.current = pointFromEvent(event);
            event.currentTarget.setPointerCapture(event.pointerId);
            draw(event);
          }}
          onPointerMove={draw}
          onPointerUp={(event) => {
            drawingRef.current = false;
            lastPoint.current = null;
            event.currentTarget.releasePointerCapture(event.pointerId);
          }}
          onPointerCancel={() => {
            drawingRef.current = false;
            lastPoint.current = null;
          }}
        />
        {enabled && <div className="mask-hint">Tô kín vùng cần phục hồi</div>}
      </div>

      {enabled && (
        <div className="editor-toolbar">
          <button className={!eraser ? "tool active" : "tool"} onClick={() => setEraser(false)}>
            Cọ vẽ
          </button>
          <button className={eraser ? "tool active" : "tool"} onClick={() => setEraser(true)}>
            Tẩy
          </button>
          <label className="brush-control">
            Kích thước
            <input
              type="range"
              min="8"
              max="120"
              value={brush}
              onChange={(event) => setBrush(Number(event.target.value))}
            />
          </label>
          <button className="tool danger" onClick={clear}>
            Xóa mask
          </button>
        </div>
      )}
    </section>
  );
});

export default MaskEditor;

