import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Language = "en" | "kn";

type Copy = {
  documentTitle: string;
  brandTagline: string;
  navigation: {
    ariaLabel: string;
    mobileAriaLabel: string;
    product: string;
    howItWorks: string;
    coverage: string;
    about: string;
    preferredLanguage: string;
    openMenu: string;
    closeMenu: string;
    signIn: string;
    signUp: string;
    signOut: string;
  };
  toolTabs: {
    diagnose: string;
    ask: string;
    audio: string;
  };
  home: {
    skipToTool: string;
    toolModeLabel: string;
    heroBadge: string;
    heroTitle: string;
    heroEmphasis: string;
    heroDescription: string;
    tryItNow: string;
    seeHowItWorks: string;
    proofPoints: string[];
    productEyebrow: string;
    productTitle: string;
    productDescription: string;
    capabilities: { title: string; body: string }[];
    pipelineEyebrow: string;
    pipelineTitle: string;
    pipelineDescription: string;
    pipelineSteps: { title: string; body: string }[];
    ctaTitle: string;
    ctaDescription: string;
    openTool: string;
    createAccount: string;
  };
  footer: {
    description: string;
    product: string;
    account: string;
    project: string;
    tryTool: string;
    capabilities: string;
    howItWorks: string;
    coverage: string;
    signIn: string;
    createAccount: string;
    projectDescription: string;
    sourceOnGitHub: string;
    legalNotice: string;
  };
  diagnose: {
    eyebrow: string;
    title: string;
    description: string;
    leafPhoto: string;
    selectedLeafAlt: string;
    overlayAlt: string;
    changePhoto: string;
    removePhoto: string;
    dropPrompt: string;
    dropHint: string;
    choosePhoto: string;
    capturePhoto: string;
    takePhoto: string;
    cancel: string;
    cameraPreview: string;
    cameraUnavailable: string;
    cameraAccessFailed: string;
    photoCaptureFailed: string;
    experimentalEnhancement: string;
    enhancementDisclaimer: string;
    enhancementApplied: string;
    qualityWarningTitle: string;
    lowResolutionWarning: string;
    lowLightWarning: string;
    overexposedWarning: string;
    blurWarning: string;
    diagnose: string;
    diagnosing: string;
    synthesizingVoice: string;
    plantName: string;
    disease: string;
    confidence: string;
    notIdentified: string;
    remedy: string;
    noRemedy: string;
    translatingRemedy: string;
    translationUnavailable: string;
    audioUnavailable: string;
    preparingAudio: string;
    groundedIn: string;
    explanationFailed: string;
    serviceUnavailable: string;
    unknownCrop: string;
    unknownDisease: string;
    lowConfidence: string;
    uncertain: string;
    networkError: string;
  };
  ask: {
    eyebrow: string;
    title: string;
    description: string;
    audioDisabled: string;
    yourQuestion: string;
    placeholder: string;
    sampleLabel: string;
    sampleQuestions: string[];
    button: string;
    thinking: string;
    synthesizing: string;
    voiceSynthesizing: string;
    groundedIn: string;
    downloadAudio: string;
    englishLanguage: string;
    kannadaLanguage: string;
    networkError: string;
  };
  tts: {
    eyebrow: string;
    title: string;
    description: string;
    audioDisabled: string;
    reportLabel: string;
    placeholder: string;
    sampleLabel: string;
    sampleButton: string;
    speakButton: string;
    loading: string;
    startBackend: string;
    networkError: string;
    englishLabel: string;
    kannadaLabel: string;
  };
  audio: {
    playerLabel: string;
    progressLabel: string;
    listen: string;
    pause: string;
    download: string;
  };
  voice: {
    playRecording: string;
    stopListening: string;
    speakQuestion: string;
    listening: string;
    speak: string;
    microphoneRequired: string;
    recognitionFailed: string;
  };
  auth: {
    asideTitle: string;
    asidePoints: string[];
    welcomeBack: string;
    signInTitle: string;
    signInDescription: string;
    contactLabel: string;
    emailOrPhonePlaceholder: string;
    password: string;
    signInLoading: string;
    newToAgroVision: string;
    createAccountLink: string;
    backHome: string;
    signInError: string;
    getStarted: string;
    signUpTitle: string;
    signUpDescription: string;
    name: string;
    namePlaceholder: string;
    contactType: string;
    email: string;
    phone: string;
    phoneNumber: string;
    phoneHint: string;
    passwordMinLength: string;
    confirmPassword: string;
    confirmPasswordPlaceholder: string;
    passwordMismatch: string;
    signUpLoading: string;
    alreadyAccount: string;
    signUpError: string;
  };
};

