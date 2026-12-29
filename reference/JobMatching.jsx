import { useState } from "react";
import {
  BriefcaseBusiness,
  MapPin,
  Clock,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Search,
  SlidersHorizontal,
  Building2,
  Bookmark,
  BookmarkCheck,
  ChevronDown,
  ChevronUp,
  IndianRupee,
  X,
} from "lucide-react";

// Candidate profile skills (sample data)
const candidateSkills = [
  "Java",
  "Python",
  "React",
  "JavaScript",
  "HTML",
  "CSS",
  "Node.js",
  "Express.js",
  "MySQL",
  "MongoDB",
  "Git",
  "AWS",
];

// Sample job listings
const jobs = [
  {
    id: 1,
    title: "Graduate Software Engineer",
    company: "Example Technology Company",
    location: "Bangalore",
    workMode: "Hybrid",
    experience: "0–1 years",
    salary: "5–8 LPA",
    employment: "Full-time",
    category: "Software Development",
    posted: "2 days ago",
    requiredSkills: [
      "Java",
      "OOP",
      "SQL",
      "Data Structures",
      "Git",
    ],
    description:
      "Join the engineering team to develop, maintain and improve enterprise software applications. Work with experienced developers and participate in the complete software development lifecycle.",
    responsibilities: [
      "Develop and maintain software applications.",
      "Write clean and maintainable code.",
      "Participate in code reviews and debugging.",
      "Collaborate with cross-functional engineering teams.",
    ],
    preferredSkills: ["Spring Boot", "REST APIs"],
  },
  {
    id: 2,
    title: "Junior Frontend Developer",
    company: "Example Digital Solutions",
    location: "Bangalore",
    workMode: "On-site",
    experience: "0–2 years",
    salary: "4–7 LPA",
    employment: "Full-time",
    category: "Frontend",
    posted: "1 day ago",
    requiredSkills: [
      "React",
      "JavaScript",
      "HTML",
      "CSS",
      "REST APIs",
    ],
    description:
      "Build responsive web applications and interactive user interfaces. Work closely with designers and backend developers to deliver quality digital products.",
    responsibilities: [
      "Develop reusable React components.",
      "Implement responsive user interfaces.",
      "Integrate frontend applications with APIs.",
      "Identify and resolve UI issues.",
    ],
    preferredSkills: ["TypeScript", "Next.js"],
  },
  {
    id: 3,
    title: "Python Developer Trainee",
    company: "Example Cloud Technologies",
    location: "Hyderabad",
    workMode: "Hybrid",
    experience: "Fresher",
    salary: "4–6 LPA",
    employment: "Full-time",
    category: "Backend",
    posted: "3 days ago",
    requiredSkills: [
      "Python",
      "SQL",
      "REST APIs",
      "Git",
    ],
    description:
      "Work on backend application development using Python. The role involves API development, database operations and application testing.",
    responsibilities: [
      "Develop Python-based applications.",
      "Build and integrate REST APIs.",
      "Work with relational databases.",
      "Debug and test application functionality.",
    ],
    preferredSkills: ["Django", "FastAPI"],
  },
  {
    id: 4,
    title: "Full Stack Developer Intern",
    company: "Example Product Labs",
    location: "Mysore",
    workMode: "On-site",
    experience: "Fresher",
    salary: "3–5 LPA",
    employment: "Internship",
    category: "Full Stack",
    posted: "5 days ago",
    requiredSkills: [
      "React",
      "Node.js",
      "JavaScript",
      "MongoDB",
      "REST APIs",
    ],
    description:
      "Contribute to full-stack application development using modern JavaScript technologies. Work on frontend components, backend services and database integration.",
    responsibilities: [
      "Develop frontend features using React.",
      "Build backend APIs using Node.js.",
      "Integrate MongoDB databases.",
      "Collaborate with the development team.",
    ],
    preferredSkills: ["Express.js", "AWS"],
  },
];

// SKILL MATCHING LOGIC

function calculateMatch(requiredSkills) {
  const matched = requiredSkills.filter((skill) =>
    candidateSkills.some(
      (candidateSkill) =>
        candidateSkill.toLowerCase() === skill.toLowerCase()
    )
  );

  const missing = requiredSkills.filter(
    (skill) => !matched.includes(skill)
  );

  const percentage = Math.round(
    (matched.length / requiredSkills.length) * 100
  );

  let matchLevel = "Needs Improvement";

  if (percentage >= 80) {
    matchLevel = "Strong Match";
  } else if (percentage >= 60) {
    matchLevel = "Moderate Match";
  }

  return {
    matched,
    missing,
    percentage,
    matchLevel,
    totalSkills: requiredSkills.length,
  };
}

