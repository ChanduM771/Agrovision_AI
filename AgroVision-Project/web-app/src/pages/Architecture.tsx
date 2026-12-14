import { Link } from "react-router-dom";
import Header from "../components/Header";
import Footer from "../components/Footer";
import { useLanguage } from "../lib/LanguageContext";
import "./Architecture.css";

export default function Architecture() {
  const { language, text } = useLanguage();
  const content = text.architecture;

  return (
    <>
      <Header />
      <main className="architecture" lang={language}>
        <section className="architecture__hero">
          <div className="container">
            <p className="eyebrow">{content.eyebrow}</p>
            <h1 className="architecture__title">{content.title}</h1>
            <p className="architecture__intro">{content.intro}</p>

            <h2 className="architecture__systems-heading">{content.systemsTitle}</h2>
            <div className="architecture__systems">
              {content.systems.map((system, index) => (
                <article className="architecture__system" key={system.title}>
                  <span className="architecture__system-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <h2>{system.title}</h2>
                  <p>{system.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="architecture__flow section" aria-labelledby="architecture-flow-title">
          <div className="container">
            <div className="architecture__section-heading">
              <span className="eyebrow">{content.eyebrow}</span>
              <h2 className="section-title" id="architecture-flow-title">
                {content.flowTitle}
              </h2>
              <p className="section-lead">{content.flowIntro}</p>
            </div>

            <ol className="architecture__steps">
              {content.steps.map((step, index) => (
                <li className="architecture__step" key={step.title}>
                  <span className="architecture__step-number">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <div className="architecture__step-card">
                    <h3>{step.title}</h3>
                    <p>{step.body}</p>
                  </div>
                </li>
              ))}
            </ol>

            <aside className="architecture__confidence">
              <span className="architecture__confidence-mark" aria-hidden="true">!</span>
              <div>
                <h3>{content.confidenceNoteTitle}</h3>
                <p>{content.confidenceNoteBody}</p>
              </div>
            </aside>
          </div>
        </section>

        <section className="architecture__knowledge section" aria-labelledby="architecture-knowledge-title">
          <div className="container">
            <h2 className="section-title" id="architecture-knowledge-title">
              {content.knowledgeTitle}
            </h2>
            <div className="architecture__knowledge-grid">
              <article className="architecture__knowledge-card">
                <span className="architecture__card-label">{content.diagnosisPathTitle}</span>
                <p>{content.diagnosisPathBody}</p>
              </article>
              <article className="architecture__knowledge-card">
                <span className="architecture__card-label">{content.askPathTitle}</span>
                <p>{content.askPathBody}</p>
              </article>
              <article className="architecture__knowledge-card architecture__knowledge-card--voice">
                <span className="architecture__card-label">{content.voiceTitle}</span>
                <p>{content.voiceBody}</p>
              </article>
            </div>
          </div>
        </section>

        <section className="architecture__scope section" aria-labelledby="architecture-scope-title">
          <div className="container architecture__scope-grid">
            <article className="architecture__data">
              <span className="eyebrow">{content.eyebrow}</span>
              <h2 id="architecture-scope-title">{content.dataTitle}</h2>
              <p>{content.dataBody}</p>
            </article>
            <article className="architecture__corrections">
              <h2>{content.correctionsTitle}</h2>
              <ul>
                {content.corrections.map((correction) => (
                  <li key={correction}>{correction}</li>
                ))}
              </ul>
            </article>
          </div>
        </section>

        <section className="architecture__cta">
          <div className="container architecture__cta-inner">
            <p>{content.ctaIntro}</p>
            <Link to="/#tool" className="btn btn--primary btn--lg">
              {content.tryTool}
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
