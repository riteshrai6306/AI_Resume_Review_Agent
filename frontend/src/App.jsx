import { useState } from "react";
import UploadForm from "./components/UploadForm";
import ReportView from "./components/ReportView";
import { reviewResume } from "./api";
import "./App.css";

function App() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (resumeFile, jobDescription) => {
    setLoading(true);
    setError(null);
    setReport(null);
    try {
      const data = await reviewResume(resumeFile, jobDescription);
      if (data.success) setReport(data.report);
      else setError(data.error || "Something went wrong.");
    } catch (err) {
      setError(err.response?.data?.detail || err.message || "Request failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <header className="header">
        <div className="header-icon">⚡</div>
        <span className="header-title">ResumeAI</span>
        <span className="header-badge">Beta</span>
      </header>

      <div className="app">
        <div className="hero">
          <h1>Review your resume<br />with AI precision.</h1>
          <p>Upload your resume and paste a job description.<br />Get an instant, production-grade analysis.</p>
        </div>

        <UploadForm onSubmit={handleSubmit} loading={loading} />
        {error && <div className="error-banner">{error}</div>}
        <ReportView report={report} />
      </div>
    </>
  );
}

export default App;