const copy: Record<Language, Copy> = {
  en: {
    documentTitle: "AgroVision AI — Agriculture knowledge, in your language",
    brandTagline: "Agriculture knowledge, in your language",
    navigation: {
      ariaLabel: "Primary navigation",
      mobileAriaLabel: "Mobile navigation",
      product: "Product",
      howItWorks: "How it works",
      coverage: "Coverage",
      about: "About",
      preferredLanguage: "Preferred language",
      openMenu: "Open menu",
      closeMenu: "Close menu",
      signIn: "Sign in",
      signUp: "Sign up",
      signOut: "Sign out",
    },
    toolTabs: {
      diagnose: "Diagnose photo",
      ask: "Ask AgroVision",
      audio: "Text to audio",
    },
    home: {
      skipToTool: "Skip to the tool",
      toolModeLabel: "AgroVision tool mode",
      heroBadge: "Agriculture knowledge, in your language",
      heroTitle: "Crop diagnosis and agronomy advice,",
      heroEmphasis: " spoken in Kannada.",
      heroDescription: "Photograph a leaf or ask a question in plain language. AgroVision AI answers from ICAR and FAO agronomy references and reads the result aloud for farmers in Karnataka.",
      tryItNow: "Try it now",
      seeHowItWorks: "See how it works",
      proofPoints: [
        "Grounded in ICAR and FAO references",
        "Answers read aloud in Kannada",
        "Works from a phone photo",
      ],
      productEyebrow: "Product",
      productTitle: "Built for the field, not the screen",
      productDescription: "One assistant that sees the crop, knows the agronomy, and speaks the farmer's language.",
      capabilities: [
        { title: "Diagnose from a photo", body: "Upload a leaf photo and get the likely disease, confidence, and a plain-language remedy." },
        { title: "Ask in plain language", body: "Type or speak a farming question the way you would ask a neighbour. Answers come from agronomy references, not guesses." },
        { title: "Hear it in Kannada", body: "Answers can be read aloud in Kannada, making them easier to use in the field." },
        { title: "Grounded and traceable", body: "Retrieval over ICAR and FAO documents, with source names shown so advice can be checked." },
      ],
      pipelineEyebrow: "The pipeline",
      pipelineTitle: "From photo to spoken answer",
      pipelineDescription: "Three steps, no typing required. Everything runs behind a single screen.",
      pipelineSteps: [
        { title: "Diagnose", body: "The vision model reads the crop image, then the retrieval pipeline grounds its explanation in ICAR and FAO agronomy documents." },
        { title: "Translate", body: "The explanation is translated into Kannada while preserving crop and chemical names." },
        { title: "Speak", body: "Kannada text-to-speech reads the result aloud for farmers in the field." },
      ],
      ctaTitle: "See it work on a real leaf.",
      ctaDescription: "Try the tool without an account. Sign up to keep your diagnosis history.",
      openTool: "Open the tool",
      createAccount: "Create account",
    },
    footer: {
      description: "A crop diagnosis and agronomy assistant for Karnataka farmers: vision, retrieval-grounded answers, and Kannada voice output.",
      product: "Product",
      account: "Account",
      project: "Project",
      tryTool: "Try the tool",
      capabilities: "Capabilities",
      howItWorks: "How it works",
      coverage: "Coverage",
      signIn: "Sign in",
      createAccount: "Create account",
      projectDescription: "Final-year B.E. CSE project (VTU).",
      sourceOnGitHub: "Source on GitHub",
      legalNotice: "Advice is informational; confirm treatments with your local agriculture officer.",
    },
    diagnose: {
      eyebrow: "Photo, diagnosis, voice",
      title: "Diagnose from a photo",
      description: "Identify the disease with the AgroVision vision model, then hear the explanation in Kannada.",
      leafPhoto: "Leaf photo",
      selectedLeafAlt: "Selected leaf photo",
      overlayAlt: "Detected regions highlighted on the photo",
      changePhoto: "Change photo",
      removePhoto: "Remove",
      dropPrompt: "Drop a leaf photo here",
      dropHint: "JPG or PNG. A close, well-lit shot of one leaf works best.",
      choosePhoto: "Choose a photo",
      capturePhoto: "Open camera",
      takePhoto: "Take photo",
      cancel: "Cancel",
      cameraPreview: "Live camera preview",
      cameraUnavailable: "Camera access is not available in this browser or page context.",
      cameraAccessFailed: "Could not open the camera.",
      photoCaptureFailed: "Could not capture a photo. Please try again.",
      experimentalEnhancement: "Try experimental image enhancement",
      enhancementDisclaimer: "Adjusts contrast and sharpness. It may help or hurt accuracy; off by default.",
      enhancementApplied: "Experimental contrast and sharpness adjustments were applied.",
      qualityWarningTitle: "Photo quality check (advisory):",
      lowResolutionWarning: "The image resolution is low; move closer or use a higher-resolution photo.",
      lowLightWarning: "The photo looks dark; add light and retake it if possible.",
      overexposedWarning: "The photo looks very bright; avoid direct glare and retake it if possible.",
      blurWarning: "The photo may be out of focus; retake a sharper image if possible.",
      diagnose: "Diagnose",
      diagnosing: "Diagnosing…",
      synthesizingVoice: "Preparing Kannada voice…",
      plantName: "Plant name",
      disease: "Disease",
      confidence: "Confidence",
      notIdentified: "Not identified",
      remedy: "Remedy",
      noRemedy: "No remedy was generated.",
      translatingRemedy: "Translating remedy and preparing Kannada audio…",
      translationUnavailable: "Kannada translation is unavailable.",
      audioUnavailable: "Audio is unavailable.",
      preparingAudio: "Preparing Kannada audio…",
      groundedIn: "Grounded in:",
      explanationFailed: "Diagnosis succeeded, but the explanation step failed.",
      serviceUnavailable: "The vision service is unavailable. Please try again later.",
      unknownCrop: "The crop could not be identified. Upload a clear photo of a supported crop leaf.",
      unknownDisease: "The model could not identify a disease confidently. Try a clearer leaf photo.",
      lowConfidence: "The result is uncertain. Please take a clearer photo and try again.",
      uncertain: "The vision model couldn't produce a confident diagnosis for this photo.",
      networkError: "Couldn't reach AgroVision AI.",
    },
    ask: {
      eyebrow: "Ask · powered by Gemini",
      title: "Ask AgroVision AI",
      description: "Type a question the way a farmer would ask it. AgroVision answers as an agronomist, then reads the answer aloud in Kannada.",
      audioDisabled: "Ask a question to enable audio.",
      yourQuestion: "Your question",
      placeholder: "e.g. My tomato leaves have brown spots, what should I do?",
      sampleLabel: "Try asking:",
      sampleQuestions: [
        "My tomato leaves have brown spots, what should I do?",
        "How do I stop whitefly on my crop?",
      ],
      button: "Ask AgroVision",
      thinking: "Thinking…",
      synthesizing: "Synthesizing Kannada voice…",
      voiceSynthesizing: "Synthesizing voice…",
      groundedIn: "Grounded in:",
      downloadAudio: "Download Kannada audio",
      englishLanguage: "English",
      kannadaLanguage: "Kannada",
      networkError: "Couldn't reach AgroVision AI.",
    },
    tts: {
      eyebrow: "Paste → Voice",
      title: "Read an existing report aloud",
      description: "Already have a diagnosis or agronomy note in English? Paste it in and AgroVision translates and speaks it in Kannada.",
      audioDisabled: "Create Kannada audio to enable playback.",
      reportLabel: "Diagnosis report (English)",
      placeholder: "Paste the model's diagnosis or RAG answer here…",
      sampleLabel: "Try a sample:",
      sampleButton: "Report",
      speakButton: "Speak in Kannada",
      loading: "Translating & synthesizing…",
      startBackend: "Start the backend with run_backend.ps1 and try again.",
      networkError: "Couldn't reach the voice service.",
      englishLabel: "English",
      kannadaLabel: "Kannada",
    },
    audio: {
      playerLabel: "Kannada audio player",
      progressLabel: "Audio progress",
      listen: "Listen in Kannada",
      pause: "Pause audio",
      download: "Download Kannada audio",
    },
    voice: {
      playRecording: "Play recorded speech",
      stopListening: "Stop listening",
      speakQuestion: "Speak your question",
      listening: "Listening",
      speak: "Speak",
      microphoneRequired: "Microphone access is needed. Allow it in your browser and try again.",
      recognitionFailed: "Speech recognition failed. Please try again.",
    },
    auth: {
      asideTitle: "Agronomy advice that speaks your farmers' language.",
      asidePoints: [
        "Save your diagnosis history and voice reports",
        "Answers grounded in ICAR and FAO references",
        "Every result can be read aloud in Kannada",
      ],
      welcomeBack: "Welcome back",
      signInTitle: "Sign in",
      signInDescription: "Sign in to save your diagnosis history and voice reports.",
      contactLabel: "Email or phone number",
      emailOrPhonePlaceholder: "you@example.com or +91 98765 43210",
      password: "Password",
      signInLoading: "Signing in…",
      newToAgroVision: "New to AgroVision?",
      createAccountLink: "Create an account",
      backHome: "← Back to home",
      signInError: "Couldn't sign in.",
      getStarted: "Get started",
      signUpTitle: "Create an account",
      signUpDescription: "Track your crop's diagnosis history and revisit past Kannada voice reports anytime.",
      name: "Name",
      namePlaceholder: "Your name",
      contactType: "Contact type",
      email: "Email",
      phone: "Phone",
      phoneNumber: "Phone number",
      phoneHint: "Include the country code, or enter 10 digits for India (+91).",
      passwordMinLength: "Password must be at least 8 characters.",
      confirmPassword: "Confirm password",
      confirmPasswordPlaceholder: "Re-enter your password",
      passwordMismatch: "Passwords do not match.",
      signUpLoading: "Creating account…",
      alreadyAccount: "Already have an account?",
      signUpError: "Couldn't create your account.",
    },
  },
  kn: {
    documentTitle: "AgroVision AI — ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ",
    brandTagline: "ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ",
    navigation: {
      ariaLabel: "ಮುಖ್ಯ ನ್ಯಾವಿಗೇಷನ್",
      mobileAriaLabel: "ಮೊಬೈಲ್ ನ್ಯಾವಿಗೇಷನ್",
      product: "ಉತ್ಪನ್ನ",
      howItWorks: "ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ",
      coverage: "ಬೆಳೆ ವ್ಯಾಪ್ತಿ",
      about: "ನಮ್ಮ ಬಗ್ಗೆ",
      preferredLanguage: "ಆದ್ಯತೆಯ ಭಾಷೆ",
      openMenu: "ಮೆನು ತೆರೆಯಿರಿ",
      closeMenu: "ಮೆನು ಮುಚ್ಚಿರಿ",
      signIn: "ಪ್ರವೇಶಿಸಿ",
      signUp: "ನೋಂದಣಿ",
      signOut: "ನಿರ್ಗಮಿಸಿ",
    },
    toolTabs: {
      diagnose: "ಫೋಟೋದಿಂದ ರೋಗ ಪತ್ತೆ",
      ask: "AgroVision ಅನ್ನು ಕೇಳಿ",
      audio: "ಪಠ್ಯದಿಂದ ಧ್ವನಿ",
    },
    home: {
      skipToTool: "ಮುಖ್ಯ ಸಾಧನಕ್ಕೆ ಹೋಗಿ",
      toolModeLabel: "AgroVision ಸಾಧನದ ವಿಧಾನ",
      heroBadge: "ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ",
      heroTitle: "ಬೆಳೆ ರೋಗ ನಿರ್ಣಯ ಮತ್ತು ಕೃಷಿ ಸಲಹೆ,",
      heroEmphasis: " ಕನ್ನಡದಲ್ಲೇ ಕೇಳಿ.",
      heroDescription: "ಎಲೆಯ ಫೋಟೋ ತೆಗೆದು ಅಥವಾ ಸರಳವಾಗಿ ಪ್ರಶ್ನೆ ಕೇಳಿ. AgroVision AI, ICAR ಮತ್ತು FAO ಕೃಷಿ ಮಾಹಿತಿಯ ಆಧಾರದಲ್ಲಿ ಉತ್ತರಿಸಿ, ಕರ್ನಾಟಕದ ರೈತರಿಗೆ ಅದನ್ನು ಧ್ವನಿಯಾಗಿ ಓದುತ್ತದೆ.",
      tryItNow: "ಈಗ ಪ್ರಯತ್ನಿಸಿ",
      seeHowItWorks: "ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ ನೋಡಿ",
      proofPoints: [
        "ICAR ಮತ್ತು FAO ಮಾಹಿತಿಯ ಆಧಾರದ ಉತ್ತರಗಳು",
        "ಉತ್ತರವನ್ನು ಕನ್ನಡದಲ್ಲಿ ಕೇಳಬಹುದು",
        "ಮೊಬೈಲ್ ಫೋನ್‌ನ ಫೋಟೋದಿಂದ ಕೆಲಸ ಮಾಡುತ್ತದೆ",
      ],
      productEyebrow: "ಉತ್ಪನ್ನ",
      productTitle: "ಪರದೆಗಾಗಿ ಅಲ್ಲ, ಹೊಲದ ಬಳಕೆಗಾಗಿ",
      productDescription: "ಬೆಳೆಯನ್ನು ಗುರುತಿಸಿ, ಕೃಷಿ ಮಾಹಿತಿ ತಿಳಿದು, ರೈತರ ಭಾಷೆಯಲ್ಲಿ ಮಾತನಾಡುವ ಸಹಾಯಕ.",
      capabilities: [
        { title: "ಫೋಟೋದಿಂದ ರೋಗ ಪತ್ತೆ", body: "ಎಲೆಯ ಫೋಟೋ ನೀಡಿ, ಸಾಧ್ಯವಾದ ರೋಗ, ವಿಶ್ವಾಸದ ಮಟ್ಟ ಮತ್ತು ಸರಳ ಪರಿಹಾರ ಪಡೆಯಿರಿ." },
        { title: "ಸರಳವಾಗಿ ಪ್ರಶ್ನೆ ಕೇಳಿ", body: "ನೆರೆಹೊರೆಯವರನ್ನು ಕೇಳುವಂತೆ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮಾತನಾಡಿ. ಉತ್ತರಗಳು ಕೃಷಿ ಮಾಹಿತಿಯನ್ನು ಆಧರಿಸಿರುತ್ತವೆ." },
        { title: "ಕನ್ನಡದಲ್ಲಿ ಕೇಳಿ", body: "ಉತ್ತರಗಳನ್ನು ಕನ್ನಡದಲ್ಲಿ ಧ್ವನಿಯಾಗಿ ಕೇಳಬಹುದು; ಹೊಲದಲ್ಲಿ ಬಳಸಲು ಸುಲಭ." },
        { title: "ಮೂಲಗಳೊಂದಿಗೆ ಮಾಹಿತಿ", body: "ICAR ಮತ್ತು FAO ದಾಖಲೆಗಳಿಂದ ಸಂಬಂಧಿತ ಮಾಹಿತಿ ಪಡೆದು, ಪರಿಶೀಲಿಸಲು ಮೂಲಗಳ ಹೆಸರನ್ನೂ ತೋರಿಸುತ್ತದೆ." },
      ],
      pipelineEyebrow: "ಕಾರ್ಯವಿಧಾನ",
      pipelineTitle: "ಫೋಟೋದಿಂದ ಧ್ವನಿ ಉತ್ತರದವರೆಗೆ",
      pipelineDescription: "ಟೈಪ್ ಮಾಡದೆ ಮೂರು ಹಂತಗಳಲ್ಲಿ ಉತ್ತರ ಪಡೆಯಿರಿ.",
      pipelineSteps: [
        { title: "ರೋಗ ಪತ್ತೆ", body: "ಚಿತ್ರ ಮಾದರಿ ಬೆಳೆಯ ಫೋಟೋ ಪರಿಶೀಲಿಸುತ್ತದೆ; ನಂತರ ICAR ಮತ್ತು FAO ಕೃಷಿ ದಾಖಲೆಗಳ ಆಧಾರದಲ್ಲಿ ವಿವರಣೆ ಸಿದ್ಧವಾಗುತ್ತದೆ." },
        { title: "ಅನುವಾದ", body: "ಬೆಳೆ ಮತ್ತು ಔಷಧಿಗಳ ಹೆಸರುಗಳನ್ನು ಉಳಿಸಿಕೊಂಡು ವಿವರಣೆಯನ್ನು ಕನ್ನಡಕ್ಕೆ ಅನುವಾದಿಸಲಾಗುತ್ತದೆ." },
        { title: "ಧ್ವನಿ", body: "ಕನ್ನಡ ಪಠ್ಯ-ಧ್ವನಿ ತಂತ್ರಜ್ಞಾನವು ಹೊಲದಲ್ಲಿರುವ ರೈತರಿಗೆ ಉತ್ತರವನ್ನು ಓದುತ್ತದೆ." },
      ],
      ctaTitle: "ನಿಜವಾದ ಎಲೆಯ ಫೋಟೋದಲ್ಲಿ ಪ್ರಯತ್ನಿಸಿ.",
      ctaDescription: "ಖಾತೆ ಇಲ್ಲದೆ ಸಾಧನವನ್ನು ಪ್ರಯತ್ನಿಸಿ. ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ ಉಳಿಸಲು ನೋಂದಣಿ ಮಾಡಿ.",
      openTool: "ಸಾಧನ ತೆರೆಯಿರಿ",
      createAccount: "ಖಾತೆ ತೆರೆಯಿರಿ",
    },
    footer: {
      description: "ಕರ್ನಾಟಕದ ರೈತರಿಗಾಗಿ ಬೆಳೆ ರೋಗ ಪತ್ತೆ ಮತ್ತು ಕೃಷಿ ಸಲಹೆ: ಚಿತ್ರ ವಿಶ್ಲೇಷಣೆ, ಮೂಲಾಧಾರಿತ ಉತ್ತರಗಳು ಮತ್ತು ಕನ್ನಡ ಧ್ವನಿ.",
      product: "ಉತ್ಪನ್ನ",
      account: "ಖಾತೆ",
      project: "ಯೋಜನೆ",
      tryTool: "ಸಾಧನ ಪ್ರಯತ್ನಿಸಿ",
      capabilities: "ಸೌಲಭ್ಯಗಳು",
      howItWorks: "ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ",
      coverage: "ಬೆಳೆ ವ್ಯಾಪ್ತಿ",
      signIn: "ಪ್ರವೇಶಿಸಿ",
      createAccount: "ಖಾತೆ ತೆರೆಯಿರಿ",
      projectDescription: "ಅಂತಿಮ ವರ್ಷದ B.E. CSE ಯೋಜನೆ (VTU).",
      sourceOnGitHub: "GitHub ನಲ್ಲಿನ ಮೂಲ ಕೋಡ್",
      legalNotice: "ಈ ಸಲಹೆ ಮಾಹಿತಿ ಉದ್ದೇಶಕ್ಕಾಗಿ ಮಾತ್ರ; ಚಿಕಿತ್ಸೆಯನ್ನು ಸ್ಥಳೀಯ ಕೃಷಿ ಅಧಿಕಾರಿಯಿಂದ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
    },
    diagnose: {
      eyebrow: "ಫೋಟೋ, ರೋಗ ಪತ್ತೆ, ಧ್ವನಿ",
      title: "ಫೋಟೋದಿಂದ ರೋಗ ಪತ್ತೆ",
      description: "AgroVision ಚಿತ್ರ ಮಾದರಿಯಿಂದ ರೋಗವನ್ನು ಗುರುತಿಸಿ, ನಂತರ ಕನ್ನಡದಲ್ಲಿ ವಿವರಣೆ ಕೇಳಿ.",
      leafPhoto: "ಎಲೆಯ ಫೋಟೋ",
      selectedLeafAlt: "ಆಯ್ಕೆಮಾಡಿದ ಎಲೆಯ ಫೋಟೋ",
      overlayAlt: "ಫೋಟೋದಲ್ಲಿ ಪತ್ತೆಯಾದ ಪ್ರದೇಶಗಳನ್ನು ಗುರುತಿಸಲಾಗಿದೆ",
      changePhoto: "ಫೋಟೋ ಬದಲಾಯಿಸಿ",
      removePhoto: "ತೆಗೆದುಹಾಕಿ",
      dropPrompt: "ಎಲೆಯ ಫೋಟೋವನ್ನು ಇಲ್ಲಿ ಬಿಡಿ",
      dropHint: "JPG ಅಥವಾ PNG. ಒಂದೇ ಎಲೆಯ ಹತ್ತಿರದಿಂದ, ಚೆನ್ನಾಗಿ ಬೆಳಕಿರುವ ಫೋಟೋ ಉತ್ತಮ.",
      choosePhoto: "ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ",
      capturePhoto: "ಕ್ಯಾಮೆರಾ ತೆರೆಯಿರಿ",
      takePhoto: "ಫೋಟೋ ತೆಗೆಯಿರಿ",
      cancel: "ರದ್ದುಮಾಡಿ",
      cameraPreview: "ನೇರ ಕ್ಯಾಮೆರಾ ಪೂರ್ವವೀಕ್ಷಣೆ",
      cameraUnavailable: "ಈ ಬ್ರೌಸರ್ ಅಥವಾ ಪುಟದಲ್ಲಿ ಕ್ಯಾಮೆರಾ ಲಭ್ಯವಿಲ್ಲ.",
      cameraAccessFailed: "ಕ್ಯಾಮೆರಾ ತೆರೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
      photoCaptureFailed: "ಫೋಟೋ ತೆಗೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
      experimentalEnhancement: "ಪ್ರಾಯೋಗಿಕ ಚಿತ್ರ ಸುಧಾರಣೆ ಪ್ರಯತ್ನಿಸಿ",
      enhancementDisclaimer: "ಕಾಂಟ್ರಾಸ್ಟ್ ಮತ್ತು ತೀಕ್ಷ್ಣತೆಯನ್ನು ಬದಲಾಯಿಸುತ್ತದೆ. ನಿಖರತೆ ಹೆಚ್ಚಬಹುದು ಅಥವಾ ಕಡಿಮೆಯಾಗಬಹುದು; ಪೂರ್ವನಿಯೋಜಿತವಾಗಿ ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ.",
      enhancementApplied: "ಪ್ರಾಯೋಗಿಕ ಕಾಂಟ್ರಾಸ್ಟ್ ಮತ್ತು ತೀಕ್ಷ್ಣತೆ ಬದಲಾವಣೆಗಳನ್ನು ಅನ್ವಯಿಸಲಾಗಿದೆ.",
      qualityWarningTitle: "ಫೋಟೋ ಗುಣಮಟ್ಟ ಪರಿಶೀಲನೆ (ಸಲಹೆ):",
      lowResolutionWarning: "ಚಿತ್ರದ ರೆಸಲ್ಯೂಶನ್ ಕಡಿಮೆಯಿದೆ; ಹತ್ತಿರದಿಂದ ಅಥವಾ ಹೆಚ್ಚಿನ ರೆಸಲ್ಯೂಶನ್‌ನಲ್ಲಿ ಚಿತ್ರ ತೆಗೆಯಿರಿ.",
      lowLightWarning: "ಫೋಟೋ ಕತ್ತಲಾಗಿ ಕಾಣುತ್ತದೆ; ಸಾಧ್ಯವಾದರೆ ಹೆಚ್ಚು ಬೆಳಕಿನಲ್ಲಿ ಮತ್ತೆ ಚಿತ್ರ ತೆಗೆಯಿರಿ.",
      overexposedWarning: "ಫೋಟೋ ತುಂಬಾ ಪ್ರಕಾಶಮಾನವಾಗಿದೆ; ನೇರ ಬೆಳಕಿನ ಪ್ರತಿಫಲನ ತಪ್ಪಿಸಿ ಮತ್ತೆ ಚಿತ್ರ ತೆಗೆಯಿರಿ.",
      blurWarning: "ಫೋಟೋ ಮಸುಕಾಗಿರಬಹುದು; ಸಾಧ್ಯವಾದರೆ ಸ್ಪಷ್ಟವಾಗಿ ಮತ್ತೆ ಚಿತ್ರ ತೆಗೆಯಿರಿ.",
      diagnose: "ರೋಗ ಪತ್ತೆಮಾಡಿ",
      diagnosing: "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…",
      synthesizingVoice: "ಕನ್ನಡ ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      plantName: "ಸಸ್ಯದ ಹೆಸರು",
      disease: "ರೋಗ",
      confidence: "ವಿಶ್ವಾಸದ ಮಟ್ಟ",
      notIdentified: "ಗುರುತಿಸಲಾಗಿಲ್ಲ",
      remedy: "ಪರಿಹಾರ",
      noRemedy: "ಪರಿಹಾರ ಸಿದ್ಧವಾಗಿಲ್ಲ.",
      translatingRemedy: "ಪರಿಹಾರವನ್ನು ಅನುವಾದಿಸಿ ಕನ್ನಡ ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      translationUnavailable: "ಕನ್ನಡ ಅನುವಾದ ಲಭ್ಯವಿಲ್ಲ.",
      audioUnavailable: "ಧ್ವನಿ ಲಭ್ಯವಿಲ್ಲ.",
      preparingAudio: "ಕನ್ನಡ ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      groundedIn: "ಮೂಲ ಮಾಹಿತಿ:",
      explanationFailed: "ರೋಗ ಪತ್ತೆಯಾಗಿದೆ, ಆದರೆ ವಿವರಣೆ ಸಿದ್ಧಪಡಿಸುವಲ್ಲಿ ತೊಂದರೆ ಉಂಟಾಯಿತು.",
      serviceUnavailable: "ಚಿತ್ರ ಪರಿಶೀಲನಾ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
      unknownCrop: "ಬೆಳೆಯನ್ನು ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ಬೆಂಬಲಿತ ಬೆಳೆಯ ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
      unknownDisease: "ರೋಗವನ್ನು ಖಚಿತವಾಗಿ ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. ಹೆಚ್ಚು ಸ್ಪಷ್ಟವಾದ ಎಲೆಯ ಫೋಟೋ ಪ್ರಯತ್ನಿಸಿ.",
      lowConfidence: "ಫಲಿತಾಂಶ ಖಚಿತವಾಗಿಲ್ಲ. ಸ್ಪಷ್ಟವಾದ ಫೋಟೋ ತೆಗೆದು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
      uncertain: "ಈ ಫೋಟೋದಿಂದ ಖಚಿತವಾದ ರೋಗ ನಿರ್ಣಯ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
      networkError: "AgroVision AI ಅನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
    },
    ask: {
      eyebrow: "ಪ್ರಶ್ನೆ ಕೇಳಿ · Gemini ಮೂಲಕ",
      title: "AgroVision AI ಅನ್ನು ಕೇಳಿ",
      description: "ರೈತರು ಕೇಳುವ ರೀತಿಯಲ್ಲಿ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ. AgroVision ಕೃಷಿ ತಜ್ಞರಂತೆ ಉತ್ತರಿಸಿ, ಅದನ್ನು ಕನ್ನಡದಲ್ಲಿ ಓದುತ್ತದೆ.",
      audioDisabled: "ಧ್ವನಿ ಕೇಳಲು ಮೊದಲು ಪ್ರಶ್ನೆ ಕೇಳಿ.",
      yourQuestion: "ನಿಮ್ಮ ಪ್ರಶ್ನೆ",
      placeholder: "ಉದಾ: ನನ್ನ ಟೊಮೇಟೊ ಎಲೆಗಳಲ್ಲಿ ಕಂದು ಕಲೆಗಳಿವೆ, ಏನು ಮಾಡಬೇಕು?",
      sampleLabel: "ಇವುಗಳನ್ನು ಕೇಳಿ:",
      sampleQuestions: [
        "ನನ್ನ ಟೊಮೇಟೊ ಎಲೆಗಳಲ್ಲಿ ಕಂದು ಕಲೆಗಳಿವೆ, ಏನು ಮಾಡಬೇಕು?",
        "ಮೆಣಸಿನ ಬೆಳೆಗೆ ಯೂರಿಯಾ ಯಾವಾಗ ಹಾಕಬೇಕು?",
        "ನನ್ನ ಬೆಳೆಯಲ್ಲಿ ಬಿಳಿ ನೊಣವನ್ನು ಹೇಗೆ ನಿಯಂತ್ರಿಸಲಿ?",
      ],
      button: "AgroVision ಅನ್ನು ಕೇಳಿ",
      thinking: "ಯೋಚಿಸಲಾಗುತ್ತಿದೆ…",
      synthesizing: "ಕನ್ನಡ ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      voiceSynthesizing: "ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      groundedIn: "ಮೂಲ ಮಾಹಿತಿ:",
      downloadAudio: "ಕನ್ನಡ ಧ್ವನಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
      englishLanguage: "ಇಂಗ್ಲಿಷ್",
      kannadaLanguage: "ಕನ್ನಡ",
      networkError: "AgroVision AI ಅನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
    },
    tts: {
      eyebrow: "ಅಂಟಿಸಿ → ಧ್ವನಿ",
      title: "ವರದಿಯನ್ನು ಧ್ವನಿಯಾಗಿ ಕೇಳಿ",
      description: "ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ರೋಗ ಪತ್ತೆ ಅಥವಾ ಕೃಷಿ ವರದಿ ಇದೆಯೇ? ಅದನ್ನು ಅಂಟಿಸಿ; AgroVision ಕನ್ನಡಕ್ಕೆ ಅನುವಾದಿಸಿ ಓದುತ್ತದೆ.",
      audioDisabled: "ಪ್ಲೇಬ್ಯಾಕ್ ಮಾಡಲು ಕನ್ನಡ ಧ್ವನಿ ರಚಿಸಿ.",
      reportLabel: "ರೋಗ ನಿರ್ಣಯ ವರದಿ (ಇಂಗ್ಲಿಷ್)",
      placeholder: "ಮಾದರಿಯ ರೋಗ ನಿರ್ಣಯ ಅಥವಾ RAG ಉತ್ತರವನ್ನು ಇಲ್ಲಿ ಅಂಟಿಸಿ…",
      sampleLabel: "ಮಾದರಿ ಪ್ರಯತ್ನಿಸಿ:",
      sampleButton: "ವರದಿ",
      speakButton: "ಕನ್ನಡದಲ್ಲಿ ಮಾತನಾಡಿಸಿ",
      loading: "ಅನುವಾದಿಸಿ ಧ್ವನಿ ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ…",
      startBackend: "ಬ್ಯಾಕೆಂಡ್ ಅನ್ನು run_backend.ps1 ಮೂಲಕ ಪ್ರಾರಂಭಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
      networkError: "ಧ್ವನಿ ಸೇವೆಯನ್ನು ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
      englishLabel: "ಇಂಗ್ಲಿಷ್",
      kannadaLabel: "ಕನ್ನಡ",
    },
    audio: {
      playerLabel: "ಕನ್ನಡ ಧ್ವನಿ ಪ್ಲೇಯರ್",
      progressLabel: "ಧ್ವನಿಯ ಪ್ರಗತಿ",
      listen: "ಕನ್ನಡದಲ್ಲಿ ಕೇಳಿ",
      pause: "ಧ್ವನಿಯನ್ನು ವಿರಾಮಗೊಳಿಸಿ",
      download: "ಕನ್ನಡ ಧ್ವನಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
    },
    voice: {
      playRecording: "ರೆಕಾರ್ಡ್ ಮಾಡಿದ ಮಾತು ಪ್ಲೇ ಮಾಡಿ",
      stopListening: "ಕೇಳುವುದನ್ನು ನಿಲ್ಲಿಸಿ",
      speakQuestion: "ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಹೇಳಿ",
      listening: "ಕೇಳುತ್ತಿದೆ",
      speak: "ಮಾತನಾಡಿ",
      microphoneRequired: "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ಅಗತ್ಯ. ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಅನುಮತಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
      recognitionFailed: "ಮಾತು ಗುರುತಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    },
    auth: {
      asideTitle: "ರೈತರ ಭಾಷೆಯಲ್ಲಿ ಮಾತನಾಡುವ ಕೃಷಿ ಸಲಹೆ.",
      asidePoints: [
        "ನಿಮ್ಮ ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ ಮತ್ತು ಧ್ವನಿ ವರದಿಗಳನ್ನು ಉಳಿಸಿ",
        "ICAR ಮತ್ತು FAO ಮಾಹಿತಿಯ ಆಧಾರದ ಉತ್ತರಗಳು",
        "ಪ್ರತಿ ಉತ್ತರವನ್ನು ಕನ್ನಡದಲ್ಲಿ ಕೇಳಬಹುದು",
      ],
      welcomeBack: "ಮತ್ತೆ ಸ್ವಾಗತ",
      signInTitle: "ಪ್ರವೇಶಿಸಿ",
      signInDescription: "ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ ಮತ್ತು ಧ್ವನಿ ವರದಿಗಳನ್ನು ಉಳಿಸಲು ಪ್ರವೇಶಿಸಿ.",
      contactLabel: "ಇಮೇಲ್ ಅಥವಾ ಫೋನ್ ಸಂಖ್ಯೆ",
      emailOrPhonePlaceholder: "you@example.com ಅಥವಾ +91 98765 43210",
      password: "ಪಾಸ್‌ವರ್ಡ್",
      signInLoading: "ಪ್ರವೇಶಿಸಲಾಗುತ್ತಿದೆ…",
      newToAgroVision: "AgroVision ಗೆ ಹೊಸಬರೇ?",
      createAccountLink: "ಖಾತೆ ತೆರೆಯಿರಿ",
      backHome: "← ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ",
      signInError: "ಪ್ರವೇಶಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
      getStarted: "ಪ್ರಾರಂಭಿಸಿ",
      signUpTitle: "ಖಾತೆ ತೆರೆಯಿರಿ",
      signUpDescription: "ಬೆಳೆಯ ರೋಗ ಪತ್ತೆ ಇತಿಹಾಸ ಉಳಿಸಿ, ಹಿಂದಿನ ಕನ್ನಡ ಧ್ವನಿ ವರದಿಗಳನ್ನು ಮತ್ತೆ ಕೇಳಿ.",
      name: "ಹೆಸರು",
      namePlaceholder: "ನಿಮ್ಮ ಹೆಸರು",
      contactType: "ಸಂಪರ್ಕದ ಪ್ರಕಾರ",
      email: "ಇಮೇಲ್",
      phone: "ಫೋನ್",
      phoneNumber: "ಫೋನ್ ಸಂಖ್ಯೆ",
      phoneHint: "ದೇಶದ ಕೋಡ್ ಸೇರಿಸಿ ಅಥವಾ ಭಾರತದ 10 ಅಂಕಿಯ ಸಂಖ್ಯೆಯನ್ನು ನಮೂದಿಸಿ (+91).",
      passwordMinLength: "ಪಾಸ್‌ವರ್ಡ್ ಕನಿಷ್ಠ 8 ಅಕ್ಷರಗಳಿರಬೇಕು.",
      confirmPassword: "ಪಾಸ್‌ವರ್ಡ್ ದೃಢೀಕರಿಸಿ",
      confirmPasswordPlaceholder: "ಪಾಸ್‌ವರ್ಡ್ ಅನ್ನು ಮತ್ತೆ ನಮೂದಿಸಿ",
      passwordMismatch: "ಪಾಸ್‌ವರ್ಡ್‌ಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತಿಲ್ಲ.",
      signUpLoading: "ಖಾತೆ ರಚಿಸಲಾಗುತ್ತಿದೆ…",
      alreadyAccount: "ಈಗಾಗಲೇ ಖಾತೆ ಇದೆಯೇ?",
      signUpError: "ಖಾತೆ ರಚಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
    },
  },
};

type LanguageContextValue = {
  language: Language;
  setLanguage: (language: Language) => void;
  text: Copy;
};

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(() => {
    const saved = localStorage.getItem("agrovision-language");
    return saved === "kn" ? "kn" : "en";
  });

  useEffect(() => {
    document.documentElement.lang = language === "kn" ? "kn" : "en";
    document.title = copy[language].documentTitle;
  }, [language]);

  function setLanguage(next: Language) {
    setLanguageState(next);
    localStorage.setItem("agrovision-language", next);
  }

  return (
    <LanguageContext.Provider value={{ language, setLanguage, text: copy[language] }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useLanguage must be used inside LanguageProvider");
  return value;
}
