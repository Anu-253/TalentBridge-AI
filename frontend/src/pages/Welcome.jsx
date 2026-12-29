import { useNavigate } from "react-router-dom";
import { ArrowRight, ArrowUpRight } from "lucide-react";
import Logo from "../Logo";
import "./Welcome.css";

function Welcome() {
  const navigate = useNavigate();

  return (
    <div className="welcome-page">
      <header className="welcome-header">
        <div className="welcome-logo">
          <Logo />
          <span>
            TalentBridge<sup>AI</sup>
          </span>
        </div>
        <nav className="welcome-nav">
          <button onClick={() => document.querySelector("dialog").showModal()}>
            How it works
          </button>
          <button onClick={() => navigate("/candidate/login")}>
            Sign in <ArrowUpRight size={18} />
          </button>
        </nav>
      </header>

      <main className="welcome-main">
        <h1>
          Find the <em>right</em> job.
          <br />
          Find the <em>right</em> person.
        </h1>
        <p>
          See how your skills match a role, or find candidates
          <br />
          who fit the job.
        </p>
        <div className="welcome-actions">
          <button
            className="primary"
            onClick={() => navigate("/candidate/login")}
          >
            I’m a candidate <ArrowRight size={18} />
          </button>
          <button onClick={() => navigate("/recruiter/login")}>
            I’m a recruiter <ArrowRight size={18} />
          </button>
        </div>
      </main>

      <footer className="welcome-footer">
        <span>© 2026 TalentBridge AI</span>
        <span>Career readiness · Hiring</span>
        <dialog
          style={{
            margin: "auto",
            padding: 32,
            maxWidth: 420,
            borderRadius: 12,
          }}
        >
          <h2>How it works</h2>
          <p>
            As a candidate, upload a resume and compare your skills with open
            roles. As a recruiter, post a role and review applications. Match
            scores are suggestions. Recruiters make final decisions.
          </p>
          <form method="dialog">
            <button style={{ marginTop: 20, padding: 10 }}>Close</button>
          </form>
        </dialog>
      </footer>
    </div>
  );
}

export default Welcome;
