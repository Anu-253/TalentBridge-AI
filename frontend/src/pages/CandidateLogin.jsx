import request from "../services/api";

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Eye, EyeOff } from "lucide-react";
import Logo from "../Logo";
import "./Auth.css";

function CandidateLogin() {
  const navigate = useNavigate();

  const [isRegister, setIsRegister] = useState(false);
  const [error, setError] = useState("");
  const [show, setShow] = useState({});

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    const formData = new FormData(e.target);

    const password = formData.get("password");
    const confirmPassword = formData.get("confirmPassword");

    if (isRegister && password !== confirmPassword) {
      setError("Passwords do not match. Please try again.");
      return;
    }

    try {
      const r = await request(
        "/auth/candidate/" + (isRegister ? "register" : "login"),
        "POST",
        Object.fromEntries(formData),
      );
      sessionStorage.setItem("tb", r.accessToken);
      navigate("/candidate/dashboard", { replace: true });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleModeChange = () => {
    setIsRegister(!isRegister);
    setError("");
  };

  return (
    <div className={`auth-page ${isRegister ? "auth-register" : "auth-login"}`}>
      <header className="auth-header">
        <div className="auth-logo">
          <Logo />
          <span>
            TalentBridge<sup>AI</sup>
          </span>
        </div>
        <button className="auth-back" onClick={() => navigate("/")}>
          <ArrowLeft size={18} />
          Back to home
        </button>
      </header>

      <main className="auth-main">
        <section className="auth-hero">
          <h2>
            Find the
            <br />
            <em>right</em> job.
          </h2>

          <p className="auth-subtitle">
            See where your skills fit and what to learn next.
          </p>
        </section>

        <section className="auth-container">
          <span className="auth-eyebrow">Candidate Portal</span>
          <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>

          <form onSubmit={handleSubmit}>
            {isRegister && (
              <div className="auth-field">
                <label>Full name</label>
                <input type="text" name="fullName" required />
              </div>
            )}

            <div className="auth-field">
              <label>Email address</label>
              <input type="email" name="email" required />
            </div>

            <div className="auth-field">
              <label>Password</label>
              <div className="auth-password">
                <input
                  type={show.password ? "text" : "password"}
                  name="password"
                  minLength="8"
                  required
                />
                <button
                  type="button"
                  aria-label={show.password ? "Hide password" : "Show password"}
                  onClick={() => setShow({ ...show, password: !show.password })}
                >
                  {show.password ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
            </div>

            {isRegister && (
              <div className="auth-field">
                <label>Confirm password</label>
                <div className="auth-password">
                  <input
                    type={show.confirmPassword ? "text" : "password"}
                    name="confirmPassword"
                    minLength="8"
                    required
                  />
                  <button
                    type="button"
                    aria-label={
                      show.confirmPassword ? "Hide password" : "Show password"
                    }
                    onClick={() =>
                      setShow({
                        ...show,
                        confirmPassword: !show.confirmPassword,
                      })
                    }
                  >
                    {show.confirmPassword ? (
                      <EyeOff size={20} />
                    ) : (
                      <Eye size={20} />
                    )}
                  </button>
                </div>
              </div>
            )}

            {error && (
              <p role="alert" className="auth-error">
                {error}
              </p>
            )}

            <button type="submit" className="auth-submit">
              {isRegister ? "Create account" : "Sign in"}{" "}
              <ArrowRight size={18} />
            </button>
          </form>

          <div className="auth-switch">
            {isRegister ? "Already registered?" : "New here?"}

            <button type="button" onClick={handleModeChange}>
              {isRegister ? "Sign in" : "Create an account"}
            </button>
          </div>
        </section>
      </main>

      <footer className="auth-footer">
        <span>© 2026 TalentBridge AI</span>
        <span className="auth-links">
          <span>Privacy</span>
          <span>Terms</span>
        </span>
      </footer>
    </div>
  );
}

export default CandidateLogin;
