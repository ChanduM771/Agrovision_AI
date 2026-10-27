import type { ReactNode } from "react";
import Header from "../components/Header";
import ToolCard from "../components/ToolCard";
import HowItWorks from "../components/HowItWorks";
import Footer from "../components/Footer";
import { useReveal } from "../hooks/useReveal";
import "./Home.css";

const icon = (children: ReactNode) => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);

const PROOF = [
  { label: "Grounded in ICAR and FAO references", icon: icon(<><path d="M12 3l8 3v6c0 4.5-3.2 7.6-8 9-4.8-1.4-8-4.5-8-9V6l8-3z" /><path d="M9 12l2 2 4-4" /></>) },
  { label: "Answers read aloud in Kannada", icon: icon(<><path d="M11 5L6 9H3v6h3l5 4V5z" /><path d="M15.5 8.5a5 5 0 010 7M18.5 5.5a9 9 0 010 13" /></>) },
  { label: "Works from a phone photo", icon: icon(<><path d="M4 8h3l1.5-2h7L17 8h3v11H4V8z" /><circle cx="12" cy="13.5" r="3.2" /></>) },
];

const CAPABILITIES = [
  {
    title: "Diagnose from a photo",
    body: "Upload a leaf photo and get the likely disease, detected lesions with confidence, and a plain-language remedy.",
    icon: icon(<><path d="M4 8h3l1.5-2h7L17 8h3v11H4V8z" /><circle cx="12" cy="13.5" r="3.2" /></>),
  },
  {
    title: "Ask in plain language",
    body: "Type or speak a farming question the way you would ask a neighbour. Answers come from agronomy references, not guesses.",
    icon: icon(<><path d="M4 5h16v11H9l-5 4V5z" /><path d="M8 9.5h8M8 12.5h5" /></>),
  },
  {
    title: "Hear it in Kannada",
    body: "Every answer is translated and spoken aloud, so it is usable in the field, with gloves on, without reading English.",
    icon: icon(<><path d="M11 5L6 9H3v6h3l5 4V5z" /><path d="M15.5 8.5a5 5 0 010 7M18.5 5.5a9 9 0 010 13" /></>),
  },
  {
    title: "Grounded and traceable",
    body: "Retrieval over ICAR and FAO documents, with the sources named under each answer so advice can be checked.",
    icon: icon(<><path d="M6 3h9l4 4v14H6V3z" /><path d="M14 3v5h5M9 13h7M9 17h5" /></>),
  },
];

const VISION_CROPS = ["Tomato", "Potato", "Corn", "Apple", "Grape"];
const RAG_CROPS = ["Tomato", "Chilli"];

export default function Home() {
  useReveal();

  return (
    <>
      <a href="#tool" className="skip-link">
        Skip to the tool
      </a>
      <Header />

      <main>
        <section className="hero">
          <div className="hero__bg" aria-hidden="true" />
          <div className="container hero__grid">
            <div className="hero__copy">
              <span className="hero__badge">
                <span className="hero__dot" />
                <span lang="kn">ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ</span>
              </span>
              <h1 className="hero__title">
                Crop diagnosis and agronomy advice, <em>spoken in Kannada.</em>
              </h1>
              <p className="hero__lead">
                Photograph a leaf or ask a question in plain language. AgroVision AI answers from ICAR and FAO agronomy
                references and reads the result aloud for farmers in Karnataka.
              </p>
              <div className="hero__cta">
                <a href="#tool" className="btn btn--primary btn--lg">
                  Try it now
                </a>
                <a href="#how" className="btn btn--secondary btn--lg">
                  See how it works
                </a>
              </div>
              <ul className="hero__proof">
                {PROOF.map((p) => (
                  <li key={p.label}>
                    <span className="hero__proof-icon">{p.icon}</span>
                    {p.label}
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
              <span className="eyebrow">Product</span>
              <h2 className="section-title">Built for the field, not the screen</h2>
              <p className="section-lead">
                One assistant that sees the crop, knows the agronomy, and speaks the farmer's language.
              </p>
            </div>

            <div className="caps">
              {CAPABILITIES.map((c, i) => (
                <article key={c.title} className="cap reveal" style={{ transitionDelay: `${i * 70}ms` }}>
                  <span className="cap__icon">{c.icon}</span>
                  <h3 className="cap__title">{c.title}</h3>
                  <p className="cap__body">{c.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <HowItWorks />

        <section id="coverage" className="section">
          <div className="container cov">
            <div className="reveal">
              <span className="eyebrow">Coverage</span>
              <h2 className="section-title">What it supports today</h2>
              <p className="section-lead">
                Photo diagnosis and question answering draw on different sources, so coverage differs between the two.
              </p>
            </div>

            <div className="cov__cards">
              <div className="cov__card reveal">
                <h3>Photo diagnosis</h3>
                <p>Vision model, five crops.</p>
                <div className="cov__chips">
                  {VISION_CROPS.map((c) => (
                    <span key={c} className="chip">
                      {c}
                    </span>
                  ))}
                </div>
              </div>
              <div className="cov__card reveal" style={{ transitionDelay: "80ms" }}>
                <h3>Ask AgroVision</h3>
                <p>ICAR crop references indexed for retrieval.</p>
                <div className="cov__chips">
                  {RAG_CROPS.map((c) => (
                    <span key={c} className="chip">
                      {c}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="cta">
          <div className="container cta__inner reveal">
            <div>
              <h2 className="cta__title">See it work on a real leaf.</h2>
              <p className="cta__lead">No account needed to try the tool. Sign up to keep your diagnosis history.</p>
            </div>
            <div className="cta__actions">
              <a href="#tool" className="btn btn--lg cta__primary">
                Open the tool
              </a>
              <a href="/signup" className="btn btn--lg cta__secondary">
                Create account
              </a>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </>
  );
}
