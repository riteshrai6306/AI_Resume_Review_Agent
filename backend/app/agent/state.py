 # Agent state (TypedDict)
from typing import TypedDict, List, Optional


class AgentState(TypedDict, total=False):
    # inputs
    session_id: str
    resume_text: str
    jd_text: str

    # intermediate results (filled in by tool nodes)
    matched_skills: List[str]
    missing_skills: List[str]
    skill_match_pct: float
    ats_score: float
    ats_issues: List[str]
    weak_bullets: List[dict]

    # control flow
    errors: List[str]
    retry_count: int

    # final output
    report: dict