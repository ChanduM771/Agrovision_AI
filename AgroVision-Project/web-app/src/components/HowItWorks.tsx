import "./HowItWorks.css";

const STEPS = [
  {
    n: "01",
    title: "Diagnose",
    body: "The vision model reads the crop image and the retrieval pipeline grounds its answer in ICAR and FAO agronomy documents.",
  },
  {
    n: "02",
    title: "Translate",
    body: "The English diagnosis is translated to Kannada, keeping crop and chemical names intact so nothing gets lost.",
  },
  {
    n: "03",
    title: "Speak",
    body: "Kannada text-to-speech reads the report aloud, built for the field and for someone who may not read English.",
  },
];

export default function HowItWorks() {
  return (
    <section id="how" className="how">
      <div className="container">
        <div className="how__head reveal">
          <span className="eyebrow">The pipeline</span>
          <h2 className="section-title">From photo to spoken answer</h2>
          <p className="section-lead">Three steps, no typing required. Everything runs behind a single screen.</p>
        </div>

        <ol className="how__steps">
          {STEPS.map((step, i) => (
            <li key={step.n} className="how__step reveal" style={{ transitionDelay: `${i * 90}ms` }}>
              <span className="how__num">{step.n}</span>
              <h3 className="how__step-title">{step.title}</h3>
              <p className="how__step-body">{step.body}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
