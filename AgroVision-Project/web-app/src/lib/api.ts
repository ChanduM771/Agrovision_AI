export interface SpeakResponse {
  kannadaText: string;
  audioUrl: string;
}

export interface AskResponse {
  english: string;
  kannada: string;
  sources: string[];
}

/** Matches docs/05_API_Contract.md from the Agrovision-AI vision-model
 * repo, plus english/kannada/sources this backend appends on success. */
export interface DiagnoseResponse {
  status:
    | "success"
    | "unknown_crop"
    | "unknown_disease"
    | "low_confidence_recapture_needed"
    | "service_unavailable";
  taxonomy_version?: string;
  crop?: string | null;
  crop_id?: string | null;
  disease?: string | null;
  disease_id?: string | null;
  confidence?: number | null;
  domain_estimate?: string | null;
  recommendation_id?: string | null;
  recommendation?: string | null;
  message?: string;
  error?: string;
  english?: string;
  kannada?: string;
  sources?: string[];
  explanation_error?: string;
  bounding_box_overlay?: string | null;
  lesions?: Lesion[] | null;
  bounding_boxes?: Lesion[] | null;
}

export interface Lesion {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  confidence: number;
}

export const VISION_SUPPORTED_CROPS = [
  "tomato",
  "potato",
  "corn",
  "apple",
  "grape",
] as const;

export async function fetchVisionCrops(): Promise<string[]> {
  try {
    const res = await fetch("/api/health");
    if (!res.ok) return [...VISION_SUPPORTED_CROPS];
    const data = (await res.json()) as { vision_backend?: string; student_crops?: string[] };
    if (data.vision_backend === "student" && data.student_crops?.length) return data.student_crops;
  } catch {
    return [...VISION_SUPPORTED_CROPS];
  }
  return [...VISION_SUPPORTED_CROPS];
}

export async function diagnosePhoto(
  file: File,
  crop?: string,
): Promise<DiagnoseResponse> {
  const form = new FormData();
  form.append("image", file);
  if (crop) form.append("crop", crop);

  const res = await fetch("/api/diagnose", { method: "POST", body: form });
  const body = await res.json().catch(() => null);

  if (!res.ok && !body) {
    throw new Error(`Diagnosis service returned ${res.status}`);
  }
  return body as DiagnoseResponse;
}

/**
 * Sends a farmer's question to the backend, which asks Gemini
 * (as an agronomy assistant grounded in the AgroVision persona)
 * and returns both the English answer and its Kannada translation.
 */
export async function askAgroVision(question: string): Promise<AskResponse> {
  const res = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = body?.error ?? "";
    } catch {
      /* not JSON */
    }
    throw new Error(detail || `AgroVision AI returned ${res.status}`);
  }

  return res.json();
}

/**
 * Synthesizes speech directly from already-Kannada text (used after
 * askAgroVision, which returns Kannada text and doesn't need a
 * second translation pass).
 */
export async function speakKannadaText(kannadaText: string): Promise<string> {
  const res = await fetch("/api/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: kannadaText }),
  });

  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = body?.error ?? "";
    } catch {
      /* not JSON */
    }
    throw new Error(detail || `Voice service returned ${res.status}`);
  }

  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

/**
 * Sends English text to the backend, which translates it to Kannada
 * and synthesizes speech. The backend returns the translated text plus
 * an audio object URL (mp3) ready to hand to an <audio> element.
 *
 * Requires the Flask backend (see /backend/app.py) running on
 * 127.0.0.1:5000, proxied through Vite at /api.
 */
export async function speakInKannada(text: string): Promise<SpeakResponse> {
  const res = await fetch("/api/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });

  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = body?.error ?? "";
    } catch {
      /* response wasn't JSON */
    }
    throw new Error(detail || `Voice service returned ${res.status}`);
  }

  const kannadaText = res.headers.get("X-Kannada-Text");
  const blob = await res.blob();
  const audioUrl = URL.createObjectURL(blob);

  return {
    kannadaText: kannadaText ? decodeURIComponent(kannadaText) : "",
    audioUrl,
  };
}
