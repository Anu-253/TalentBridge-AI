import { useState, useEffect } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import {
  LayoutDashboard,
  Brain,
  BriefcaseBusiness,
  FileText,
  Bell,
  Sun,
  Moon,
  LogOut,
} from "lucide-react";
import Logo from "../Logo";

function CandidateLayout() {
  const navigate = useNavigate();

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

  const handleLogout = () => {
    navigate("/");
  };

  const navItems = [
    {
      to: "/candidate/dashboard",
      label: "Dashboard",
      icon: LayoutDashboard,
    },
    {
      to: "/candidate/career-readiness",
      label: "Career Readiness",
      icon: Brain,
    },
    {
      to: "/candidate/job-matching",
      label: "AI Job Matching",
      icon: BriefcaseBusiness,
    },
    {
      to: "/candidate/resume-simulator",
      label: "Resume Simulator",
      icon: FileText,
    },
  ];

  return (
    <div className="app-container">

      {/* HEADER */}

      <header className="main-header">

        <div
          className="logo"
          onClick={() => navigate("/candidate/dashboard")}
          style={{ cursor: "pointer" }}
        >
          <Logo />

          <span>
            TalentBridge<span className="logo-ai"> AI</span>
          </span>
        </div>

        {/* NAVIGATION */}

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

        {/* PROFILE ACTIONS */}

        <div className="header-profile">

          <button
            className="theme-toggle"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
          >
            {darkMode ? <Sun size={19} /> : <Moon size={19} />}
          </button>

          <button
            className="notification-button"
            aria-label="Notifications"
          >
            <Bell size={19} />
          </button>

          <div className="profile-avatar">S</div>

          <button
            className="logout-button"
            onClick={handleLogout}
            title="Logout"
          >
            <LogOut size={18} />
          </button>

        </div>

      </header>

      {/* PAGE CONTENT */}

      <main className="main-content">

        <section className="page-content">
          <Outlet />
        </section>

      </main>

    </div>
  );
}

export default CandidateLayout;
