import { useEffect, useRef, useState, type DragEvent } from "react";
import {
  diagnosePhoto,
  speakInKannada,
  type DiagnoseResponse,
} from "../lib/api";
import "./ToolCard.css";
import { useLanguage } from "../lib/LanguageContext";
import AudioPlayer from "./AudioPlayer";

type Status = "idle" | "diagnosing" | "speaking" | "ready" | "info" | "error";

function formatLabel(s?: string | null): string {
  if (!s) return "";
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function DiagnoseCard() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [result, setResult] = useState<DiagnoseResponse | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [kannadaRemedy, setKannadaRemedy] = useState("");
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [audioError, setAudioError] = useState("");
  const [dragging, setDragging] = useState(false);
  const { text } = useLanguage();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [previewUrl, audioUrl]);

  function acceptFile(f: File | undefined | null) {
    if (!f || !f.type.startsWith("image/")) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
    setResult(null);
    setAudioUrl(null);
    setKannadaRemedy("");
    setAudioError("");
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
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
    setAudioUrl(null);
    setKannadaRemedy("");
    setAudioError("");
    setStatus("idle");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleDiagnose() {
    if (!file) return;

    setStatus("diagnosing");
    setErrorMsg("");
    setAudioError("");
    setResult(null);
    setKannadaRemedy("");
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl(null);

    try {
      const res = await diagnosePhoto(file);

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

      if (res.english) {
        setStatus("speaking");
        try {
          const voice = await speakInKannada(res.english);
          setKannadaRemedy(voice.kannadaText);
          setAudioUrl(voice.audioUrl);
        } catch (err) {
          setAudioError(
            err instanceof Error
              ? err.message
              : "Kannada translation and audio could not be generated.",
          );
        }
      }
      setStatus("ready");
    } catch (err) {
      setStatus("error");
      setErrorMsg(
        err instanceof Error ? err.message : "Couldn't reach AgroVision AI.",
      );
    }
  }

  const busy = status === "diagnosing" || status === "speaking";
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
            <p className="dropzone__hint">JPG or PNG. A close, well-lit shot of one leaf works best.</p>
            <button type="button" className="btn btn--secondary btn--sm" onClick={() => fileInputRef.current?.click()}>
              {text.choosePhoto}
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
            <h3 className="block__title">{text.remedy}</h3>
            <p className="result__en">{result.english || "No remedy was generated."}</p>
          </div>

          {status === "speaking" && (
            <p className="tool__hint" role="status">
              Translating remedy and preparing Kannada audio…
            </p>
          )}

          {kannadaRemedy && (
            <div className="block">
              <h3 className="block__title">ಪರಿಹಾರ ಕನ್ನಡದಲ್ಲಿ (Kannada remedy)</h3>
              <p className="result__kn" lang="kn">{kannadaRemedy}</p>
            </div>
          )}

          {audioError && (
            <p className="alert alert--error tool__alert" role="alert">
              {audioError}
            </p>
          )}

          <AudioPlayer
            audioUrl={audioUrl}
            downloadName="agrovision-diagnosis-kannada.mp3"
            disabledMessage={
              audioError ? "Audio is unavailable." : "Preparing Kannada audio…"
            }
          />

          {result.sources && result.sources.length > 0 && <p className="tool__hint">Grounded in: {result.sources.join(", ")}</p>}

          {result.explanation_error && (
            <p className="tool__hint">(Diagnosis succeeded, but the explanation step failed: {result.explanation_error})</p>
          )}

        </div>
      )}
    </div>
  );
}
