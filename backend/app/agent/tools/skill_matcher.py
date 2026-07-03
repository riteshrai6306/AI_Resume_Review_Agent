#to match the skills
from pydantic import BaseModel, Field
from typing import List

from app.core.llm import get_llm_provider


class SkillMatchOutput(BaseModel):
    matched_skills: List[str] = Field(..., description="Skills present in both resume and JD")
    missing_skills: List[str] = Field(..., description="Skills in JD but missing from resume")
    skill_match_pct: float = Field(..., description="0-100 match percentage")


def match_skills(resume_text: str, jd_text: str) -> dict:
    llm = get_llm_provider().get_client()
    structured_llm = llm.with_structured_output(SkillMatchOutput)

    prompt = f"""Compare this resume against the job description.
Identify matched skills, missing skills, and an overall match percentage.

RESUME:
{resume_text[:4000]}

JOB DESCRIPTION:
{jd_text[:2000]}
"""

    result: SkillMatchOutput = structured_llm.invoke(prompt)
    return result.model_dump()