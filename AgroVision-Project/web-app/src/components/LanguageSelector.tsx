import { useLanguage } from "../lib/LanguageContext";

export default function LanguageSelector({ className }: { className: string }) {
  const { language, setLanguage, text } = useLanguage();

  return (
    <select
      className={className}
      value={language}
      onChange={(event) => setLanguage(event.target.value === "kn" ? "kn" : "en")}
      aria-label={text.navigation.preferredLanguage}
    >
      <option value="en">English</option>
      <option value="kn">ಕನ್ನಡ</option>
    </select>
  );
}
