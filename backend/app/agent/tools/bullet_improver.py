from pydantic import BaseModel, Field
from typing import List

from app.core.llm import get_llm_provider


class BulletImprovement(BaseModel):
    original: str
    improved: str
    has_metrics: bool = Field(..., description="True if original bullet already contained numbers/metrics")


class BulletImprovementOutput(BaseModel):
    improvements: List[BulletImprovement]


def improve_bullets(resume_text: str) -> list[dict]:
    llm = get_llm_provider().get_client()
    structured_llm = llm.with_structured_output(BulletImprovementOutput)

    prompt = f"""You are a professional resume editor. Find up to 5 weak bullet points and rewrite them.

STRICT RULES:
1. If original has NO numbers/percentages → improve verb strength and clarity ONLY. Do NOT add any metric, percentage, or number that wasn't there. Set has_metrics: false.
2. If original ALREADY HAS numbers → restructure using those existing numbers only, never add new ones. Set has_metrics: true.
3. Never invent company names, team sizes, timeframes, or dollar amounts.
4. Start every improved bullet with a strong past-tense action verb.
5. Stay grounded in what the original actually says — no embellishment.

RESUME:
{resume_text[:4000]}
"""

    result: BulletImprovementOutput = structured_llm.invoke(prompt)
    return [{"original": b.original, "improved": b.improved} for b in result.improvements]