import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import Logo from "../components/Logo";
import AuthAside from "../components/AuthAside";
import LanguageSelector from "../components/LanguageSelector";
import { useLanguage } from "../lib/LanguageContext";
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
  const { language, text } = useLanguage();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    if (password.length < 8) {
      setError(text.auth.passwordMinLength);
      return;
    }
    if (password !== confirmPassword) {
      setError(text.auth.passwordMismatch);
      return;
    }

    setSubmitting(true);
    try {
      await signUp(name.trim(), contact.trim(), password, confirmPassword);
      navigate("/");
    } catch (err) {
      setError(language === "en" && err instanceof Error ? err.message : text.auth.signUpError);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="authpage">
      <header className="authpage__header">
        <div className="container authpage__header-inner">
          <Link to="/" className="authpage__brand">
            <Logo size={30} />
            <span className="authpage__brand-name">AgroVision AI</span>
          </Link>
          <LanguageSelector className="authpage__language" />
        </div>
      </header>

      <main className="authpage__main">
        <AuthAside />
        <div className="authpage__formcol">
          <form className="authcard" onSubmit={handleSubmit} noValidate>
            <span className="authcard__eyebrow">{text.auth.getStarted}</span>
            <h1 className="authcard__title">{text.auth.signUpTitle}</h1>
            <p className="authcard__sub">
              {text.auth.signUpDescription}
            </p>

            {error && (
              <p className="authcard__error" role="alert">
                {error}
              </p>
            )}

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-name">
                {text.auth.name}
              </label>
              <input
                id="signup-name"
                className="authcard__input"
                type="text"
                autoComplete="name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={text.auth.namePlaceholder}
              />
            </div>

            <div className="authcard__field">
              <span className="authcard__label" id="signup-contact-label">
                {text.auth.contactType}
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
                  {text.auth.email}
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
                  {text.auth.phone}
                </button>
              </div>
            </div>

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-contact">
                {method === "email" ? text.auth.email : text.auth.phoneNumber}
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
                  {text.auth.phoneHint}
                </p>
              )}
            </div>

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-password">
                {text.auth.password}
              </label>
              <input
                id="signup-password"
                className="authcard__input"
                type="password"
                autoComplete="new-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={text.auth.passwordMinLength}
              />
            </div>

            <div className="authcard__field">
              <label className="authcard__label" htmlFor="signup-confirm-password">
                {text.auth.confirmPassword}
              </label>
              <input
                id="signup-confirm-password"
                className="authcard__input"
                type="password"
                autoComplete="new-password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder={text.auth.confirmPasswordPlaceholder}
              />
            </div>

            <button type="submit" className="authcard__cta" disabled={submitting}>
              {submitting ? text.auth.signUpLoading : text.auth.signUpTitle}
            </button>

            <p className="authcard__switch">
              {text.auth.alreadyAccount} <Link to="/signin">{text.auth.signInTitle}</Link>
            </p>
            <Link to="/" className="authcard__back">
              {text.auth.backHome}
            </Link>
          </form>
        </div>
      </main>
    </div>
  );
}
