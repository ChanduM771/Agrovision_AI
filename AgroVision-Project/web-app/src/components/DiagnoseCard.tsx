import { useEffect, useRef, useState, type DragEvent } from "react";
import {
  diagnosePhoto,
  fetchVisionCrops,
  speakKannadaText,
  VISION_SUPPORTED_CROPS,
  type DiagnoseResponse,
} from "../lib/api";
import "./ToolCard.css";
import { useLanguage } from "../lib/LanguageContext";

type Status = "idle" | "diagnosing" | "speaking" | "ready" | "info" | "error";

function formatLabel(s?: string | null): string {
  if (!s) return "";
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function DiagnoseCard() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [crop, setCrop] = useState<string>("");
  const [result, setResult] = useState<DiagnoseResponse | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [dragging, setDragging] = useState(false);
  const [crops, setCrops] = useState<string[]>([...VISION_SUPPORTED_CROPS]);
  const { text } = useLanguage();
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const cameraInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    let alive = true;
    fetchVisionCrops().then((list) => {
      if (alive) setCrops(list);
    });
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [previewUrl, audioUrl]);

  function acceptFile(f: File | undefined | null) {
    if (!f || !f.type.startsWith("image/")) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setResult(null);
    setStatus("idle");
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    acceptFile(e.target.files?.[0]);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    acceptFile(e.dataTransfer.files?.[0]);
  }

  function clearPhoto() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
    setStatus("idle");
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (cameraInputRef.current) cameraInputRef.current.value = "";
  }

  async function handleDiagnose() {
    if (!file) return;

    setStatus("diagnosing");
    setErrorMsg("");
    setResult(null);
    setIsPlaying(false);
    setProgress(0);
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl(null);

    try {
      const res = await diagnosePhoto(file, crop || undefined);

      if (res.status === "service_unavailable") {
        setStatus("error");
        setErrorMsg(
          res.error ||
            "The vision model service isn't running yet — it's a separate repo that needs to be started on its own.",
        );
        return;
      }

      setResult(res);

      if (res.status !== "success") {
        setStatus("info");
        return;
      }

      if (res.kannada) {
        setStatus("speaking");
        const url = await speakKannadaText(res.kannada);
        setAudioUrl(url);
      }
      setStatus("ready");
    } catch (err) {
      setStatus("error");
      setErrorMsg(
        err instanceof Error ? err.message : "Couldn't reach AgroVision AI.",
      );
    }
  }

  function togglePlay() {
    const audio = audioRef.current;
    if (!audio) return;
    if (isPlaying) audio.pause();
    else audio.play();
  }

  const busy = status === "diagnosing" || status === "speaking";
  const lesions = result?.lesions ?? result?.bounding_boxes ?? [];
  const confidencePct = typeof result?.confidence === "number" ? Math.round(result.confidence * 100) : null;

  return (
    <div className="tool__body">
      <div className="tool__head">
        <span className="eyebrow">Photo, diagnosis, voice</span>
        <h2 className="tool__title">{text.diagnoseTitle}</h2>
        <p className="tool__sub">
          Identify the disease with the AgroVision vision model, then hear the explanation in Kannada.
        </p>
      </div>

      <div className="tool__field">
        <label className="label" htmlFor="crop-select">
          Crop <small>(optional, detected automatically if blank)</small>
        </label>
        <select id="crop-select" className="select" value={crop} onChange={(e) => setCrop(e.target.value)}>
          <option value="">Auto-detect</option>
          {crops.map((c) => (
            <option key={c} value={c}>
              {formatLabel(c)}
            </option>
          ))}
        </select>
      </div>

      <div className="tool__field">
        <span className="label" id="photo-label">
          Leaf photo
        </span>
        <input
          id="photo-input"
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          className="visually-hidden"
          aria-labelledby="photo-label"
        />
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          onChange={handleFileChange}
          className="visually-hidden"
          aria-labelledby="photo-label"
        />
        {previewUrl ? (
          <div className="preview">
            <img src={previewUrl} alt="Selected leaf" className="preview__img" />
            <div className="preview__bar">
              <span className="preview__name" title={file?.name}>
                {file?.name}
              </span>
              <button type="button" className="btn btn--secondary btn--sm" onClick={() => fileInputRef.current?.click()}>
                {text.changePhoto}
              </button>
              <button type="button" className="btn btn--secondary btn--sm" onClick={() => cameraInputRef.current?.click()}>
                Take photo
              </button>
              <button type="button" className="btn btn--ghost btn--sm" onClick={clearPhoto}>
                Remove
              </button>
            </div>
          </div>
        ) : (
          <div
            className={`dropzone ${dragging ? "dropzone--active" : ""}`}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
          >
            <span className="dropzone__icon" aria-hidden="true">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 16V5M7.5 9.5L12 5l4.5 4.5M5 19h14" />
              </svg>
            </span>
            <p className="dropzone__title">Drop a leaf photo here</p>
            <p className="dropzone__hint">Choose a photo or take one with your camera. A close, well-lit shot of one leaf works best.</p>
            <button type="button" className="btn btn--secondary btn--sm" onClick={() => fileInputRef.current?.click()}>
              {text.choosePhoto}
            </button>
            <button type="button" className="btn btn--secondary btn--sm" onClick={() => cameraInputRef.current?.click()}>
              Take photo
            </button>
          </div>
        )}
      </div>

      <button type="button" className="btn btn--primary btn--lg btn--block tool__cta" onClick={handleDiagnose} disabled={busy || !file}>
        {busy && <span className="spinner" aria-hidden="true" />}
        {status === "diagnosing" ? "Diagnosing…" : status === "speaking" ? "Synthesizing Kannada voice…" : "Diagnose"}
      </button>

      {status === "error" && (
        <p className="alert alert--error tool__alert" role="alert">
          {errorMsg}
        </p>
      )}

      {status === "info" && result && (
        <p className="alert alert--warn tool__alert">
          {result.message || "The vision model couldn't produce a confident diagnosis for this photo."}
        </p>
      )}

      {result?.status === "success" && status !== "diagnosing" && (
        <div className="result">
          {result.bounding_box_overlay && (
            <img
              src={`data:image/png;base64,${result.bounding_box_overlay}`}
              alt="YOLOv8 result with detected regions highlighted"
              className="result__overlay"
            />
          )}

          <dl className="facts">
            <div className="facts__item">
              <dt>{text.plantName}</dt>
              <dd>{formatLabel(result.crop) || "Not identified"}</dd>
            </div>
            <div className="facts__item">
              <dt>{text.disease}</dt>
              <dd>{formatLabel(result.disease) || "Not identified"}</dd>
            </div>
            {confidencePct !== null && (
              <div className="facts__item facts__item--wide">
                <dt>Confidence</dt>
                <dd>
                  <span className="meter" role="img" aria-label={`${confidencePct}% confidence`}>
                    <span className="meter__fill" style={{ width: `${confidencePct}%` }} />
                  </span>
                  <span className="meter__value">{confidencePct}%</span>
                </dd>
              </div>
            )}
          </dl>

          <div className="block">
            <h3 className="block__title">{text.detectedLesions}</h3>
            {lesions.length > 0 ? (
              <ul className="lesions">
                {lesions.map((lesion, index) => (
                  <li key={`${lesion.label}-${index}`}>
                    <span>{formatLabel(lesion.label)}</span>
                    <span className="chip">{Math.round(lesion.confidence * 100)}%</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="tool__hint">{text.noLesions}</p>
            )}
          </div>

          <div className="block">
            <h3 className="block__title">{text.remedy}</h3>
            <p className="result__en">{result.english || "No remedy was generated."}</p>
          </div>

          {result.sources && result.sources.length > 0 && <p className="tool__hint">Grounded in: {result.sources.join(", ")}</p>}

          {result.explanation_error && (
            <p className="tool__hint">(Diagnosis succeeded, but the explanation step failed: {result.explanation_error})</p>
          )}

          {result.kannada && (
            <>
              <div className={`bridge ${isPlaying ? "bridge--active" : ""}`} aria-hidden="true">
                <span className="bridge__en">English</span>
                <div className="bridge__bars">
                  {Array.from({ length: 14 }).map((_, i) => (
                    <span key={i} className="bridge__bar" style={{ ["--i" as string]: i }} />
                  ))}
                </div>
                <span className="bridge__kn" lang="kn">
                  ಕನ್ನಡ
                </span>
              </div>

              <p className="result__kn" lang="kn">
                {result.kannada}
              </p>
            </>
          )}

          {status === "speaking" && <p className="tool__hint">Synthesizing voice…</p>}

          {audioUrl && (
            <div className="player">
              <button
                type="button"
                className="player__toggle"
                onClick={togglePlay}
                aria-label={isPlaying ? "Pause" : "Play"}
                title={isPlaying ? "Pause Kannada audio" : "Play Kannada audio"}
              >
                {isPlaying ? (
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                    <rect x="5" y="4" width="5" height="16" rx="1" />
                    <rect x="14" y="4" width="5" height="16" rx="1" />
                  </svg>
                ) : (
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                    <path d="M7 4v16l14-8L7 4z" />
                  </svg>
                )}
              </button>

              <div className="player__track">
                <div className="player__fill" style={{ width: `${progress * 100}%` }} />
              </div>

              <a className="player__download" href={audioUrl} download="agrovision-diagnosis-kannada.mp3" aria-label="Download Kannada audio">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M12 3v10.6l3.3-3.3 1.4 1.4L12 17l-4.7-4.7 1.4-1.4 3.3 3.3V3h0zM5 19h14v2H5v-2z" />
                </svg>
              </a>

              <audio
                ref={audioRef}
                src={audioUrl}
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
                onEnded={() => setIsPlaying(false)}
                onTimeUpdate={(e) => {
                  const el = e.currentTarget;
                  if (el.duration) setProgress(el.currentTime / el.duration);
                }}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
