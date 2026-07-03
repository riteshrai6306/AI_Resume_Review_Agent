  # FastAPI app, routes
import uuid
import json
import logging

from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import init_db, get_db, ReviewSession
from app.models.schemas import ReviewResponse, ReviewReport
from app.agent.tools.resume_parser import parse_resume
from app.agent.tools.jd_parser import parse_jd
from app.agent.graph import build_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

app = FastAPI(title="Resume Review Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # React dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

agent_graph = build_graph()


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/review", response_model=ReviewResponse)
async def review_resume(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    session_id = str(uuid.uuid4())

    # --- validate ---
    file_bytes = await resume.read()
    if len(file_bytes) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(400, f"File too large (max {settings.MAX_UPLOAD_MB}MB)")

    try:
        resume_text = parse_resume(file_bytes, resume.filename)
        jd_text = parse_jd(job_description)
    except ValueError as e:
        return ReviewResponse(success=False, error=str(e))

    # --- invoke agent ---
    initial_state = {
        "session_id": session_id,
        "resume_text": resume_text,
        "jd_text": jd_text,
        "errors": [],
    }

    final_state = agent_graph.invoke(initial_state)

    if not final_state.get("report"):
        error_msg = "; ".join(final_state.get("errors", ["Unknown agent failure"]))
        return ReviewResponse(success=False, error=error_msg)

    report = ReviewReport(**final_state["report"])

    # --- persist ---
    db_record = ReviewSession(
        id=session_id,
        resume_filename=resume.filename,
        jd_text_snippet=jd_text[:500],
        overall_score=report.overall_score,
        ats_score=report.ats_score,
        skill_match_pct=report.skill_match_pct,
        report_json=json.dumps(report.model_dump()),
    )
    db.add(db_record)
    db.commit()

    return ReviewResponse(success=True, report=report)