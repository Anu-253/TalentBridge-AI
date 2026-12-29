import {
  Brain,
  Target,
  TrendingUp,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  BookOpen,
  ArrowRight,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

function CareerReadiness() {

  const skillData = [
    { skill: "Java", score: 90 },
    { skill: "React", score: 75 },
    { skill: "Python", score: 80 },
    { skill: "SQL", score: 55 },
    { skill: "DSA", score: 40 },
    { skill: "Communication", score: 85 },
  ];

  const strongSkills = [
    "Java",
    "Python",
    "React",
    "HTML & CSS",
    "Communication",
  ];

  const missingSkills = [
    "Advanced DSA",
    "System Design",
    "SQL Optimization",
    "Cloud Computing",
  ];

  const recommendations = [
    {
      title: "Improve Data Structures & Algorithms",
      description:
        "Practice arrays, strings, linked lists and problem-solving patterns.",
      priority: "High Priority",
      duration: "3 weeks",
    },
    {
      title: "Strengthen SQL Knowledge",
      description:
        "Learn joins, subqueries, aggregate functions and query optimization.",
      priority: "Medium Priority",
      duration: "2 weeks",
    },
    {
      title: "Explore Cloud Computing",
      description:
        "Understand cloud fundamentals, AWS services and deployment.",
      priority: "Medium Priority",
      duration: "2 weeks",
    },
  ];

  return (
    <div className="career-page">

      {/* Heading */}

      <div className="career-heading">
        <div>
          <p className="welcome-label">AI CAREER INTELLIGENCE</p>
          <h1>Career Readiness Analysis</h1>
          <p>
            Understand your strengths, identify skill gaps and
            improve your placement preparation.
          </p>
        </div>

        <div className="ai-badge">
          <Sparkles size={17} />
          AI Assessment
        </div>
      </div>

      {/* Readiness Overview */}

      <div className="career-overview">

        <div className="career-score-card">

          <div className="career-score-header">
            <div>
              <h3>Overall Readiness Score</h3>
              <p>Your estimated career readiness</p>
            </div>

            <Target size={23} />
          </div>

          <div className="career-score">
            <h1>76<span>%</span></h1>
            <span className="score-status">
              Good Progress
            </span>
          </div>

          <div className="score-progress">
            <div style={{ width: "76%" }}></div>
          </div>

          <p className="score-description">
            You have a good foundation. Strengthening your
            problem-solving and technical skills can improve
            your readiness further.
          </p>

        </div>

        <div className="career-mini-card">
          <div className="stat-icon green">
            <CheckCircle2 size={22} />
          </div>

          <h2>8</h2>
          <p>Skills Demonstrated</p>
          <span>Identified strengths</span>
        </div>

        <div className="career-mini-card">
          <div className="stat-icon orange">
            <AlertCircle size={22} />
          </div>

          <h2>4</h2>
          <p>Skills to Improve</p>
          <span>Potential skill gaps</span>
        </div>

      </div>

      {/* Skill Analysis */}

      <div className="career-content-grid">

        <div className="dashboard-card career-chart-card">

          <div className="card-heading">
            <div>
              <h3>Technical Skill Analysis</h3>
              <p>Estimated proficiency across different skills</p>
            </div>

            <Brain size={21} />
          </div>

          <ResponsiveContainer width="100%" height={310}>
            <BarChart
              data={skillData}
              layout="vertical"
              margin={{ left: 15, right: 25 }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                horizontal={false}
              />

              <XAxis
                type="number"
                domain={[0, 100]}
              />

              <YAxis
                dataKey="skill"
                type="category"
                width={105}
                tick={{ fontSize: 11 }}
              />

              <Tooltip />

              <Bar
                dataKey="score"
                fill="#0b0b0a"
                radius={[0, 8, 8, 0]}
                barSize={17}
              />

            </BarChart>
          </ResponsiveContainer>

        </div>

        {/* Skill Distribution */}

        <div className="dashboard-card">

          <div className="card-heading">
            <div>
              <h3>Your Skill Inventory</h3>
              <p>Existing strengths and improvement areas</p>
            </div>

            <TrendingUp size={21} />
          </div>

          <div className="inventory-section">

            <h4>
              <CheckCircle2 size={17} />
              Existing Skills
            </h4>

            <div className="skill-tags">
              {strongSkills.map((skill) => (
                <span className="existing-tag" key={skill}>
                  {skill}
                </span>
              ))}
            </div>

          </div>

          <div className="inventory-section">

            <h4>
              <AlertCircle size={17} />
              Skills to Improve
            </h4>

            <div className="skill-tags">
              {missingSkills.map((skill) => (
                <span className="missing-tag" key={skill}>
                  {skill}
                </span>
              ))}
            </div>

          </div>

        </div>

      </div>

      {/* Recommendations */}

      <div className="dashboard-card recommendations-card">

        <div className="card-heading">
          <div>
            <h3>Personalised Improvement Roadmap</h3>
            <p>
              Recommended actions based on your identified skill gaps
            </p>
          </div>

          <Sparkles size={22} />
        </div>

        <div className="recommendation-list">

          {recommendations.map((item, index) => (

            <div className="recommendation-item" key={index}>

              <div className="recommendation-number">
                {index + 1}
              </div>

              <div className="recommendation-details">
                <h4>{item.title}</h4>
                <p>{item.description}</p>

                <div className="recommendation-meta">
                  <span>{item.priority}</span>
                  <span>
                    <BookOpen size={13} />
                    {item.duration}
                  </span>
                </div>
              </div>

              <ArrowRight size={19} className="recommendation-arrow" />

            </div>

          ))}

        </div>

      </div>

      {/* Report Section */}

      <div className="career-report">

        <div>
          <Sparkles size={24} />

          <div>
            <h3>Your Career Development Report</h3>
            <p>
              Review your strengths, skill gaps and recommended
              improvement areas.
            </p>
          </div>
        </div>

        <button
          className="report-button"
          onClick={() => window.print()}
        >
          View / Print Report
          <ArrowRight size={16} />
        </button>

      </div>

      <p className="dashboard-footer">
        TalentBridge AI · AI Career Readiness Assessment
      </p>

    </div>
  );
}

export default CareerReadiness;
