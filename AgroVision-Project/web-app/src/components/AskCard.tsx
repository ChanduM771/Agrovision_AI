import { useEffect, useRef, useState } from "react";
import { askAgroVision, speakKannadaText } from "../lib/api";
import "./ToolCard.css";
import { useLanguage } from "../lib/LanguageContext";
import { useVoiceAgent } from "../lib/VoiceAgentContext";
import AudioPlayer from "./AudioPlayer";

const SAMPLE_QUESTIONS = [
  "My tomato leaves have brown spots, what should I do?",
  "When should I apply urea to a chilli crop?",
  "How do I stop whitefly on my crop?",
];

type Status = "idle" | "asking" | "speaking" | "ready" | "error";

export default function AskCard() {
  const [question, setQuestion] = useState("");
  const [english, setEnglish] = useState("");
  const [kannada, setKannada] = useState("");
  const [sources, setSources] = useState<string[]>([]);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const lastVoiceQuestion = useRef("");
  const { listening, transcript } = useVoiceAgent();
  const { text } = useLanguage();

  useEffect(() => {
    return () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  useEffect(() => {
    if (transcript) setQuestion(transcript);
    if (!listening && transcript.trim() && transcript !== lastVoiceQuestion.current) {
      lastVoiceQuestion.current = transcript;
      void handleAsk(transcript);
    }
  }, [listening, transcript]);

  async function handleAsk(voiceQuestion?: string) {
    const q = (voiceQuestion ?? question).trim();
    if (!q) return;

    setStatus("asking");
    setErrorMsg("");
    setIsPlaying(false);
    setProgress(0);
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioUrl(null);

    try {
      const answer = await askAgroVision(q);
      setEnglish(answer.english);
      setKannada(answer.kannada);
      setSources(answer.sources ?? []);

      setStatus("speaking");
      const url = await speakKannadaText(answer.kannada);
      setAudioUrl(url);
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
    if (isPlaying) {
      audio.pause();
    } else {
      void audio.play().catch(() => setIsPlaying(false));
    }
  }

  function loadSample(sample: string) {
    setQuestion(sample);
  }

  const busy = status === "asking" || status === "speaking";

  return (
    <div className="tool__body">
      <div className="tool__head">
        <span className="eyebrow">Ask · powered by Gemini</span>
        <h2 className="tool__title">{text.askTitle}</h2>
        <p className="tool__sub">
          Type a question the way a farmer would ask it. AgroVision answers
          as an agronomist, then reads the answer aloud in Kannada.
        </p>
      </div>

      {!audioUrl && (
        <AudioPlayer
          audioUrl={null}
          downloadName="agrovision-answer-kannada.mp3"
          disabledMessage="Ask a question to enable audio."
        />
      )}

      <label className="label" htmlFor="ask-input">
        {text.yourQuestion}
      </label>
      <textarea
        id="ask-input"
        className="textarea"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        rows={3}
        placeholder="e.g. My tomato leaves have brown spots, what should I do?"
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleAsk();
        }}
      />

      <div className="tool__samples">
        <span>Try asking:</span>
        {SAMPLE_QUESTIONS.map((sample, i) => (
          <button
            key={i}
            type="button"
            className="chipbtn"
            onClick={() => loadSample(sample)}
          >
            Q{i + 1}
          </button>
        ))}
      </div>

      <button
        type="button"
        className="btn btn--primary btn--lg tool__cta"
        onClick={() => void handleAsk()}
        disabled={busy || !question.trim()}
      >
        {status === "asking"
          ? "Thinking…"
          : status === "speaking"
            ? "Synthesizing Kannada voice…"
            : text.askButton}
      </button>

      {status === "error" && (
        <p className="alert alert--error tool__alert" role="alert">
          {errorMsg}
        </p>
      )}

      {(status === "speaking" || status === "ready") && english && (
        <div className="result">
          <p className="result__en">{english}</p>

          {sources.length > 0 && (
            <p className="tool__hint" style={{ marginTop: "-0.6rem" }}>
              Grounded in: {sources.join(", ")}
            </p>
          )}

          <div
            className="bridge"
            aria-hidden="true"
          >
            <span className="bridge__en">English</span>
            <div className="bridge__bars">
              {Array.from({ length: 14 }).map((_, i) => (
                <span
                  key={i}
                  className="bridge__bar"
                  style={{ ["--i" as string]: i }}
                />
              ))}
            </div>
            <span className="bridge__kn" lang="kn">
              ಕನ್ನಡ
            </span>
          </div>

          <p className="result__kn" lang="kn">
            {kannada}
          </p>

          {status === "speaking" && (
            <p className="tool__hint" style={{ marginTop: 0 }}>
              Synthesizing voice…
            </p>
          )}

          {audioUrl && (
            <div className="player">
              <button
                type="button"
                className="player__toggle"
                onClick={togglePlay}
                aria-label={isPlaying ? text.pauseAudio : text.listenInKannada}
                title={isPlaying ? text.pauseAudio : text.listenInKannada}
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
                <span>{isPlaying ? text.pauseAudio : text.listenInKannada}</span>
              </button>

              <div className="player__track">
                <div
                  className="player__fill"
                  style={{ width: `${progress * 100}%` }}
                />
              </div>

              <a
                className="player__download"
                href={audioUrl}
                download="agrovision-answer-kannada.mp3"
                aria-label="Download Kannada audio"
              >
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
