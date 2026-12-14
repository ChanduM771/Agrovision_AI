import Logo from "./Logo";
import "./Footer.css";
import { useLanguage } from "../lib/LanguageContext";
import { Link } from "react-router-dom";

export default function Footer() {
  const { language, text } = useLanguage();

  return (
    <footer id="about" className="footer">
      <div className="container footer__grid">
        <div className="footer__brand">
          <div className="footer__logo">
            <Logo size={34} />
            <span className="footer__name">AgroVision AI</span>
          </div>
          <p className="footer__blurb">{text.footer.description}</p>
          <p className="footer__kn" lang={language === "kn" ? "kn" : "en"}>{text.brandTagline}</p>
        </div>

        <nav className="footer__col" aria-label={text.footer.product}>
          <h3>{text.footer.product}</h3>
          <a href="/#tool">{text.footer.tryTool}</a>
          <a href="/#product">{text.footer.capabilities}</a>
          <Link to="/architecture">{text.footer.howItWorks}</Link>
          <a href="/#coverage">{text.footer.coverage}</a>
        </nav>

        <nav className="footer__col" aria-label={text.footer.account}>
          <h3>{text.footer.account}</h3>
          <a href="/signin">{text.footer.signIn}</a>
          <a href="/signup">{text.footer.createAccount}</a>
        </nav>

        <div className="footer__col">
          <h3>{text.footer.project}</h3>
          <p>{text.footer.projectDescription}</p>
          <a href="https://github.com/ChanduM771/avai" target="_blank" rel="noreferrer">
            {text.footer.sourceOnGitHub}
          </a>
        </div>
      </div>

      <div className="container footer__legal">
        <p>© {new Date().getFullYear()} AgroVision AI. {text.footer.legalNotice}</p>
      </div>
    </footer>
  );
}
