import {
  Sparkles,
  TrendingUp,
  Target,
  BriefcaseBusiness,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  Code2,
} from "lucide-react";

import {
  ResponsiveContainer,
  RadialBarChart,
  RadialBar,
} from "recharts";

function Dashboard() {
  const readinessData = [
    { name: "Readiness", value: 76, fill: "#0b0b0a" },
  ];

  const skills = [
    { name: "Java", level: "Strong", color: "strong" },
    { name: "React", level: "Good", color: "good" },
    { name: "SQL", level: "Needs improvement", color: "weak" },
    { name: "Data Structures", level: "Needs improvement", color: "weak" },
  ];

  return (
    <div className="dashboard">

      {/* Welcome Section */}

      <div className="welcome-section">
        <div>
          <p className="welcome-label">CANDIDATE OVERVIEW</p>
          <h1>Welcome back, Candidate! 👋</h1>
          <p className="welcome-description">
            Track your career readiness, discover opportunities
            and take the next step towards your dream job.
          </p>
        </div>

        <div className="ai-badge">
          <Sparkles size={17} />
          AI Powered Insights
        </div>
      </div>

      {/* Statistics Cards */}

      <div className="stats-grid">

        <div className="stat-card">
          <div className="stat-icon purple">
            <Target size={22} />
          </div>
          <p>Career Readiness</p>
          <h2>76%</h2>
          <span className="stat-positive">
            <TrendingUp size={14} /> +8% this month
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon blue">
            <Code2 size={22} />
          </div>
          <p>Skills Identified</p>
          <h2>12</h2>
          <span className="stat-subtitle">
            8 strong · 4 need improvement
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon green">
            <BriefcaseBusiness size={22} />
          </div>
          <p>Job Matches</p>
          <h2>18</h2>
          <span className="stat-subtitle">
            Opportunities based on your profile
          </span>
        </div>

        <div className="stat-card">
          <div className="stat-icon orange">
            <TrendingUp size={22} />
          </div>
          <p>Profile Improvement</p>
          <h2>+12%</h2>
          <span className="stat-positive">
            <TrendingUp size={14} /> Progress indicator
          </span>
        </div>

      </div>

      {/* Main Dashboard Content */}

      <div className="dashboard-grid">

        {/* Readiness Score */}

        <div className="dashboard-card readiness-card">

          <div className="card-heading">
            <div>
              <h3>Career Readiness Score</h3>
              <p>Your current placement preparation level</p>
            </div>
            <Target size={21} />
          </div>

          <div className="readiness-chart">

            <ResponsiveContainer width="100%" height={220}>
              <RadialBarChart
                innerRadius="75%"
                outerRadius="100%"
                data={readinessData}
                startAngle={90}
                endAngle={-270}
              >
                <RadialBar
                  dataKey="value"
                  cornerRadius={20}
                  background={{ fill: "#0b0b0a" }}
                />
              </RadialBarChart>
            </ResponsiveContainer>

            <div className="chart-center">
              <h2>76%</h2>
              <p>Readiness</p>
            </div>

          </div>

          <div className="readiness-message">
            <CheckCircle2 size={18} />
            <span>You're making good progress!</span>
          </div>

          <p className="card-description">
            Strengthen your technical skills to improve your
            overall career readiness.
          </p>

        </div>

        {/* Skills Overview */}

        <div className="dashboard-card skills-card">

          <div className="card-heading">
            <div>
              <h3>Skill Gap Overview</h3>
              <p>Your current skill assessment</p>
            </div>
            <Code2 size={21} />
          </div>

          <div className="skills-list">

            {skills.map((skill) => (
              <div className="skill-row" key={skill.name}>

                <div className="skill-name">
                  <span>{skill.name}</span>
                  <span className={`skill-status ${skill.color}`}>
                    {skill.level}
                  </span>
                </div>

                <div className="skill-progress">
                  <div
                    className={`skill-progress-fill ${skill.color}`}
                    style={{
                      width:
                        skill.color === "strong"
                          ? "90%"
                          : skill.color === "good"
                          ? "70%"
                          : "35%",
                    }}
                  />
                </div>

              </div>
            ))}

          </div>

          <a href="/career-readiness" className="text-link">
            View detailed skill analysis
            <ArrowUpRight size={16} />
          </a>

        </div>

      </div>

      {/* Bottom Section */}

      <div className="dashboard-grid bottom-grid">

        <div className="dashboard-card">

          <div className="card-heading">
            <div>
              <h3>Recommended Actions</h3>
              <p>Focus on these areas to improve your readiness</p>
            </div>
            <Sparkles size={21} />
          </div>

          <div className="action-item">
            <div className="action-icon">
              <Code2 size={19} />
            </div>
            <div>
              <h4>Improve Data Structures</h4>
              <p>Practice arrays, strings and problem solving.</p>
            </div>
            <Clock size={17} />
          </div>

          <div className="action-item">
            <div className="action-icon">
              <Target size={19} />
            </div>
            <div>
              <h4>Strengthen SQL Skills</h4>
              <p>Focus on joins, subqueries and queries.</p>
            </div>
            <Clock size={17} />
          </div>

          <div className="action-item">
            <div className="action-icon">
              <BriefcaseBusiness size={19} />
            </div>
            <div>
              <h4>Explore Job Opportunities</h4>
              <p>Discover roles matching your technical profile.</p>
            </div>
            <Clock size={17} />
          </div>

        </div>

        <div className="dashboard-card opportunity-card">

          <div className="opportunity-icon">
            <Sparkles size={25} />
          </div>

          <p className="opportunity-label">YOUR NEXT STEP</p>

          <h3>Discover opportunities that match your skills.</h3>

          <p>
            Explore AI-powered job recommendations with
            explanations of your compatibility.
          </p>

          <a href="/job-matching" className="opportunity-button">
            Explore Job Matches
            <ArrowUpRight size={17} />
          </a>

        </div>

      </div>

      <p className="dashboard-footer">
        TalentBridge AI · Intelligent Career & Placement Platform
      </p>

    </div>
  );
}

export default Dashboard;