function JobMatching() {
  const [searchTerm, setSearchTerm] = useState("");
  const [category, setCategory] = useState("All");
  const [location, setLocation] = useState("All");
  const [sortBy, setSortBy] = useState("match");
  const [savedJobs, setSavedJobs] = useState([]);
  const [expandedJob, setExpandedJob] = useState(null);
  const [showSavedOnly, setShowSavedOnly] = useState(false);

  const categories = [
    "All",
    "Software Development",
    "Frontend",
    "Backend",
    "Full Stack",
  ];

  const locations = [
    "All",
    "Bangalore",
    "Mysore",
    "Hyderabad",
  ];

  // SAVE JOB

  const toggleSave = (id) => {
    setSavedJobs((previous) =>
      previous.includes(id)
        ? previous.filter((jobId) => jobId !== id)
        : [...previous, id]
    );
  };

  // SEARCH AND FILTER

  const filteredJobs = jobs
    .filter((job) => {
      const search = searchTerm.toLowerCase();

      const matchesSearch =
        job.title.toLowerCase().includes(search) ||
        job.company.toLowerCase().includes(search) ||
        job.location.toLowerCase().includes(search) ||
        job.requiredSkills.some((skill) =>
          skill.toLowerCase().includes(search)
        );

      const matchesCategory =
        category === "All" || job.category === category;

      const matchesLocation =
        location === "All" || job.location === location;

      const matchesSaved =
        !showSavedOnly || savedJobs.includes(job.id);

      return (
        matchesSearch &&
        matchesCategory &&
        matchesLocation &&
        matchesSaved
      );
    })
    .sort((a, b) => {
      if (sortBy === "match") {
        return (
          calculateMatch(b.requiredSkills).percentage -
          calculateMatch(a.requiredSkills).percentage
        );
      }

      if (sortBy === "salary") {
        return b.salary.localeCompare(a.salary);
      }

      return 0;
    });

  return (
    <div className="matching-page">

      {/* HEADER */}

      <div className="matching-heading">
        <div>
          <p className="welcome-label">
            INTELLIGENT JOB DISCOVERY
          </p>

          <h1>Find Opportunities That Match You</h1>

          <p>
            Discover relevant jobs based on your skills
            and career profile.
          </p>
        </div>

        <div className="ai-badge">
          <Sparkles size={17} />
          AI-Powered Recommendations
        </div>
      </div>

      {/* PROFILE SUMMARY */}

      <div className="dashboard-card profile-match-card">

        <div className="profile-match-icon">
          <Sparkles size={23} />
        </div>

        <div className="profile-match-content">
          <h3>Your profile is ready for matching</h3>

          <p>
            Recommendations are compared against your{" "}
            {candidateSkills.length} listed technical skills.
          </p>
        </div>

        <div className="profile-match-count">
          <h2>{savedJobs.length}</h2>
          <span>Saved Jobs</span>
        </div>

      </div>

      {/* SEARCH */}

      <div className="dashboard-card job-search-card">

        <div className="job-search-box">

          <Search size={19} />

          <input
            type="text"
            placeholder="Search job titles, companies or skills..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />

          {searchTerm && (
            <button
              onClick={() => setSearchTerm("")}
              className="clear-search"
              aria-label="Clear search"
            >
              <X size={17} />
            </button>
          )}

        </div>

        {/* FILTERS */}

        <div className="real-job-filters">

          <div className="filter-label">
            <SlidersHorizontal size={17} />
            Filters
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            {categories.map((item) => (
              <option key={item} value={item}>
                {item === "All" ? "All Categories" : item}
              </option>
            ))}
          </select>

          <select
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          >
            {locations.map((item) => (
              <option key={item} value={item}>
                {item === "All" ? "All Locations" : item}
              </option>
            ))}
          </select>

          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
          >
            <option value="match">Best Match</option>
            <option value="salary">Salary</option>
          </select>

          <button
            className={
              showSavedOnly
                ? "saved-filter active"
                : "saved-filter"
            }
            onClick={() => setShowSavedOnly(!showSavedOnly)}
          >
            <Bookmark size={15} />
            Saved Jobs
          </button>

        </div>

      </div>

      {/* RESULTS HEADING */}

      <div className="job-results-heading">

        <div>
          <h2>
            {showSavedOnly
              ? "Your Saved Jobs"
              : "Recommended Opportunities"}
          </h2>

          <p>
            {filteredJobs.length} opportunities found
          </p>
        </div>

        <span>
          <Sparkles size={15} />
          Ranked by skill compatibility
        </span>

      </div>

      {/* JOB LIST */}

      <div className="job-list">

        {filteredJobs.length > 0 ? (

          filteredJobs.map((job) => {

            const result = calculateMatch(job.requiredSkills);

            const isSaved = savedJobs.includes(job.id);

            const isExpanded = expandedJob === job.id;

            return (

              <div
                className="dashboard-card realistic-job-card"
                key={job.id}
              >

                {/* JOB HEADER */}

                <div className="real-job-header">

                  <div className="real-company-icon">
                    <Building2 size={25} />
                  </div>

                  <div className="real-job-title">

                    <h3>{job.title}</h3>

                    <p>{job.company}</p>

                    <div className="real-job-meta">

                      <span>
                        <MapPin size={14} />
                        {job.location}
                      </span>

                      <span>
                        <BriefcaseBusiness size={14} />
                        {job.experience}
                      </span>

                      <span>
                        <Clock size={14} />
                        {job.posted}
                      </span>

                    </div>

                  </div>

                  <button
                    className="save-job-button"
                    onClick={() => toggleSave(job.id)}
                    aria-label={
                      isSaved ? "Unsave job" : "Save job"
                    }
                  >
                    {isSaved
                      ? <BookmarkCheck size={20} />
                      : <Bookmark size={20} />
                    }
                  </button>

                </div>

                {/* JOB TAGS */}

                <div className="real-job-tags">
                  <span>{job.workMode}</span>
                  <span>{job.employment}</span>
                  <span>{job.category}</span>
                </div>

                {/* SALARY */}

                <div className="real-job-salary">

                  <IndianRupee size={16} />

                  <strong>{job.salary}</strong>

                  <span>Annual compensation</span>

                </div>

                {/* COMPATIBILITY */}

                <div className="real-match-section">

                  <div className="real-match-heading">

                    <div>
                      <Sparkles size={17} />
                      <strong>Skill Compatibility</strong>
                    </div>

                    <h3>{result.percentage}%</h3>

                  </div>

                  <div className="compatibility-bar">
                    <div
                      className="compatibility-progress"
                      style={{
                        width: `${result.percentage}%`,
                      }}
                    />
                  </div>

                  <p>
                    {result.matched.length} of{" "}
                    {result.totalSkills} required skills
                    match your profile.
                  </p>

                </div>

                {/* MATCHED SKILLS */}

                <div className="real-skills-section">

                  <h4>
                    <CheckCircle2 size={15} />
                    Matching Skills
                  </h4>

                  <div className="skill-tags">

                    {result.matched.map((skill) => (
                      <span
                        className="matched-tag"
                        key={skill}
                      >
                        {skill}
                      </span>
                    ))}

                  </div>

                </div>

                {/* MISSING SKILLS */}

                <div className="real-skills-section">

                  <h4>
                    <AlertCircle size={15} />
                    Skills to Develop
                  </h4>

                  <div className="skill-tags">

                    {result.missing.map((skill) => (
                      <span
                        className="missing-tag"
                        key={skill}
                      >
                        {skill}
                      </span>
                    ))}

                  </div>

                </div>

                {/* EXPLAINABLE AI */}

                {isExpanded && (

                  <div className="explainability-section">

                    <h4>
                      <Sparkles size={16} />
                      Why You Received This Score
                    </h4>

                    <div className="explainability-summary">

                      <div>
                        <strong>{result.matched.length}</strong>
                        <span>Matched</span>
                      </div>

                      <div>
                        <strong>{result.missing.length}</strong>
                        <span>Missing</span>
                      </div>

                      <div>
                        <strong>{result.totalSkills}</strong>
                        <span>Total Required</span>
                      </div>

                    </div>

                    <div className="skill-breakdown-list">

                      {job.requiredSkills.map((skill) => {

                        const isMatched =
                          result.matched.includes(skill);

                        return (

                          <div
                            className="breakdown-item"
                            key={skill}
                          >

                            <span>{skill}</span>

                            {isMatched ? (

                              <span className="breakdown-matched">
                                <CheckCircle2 size={14} />
                                Matched
                              </span>

                            ) : (

                              <span className="breakdown-missing">
                                <AlertCircle size={14} />
                                Missing
                              </span>

                            )}

                          </div>

                        );

                      })}

                    </div>

                    <div className="match-level">
                      <span>Overall Assessment</span>
                      <strong>{result.matchLevel}</strong>
                    </div>

                  </div>

                )}

                {/* JOB DESCRIPTION */}

                {isExpanded && (

                  <div className="real-job-description">

                    <h4>About the Role</h4>

                    <p>{job.description}</p>

                    <h4>Key Responsibilities</h4>

                    <ul>
                      {job.responsibilities.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>

                    <h4>Preferred Skills</h4>

                    <div className="skill-tags">
                      {job.preferredSkills.map((skill) => (
                        <span
                          className="missing-tag"
                          key={skill}
                        >
                          {skill}
                        </span>
                      ))}
                    </div>

                  </div>

                )}

                {/* FOOTER */}

                <div className="real-job-footer">

                  <span className="demo-listing-label">
                    Sample listing · Demo data
                  </span>

                  <button
                    className="job-details-btn"
                    onClick={() =>
                      setExpandedJob(
                        isExpanded ? null : job.id
                      )
                    }
                  >
                    {isExpanded ? "Show Less" : "View Details"}

                    {isExpanded
                      ? <ChevronUp size={16} />
                      : <ChevronDown size={16} />
                    }

                  </button>

                </div>

              </div>

            );

          })

        ) : (

          <div className="dashboard-card no-jobs">

            <Search size={30} />

            <h3>No matching opportunities found</h3>

            <p>
              Try changing your search or filters.
            </p>

            <button
              onClick={() => {
                setSearchTerm("");
                setCategory("All");
                setLocation("All");
                setShowSavedOnly(false);
              }}
            >
              Clear All Filters
            </button>

          </div>

        )}

      </div>

      <p className="dashboard-footer">
        TalentBridge AI · Explainable Candidate Matching
      </p>

    </div>
  );
}

export default JobMatching;
