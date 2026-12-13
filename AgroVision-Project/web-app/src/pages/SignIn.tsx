import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import Logo from "../components/Logo";
import AuthAside from "../components/AuthAside";
import LanguageSelector from "../components/LanguageSelector";
import { useLanguage } from "../lib/LanguageContext";
import "./Auth.css";

export default function SignIn() {
  const [contact, setContact] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { signIn } = useAuth();
  const { language, text } = useLanguage();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await signIn(contact.trim(), password);
      navigate("/");
    } catch (err) {
      setError(language === "en" && err instanceof Error ? err.message : text.auth.signInError);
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
          <span className="authcard__eyebrow">{text.auth.welcomeBack}</span>
          <h1 className="authcard__title">{text.auth.signInTitle}</h1>
          <p className="authcard__sub">
            {text.auth.signInDescription}
          </p>

          {error && (
            <p className="authcard__error" role="alert">
              {error}
            </p>
          )}

          <div className="authcard__field">
            <label className="authcard__label" htmlFor="signin-contact">
              {text.auth.contactLabel}
            </label>
            <input
              id="signin-contact"
              className="authcard__input"
              type="text"
              inputMode="email"
              autoComplete="username"
              required
              value={contact}
              onChange={(e) => setContact(e.target.value)}
              placeholder={text.auth.emailOrPhonePlaceholder}
            />
          </div>

          <div className="authcard__field">
            <label className="authcard__label" htmlFor="signin-password">
              {text.auth.password}
            </label>
            <input
              id="signin-password"
              className="authcard__input"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>

          <button type="submit" className="authcard__cta" disabled={submitting}>
            {submitting ? text.auth.signInLoading : text.auth.signInTitle}
          </button>

          <p className="authcard__switch">
            {text.auth.newToAgroVision} <Link to="/signup">{text.auth.createAccountLink}</Link>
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
