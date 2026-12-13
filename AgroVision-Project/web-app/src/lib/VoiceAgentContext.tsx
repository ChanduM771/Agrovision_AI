import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { useLanguage } from "./LanguageContext";

type SpeechRecognitionEventLike = Event & { results: { length: number; [index: number]: { [index: number]: { transcript: string } } } };
type SpeechRecognitionLike = {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
  start: () => void;
  stop: () => void;
};
type SpeechRecognitionConstructor = new () => SpeechRecognitionLike;

type VoiceAgentValue = {
  supported: boolean;
  listening: boolean;
  transcript: string;
  recordingUrl: string | null;
  error: string;
  toggleListening: () => void;
};

const VoiceAgentContext = createContext<VoiceAgentValue | null>(null);

export function VoiceAgentProvider({ children }: { children: ReactNode }) {
  const { language, text } = useLanguage();
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const keepListeningRef = useRef(false);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [recordingUrl, setRecordingUrl] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [supported, setSupported] = useState(false);

  useEffect(() => {
    const browserWindow = window as Window & { SpeechRecognition?: SpeechRecognitionConstructor; webkitSpeechRecognition?: SpeechRecognitionConstructor };
    const Recognition = browserWindow.SpeechRecognition ?? browserWindow.webkitSpeechRecognition;
    if (!Recognition) return;

    setSupported(true);
    const recognition = new Recognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = language === "kn" ? "kn-IN" : "en-IN";
    recognition.onresult = (event) => {
      const parts: string[] = [];
      for (let index = 0; index < event.results.length; index += 1) {
        parts.push(event.results[index][0].transcript);
      }
      setTranscript(parts.join(" ").trim());
    };
    recognition.onend = () => {
      if (keepListeningRef.current) {
        window.setTimeout(() => {
          if (keepListeningRef.current) {
            try {
              recognition.start();
            } catch {
              // The browser may already have restarted recognition.
            }
          }
        }, 150);
      } else {
        setListening(false);
      }
    };
    recognition.onerror = () => {
      setListening(false);
      setError(text.voice.recognitionFailed);
    };
    recognitionRef.current = recognition;

    return () => {
      keepListeningRef.current = false;
      recognition.stop();
      if (recorderRef.current?.state !== "inactive") recorderRef.current?.stop();
      streamRef.current?.getTracks().forEach((track) => track.stop());
      recognitionRef.current = null;
      setListening(false);
    };
  }, [language, text.voice.recognitionFailed]);

  useEffect(() => {
    return () => {
      if (recordingUrl) URL.revokeObjectURL(recordingUrl);
    };
  }, [recordingUrl]);

  async function toggleListening() {
    const recognition = recognitionRef.current;
    if (!recognition) return;
    setError("");
    if (listening) {
      keepListeningRef.current = false;
      recognition.stop();
      recorderRef.current?.stop();
      streamRef.current?.getTracks().forEach((track) => track.stop());
      setListening(false);
    } else {
      try {
        keepListeningRef.current = true;
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        streamRef.current = stream;
        chunksRef.current = [];
        const recorder = new MediaRecorder(stream);
        recorder.ondataavailable = (event) => {
          if (event.data.size > 0) chunksRef.current.push(event.data);
        };
        recorder.onstop = () => {
          const blob = new Blob(chunksRef.current, { type: "audio/webm" });
          setRecordingUrl((previous) => {
            if (previous) URL.revokeObjectURL(previous);
            return URL.createObjectURL(blob);
          });
        };
        recorderRef.current = recorder;
        recorder.start();
        setTranscript("");
        recognition.start();
        setListening(true);
      } catch {
        keepListeningRef.current = false;
        streamRef.current?.getTracks().forEach((track) => track.stop());
        setListening(false);
        setError(text.voice.microphoneRequired);
      }
    }
  }

  return <VoiceAgentContext.Provider value={{ supported, listening, transcript, recordingUrl, error, toggleListening }}>{children}</VoiceAgentContext.Provider>;
}

export function useVoiceAgent() {
  const value = useContext(VoiceAgentContext);
  if (!value) throw new Error("useVoiceAgent must be used inside VoiceAgentProvider");
  return value;
}
