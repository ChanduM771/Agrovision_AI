import { useEffect, useRef, useState, type DragEvent } from "react";
import {
  diagnosePhoto,
  speakInKannada,
  type DiagnoseResponse,
  type ImageQualityWarningCode,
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
  const [cameraOpen, setCameraOpen] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [enhanceImage, setEnhanceImage] = useState(false);
  const { language, text } = useLanguage();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const cameraStreamRef = useRef<MediaStream | null>(null);
  const mountedRef = useRef(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [previewUrl, audioUrl]);

  useEffect(() => {
    if (!cameraOpen || !videoRef.current || !cameraStreamRef.current) return;

    videoRef.current.srcObject = cameraStreamRef.current;
    void videoRef.current.play().catch((err: unknown) => {
      setCameraError(
        err instanceof Error
          ? `${text.diagnose.cameraAccessFailed} ${language === "en" ? err.message : ""}`.trim()
          : text.diagnose.cameraAccessFailed,
      );
    });
  }, [cameraOpen, language, text.diagnose.cameraAccessFailed]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      cameraStreamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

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
    e.target.value = "";
  }

  async function openCamera() {
    setCameraError("");

    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError(text.diagnose.cameraUnavailable);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: "environment" } },
      });
      if (!mountedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      cameraStreamRef.current = stream;
      setCameraOpen(true);
    } catch (err) {
      if (!mountedRef.current) return;
      setCameraError(
        err instanceof Error
          ? `${text.diagnose.cameraAccessFailed} ${language === "en" ? err.message : ""}`.trim()
          : text.diagnose.cameraAccessFailed,
      );
    }
  }

  function closeCamera() {
    cameraStreamRef.current?.getTracks().forEach((track) => track.stop());
    cameraStreamRef.current = null;
    setCameraOpen(false);
  }

  function takePhoto() {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0 || video.videoHeight === 0) {
      setCameraError(text.diagnose.photoCaptureFailed);
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const context = canvas.getContext("2d");
    if (!context) {
      setCameraError(text.diagnose.photoCaptureFailed);
      return;
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setCameraError(text.diagnose.photoCaptureFailed);
          return;
        }

        const photo = new File([blob], `agrovision-capture-${Date.now()}.jpg`, {
          type: "image/jpeg",
        });
        closeCamera();
        acceptFile(photo);
      },
      "image/jpeg",
      0.92,
    );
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
      const res = await diagnosePhoto(file, enhanceImage);

      if (res.status === "service_unavailable") {
        setStatus("error");
        setErrorMsg(
          language === "en"
            ? res.error || text.diagnose.serviceUnavailable
            : text.diagnose.serviceUnavailable,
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
            language === "en" && err instanceof Error
              ? err.message
              : text.diagnose.audioUnavailable,
          );
        }
      }
      setStatus("ready");
    } catch (err) {
      setStatus("error");
      setErrorMsg(
        language === "en" && err instanceof Error
          ? err.message
          : text.diagnose.networkError,
      );
    }
  }

  const busy = status === "diagnosing" || status === "speaking";
  const confidencePct = typeof result?.confidence === "number" ? Math.round(result.confidence * 100) : null;
  const qualityWarningMessages: Record<ImageQualityWarningCode, string> = {
    low_resolution: text.diagnose.lowResolutionWarning,
    low_light: text.diagnose.lowLightWarning,
    overexposed: text.diagnose.overexposedWarning,
    possible_blur: text.diagnose.blurWarning,
  };
  const infoMessage =
    result?.status === "unknown_crop"
      ? text.diagnose.unknownCrop
      : result?.status === "unknown_disease"
        ? text.diagnose.unknownDisease
        : result?.status === "low_confidence_recapture_needed"
          ? text.diagnose.lowConfidence
          : result?.message || text.diagnose.uncertain;
  const remedyText =
    language === "kn"
      ? kannadaRemedy ||
        (status === "speaking"
          ? text.diagnose.translatingRemedy
          : text.diagnose.translationUnavailable)
      : result?.english || text.diagnose.noRemedy;

  return (
    <div className="tool__body">
      <div className="tool__head">
        <span className="eyebrow">{text.diagnose.eyebrow}</span>
        <h2 className="tool__title">{text.diagnose.title}</h2>
        <p className="tool__sub">
          {text.diagnose.description}
        </p>
      </div>

      <div className="tool__field">
        <span className="label" id="photo-label">
          {text.diagnose.leafPhoto}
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
            <img src={previewUrl} alt={text.diagnose.selectedLeafAlt} className="preview__img" />
            <div className="preview__bar">
              <span className="preview__name" title={file?.name}>
                {file?.name}
              </span>
              <button type="button" className="btn btn--secondary btn--sm" onClick={() => fileInputRef.current?.click()}>
                {text.diagnose.changePhoto}
              </button>
              <button type="button" className="btn btn--ghost btn--sm" onClick={clearPhoto}>
                {text.diagnose.removePhoto}
              </button>
            </div>
          </div>
        ) : cameraOpen ? (
          <div className="camera-preview">
            <video
              ref={videoRef}
              className="camera-preview__video"
              autoPlay
              playsInline
              muted
              aria-label={text.diagnose.cameraPreview}
            />
            {cameraError && (
              <p className="alert alert--error tool__alert" role="alert">
                {cameraError}
              </p>
            )}
            <div className="dropzone__actions">
              <button type="button" className="btn btn--primary btn--sm" onClick={takePhoto}>
                {text.diagnose.takePhoto}
              </button>
              <button type="button" className="btn btn--secondary btn--sm" onClick={closeCamera}>
                {text.diagnose.cancel}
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
            <p className="dropzone__title">{text.diagnose.dropPrompt}</p>
            <p className="dropzone__hint">{text.diagnose.dropHint}</p>
            <div className="dropzone__actions">
              <button type="button" className="btn btn--secondary btn--sm" onClick={openCamera}>
                {text.diagnose.capturePhoto}
              </button>
              <button type="button" className="btn btn--secondary btn--sm" onClick={() => fileInputRef.current?.click()}>
                {text.diagnose.choosePhoto}
              </button>
            </div>
            {cameraError && (
              <p className="alert alert--error tool__alert" role="alert">
                {cameraError}
              </p>
            )}
          </div>
        )}
        <label className="image-enhancement">
          <input
            type="checkbox"
            checked={enhanceImage}
            onChange={(event) => setEnhanceImage(event.target.checked)}
          />
          <span>
            <strong>{text.diagnose.experimentalEnhancement}</strong>
            <small>{text.diagnose.enhancementDisclaimer}</small>
          </span>
        </label>
      </div>

      <button type="button" className="btn btn--primary btn--lg btn--block tool__cta" onClick={handleDiagnose} disabled={busy || !file}>
        {busy && <span className="spinner" aria-hidden="true" />}
        {status === "diagnosing"
          ? text.diagnose.diagnosing
          : status === "speaking"
            ? text.diagnose.synthesizingVoice
            : text.diagnose.diagnose}
      </button>

      {result?.quality_warnings && result.quality_warnings.length > 0 && (
        <p className="alert alert--warn tool__alert" role="status">
          <span>
            <strong>{text.diagnose.qualityWarningTitle}</strong>{" "}
            {result.quality_warnings
              .map((warning) => qualityWarningMessages[warning])
              .join(" ")}
          </span>
        </p>
      )}

      {result?.enhancement_applied && (
        <p className="tool__hint" role="status">
          {text.diagnose.enhancementApplied}
        </p>
      )}

      {status === "error" && (
        <p className="alert alert--error tool__alert" role="alert">
          {errorMsg}
        </p>
      )}

      {status === "info" && result && (
        <p className="alert alert--warn tool__alert">
          {infoMessage}
        </p>
      )}

      {result?.status === "success" && status !== "diagnosing" && (
        <div className="result">
          {result.bounding_box_overlay && (
            <img
              src={`data:image/png;base64,${result.bounding_box_overlay}`}
              alt={text.diagnose.overlayAlt}
              className="result__overlay"
            />
          )}

          <dl className="facts">
            <div className="facts__item">
              <dt>{text.diagnose.plantName}</dt>
              <dd>{formatLabel(result.crop) || text.diagnose.notIdentified}</dd>
            </div>
            <div className="facts__item">
              <dt>{text.diagnose.disease}</dt>
              <dd>{formatLabel(result.disease) || text.diagnose.notIdentified}</dd>
            </div>
            {confidencePct !== null && (
              <div className="facts__item facts__item--wide">
                <dt>{text.diagnose.confidence}</dt>
                <dd>
                  <span className="meter" role="img" aria-label={`${confidencePct}% ${text.diagnose.confidence.toLowerCase()}`}>
                    <span className="meter__fill" style={{ width: `${confidencePct}%` }} />
                  </span>
                  <span className="meter__value">{confidencePct}%</span>
                </dd>
              </div>
            )}
          </dl>

          <div className="block">
            <h3 className="block__title">{text.diagnose.remedy}</h3>
            <p className={language === "kn" ? "result__kn" : "result__en"} lang={language}>
              {remedyText}
            </p>
          </div>

          {audioError && (
            <p className="alert alert--error tool__alert" role="alert">
              {audioError}
            </p>
          )}

          <AudioPlayer
            audioUrl={audioUrl}
            downloadName="agrovision-diagnosis-kannada.mp3"
            disabledMessage={
              audioError ? text.diagnose.audioUnavailable : text.diagnose.preparingAudio
            }
          />

          {result.sources && result.sources.length > 0 && <p className="tool__hint">{text.diagnose.groundedIn} {result.sources.join(", ")}</p>}

          {result.explanation_error && (
            <p className="tool__hint">
              {language === "en"
                ? `${text.diagnose.explanationFailed} ${result.explanation_error}`
                : text.diagnose.explanationFailed}
            </p>
          )}

        </div>
      )}
    </div>
  );
}
