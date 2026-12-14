import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import Header from "../components/Header";
import ToolCard from "../components/ToolCard";
import HowItWorks from "../components/HowItWorks";
import Footer from "../components/Footer";
import { useReveal } from "../hooks/useReveal";
import { useLanguage } from "../lib/LanguageContext";
import "./Home.css";

const icon = (children: ReactNode) => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);

const PROOF_ICONS = [
  icon(<><path d="M12 3l8 3v6c0 4.5-3.2 7.6-8 9-4.8-1.4-8-4.5-8-9V6l8-3z" /><path d="M9 12l2 2 4-4" /></>),
  icon(<><path d="M11 5L6 9H3v6h3l5 4V5z" /><path d="M15.5 8.5a5 5 0 010 7M18.5 5.5a9 9 0 010 13" /></>),
  icon(<><path d="M4 8h3l1.5-2h7L17 8h3v11H4V8z" /><circle cx="12" cy="13.5" r="3.2" /></>),
];

const CAPABILITY_ICONS = [
  icon(<><path d="M4 8h3l1.5-2h7L17 8h3v11H4V8z" /><circle cx="12" cy="13.5" r="3.2" /></>),
  icon(<><path d="M4 5h16v11H9l-5 4V5z" /><path d="M8 9.5h8M8 12.5h5" /></>),
  icon(<><path d="M11 5L6 9H3v6h3l5 4V5z" /><path d="M15.5 8.5a5 5 0 010 7M18.5 5.5a9 9 0 010 13" /></>),
  icon(<><path d="M6 3h9l4 4v14H6V3z" /><path d="M14 3v5h5M9 13h7M9 17h5" /></>),
];

export default function Home() {
  const { language, text } = useLanguage();
  useReveal();

  return (
    <>
      <a href="#tool" className="skip-link">
        {text.home.skipToTool}
      </a>
      <Header />

      <main>
        <section className="hero">
          <div className="hero__bg" aria-hidden="true" />
          <div className="container hero__grid">
            <div className="hero__copy">
              <span className="hero__badge">
                <span className="hero__dot" />
                <span lang={language === "kn" ? "kn" : "en"}>
                  {text.home.heroBadge}
                </span>
              </span>
              <h1 className="hero__title">
                {text.home.heroTitle}<em>{text.home.heroEmphasis}</em>
              </h1>
              <p className="hero__lead">
                {text.home.heroDescription}
              </p>
              <div className="hero__cta">
                <a href="#tool" className="btn btn--primary btn--lg">
                  {text.home.tryItNow}
                </a>
                <Link to="/architecture" className="btn btn--secondary btn--lg">
                  {text.home.seeHowItWorks}
                </Link>
              </div>
              <ul className="hero__proof">
                {text.home.proofPoints.map((point, index) => (
                  <li key={point}>
                    <span className="hero__proof-icon">{PROOF_ICONS[index]}</span>
                    {point}
                  </li>
                ))}
              </ul>
            </div>

            <div className="hero__tool">
              <ToolCard />
            </div>
          </div>
        </section>

        <section id="product" className="section">
          <div className="container">
            <div className="reveal">
              <span className="eyebrow">{text.home.productEyebrow}</span>
              <h2 className="section-title">{text.home.productTitle}</h2>
              <p className="section-lead">
                {text.home.productDescription}
              </p>
            </div>

            <div className="caps">
              {text.home.capabilities.map((capability, i) => (
                <article key={capability.title} className="cap reveal" style={{ transitionDelay: `${i * 70}ms` }}>
                  <span className="cap__icon">{CAPABILITY_ICONS[i]}</span>
                  <h3 className="cap__title">{capability.title}</h3>
                  <p className="cap__body">{capability.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <HowItWorks />

        <section className="cta">
          <div className="container cta__inner reveal">
            <div>
              <h2 className="cta__title">{text.home.ctaTitle}</h2>
              <p className="cta__lead">{text.home.ctaDescription}</p>
            </div>
            <div className="cta__actions">
              <a href="#tool" className="btn btn--lg cta__primary">
                {text.home.openTool}
              </a>
              <a href="/signup" className="btn btn--lg cta__secondary">
                {text.home.createAccount}
              </a>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </>
  );
}
