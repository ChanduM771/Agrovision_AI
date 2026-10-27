import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import Logo from "../components/Logo";
import AuthAside from "../components/AuthAside";
import { fetchOtpChannels, type OtpChannels } from "../lib/authApi";
import "./Auth.css";

const RESEND_COOLDOWN_SECONDS = 30;

export default function SignUp() {
  const [step, setStep] = useState<"details" | "otp">("details");

  const [name, setName] = useState("");
  const [method, setMethod] = useState<"email" | "phone">("email");
  const [contactInput, setContactInput] = useState("");
  const [verifyContact, setVerifyContact] = useState("");
  const [masked, setMasked] = useState("");
  const [channels, setChannels] = useState<OtpChannels>({ email: true, phone: true, dev_mode: false });
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);

  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [cooldown, setCooldown] = useState(0);

  const { requestSignupOtp, verifySignupOtp, resendSignupOtp } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    let alive = true;
    fetchOtpChannels().then((c) => {
      if (!alive) return;
      setChannels(c);
      if (!c.email && c.phone) setMethod("phone");
    });
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setInterval(() => setCooldown((c) => Math.max(0, c - 1)), 1000);
    return () => clearInterval(t);
  }, [cooldown]);

  async function handleDetailsSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await requestSignupOtp(name.trim(), contactInput.trim(), password);
      setVerifyContact(res.contact);
      setMasked(res.masked);
      setInfo(res.message);
      setDevOtp(res.dev_otp ?? null);
      setStep("otp");
      setCooldown(RESEND_COOLDOWN_SECONDS);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't send a code.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleOtpSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await verifySignupOtp(verifyContact, otp.trim());
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't verify that code.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    if (cooldown > 0) return;
    setError("");
    try {
      const res = await resendSignupOtp(verifyContact);
      setInfo(res.message);
      setDevOtp(res.dev_otp ?? null);
      setCooldown(RESEND_COOLDOWN_SECONDS);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't resend the code.");
    }
  }

  return (
    <div className="authpage">
      <header className="authpage__header">
        <div className="container">
          <Link to="/" className="authpage__brand">
            <Logo size={30} />
            <span className="authpage__brand-name">AgroVision AI</span>
          </Link>
        </div>
      </header>

      <main className="authpage__main">
        <AuthAside />
        <div className="authpage__formcol">
        {step === "details" ? (
          <form className="authcard" onSubmit={handleDetailsSubmit} noValidate>
            <span className="authcard__eyebrow">Get started</span>
            <h1 className="authcard__title">Create an account</h1>
            <p className="authcard__sub">
              Track your crop's diagnosis history and revisit past Kannada
              voice reports anytime.
            </p>

            {error && (
              <p className="authcard__error" role="alert">
                {error}
              </p>
            )}

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-name">
                Name
              </label>
              <input
                id="signup-name"
                className="authcard__input"
                type="text"
                autoComplete="name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Your name"
              />
            </div>

            <div className="authcard__field">
              <span className="authcard__label" id="signup-method-label">
                Verify with
              </span>
              <div className="seg" role="radiogroup" aria-labelledby="signup-method-label">
                <button
                  type="button"
                  role="radio"
                  aria-checked={method === "email"}
                  className={`seg__btn ${method === "email" ? "seg__btn--active" : ""}`}
                  disabled={!channels.email}
                  onClick={() => {
                    setMethod("email");
                    setContactInput("");
                  }}
                >
                  Email
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={method === "phone"}
                  className={`seg__btn ${method === "phone" ? "seg__btn--active" : ""}`}
                  disabled={!channels.phone}
                  onClick={() => {
                    setMethod("phone");
                    setContactInput("");
                  }}
                >
                  Phone
                </button>
              </div>
              {(!channels.email || !channels.phone) && (
                <p className="authcard__hint">
                  {!channels.phone ? "Phone codes aren't set up on this server yet." : "Email codes aren't set up on this server yet."}
                </p>
              )}
            </div>

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-contact">
                {method === "email" ? "Email" : "Phone number"}
              </label>
              <input
                id="signup-contact"
                className="authcard__input"
                type={method === "email" ? "email" : "tel"}
                inputMode={method === "email" ? "email" : "tel"}
                autoComplete={method === "email" ? "email" : "tel"}
                required
                value={contactInput}
                onChange={(e) => setContactInput(e.target.value)}
                placeholder={method === "email" ? "you@example.com" : "+91 98765 43210"}
              />
              {method === "phone" && <p className="authcard__hint">Include the country code, or enter 10 digits for India (+91).</p>}
            </div>

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-password">
                Password
              </label>
              <input
                id="signup-password"
                className="authcard__input"
                type="password"
                autoComplete="new-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters"
              />
            </div>

            <button type="submit" className="authcard__cta" disabled={submitting}>
              {submitting ? "Sending code…" : "Send verification code"}
            </button>

            <p className="authcard__switch">
              Already have an account? <Link to="/signin">Sign in</Link>
            </p>
            <Link to="/" className="authcard__back">
              ← Back to home
            </Link>
          </form>
        ) : (
          <form className="authcard" onSubmit={handleOtpSubmit} noValidate>
            <span className="authcard__eyebrow">{method === "email" ? "Verify your email" : "Verify your phone"}</span>
            <h1 className="authcard__title">Enter the code</h1>
            <p className="authcard__sub">
              {info || `We sent a 6-digit code to ${masked}.`}
            </p>

            {devOtp && (
              <p className="alert alert--warn authcard__devnote">
                Dev mode (no delivery provider configured): your code is{" "}
                <strong>{devOtp}</strong>.
              </p>
            )}

            {error && (
              <p className="authcard__error" role="alert">
                {error}
              </p>
            )}

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-otp">
                6-digit code
              </label>
              <input
                id="signup-otp"
                className="authcard__input"
                type="text"
                inputMode="numeric"
                pattern="[0-9]{6}"
                maxLength={6}
                autoComplete="one-time-code"
                required
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="000000"
                style={{ letterSpacing: "0.3em", textAlign: "center" }}
              />
            </div>

            <button
              type="submit"
              className="authcard__cta"
              disabled={submitting || otp.length !== 6}
            >
              {submitting ? "Verifying…" : "Verify & create account"}
            </button>

            <p className="authcard__switch">
              Didn't get it?{" "}
              {cooldown > 0 ? (
                <span>Resend in {cooldown}s</span>
              ) : (
                <a
                  href="#"
                  onClick={(e) => {
                    e.preventDefault();
                    handleResend();
                  }}
                >
                  Resend code
                </a>
              )}
            </p>
            <button
              type="button"
              className="authcard__back"
              style={{
                background: "none",
                border: "none",
                width: "100%",
                cursor: "pointer",
                font: "inherit",
              }}
              onClick={() => {
                setStep("details");
                setOtp("");
                setError("");
              }}
            >
              ← Use a different {method === "email" ? "email" : "number"}
            </button>
          </form>
        )}
      </div>
      </main>
    </div>
  );
}
