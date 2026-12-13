import { useLanguage } from "../lib/LanguageContext";
import { useVoiceAgent } from "../lib/VoiceAgentContext";
import "./VoiceAgent.css";

export default function VoiceAgent() {
  const { text } = useLanguage();
  const { supported, listening, transcript, recordingUrl, error, toggleListening } = useVoiceAgent();

  if (!supported) return null;

  return (
    <aside className={`voice-agent ${listening ? "voice-agent--listening" : ""}`} aria-live="polite">
      {listening && transcript && <p className="voice-agent__transcript">{transcript}</p>}
      {!listening && recordingUrl && <audio className="voice-agent__audio" src={recordingUrl} controls aria-label={text.voice.playRecording} />}
      {error && <span className="voice-agent__error" role="alert">{error}</span>}
      <button type="button" className="voice-agent__button" onClick={toggleListening} aria-label={listening ? text.voice.stopListening : text.voice.speakQuestion} title={listening ? text.voice.stopListening : text.voice.speakQuestion}>
        <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <rect x="8" y="3" width="8" height="12" rx="4" />
          <path d="M5 11a7 7 0 0 0 14 0M12 18v3M9 21h6" />
        </svg>
      </button>
      <span className="voice-agent__label">{listening ? text.voice.listening : text.voice.speak}</span>
    </aside>
  );
}
