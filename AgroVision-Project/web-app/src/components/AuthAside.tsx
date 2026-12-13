import { useLanguage } from "../lib/LanguageContext";

export default function AuthAside() {
  const { language, text } = useLanguage();

  return (
    <aside className="authaside" aria-hidden="false">
      <div className="authaside__inner">
        <p className="authaside__kn" lang={language === "kn" ? "kn" : "en"}>{text.brandTagline}</p>
        <h2 className="authaside__title">{text.auth.asideTitle}</h2>
        <ul className="authaside__list">
          {text.auth.asidePoints.map((point) => (
            <li key={point}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 12.5l4.5 4.5L19 7.5" />
              </svg>
              {point}
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
