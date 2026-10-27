import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import type { AuthUser, OtpRequestResponse } from "./authApi";
import {
  signIn as apiSignIn,
  requestSignupOtp as apiRequestSignupOtp,
  verifySignupOtp as apiVerifySignupOtp,
  resendSignupOtp as apiResendSignupOtp,
} from "./authApi";

interface AuthContextValue {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  signIn: (contact: string, password: string) => Promise<void>;
  requestSignupOtp: (
    name: string,
    contact: string,
    password: string,
  ) => Promise<OtpRequestResponse>;
  verifySignupOtp: (contact: string, otp: string) => Promise<void>;
  resendSignupOtp: (contact: string) => Promise<OtpRequestResponse>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const STORAGE_KEY = "agrovision.auth";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        setUser(parsed.user);
        setToken(parsed.token);
      } catch {
        localStorage.removeItem(STORAGE_KEY);
      }
    }
  }, []);

  function persist(nextUser: AuthUser, nextToken: string) {
    setUser(nextUser);
    setToken(nextToken);
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ user: nextUser, token: nextToken }),
    );
  }

  async function signIn(contact: string, password: string) {
    setLoading(true);
    try {
      const res = await apiSignIn(contact, password);
      persist(res.user, res.token);
    } finally {
      setLoading(false);
    }
  }

  /** Step 1: send the OTP. Doesn't log the person in yet. */
  async function requestSignupOtp(name: string, contact: string, password: string) {
    setLoading(true);
    try {
      return await apiRequestSignupOtp(name, contact, password);
    } finally {
      setLoading(false);
    }
  }

  /** Step 2: verify the code, which actually creates the account and logs in. */
  async function verifySignupOtp(contact: string, otp: string) {
    setLoading(true);
    try {
      const res = await apiVerifySignupOtp(contact, otp);
      persist(res.user, res.token);
    } finally {
      setLoading(false);
    }
  }

  async function resendSignupOtp(contact: string) {
    return apiResendSignupOtp(contact);
  }

  function signOut() {
    setUser(null);
    setToken(null);
    localStorage.removeItem(STORAGE_KEY);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        signIn,
        requestSignupOtp,
        verifySignupOtp,
        resendSignupOtp,
        signOut,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
