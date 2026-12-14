import "./HowItWorks.css";
import { useLanguage } from "../lib/LanguageContext";
import { Link } from "react-router-dom";

export default function HowItWorks() {
  const { text } = useLanguage();

  return (
    <section id="how" className="how">
      <div className="container">
        <div className="how__head reveal">
          <span className="eyebrow">{text.home.pipelineEyebrow}</span>
          <h2 className="section-title">{text.home.pipelineTitle}</h2>
          <p className="section-lead">{text.home.pipelineDescription}</p>
        </div>

        <ol className="how__steps">
          {text.home.pipelineSteps.map((step, i) => (
            <li key={i} className="how__step reveal" style={{ transitionDelay: `${i * 90}ms` }}>
              <span className="how__num">{String(i + 1).padStart(2, "0")}</span>
              <h3 className="how__step-title">{step.title}</h3>
              <p className="how__step-body">{step.body}</p>
            </li>
          ))}
        </ol>
        <div className="how__details">
          <Link to="/architecture" className="btn btn--secondary">
            {text.home.seeHowItWorks}
          </Link>
        </div>
      </div>
    </section>
  );
}
