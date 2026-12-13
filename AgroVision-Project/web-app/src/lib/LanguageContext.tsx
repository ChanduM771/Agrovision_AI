import { createContext, useContext, useState, type ReactNode } from "react";

export type Language = "en" | "kn";

type Copy = {
  voiceTool: string;
  howItWorks: string;
  about: string;
  signIn: string;
  signUp: string;
  signOut: string;
  diagnosePhoto: string;
  askAgroVision: string;
  pasteReport: string;
  audioFromText: string;
  listenInKannada: string;
  pauseAudio: string;
  diagnoseTitle: string;
  choosePhoto: string;
  changePhoto: string;
  plantName: string;
  disease: string;
  remedy: string;
  askTitle: string;
  yourQuestion: string;
  askButton: string;
  pasteTitle: string;
  speakButton: string;
};

const copy: Record<Language, Copy> = {
  en: {
    voiceTool: "Voice tool", howItWorks: "How it works", about: "About", signIn: "Sign in", signUp: "Sign up", signOut: "Sign out",
    diagnosePhoto: "Diagnose photo", askAgroVision: "Ask AgroVision", pasteReport: "Paste a report", audioFromText: "Text to audio", listenInKannada: "Listen in Kannada", pauseAudio: "Pause audio", diagnoseTitle: "Diagnose from a photo",
    choosePhoto: "Choose a photo", changePhoto: "Change photo", plantName: "Plant name", disease: "Disease", remedy: "Remedy",
    askTitle: "Ask AgroVision AI", yourQuestion: "Your question", askButton: "Ask AgroVision", pasteTitle: "Read an existing report aloud", speakButton: "Speak in Kannada",
  },
  kn: {
    voiceTool: "ಧ್ವನಿ ಸಾಧನ", howItWorks: "ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ", about: "ನಮ್ಮ ಬಗ್ಗೆ", signIn: "ಪ್ರವೇಶಿಸಿ", signUp: "ನೋಂದಣಿ", signOut: "ನಿರ್ಗಮಿಸಿ",
    diagnosePhoto: "ಫೋಟೋದಿಂದ ರೋಗನಿರ್ಣಯ", askAgroVision: "AgroVision ಅನ್ನು ಕೇಳಿ", pasteReport: "ವರದಿಯನ್ನು ಅಂಟಿಸಿ", audioFromText: "ಪಠ್ಯದಿಂದ ಧ್ವನಿ", listenInKannada: "ಕನ್ನಡದಲ್ಲಿ ಕೇಳಿ", pauseAudio: "ಆಡಿಯೊ ವಿರಾಮಗೊಳಿಸಿ", diagnoseTitle: "ಫೋಟೋದಿಂದ ರೋಗನಿರ್ಣಯ",
    choosePhoto: "ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ", changePhoto: "ಫೋಟೋ ಬದಲಾಯಿಸಿ", plantName: "ಸಸ್ಯದ ಹೆಸರು", disease: "ರೋಗ", remedy: "ಪರಿಹಾರ",
    askTitle: "AgroVision AI ಅನ್ನು ಕೇಳಿ", yourQuestion: "ನಿಮ್ಮ ಪ್ರಶ್ನೆ", askButton: "AgroVision ಅನ್ನು ಕೇಳಿ", pasteTitle: "ವರದಿಯನ್ನು ಧ್ವನಿಯಾಗಿ ಕೇಳಿ", speakButton: "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿಸಿ",
  },
};

type LanguageContextValue = { language: Language; setLanguage: (language: Language) => void; text: Copy };
const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(() => {
    const saved = localStorage.getItem("agrovision-language");
    return saved === "kn" ? "kn" : "en";
  });

  function setLanguage(next: Language) {
    setLanguageState(next);
    localStorage.setItem("agrovision-language", next);
  }

  return <LanguageContext.Provider value={{ language, setLanguage, text: copy[language] }}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useLanguage must be used inside LanguageProvider");
  return value;
}
