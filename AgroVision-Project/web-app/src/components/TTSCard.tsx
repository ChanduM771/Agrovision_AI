import { useEffect, useRef, useState } from "react";
import { speakInKannada } from "../lib/api";
import "./ToolCard.css";
import { useLanguage } from "../lib/LanguageContext";
import AudioPlayer from "./AudioPlayer";

const SAMPLE_REPORTS = [
  "Early blight detected on the tomato leaves, moderate severity. Remove affected lower leaves and apply a copper-based fungicide every seven days. Avoid overhead watering in the evening.",
  "The soil sample shows nitrogen deficiency typical of red sandy loam. Apply urea in two split doses and add compost before the next sowing to improve retention.",
  "Leaf curl virus suspected in the chilli crop, spread by whitefly. Isolate infected plants, use yellow sticky traps, and avoid working in the field when leaves are wet.",
];

type Status = "idle" | "loading" | "ready" | "error";

export default function TTSCard() {
  const [text, setText] = useState(SAMPLE_REPORTS[0]);
  const [kannadaText, setKannadaText] = useState("");
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const { text: uiText } = useLanguage();

  useEffect(() => {
    return () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  async function handleSpeak() {
    const trimmed = text.trim();
    if (!trimmed) return;

    setStatus("loading");
    setErrorMsg("");
    setIsPlaying(false);
    setProgress(0);

    try {
      const result = await speakInKannada(trimmed);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
      setKannadaText(result.kannadaText);
      setAudioUrl(result.audioUrl);
      setStatus("ready");
    } catch (err) {
      setStatus("error");
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Couldn't reach the voice service.",
      );
    }
  }

  function togglePlay() {
    const audio = audioRef.current;
    if (!audio) return;
    if (isPlaying) {
      audio.pause();
    } else {
      audio.play();
    }
  }

  function loadSample(sample: string) {
    setText(sample);
    setStatus("idle");
    setKannadaText("");
    setIsPlaying(false);
    setProgress(0);
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl(null);
  }

  return (
    <div className="tool__body">
      <div className="tool__head">
        <span className="eyebrow">Paste → Voice</span>
        <h2 className="tool__title">{uiText.pasteTitle}</h2>
        <p className="tool__sub">
          Already have a diagnosis or agronomy note in English? Paste it in
          and AgroVision translates and speaks it in Kannada.
        </p>
      </div>

      {!audioUrl && (
        <AudioPlayer
          audioUrl={null}
          downloadName="agrovision-kannada.mp3"
          disabledMessage="Create Kannada audio to enable playback."
        />
      )}

      <label className="label" htmlFor="report-input">
        Diagnosis report (English)
      </label>
      <textarea
        id="report-input"
        className="textarea"
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setStatus("idle");
          setKannadaText("");
          setIsPlaying(false);
          setProgress(0);
          if (audioUrl) URL.revokeObjectURL(audioUrl);
          setAudioUrl(null);
        }}
        rows={5}
        placeholder="Paste the model's diagnosis or RAG answer here…"
      />

      <div className="tool__samples">
        <span>Try a sample:</span>
        {SAMPLE_REPORTS.map((sample, i) => (
          <button
            key={i}
            type="button"
            className="chipbtn"
            onClick={() => loadSample(sample)}
          >
            Report {i + 1}
          </button>
        ))}
      </div>

      <button
        type="button"
        className="btn btn--primary btn--lg tool__cta"
        onClick={handleSpeak}
        disabled={status === "loading" || !text.trim()}
      >
        {status === "loading" ? "Translating & synthesizing…" : uiText.speakButton}
      </button>

      {status === "error" && (
        <p className="alert alert--error tool__alert" role="alert">
          {errorMsg} — start the backend with{" "}
          <code>run_backend.ps1</code> and try again.
        </p>
      )}

      {status === "ready" && (
        <div className="result">
          <div className={`bridge ${isPlaying ? "bridge--active" : ""}`} aria-hidden="true">
            <span className="bridge__en">English</span>
            <div className="bridge__bars">
              {Array.from({ length: 14 }).map((_, i) => (
                <span key={i} className="bridge__bar" style={{ ["--i" as string]: i }} />
              ))}
            </div>
            <span className="bridge__kn" lang="kn">ಕನ್ನಡ</span>
          </div>

          <p className="result__kn" lang="kn">
            {kannadaText}
          </p>

          <div className="player">
            <button
              type="button"
              className="player__toggle"
              onClick={togglePlay}
              aria-label={isPlaying ? uiText.pauseAudio : uiText.listenInKannada}
              title={isPlaying ? uiText.pauseAudio : uiText.listenInKannada}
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
              <span>{isPlaying ? uiText.pauseAudio : uiText.listenInKannada}</span>
            </button>

            <div className="player__track">
              <div className="player__fill" style={{ width: `${progress * 100}%` }} />
            </div>

            <a
              className="player__download"
              href={audioUrl ?? undefined}
              download="agrovision-kannada.mp3"
              aria-label="Download Kannada audio"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 3v10.6l3.3-3.3 1.4 1.4L12 17l-4.7-4.7 1.4-1.4 3.3 3.3V3h0zM5 19h14v2H5v-2z" />
              </svg>
            </a>
          </div>

          {audioUrl && (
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
          )}
        </div>
      )}
    </div>
  );
}
