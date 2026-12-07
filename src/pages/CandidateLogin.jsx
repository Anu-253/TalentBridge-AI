
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ArrowLeft, UserRound } from "lucide-react";
import "./CandidateLogin.css";

function CandidateLogin() {
  const navigate = useNavigate();

  const [isRegister, setIsRegister] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    setError("");

    const formData = new FormData(e.target);

    const password = formData.get("password");
    const confirmPassword = formData.get("confirmPassword");

    if (isRegister && password !== confirmPassword) {
      setError("Passwords do not match. Please try again.");
      return;
    }

    setError(
      "Authentication is not connected yet. Please try again after backend integration."
    );
  };

  const handleModeChange = () => {
    setIsRegister(!isRegister);
    setError("");
  };

  return (
    <div className="auth-page">

      <button className="auth-back" onClick={() => navigate("/")}>
        <ArrowLeft size={18} />
        Back
      </button>

      <div className="auth-container">

        <div className="auth-logo">
          <Sparkles size={27} />
          <span>TalentBridge <span>AI</span></span>
        </div>

        <div className="auth-icon">
          <UserRound size={28} />
        </div>

        <h1>
          {isRegister ? "Create Your Account" : "Welcome Back!"}
        </h1>

        <p className="auth-subtitle">
          {isRegister
            ? "Create your candidate account and discover new opportunities."
            : "Sign in to continue your career journey."}
        </p>

        <form onSubmit={handleSubmit}>

          {isRegister && (
            <div className="auth-field">
              <label>Full Name</label>
              <input
                type="text"
                name="fullName"
                placeholder="Enter your full name"
                required
              />
            </div>
          )}

          <div className="auth-field">
            <label>Email Address</label>
            <input
              type="email"
              name="email"
              placeholder="Enter your email"
              required
            />
          </div>

          <div className="auth-field">
            <label>Password</label>
            <input
              type="password"
              name="password"
              placeholder="Enter your password"
              minLength="8"
              required
            />
          </div>

          {isRegister && (
            <div className="auth-field">
              <label>Confirm Password</label>
              <input
                type="password"
                name="confirmPassword"
                placeholder="Confirm your password"
                minLength="8"
                required
              />
            </div>
          )}

          {!isRegister && (
            <div className="forgot-password">
              <button type="button">Forgot Password?</button>
            </div>
          )}

          {error && (
            <p
              role="alert"
              style={{
                color: "#ff7a45",
                fontSize: "13px",
                marginTop: "12px",
                lineHeight: "1.5",
              }}
            >
              {error}
            </p>
          )}

          <button type="submit" className="auth-submit">
            {isRegister ? "Create Account" : "Login"}
          </button>

        </form>

        <div className="auth-switch">
          {isRegister
            ? "Already have an account?"
            : "Don't have an account?"}

          <button type="button" onClick={handleModeChange}>
            {isRegister ? "Login" : "Register"}
          </button>
        </div>

        <div className="auth-footer">
          Candidate Portal | TalentBridge AI
        </div>

      </div>
    </div>
  );
}

export default CandidateLogin;
