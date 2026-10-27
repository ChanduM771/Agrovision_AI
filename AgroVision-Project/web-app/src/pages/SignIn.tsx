import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import Logo from "../components/Logo";
import AuthAside from "../components/AuthAside";
import "./Auth.css";

export default function SignIn() {
  const [contact, setContact] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { signIn } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await signIn(contact.trim(), password);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't sign in.");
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
          <span className="authcard__eyebrow">Welcome back</span>
          <h1 className="authcard__title">Sign in</h1>
          <p className="authcard__sub">
            Sign in to save your diagnosis history and voice reports.
          </p>

          {error && (
            <p className="authcard__error" role="alert">
              {error}
            </p>
          )}

          <div className="authcard__field">
            <label className="authcard__label" htmlFor="signin-contact">
              Email or phone number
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
              placeholder="you@example.com or +91 98765 43210"
            />
          </div>

          <div className="authcard__field">
            <label className="authcard__label" htmlFor="signin-password">
              Password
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
            {submitting ? "Signing in…" : "Sign in"}
          </button>

          <p className="authcard__switch">
            New to AgroVision? <Link to="/signup">Create an account</Link>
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
