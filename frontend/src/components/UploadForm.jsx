import { useState } from "react";

export default function UploadForm({ onSubmit, loading }) {
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescription, setJobDescription] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!resumeFile || !jobDescription.trim()) {
      alert("Please upload a resume and paste the job description.");
      return;
    }
    onSubmit(resumeFile, jobDescription);
  };

  return (
    <form onSubmit={handleSubmit} className="upload-form">
      <div className="form-group">
        <span className="form-label">Resume</span>
        <div className="file-upload-area">
          <input type="file" accept=".pdf,.docx"
            onChange={(e) => setResumeFile(e.target.files[0])} />
          <div className="file-upload-icon">📄</div>
          <div className="file-upload-text">
            <span>Click to upload</span> or drag and drop
          </div>
          <div className="file-hint">PDF or DOCX · Max 5MB</div>
          {resumeFile && <div className="file-selected">✓ {resumeFile.name}</div>}
        </div>
      </div>

      <div className="form-group">
        <span className="form-label">Job Description</span>
        <textarea
          value={jobDescription}
          onChange={(e) => setJobDescription(e.target.value)}
          placeholder="Paste the full job description here..."
        />
      </div>

      <button type="submit" className="submit-btn" disabled={loading}>
        {loading ? "Analyzing your resume..." : "Analyze Resume →"}
      </button>
      {loading && <p className="loading-hint">This may take 20–30 seconds</p>}
    </form>
  );
}