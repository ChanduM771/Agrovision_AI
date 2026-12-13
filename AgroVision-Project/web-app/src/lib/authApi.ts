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

export async function signUp(
  name: string,
  contact: string,
  password: string,
  confirmPassword: string,
): Promise<AuthResponse> {
  const res = await fetch("/api/auth/signup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, contact, password, confirm_password: confirmPassword }),
  });
  return parseErrorOrJson<AuthResponse>(res);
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
