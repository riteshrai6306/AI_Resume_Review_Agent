# Pydantic request/response models
from pydantic import BaseModel, Field
from typing import List, Optional


class ReviewRequest(BaseModel):
    job_description: str = Field(..., description="Raw JD text pasted by user")


class SkillMatch(BaseModel):
    matched_skills: List[str]
    missing_skills: List[str]
    skill_match_pct: float


class ATSResult(BaseModel):
    ats_score: float
    issues: List[str]


class BulletImprovement(BaseModel):
    original: str
    improved: str


class ReviewReport(BaseModel):
    session_id: str
    overall_score: float
    ats_score: float
    skill_match_pct: float
    matched_skills: List[str]
    missing_skills: List[str]
    weak_bullets: List[BulletImprovement]
    suggestions: List[str]
    summary: str


class ReviewResponse(BaseModel):
    success: bool
    report: Optional[ReviewReport] = None
    error: Optional[str] = None