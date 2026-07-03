# LangGraph definition (planner, router, observer)
from langgraph.graph import StateGraph, END

from app.agent.state import AgentState
from app.core.retry import with_retry
from app.agent.tools.skill_matcher import match_skills
from app.agent.tools.ats_scorer import score_ats
from app.agent.tools.bullet_improver import improve_bullets
from app.agent.tools.report_generator import generate_report


@with_retry(max_retries=1)
def skill_match_node(state: AgentState) -> AgentState:
    result = match_skills(state["resume_text"], state["jd_text"])
    state["matched_skills"] = result["matched_skills"]
    state["missing_skills"] = result["missing_skills"]
    state["skill_match_pct"] = result["skill_match_pct"]
    return state


@with_retry(max_retries=1)
def ats_node(state: AgentState) -> AgentState:
    result = score_ats(state["resume_text"], state.get("jd_text", ""))
    state["ats_score"] = result["ats_score"]
    state["ats_issues"] = result["issues"]
    return state


@with_retry(max_retries=1)
def bullet_improver_node(state: AgentState) -> AgentState:
    state["weak_bullets"] = improve_bullets(state["resume_text"])
    return state


@with_retry(max_retries=1)
def report_node(state: AgentState) -> AgentState:
    state["report"] = generate_report(state)
    return state


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("skill_match", skill_match_node)
    graph.add_node("ats_scoring", ats_node)
    graph.add_node("bullet_improve", bullet_improver_node)
    graph.add_node("generate_report", report_node)

    graph.set_entry_point("skill_match")
    graph.add_edge("skill_match", "ats_scoring")
    graph.add_edge("ats_scoring", "bullet_improve")
    graph.add_edge("bullet_improve", "generate_report")
    graph.add_edge("generate_report", END)

    return graph.compile()