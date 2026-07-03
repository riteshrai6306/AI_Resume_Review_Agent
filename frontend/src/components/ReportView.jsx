export default function ReportView({ report }) {
  if (!report) return null;

  return (
    <div className="report-view">
      <div className="report-header">
        <h2>Review Report</h2>
        <span className="session-id">{report.session_id.slice(0, 8)}...</span>
      </div>

      <div className="score-row">
        <ScoreCard label="Overall Score" value={report.overall_score} />
        <ScoreCard label="ATS Score" value={report.ats_score} />
        <ScoreCard label="Skill Match" value={`${report.skill_match_pct}%`} />
      </div>

      <div className="report-section">
        <h3>Summary</h3>
        <p>{report.summary}</p>
      </div>

      <div className="report-section">
        <h3>Matched Skills</h3>
        <ul className="tag-list matched">
          {report.matched_skills.map((s) => <li key={s}>{s}</li>)}
        </ul>
      </div>

      <div className="report-section">
        <h3>Missing Skills</h3>
        <ul className="tag-list missing">
          {report.missing_skills.map((s) => <li key={s}>{s}</li>)}
        </ul>
      </div>

      <div className="report-section">
        <h3>Bullet Improvements</h3>
        {report.weak_bullets.map((b, i) => (
          <div key={i} className="bullet-pair">
            <p className="bullet-original">{b.original}</p>
            <p className="bullet-improved">{b.improved}</p>
          </div>
        ))}
      </div>

      <div className="report-section">
        <h3>Suggestions</h3>
        <ul className="suggestion-list">
          {report.suggestions.map((s, i) => <li key={i}>{s}</li>)}
        </ul>
      </div>
    </div>
  );
}

function ScoreCard({ label, value }) {
  return (
    <div className="score-card">
      <div className="score-value">{value}</div>
      <div className="score-label">{label}</div>
    </div>
  );
}