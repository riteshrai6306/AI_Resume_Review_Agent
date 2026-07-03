 # SQLite/sql alchemy or postgree session/history storage
from sqlalchemy import create_engine, Column, String, Float, DateTime, Text
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime, timezone

from app.config import get_settings

settings = get_settings()

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ReviewSession(Base):
    __tablename__ = "review_sessions"

    id = Column(String, primary_key=True)             # uuid4 string
    resume_filename = Column(String)
    jd_text_snippet = Column(Text)
    overall_score = Column(Float, nullable=True)
    ats_score = Column(Float, nullable=True)
    skill_match_pct = Column(Float, nullable=True)
    report_json = Column(Text, nullable=True)          # full report, stored as JSON string
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields a session, always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()