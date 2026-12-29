function RecruiterDashboard() {
  return (
    <div style={{ width: "100%", height: "100vh", overflow: "hidden" }}>
      <iframe
        src="/recruiter/index.html"
        title="TalentBridge AI Recruiter Portal"
        style={{
          width: "100%",
          height: "100%",
          border: "none",
        }}
      />
    </div>
  );
}

export default RecruiterDashboard;
