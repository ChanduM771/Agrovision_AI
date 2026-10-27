import Logo from "./Logo";
import "./Footer.css";

export default function Footer() {
  return (
    <footer id="about" className="footer">
      <div className="container footer__grid">
        <div className="footer__brand">
          <div className="footer__logo">
            <Logo size={34} />
            <span className="footer__name">AgroVision AI</span>
          </div>
          <p className="footer__blurb">
            A crop diagnosis and agronomy assistant for Karnataka farmers: vision, retrieval-grounded answers, and
            Kannada voice output.
          </p>
          <p className="footer__kn" lang="kn">
            ಕೃಷಿ ಜ್ಞಾನ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ
          </p>
        </div>

        <nav className="footer__col" aria-label="Product">
          <h3>Product</h3>
          <a href="/#tool">Try the tool</a>
          <a href="/#product">Capabilities</a>
          <a href="/#how">How it works</a>
          <a href="/#coverage">Coverage</a>
        </nav>

        <nav className="footer__col" aria-label="Account">
          <h3>Account</h3>
          <a href="/signin">Sign in</a>
          <a href="/signup">Create account</a>
        </nav>

        <div className="footer__col">
          <h3>Project</h3>
          <p>Final-year B.E. CSE project (VTU).</p>
          <a href="https://github.com/ChanduM771/avai" target="_blank" rel="noreferrer">
            Source on GitHub
          </a>
        </div>
      </div>

      <div className="container footer__legal">
        <p>© {new Date().getFullYear()} AgroVision AI. Advice is informational; confirm treatments with your local agriculture officer.</p>
      </div>
    </footer>
  );
}
