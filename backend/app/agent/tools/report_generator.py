from app.core.llm import get_llm_provider


def _compute_overall_score(ats_score: float, skill_match_pct: float) -> float:
    # weighted, transparent formula — not an LLM call.
    # ATS weighted slightly higher: a great resume that fails ATS parsing
    # never reaches a human, so parseability matters most.
    overall = (ats_score * 0.5) + (skill_match_pct * 0.5)
    return round(overall, 1)


def _generate_summary(state: dict) -> str:
    llm = get_llm_provider().get_client()
    prompt = f"""Write a 3-sentence executive summary of this resume review for the candidate.
ATS score: {state.get('ats_score')}/100
Skill match: {state.get('skill_match_pct')}%
Missing skills: {', '.join(state.get('missing_skills', [])) or 'none'}
Be direct and constructive, not generic.
"""
    response = llm.invoke(prompt)
    return response.content


def generate_report(state: dict) -> dict:
    overall_score = _compute_overall_score(
        state.get("ats_score", 0),
        state.get("skill_match_pct", 0),
    )

    suggestions = []
    if state.get("missing_skills"):
        suggestions.append(f"Consider adding evidence of: {', '.join(state['missing_skills'][:5])}")
    suggestions.extend(state.get("ats_issues", []))

    summary = _generate_summary(state)

    return {
        "session_id": state["session_id"],
        "overall_score": overall_score,
        "ats_score": state.get("ats_score", 0),
        "skill_match_pct": state.get("skill_match_pct", 0),
        "matched_skills": state.get("matched_skills", []),
        "missing_skills": state.get("missing_skills", []),
        "weak_bullets": state.get("weak_bullets", []),
        "suggestions": suggestions,
        "summary": summary,
    }