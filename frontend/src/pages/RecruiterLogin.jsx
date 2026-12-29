import request from "../services/api";

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Eye, EyeOff } from "lucide-react";
import Logo from "../Logo";
import "./Auth.css";

function RecruiterLogin() {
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
        "/auth/recruiter/" + (isRegister ? "register" : "login"),
        "POST",
        Object.fromEntries(formData),
      );
      sessionStorage.setItem("tb", r.accessToken);
      navigate("/recruiter/dashboard", { replace: true });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleModeChange = () => {
    setIsRegister(!isRegister);
    setError("");
  };

  return (
    <div className="auth-page">
      <header className="auth-header">
        <div className="auth-logo">
          <Logo />
          <span>
            TalentBridge<sup>AI</sup>
          </span>
        </div>
        <button className="auth-back" onClick={() => navigate("/")}>
          <ArrowLeft size={18} />
          Back
        </button>
      </header>

      <main className="auth-main">
        <section className="auth-hero">
          <h2>
            Find the
            <br />
            <em>right</em> person.
          </h2>

          <p className="auth-subtitle">
            {isRegister
              ? "Join TalentBridge AI and discover exceptional talent."
              : "Sign in to manage your recruitment activities."}
          </p>
        </section>

        <section className="auth-container">
          <span className="auth-eyebrow">Recruiter Portal</span>
          <h1>{isRegister ? "Create Recruiter Account" : "Welcome Back!"}</h1>

          <form onSubmit={handleSubmit}>
            {isRegister && (
              <>
                <div className="auth-field">
                  <label>Recruiter Name</label>
                  <input
                    type="text"
                    name="recruiterName"
                    placeholder="Enter your full name"
                    required
                  />
                </div>

                <div className="auth-field">
                  <label>Company Name</label>
                  <input
                    type="text"
                    name="companyName"
                    placeholder="Enter your company name"
                    required
                  />
                </div>
              </>
            )}

            <div className="auth-field">
              <label>Official Email Address</label>
              <input
                type="email"
                name="email"
                placeholder="Enter your official email"
                required
              />
            </div>

            <div className="auth-field">
              <label>Password</label>
              <div className="auth-password">
                <input
                  type={show.password ? "text" : "password"}
                  name="password"
                  placeholder="Enter your password"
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
                <label>Confirm Password</label>
                <div className="auth-password">
                  <input
                    type={show.confirmPassword ? "text" : "password"}
                    name="confirmPassword"
                    placeholder="Confirm your password"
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

            {!isRegister && (
              <div className="recruiter-forgot-password">
                <button type="button">Forgot Password?</button>
              </div>
            )}

            {error && (
              <p role="alert" className="auth-error">
                {error}
              </p>
            )}

            <button type="submit" className="auth-submit">
              {isRegister ? "Create Account" : "Login"} <ArrowRight size={18} />
            </button>
          </form>

          <div className="auth-switch">
            {isRegister ? "Already have an account?" : "Don't have an account?"}

            <button type="button" onClick={handleModeChange}>
              {isRegister ? "Login" : "Register"}
            </button>
          </div>
        </section>
      </main>

      <footer className="auth-footer">© 2026 TalentBridge AI</footer>
    </div>
  );
}

export default RecruiterLogin;
