import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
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
        <Route path="/" element={<CandidateLayout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="career-readiness" element={<CareerReadiness />} />
          <Route path="job-matching" element={<JobMatching />} />
          <Route path="resume-simulator" element={<ResumeSimulator />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;