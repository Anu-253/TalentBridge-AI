import { useState, useEffect } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard,
  Brain,
  BriefcaseBusiness,
  FileText,
  Bell,
  Sparkles,
  Sun,
  Moon,
} from "lucide-react";

function CandidateLayout() {

  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem("theme") !== "light";
  });

  useEffect(() => {
    document.body.classList.toggle("light-mode", !darkMode);
    localStorage.setItem("theme", darkMode ? "dark" : "light");
  }, [darkMode]);

  const toggleTheme = () => {
    setDarkMode((prev) => !prev);
  };

  const navItems = [
    {
      to: "/dashboard",
      label: "Dashboard",
      icon: LayoutDashboard,
    },
    {
      to: "/career-readiness",
      label: "Career Readiness",
      icon: Brain,
    },
    {
      to: "/job-matching",
      label: "AI Job Matching",
      icon: BriefcaseBusiness,
    },
    {
      to: "/resume-simulator",
      label: "Resume Simulator",
      icon: FileText,
    },
  ];

  return (
    <div className="app-container">

      <header className="main-header">

        <div className="logo">
          <Sparkles size={23} />
          <span>
            TalentBridge<span className="logo-ai"> AI</span>
          </span>
        </div>

        <nav className="main-nav">
          {navItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  isActive ? "nav-item active" : "nav-item"
                }
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="header-profile">

          <button
            className="theme-toggle"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
          >
            {darkMode ? <Sun size={19} /> : <Moon size={19} />}
          </button>

          <button className="notification-button" aria-label="Notifications">
            <Bell size={19} />
          </button>

          <div className="profile-avatar">S</div>

        </div>

      </header>

      <main className="main-content">

        <section className="page-content">
          <Outlet />
        </section>

      </main>

    </div>
  );
}

export default CandidateLayout;