export interface AuthUser {
  id: number;
  name: string;
  email: string | null;
  phone: string | null;
}

export interface AuthResponse {
  token: string;
  user: AuthUser;
}

export interface OtpRequestResponse {
  message: string;
  channel: "email" | "phone";
  /** The normalised email or E.164 phone number the code was sent to. */
  contact: string;
  /** A display-safe version, e.g. a•••@example.com */
  masked: string;
  /** Only present when the server runs with AUTH_DEV_MODE=1 and no
   * delivery provider is configured. */
  dev_otp?: string;
}

export interface OtpChannels {
  email: boolean;
  phone: boolean;
  dev_mode: boolean;
}

export async function fetchOtpChannels(): Promise<OtpChannels> {
  const fallback = { email: true, phone: true, dev_mode: false };
  try {
    const res = await fetch("/api/health");
    if (!res.ok) return fallback;
    const data = (await res.json()) as { otp_channels?: OtpChannels };
    return data.otp_channels ?? fallback;
  } catch {
    return fallback;
  }
}

async function parseErrorOrJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = body?.error ?? "";
    } catch {
      /* not JSON */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return res.json();
}

/** Step 1 of signup: validates details and sends a 6-digit code by email or SMS.
 * Does not create the account yet. */
export async function requestSignupOtp(
  name: string,
  contact: string,
  password: string,
): Promise<OtpRequestResponse> {
  const res = await fetch("/api/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, contact, password }),
  });
  return parseErrorOrJson<OtpRequestResponse>(res);
}

/** Step 2 of signup: verifies the code and actually creates the account. */
export async function verifySignupOtp(
  contact: string,
  otp: string,
): Promise<AuthResponse> {
  const res = await fetch("/api/auth/signup/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ contact, otp }),
  });
  return parseErrorOrJson<AuthResponse>(res);
}

export async function resendSignupOtp(
  contact: string,
): Promise<OtpRequestResponse> {
  const res = await fetch("/api/auth/signup/resend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ contact }),
  });
  return parseErrorOrJson<OtpRequestResponse>(res);
}

export async function signIn(
  contact: string,
  password: string,
): Promise<AuthResponse> {
  const res = await fetch("/api/auth/signin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ contact, password }),
  });
  return parseErrorOrJson<AuthResponse>(res);
}
