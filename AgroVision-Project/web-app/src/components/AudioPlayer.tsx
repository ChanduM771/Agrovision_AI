import { useEffect, useRef, useState } from "react";
import "./ToolCard.css";
import { useLanguage } from "../lib/LanguageContext";

interface AudioPlayerProps {
  audioUrl: string | null;
  downloadName: string;
  disabledMessage: string;
}

export default function AudioPlayer({
  audioUrl,
  downloadName,
  disabledMessage,
}: AudioPlayerProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const { text } = useLanguage();

  useEffect(() => {
    setIsPlaying(false);
    setProgress(0);
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
  }, [audioUrl]);

  function togglePlay() {
    const audio = audioRef.current;
    if (!audio || !audioUrl) return;
    if (isPlaying) {
      audio.pause();
    } else {
      void audio.play().catch(() => setIsPlaying(false));
    }
  }

  return (
    <div className="player" aria-label="Kannada audio player">
      <button
        type="button"
        className="player__toggle"
        onClick={togglePlay}
        disabled={!audioUrl}
        aria-label={isPlaying ? text.pauseAudio : text.listenInKannada}
        title={isPlaying ? text.pauseAudio : text.listenInKannada}
      >
        {isPlaying ? (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <rect x="5" y="4" width="5" height="16" rx="1" />
            <rect x="14" y="4" width="5" height="16" rx="1" />
          </svg>
        ) : (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M7 4v16l14-8L7 4z" />
          </svg>
        )}
        <span>{isPlaying ? text.pauseAudio : text.listenInKannada}</span>
      </button>

      <div
        className="player__track"
        role="progressbar"
        aria-label="Audio progress"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(progress * 100)}
      >
        <div className="player__fill" style={{ width: `${progress * 100}%` }} />
      </div>

      {audioUrl ? (
        <a
          className="player__download"
          href={audioUrl}
          download={downloadName}
          aria-label="Download Kannada audio"
          title="Download Kannada audio"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M12 3v10.6l3.3-3.3 1.4 1.4L12 17l-4.7-4.7 1.4-1.4 3.3 3.3V3h0zM5 19h14v2H5v-2z" />
          </svg>
        </a>
      ) : (
        <span className="player__hint">{disabledMessage}</span>
      )}

      {audioUrl && (
        <audio
          ref={audioRef}
          src={audioUrl}
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => {
            setIsPlaying(false);
            setProgress(0);
          }}
          onTimeUpdate={(event) => {
            const audio = event.currentTarget;
            if (audio.duration) setProgress(audio.currentTime / audio.duration);
          }}
        />
      )}
    </div>
  );
}
