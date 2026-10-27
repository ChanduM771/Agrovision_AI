const POINTS = [
  "Save your diagnosis history and voice reports",
  "Answers grounded in ICAR and FAO references",
  "Every result can be read aloud in Kannada",
];

export default function AuthAside() {
  return (
    <aside className="authaside" aria-hidden="false">
      <div className="authaside__inner">
        <p className="authaside__kn" lang="kn">
          ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ
        </p>
        <h2 className="authaside__title">Agronomy advice that speaks your farmers' language.</h2>
        <ul className="authaside__list">
          {POINTS.map((p) => (
            <li key={p}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
              {p}
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
