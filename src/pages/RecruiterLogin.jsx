
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ArrowLeft, Building2 } from "lucide-react";
import "./RecruiterLogin.css";

function RecruiterLogin() {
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
    <div className="recruiter-auth-page">

      <button
        className="recruiter-auth-back"
        onClick={() => navigate("/")}
      >
        <ArrowLeft size={18} />
        Back
      </button>

      <div className="recruiter-auth-container">

        <div className="recruiter-auth-logo">
          <Sparkles size={27} />
          <span>
            TalentBridge <span>AI</span>
          </span>
        </div>

        <div className="recruiter-auth-icon">
          <Building2 size={28} />
        </div>

        <h1>
          {isRegister ? "Create Recruiter Account" : "Welcome Back!"}
        </h1>

        <p className="recruiter-auth-subtitle">
          {isRegister
            ? "Join TalentBridge AI and discover exceptional talent."
            : "Sign in to manage your recruitment activities."}
        </p>

        <form onSubmit={handleSubmit}>

          {isRegister && (
            <>
              <div className="recruiter-auth-field">
                <label>Recruiter Name</label>
                <input
                  type="text"
                  name="recruiterName"
                  placeholder="Enter your full name"
                  required
                />
              </div>

              <div className="recruiter-auth-field">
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

          <div className="recruiter-auth-field">
            <label>Official Email Address</label>
            <input
              type="email"
              name="email"
              placeholder="Enter your official email"
              required
            />
          </div>

          <div className="recruiter-auth-field">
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
            <div className="recruiter-auth-field">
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
            <div className="recruiter-forgot-password">
              <button type="button">
                Forgot Password?
              </button>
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

          <button
            type="submit"
            className="recruiter-auth-submit"
          >
            {isRegister ? "Create Account" : "Login"}
          </button>

        </form>

        <div className="recruiter-auth-switch">
          {isRegister
            ? "Already have an account?"
            : "Don't have an account?"}

          <button type="button" onClick={handleModeChange}>
            {isRegister ? "Login" : "Register"}
          </button>
        </div>

        <div className="recruiter-auth-footer">
          Recruiter Portal | TalentBridge AI
        </div>

      </div>
    </div>
  );
}

export default RecruiterLogin;
