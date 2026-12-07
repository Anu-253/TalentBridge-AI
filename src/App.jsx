
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Welcome from "./pages/Welcome";
import CandidateLogin from "./pages/CandidateLogin";
import RecruiterLogin from "./pages/RecruiterLogin";
import RecruiterDashboard from "./pages/RecruiterDashboard";

import CandidateLayout from "./layouts/CandidateLayout";

import Dashboard from "./pages/Dashboard";
import CareerReadiness from "./pages/CareerReadiness";
import JobMatching from "./pages/JobMatching";
import ResumeSimulator from "./pages/ResumeSimulator";

import "./App.css";

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* Common Welcome Page */}
        <Route path="/" element={<Welcome />} />

        {/* Candidate Login */}
        <Route
          path="/candidate/login"
          element={<CandidateLogin />}
        />

        {/* Recruiter Login */}
        <Route
          path="/recruiter/login"
          element={<RecruiterLogin />}
        />

        {/* Recruiter Dashboard */}
        <Route
          path="/recruiter/dashboard"
          element={<RecruiterDashboard />}
        />

        {/* Candidate Portal */}
        <Route path="/candidate" element={<CandidateLayout />}>
          <Route
            index
            element={<Navigate to="dashboard" replace />}
          />

          <Route
            path="dashboard"
            element={<Dashboard />}
          />

          <Route
            path="career-readiness"
            element={<CareerReadiness />}
          />

          <Route
            path="job-matching"
            element={<JobMatching />}
          />

          <Route
            path="resume-simulator"
            element={<ResumeSimulator />}
          />
        </Route>

        {/* Old Dashboard URL Redirect */}
        <Route
          path="/dashboard"
          element={<Navigate to="/candidate/dashboard" replace />}
        />

        {/* Unknown URLs */}
        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;
