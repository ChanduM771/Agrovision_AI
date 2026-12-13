import { useState } from "react";
import { useLanguage } from "../lib/LanguageContext";
import DiagnoseCard from "./DiagnoseCard";
import AskCard from "./AskCard";
import TTSCard from "./TTSCard";
import "./ToolCard.css";

type Tab = "diagnose" | "ask" | "paste";

export default function ToolCard() {
  const [tab, setTab] = useState<Tab>("diagnose");
  const { text } = useLanguage();

  const tabs: { id: Tab; label: string }[] = [
    { id: "diagnose", label: text.toolTabs.diagnose },
    { id: "ask", label: text.toolTabs.ask },
    { id: "paste", label: text.toolTabs.audio },
  ];

  return (
    <div id="tool" className="toolwrap">
      <div className="tabs" role="tablist" aria-label={text.home.toolModeLabel}>
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls="tool-panel"
            className={`tabs__btn ${tab === t.id ? "tabs__btn--active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div id="tool-panel" role="tabpanel" aria-labelledby={`tab-${tab}`} className="toolwrap__panel">
        {tab === "diagnose" && <DiagnoseCard />}
        {tab === "ask" && <AskCard />}
        {tab === "paste" && <TTSCard />}
      </div>
    </div>
  );
}
