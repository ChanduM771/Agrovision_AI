import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import Logo from "../components/Logo";
import AuthAside from "../components/AuthAside";
import "./Auth.css";

export default function SignUp() {
  const [name, setName] = useState("");
  const [method, setMethod] = useState<"email" | "phone">("email");
  const [contact, setContact] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { signUp } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      await signUp(name.trim(), contact.trim(), password, confirmPassword);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't create your account.");
    } finally {
      setSubmitting(false);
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
          <form className="authcard" onSubmit={handleSubmit} noValidate>
            <span className="authcard__eyebrow">Get started</span>
            <h1 className="authcard__title">Create an account</h1>
            <p className="authcard__sub">
              Track your crop&apos;s diagnosis history and revisit past Kannada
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
              <span className="authcard__label" id="signup-contact-label">
                Contact type
              </span>
              <div className="seg" role="radiogroup" aria-labelledby="signup-contact-label">
                <button
                  type="button"
                  role="radio"
                  aria-checked={method === "email"}
                  className={`seg__btn ${method === "email" ? "seg__btn--active" : ""}`}
                  onClick={() => {
                    setMethod("email");
                    setContact("");
                  }}
                >
                  Email
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={method === "phone"}
                  className={`seg__btn ${method === "phone" ? "seg__btn--active" : ""}`}
                  onClick={() => {
                    setMethod("phone");
                    setContact("");
                  }}
                >
                  Phone
                </button>
              </div>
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
                value={contact}
                onChange={(e) => setContact(e.target.value)}
                placeholder={method === "email" ? "you@example.com" : "+91 98765 43210"}
              />
              {method === "phone" && (
                <p className="authcard__hint">
                  Include the country code, or enter 10 digits for India (+91).
                </p>
              )}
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

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-confirm-password">
                Confirm password
              </label>
              <input
                id="signup-confirm-password"
                className="authcard__input"
                type="password"
                autoComplete="new-password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
              />
            </div>

            <button type="submit" className="authcard__cta" disabled={submitting}>
              {submitting ? "Creating account…" : "Create account"}
            </button>

            <p className="authcard__switch">
              Already have an account? <Link to="/signin">Sign in</Link>
            </p>
            <Link to="/" className="authcard__back">
              ← Back to home
            </Link>
          </form>
        </div>
      </main>
    </div>
  );
}
