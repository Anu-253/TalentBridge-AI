import { useState } from "react";
import {
  FileText,
  UploadCloud,
  Sparkles,
  Target,
  CheckCircle2,
  AlertCircle,
  TrendingUp,
  ArrowRight,
  X,
} from "lucide-react";

function ResumeSimulator() {
  const [targetJob, setTargetJob] = useState("");
  const [resume, setResume] = useState(null);
  const [improvedResume, setImprovedResume] = useState(null);
  const [analyzed, setAnalyzed] = useState(false);

  const handleResumeUpload = (event) => {
    const file = event.target.files[0];

    if (file) {
      setResume(file);
      setAnalyzed(false);
    }
  };

  const handleImprovedUpload = (event) => {
    const file = event.target.files[0];

    if (file) {
      setImprovedResume(file);
    }
  };

  const handleAnalysis = () => {
    if (!resume || !targetJob) {
      alert("Please select a target job and upload your resume.");
      return;
    }

    setAnalyzed(true);
  };

  return (
    <div className="resume-page">

      {/* Heading */}

      <div className="resume-heading">
        <div>
          <p className="welcome-label">AI RESUME INTELLIGENCE</p>
          <h1>Resume-to-Opportunity Simulator</h1>
          <p>
            Discover how well your resume aligns with your dream job
            and identify opportunities for improvement.
          </p>
        </div>

        <div className="ai-badge">
          <Sparkles size={17} />
          AI Resume Analysis
        </div>
      </div>

      {/* Target Job Selection */}

      <div className="dashboard-card resume-setup">

        <div className="card-heading">
          <div>
            <h3>Step 1: Choose Your Target Opportunity</h3>
            <p>Select the role you want to prepare your resume for.</p>
          </div>

          <Target size={22} />
        </div>

        <label className="resume-label">
          Select Target Job Role
        </label>

        <select
          className="resume-select"
          value={targetJob}
          onChange={(e) => {
            setTargetJob(e.target.value);
            setAnalyzed(false);
          }}
        >
          <option value="">Choose a job role</option>
          <option value="Java Developer">Java Developer</option>
          <option value="Frontend Developer">Frontend Developer</option>
          <option value="Python Developer">Python Developer</option>
          <option value="Full Stack Developer">Full Stack Developer</option>
          <option value="Software Engineer">Software Engineer</option>
          <option value="Data Analyst">Data Analyst</option>
        </select>

      </div>

      {/* Resume Upload */}

      <div className="resume-upload-grid">

        {/* Original Resume */}

        <div className="dashboard-card upload-card">

          <div className="upload-title">
            <div className="upload-icon purple">
              <FileText size={22} />
            </div>

            <div>
              <h3>Step 2: Upload Your Resume</h3>
              <p>Upload your current resume for analysis.</p>
            </div>
          </div>

          <label className="upload-area">

            <UploadCloud size={34} />

            <h4>Upload your resume</h4>

            <p>Click to browse your files</p>

            <span>PDF or DOCX format</span>

            <input
              type="file"
              accept=".pdf,.doc,.docx"
              onChange={handleResumeUpload}
            />

          </label>

          {resume && (
            <div className="uploaded-file">
              <FileText size={19} />

              <div>
                <h4>{resume.name}</h4>
                <p>Resume uploaded successfully</p>
              </div>

              <button
                onClick={() => {
                  setResume(null);
                  setAnalyzed(false);
                }}
                aria-label="Remove resume"
              >
                <X size={17} />
              </button>
            </div>
          )}

        </div>

        {/* Improved Resume */}

        <div className="dashboard-card upload-card">

          <div className="upload-title">
            <div className="upload-icon green">
              <TrendingUp size={22} />
            </div>

            <div>
              <h3>Step 3: Upload Improved Resume</h3>
              <p>Upload your revised resume to compare scores.</p>
            </div>
          </div>

          <label className="upload-area improved-upload">

            <UploadCloud size={34} />

            <h4>Upload improved resume</h4>

            <p>Upload your updated version here</p>

            <span>PDF or DOCX format</span>

            <input
              type="file"
              accept=".pdf,.doc,.docx"
              onChange={handleImprovedUpload}
            />

          </label>

          {improvedResume && (
            <div className="uploaded-file">
              <FileText size={19} />

              <div>
                <h4>{improvedResume.name}</h4>
                <p>Improved resume uploaded</p>
              </div>

              <button
                onClick={() => setImprovedResume(null)}
                aria-label="Remove improved resume"
              >
                <X size={17} />
              </button>
            </div>
          )}

        </div>

      </div>

      {/* Analyze Button */}

      <div className="resume-analyze-section">

        <button
          className="analyze-button"
          onClick={handleAnalysis}
        >
          <Sparkles size={18} />
          Analyse Resume Compatibility
          <ArrowRight size={17} />
        </button>

        <p>
          Select a target role and upload your resume to begin.
        </p>

      </div>

      {/* Analysis Results */}

      {analyzed && (

        <div className="resume-results">

          <div className="results-heading">
            <div>
              <p className="welcome-label">ANALYSIS RESULTS</p>
              <h2>Your Resume Compatibility Report</h2>
              <p>Target Role: {targetJob}</p>
            </div>

            <div className="ai-badge">
              <Sparkles size={16} />
              Demo Analysis
            </div>
          </div>

          {/* Score Comparison */}

          <div className="score-comparison">

            <div className="score-box">
              <p>Original Resume Score</p>
              <h1>68%</h1>
              <span>Before improvement</span>
            </div>

            <div className="score-arrow">
              <ArrowRight size={25} />
            </div>

            <div className="score-box improved-score">
              <p>Improved Resume Score</p>
              <h1>{improvedResume ? "86%" : "--"}</h1>
              <span>
                {improvedResume
                  ? "Demo comparison score"
                  : "Upload improved resume"}
              </span>
            </div>

          </div>

          {/* Suggestions */}

          <div className="dashboard-card suggestions-card">

            <div className="card-heading">
              <div>
                <h3>AI Resume Improvement Suggestions</h3>
                <p>Recommended changes to strengthen your resume.</p>
              </div>

              <Sparkles size={21} />
            </div>

            <div className="suggestion-item">
              <AlertCircle size={19} />

              <div>
                <h4>Highlight Relevant Technical Skills</h4>
                <p>
                  Include skills relevant to the selected job role
                  and clearly demonstrate your proficiency.
                </p>
              </div>
            </div>

            <div className="suggestion-item">
              <AlertCircle size={19} />

              <div>
                <h4>Improve Project Descriptions</h4>
                <p>
                  Describe your project contributions, technologies
                  used and measurable outcomes.
                </p>
              </div>
            </div>

            <div className="suggestion-item">
              <CheckCircle2 size={19} />

              <div>
                <h4>Highlight Relevant Experience</h4>
                <p>
                  Bring forward internships, certifications
                  and experiences related to the target role.
                </p>
              </div>
            </div>

          </div>

          {improvedResume && (
            <div className="improvement-success">
              <CheckCircle2 size={20} />

              <div>
                <h4>Improved resume uploaded!</h4>
                <p>
                  Your updated resume is ready for comparison.
                  The displayed score is illustrative until AI
                  analysis is integrated.
                </p>
              </div>
            </div>
          )}

        </div>

      )}

      <p className="dashboard-footer">
        TalentBridge AI · Resume-to-Opportunity Simulator
      </p>

    </div>
  );
}

export default ResumeSimulator;
