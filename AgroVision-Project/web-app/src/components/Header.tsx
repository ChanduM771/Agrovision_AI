import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../lib/AuthContext";
import { useLanguage } from "../lib/LanguageContext";
import Logo from "./Logo";
import LanguageSelector from "./LanguageSelector";
import "./Header.css";

export default function Header() {
  const { user, signOut } = useAuth();
  const { language, text } = useLanguage();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const close = () => setOpen(false);

  return (
    <header className={`header ${scrolled ? "header--scrolled" : ""}`}>
      <div className="container header__row">
        <Link to="/" className="header__brand" onClick={close} aria-label={text.navigation.ariaLabel}>
          <Logo size={34} />
          <span className="header__wordmark">
            <span className="header__name">AgroVision AI</span>
            <span className="header__kn" lang={language === "kn" ? "kn" : "en"}>
              {text.brandTagline}
            </span>
          </span>
        </Link>

        <nav className="header__nav" aria-label={text.navigation.ariaLabel}>
          <a href="/#product">{text.navigation.product}</a>
          <Link to="/architecture">{text.navigation.howItWorks}</Link>
          <a href="/#coverage">{text.navigation.coverage}</a>
          <a href="/#about">{text.navigation.about}</a>
        </nav>

        <div className="header__actions">
          <LanguageSelector className="header__language" />

          {user ? (
            <>
              <span className="header__username">{user.name.split(" ")[0]}</span>
              <button type="button" className="btn btn--secondary btn--sm header__signout" onClick={signOut}>
                {text.navigation.signOut}
              </button>
            </>
          ) : (
            <>
              <Link to="/signin" className="btn btn--ghost btn--sm header__signin">
                {text.navigation.signIn}
              </Link>
              <Link to="/signup" className="btn btn--primary btn--sm header__signup">
                {text.navigation.signUp}
              </Link>
            </>
          )}

          <button
            type="button"
            className="header__menu"
            aria-label={open ? text.navigation.closeMenu : text.navigation.openMenu}
            aria-expanded={open}
            aria-controls="mobile-nav"
            onClick={() => setOpen((v) => !v)}
          >
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
              {open ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
      </div>

      <div id="mobile-nav" className={`header__drawer ${open ? "header__drawer--open" : ""}`}>
        <nav className="container header__drawer-nav" aria-label={text.navigation.mobileAriaLabel}>
          <a href="/#product" onClick={close}>{text.navigation.product}</a>
          <Link to="/architecture" onClick={close}>{text.navigation.howItWorks}</Link>
          <a href="/#coverage" onClick={close}>{text.navigation.coverage}</a>
          <a href="/#about" onClick={close}>{text.navigation.about}</a>
          {user ? (
            <button
              type="button"
              className="header__drawer-btn"
              onClick={() => {
                close();
                signOut();
              }}
            >
              {text.navigation.signOut}
            </button>
          ) : (
            <>
              <Link to="/signin" onClick={close}>
                {text.navigation.signIn}
              </Link>
              <Link to="/signup" onClick={close} className="header__drawer-cta">
                {text.navigation.signUp}
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
