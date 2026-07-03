# AI Resume Review Agent

A production-grade agentic AI application that reviews resumes against job descriptions using a multi-tool LangGraph pipeline. Built as a full-stack project covering backend, frontend, containerization, and AWS deployment.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Backend](#backend)
6. [Frontend](#frontend)
7. [Docker](#docker)
8. [AWS EC2 Deployment](#aws-ec2-deployment)
9. [Environment Variables](#environment-variables)
10. [API Reference](#api-reference)
11. [Design Decisions & Tradeoffs](#design-decisions--tradeoffs)
12. [Known Limitations & Future Work](#known-limitations--future-work)

---

## Project Overview

Users upload a resume (PDF or DOCX) and paste a job description. The system runs an agentic pipeline that produces:

- ATS score (0–88) with specific formatting and keyword issues
- Skill match percentage against the JD
- Matched and missing skills
- Improved bullet point suggestions (no hallucinated metrics)
- Executive summary and actionable suggestions

---

## Architecture

```
User (Browser)
     │
     ▼
React Frontend (Vite)
     │  POST /review (multipart/form-data)
     ▼
FastAPI Backend
     │
     ├── Resume Parser (PyMuPDF / python-docx)
     ├── JD Parser (text validation)
     │
     └── LangGraph Agent
           │
           ├── Node 1: Skill Matcher       (LLM — structured output)
           ├── Node 2: ATS Scorer          (rule-based, no LLM)
           ├── Node 3: Bullet Improver     (LLM — structured output)
           └── Node 4: Report Generator   (formula + LLM summary)
                 │
                 ▼
           PostgreSQL (SQLite locally)
```

Each node is wrapped with a generic `@with_retry(max_retries=1)` decorator that catches failures, logs them into `state["errors"]`, and continues the pipeline instead of crashing — so partial reports are still returned if one tool fails.

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Backend | FastAPI | Async, auto Swagger docs, clean dependency injection |
| Agent | LangGraph | Explicit deterministic graph over LLM's free-form ReAct loop |
| LLM | OpenAI GPT-4o-mini | Cost/latency balance for extraction tasks |
| LLM Abstraction | LangChain BaseChatModel | Provider-swappable without changing agent code |
| PDF Parsing | PyMuPDF (fitz) | Fastest, most reliable text extraction |
| DOCX Parsing | python-docx | Native DOCX reading |
| ORM | SQLAlchemy | Database-agnostic, SQLite locally → Postgres in production |
| Database | PostgreSQL (prod) / SQLite (dev) | Single connection string swap via DATABASE_URL |
| Frontend | React + Vite | Modern toolchain, fast HMR, replaces deprecated CRA |
| Containerization | Docker + Docker Compose | Environment parity, reproducible builds |
| Web Server | Nginx | Reverse proxy + static file serving |
| Deployment | AWS EC2 (t2.micro) | Free tier, real cloud infrastructure experience |
| Logging | CloudWatch | Centralized log aggregation from Docker containers |

---

## Project Structure

```
resume-review-agent/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, routes, startup
│   │   ├── config.py                # Pydantic BaseSettings, lru_cache
│   │   ├── models/
│   │   │   └── schemas.py           # Request/response Pydantic models
│   │   ├── agent/
│   │   │   ├── graph.py             # LangGraph node wiring
│   │   │   ├── state.py             # AgentState TypedDict
│   │   │   └── tools/
│   │   │       ├── resume_parser.py
│   │   │       ├── jd_parser.py
│   │   │       ├── skill_matcher.py
│   │   │       ├── ats_scorer.py
│   │   │       ├── bullet_improver.py
│   │   │       └── report_generator.py
│   │   ├── core/
│   │   │   ├── llm.py               # LLM provider abstraction + factory
│   │   │   └── retry.py             # Generic retry decorator
│   │   └── db/
│   │       └── database.py          # SQLAlchemy engine, session, models
│   ├── requirements.txt
│   ├── .env                         # gitignored
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── api.js                   # Axios wrapper
│   │   └── components/
│   │       ├── UploadForm.jsx
│   │       └── ReportView.jsx
│   ├── package.json
│   ├── .env.production
│   └── Dockerfile
├── nginx/
│   └── nginx.conf
├── docker-compose.yml               # Local dev
├── docker-compose.prod.yml          # Production
├── .gitignore
└── README.md
```

---

## Backend

### FastAPI Entry Point (`main.py`)

- `POST /review` — accepts `multipart/form-data` (resume file + JD text)
- `GET /health` — health check endpoint
- CORS configured for `localhost:5173` (dev) and production domain
- `init_db()` called on startup to create tables if not present

### LangGraph Agent

The agent uses a **deterministic linear graph**, not a dynamic planner. The workflow is always:

```
skill_match → ats_scoring → bullet_improve → generate_report → END
```

**Why deterministic over dynamic:** The task has fixed, known steps. A dynamic planner (ReAct loop) adds non-determinism without adding value here — it's the right choice for open-ended research agents, not structured pipelines.

### Tools

**Skill Matcher** — LLM-based with `with_structured_output(SkillMatchOutput)`. Forces the model to return validated JSON matching the Pydantic schema instead of free text.

**ATS Scorer** — fully rule-based (no LLM). Checks 8 factors:
1. Keyword match vs JD (30 pts) — highest weight, includes synonym expansion
2. Formatting & parseability (20 pts)
3. Section completeness (15 pts)
4. Action verb quality (15 pts)
5. Quantified achievements (10 pts)
6. LinkedIn/GitHub presence (5 pts)
7. Contact completeness (5 pts)
8. Capped at 88 — real ATS never give 100

**Why rule-based for ATS?** ATS scoring is a parseability check, not a judgment task. Using an LLM here adds cost, latency, and non-determinism without improving accuracy.

**Bullet Improver** — LLM-based with strict hallucination guard. The prompt forces the model to declare `has_metrics: bool` before rewriting — if the original has no numbers, it must improve verb strength only, never invent metrics.

**Report Generator** — overall score is a transparent weighted formula (`ats_score * 0.5 + skill_match_pct * 0.5`), not an LLM call. Only the summary paragraph uses the LLM.

### Retry Pattern

```python
@with_retry(max_retries=1)
def skill_match_node(state: AgentState) -> AgentState:
    ...
```

One generic decorator wraps every node. On failure: retries once, logs error into `state["errors"]`, returns state so the pipeline continues. This means a single tool failure produces a partial report rather than a 500 error.

### LLM Provider Abstraction

```python
# Adding a new provider = one class + one elif in the factory
def get_llm_provider() -> LLMProvider:
    if settings.LLM_PROVIDER == "openai":
        return OpenAIProvider(...)
    # elif settings.LLM_PROVIDER == "gemini":
    #     return GeminiProvider(...)
```

Agent code only ever receives a `BaseChatModel` — it never imports `ChatOpenAI` directly.

### Database

SQLAlchemy with `DATABASE_URL` environment variable:
- `sqlite:///./resume_agent.db` — local dev
- `postgresql://user:pass@host:5432/dbname` — production

`pool_pre_ping=True` prevents stale connection errors after Postgres idle timeouts.

---

## Frontend

Built with **React + Vite** (replaced Create React App — unmaintained, slow Webpack-based dev server).

### Components

- `UploadForm.jsx` — controlled inputs, file drag-and-drop area, loading state
- `ReportView.jsx` — score cards, matched/missing skill tags, bullet improvements, suggestions
- `api.js` — Axios wrapper, `VITE_API_URL` env var for backend URL

### Design

Apple-inspired dark theme: true black background, SF Pro system font stack, `#2997ff` accent, CSS custom properties throughout. No UI library — plain CSS keeps bundle size minimal.

### Error Handling

Two distinct failure paths handled separately:
1. `data.success === false` — backend's structured error (bad file, parse failure)
2. Thrown Axios error — network failure, CORS issue, 500 response

---

## Docker

### Backend Dockerfile

```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m spacy download en_core_web_sm
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend Dockerfile

Multi-stage build:
1. **Stage 1 (build):** Node.js installs deps and runs `npm run build` → produces `dist/`
2. **Stage 2 (serve):** Nginx serves the static `dist/` folder

Multi-stage keeps the final image small — Node.js and node_modules are not in the production image.

### Docker Compose (Local Dev)

Three services:
- `db` — Postgres 16
- `backend` — FastAPI, depends on `db`
- `frontend` — React dev server

### Docker Compose (Production)

Same services but:
- Backend uses `restart: always`
- Frontend served via Nginx (static build)
- Environment variables from `.env` file on EC2

---

## AWS EC2 Deployment

### Infrastructure

- **Instance:** t2.micro (free tier) — Ubuntu 22.04 LTS
- **Security Groups:** port 22 (SSH), 80 (HTTP), 443 (HTTPS), 8000 (API)
- **Storage:** 20GB gp2

### Deployment Steps

```bash
# 1. SSH into EC2
ssh -i your-key.pem ubuntu@YOUR_EC2_IP

# 2. Install Docker
sudo apt update && sudo apt install -y docker.io docker-compose
sudo usermod -aG docker ubuntu

# 3. Clone repo
git clone https://github.com/YOUR_USERNAME/resume-review-agent.git
cd resume-review-agent

# 4. Create .env
cp backend/.env.example backend/.env
nano backend/.env   # add real OPENAI_API_KEY, DATABASE_URL

# 5. Run
docker compose -f docker-compose.prod.yml up -d --build
```

### Nginx

Nginx runs inside Docker and:
- Serves React static files on port 80
- Proxies `/api/*` requests to the FastAPI backend on port 8000
- Handles SSL termination (Let's Encrypt via Certbot)

### CloudWatch Logs

Docker containers ship logs to CloudWatch using the `awslogs` log driver:

```yaml
logging:
  driver: awslogs
  options:
    awslogs-group: /resume-review-agent
    awslogs-region: ap-south-1
```

---

## Environment Variables

| Variable | Description | Example |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy connection string | `postgresql://postgres:postgres@db:5432/resume_agent` |
| `LLM_PROVIDER` | Active LLM provider | `openai` |
| `LLM_MODEL` | Model name | `gpt-4o-mini` |
| `OPENAI_API_KEY` | OpenAI API key | `sk-...` |
| `MAX_UPLOAD_MB` | Max resume file size | `5` |

Frontend:

| Variable | Description | Example |
|---|---|---|
| `VITE_API_URL` | Backend base URL | `http://YOUR_EC2_IP:8000` |

---

## API Reference

### `POST /review`

**Request:** `multipart/form-data`

| Field | Type | Description |
|---|---|---|
| `resume` | File | PDF or DOCX, max 5MB |
| `job_description` | string | Full JD text |

**Response:**

```json
{
  "success": true,
  "report": {
    "session_id": "uuid",
    "overall_score": 72.5,
    "ats_score": 76.2,
    "skill_match_pct": 52.0,
    "matched_skills": ["Python", "LangGraph"],
    "missing_skills": ["PyTorch", "BERT"],
    "weak_bullets": [
      { "original": "...", "improved": "..." }
    ],
    "suggestions": ["..."],
    "summary": "..."
  },
  "error": null
}
```

### `GET /health`

```json
{ "status": "ok" }
```

---

## Design Decisions & Tradeoffs

**LangGraph over LangChain AgentExecutor**
AgentExecutor's ReAct loop is non-deterministic — the LLM decides next steps each iteration. For a fixed workflow (parse → match → score → improve), an explicit graph is more reliable and debuggable. Dynamic planners are right for open-ended agents, not structured pipelines.

**Rule-based ATS scoring over LLM**
ATS scoring is a parseability/formatting check, not a semantic task. An LLM would add ~$0.001/request in cost, 2-3s in latency, and non-determinism (same resume scores differently on each call) for no accuracy gain.

**SQLite (dev) → Postgres (prod) via SQLAlchemy**
SQLAlchemy abstracts the database — switching is a single `DATABASE_URL` environment variable change, no code changes. SQLite's single-writer lock is fine for local dev; Postgres handles concurrent requests properly in production.

**Dynamic LLM provider via factory pattern**
One `LLMProvider` interface, concrete implementations per provider, one factory function. Adding Gemini or Anthropic = one new class + one `elif`. Agent code never imports provider SDKs directly.

**Hallucination guard on bullet improvements**
The `has_metrics: bool` field forces the model to reason about whether the original bullet has numbers before rewriting. This chain-of-thought step significantly reduces fabricated metrics compared to a simple "don't invent numbers" instruction.

**Multi-stage Docker builds for frontend**
Keeps the production image lean — Node.js and `node_modules` (400MB+) are only in the build stage. The final Nginx image with static files is ~25MB.

---

## Known Limitations & Future Work

- **OCR not implemented** — scanned/image-only PDFs return an error asking the user to re-upload a text-based PDF. Would add Tesseract as a fallback.
- **Bullet hallucination not fully eliminated** — the `has_metrics` prompt guard reduces but doesn't eliminate fabricated metrics. Production fix: post-process improved bullets with a rule-based number-diff check against the original.
- **ATS synonym map is small** — currently covers 5 common AI/ML synonyms. Would expand with a proper skills taxonomy (e.g. ESCO, O*NET).
- **No authentication** — sessions are anonymous UUIDs. Would add JWT auth as a FastAPI dependency injection layer without touching agent code.
- **Single-node deployment** — EC2 t2.micro runs all services. Production would separate concerns: ECS for containers, RDS for Postgres, CloudFront for frontend CDN.
- **No streaming** — the full report returns after all nodes complete (~20-30s). Would add Server-Sent Events (SSE) to stream partial results as each node finishes.