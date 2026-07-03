import re

STRONG_ACTION_VERBS = [
    "built", "led", "developed", "designed", "implemented", "improved",
    "created", "managed", "optimized", "deployed", "engineered", "architected",
    "launched", "delivered", "reduced", "increased", "automated", "scaled",
    "migrated", "integrated", "mentored", "streamlined", "established"
]

REQUIRED_SECTIONS = ["experience", "education", "skills"]
OPTIONAL_SECTIONS = ["summary", "certifications", "projects"]

WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "assisted in",
    "was involved in", "duties included", "participated in"
]

# Basic synonym map for semantic matching
SYNONYMS = {
    "llm": ["large language model", "gpt", "openai api", "language model"],
    "rag": ["retrieval augmented generation", "retrieval-augmented"],
    "ml": ["machine learning"],
    "ai": ["artificial intelligence"],
    "nlp": ["natural language processing"],
}


def _keyword_match_score(resume_lower: str, jd_text: str) -> tuple[float, list[str]]:
    """Keyword matching against JD — highest weight factor (30 pts)."""
    if not jd_text:
        return 15.0, ["No JD provided — keyword matching skipped"]

    issues = []
    jd_lower = jd_text.lower()

    # Extract meaningful words from JD (filter stop words roughly)
    stop_words = {"the", "and", "for", "with", "this", "that", "are", "will",
                  "you", "our", "have", "from", "your", "they", "been", "has"}
    jd_words = set(w.strip(".,()") for w in jd_lower.split()
                   if len(w) > 3 and w not in stop_words)

    # Check JD keywords in resume (with synonym expansion)
    matched = 0
    total = min(len(jd_words), 40)  # cap at 40 relevant keywords

    for word in list(jd_words)[:40]:
        if word in resume_lower:
            matched += 1
        else:
            # check synonyms
            for key, syns in SYNONYMS.items():
                if word == key and any(s in resume_lower for s in syns):
                    matched += 1
                    break

    ratio = matched / total if total > 0 else 0

    if ratio < 0.3:
        issues.append("Low keyword overlap with job description — tailor resume to the JD")
    elif ratio < 0.5:
        issues.append("Moderate keyword match — add more JD-specific terms to your resume")

    return round(ratio * 30, 1), issues


def score_ats(resume_text: str, jd_text: str = "") -> dict:
    issues = []
    score = 0.0
    text_lower = resume_text.lower()

    # 1. Keyword matching vs JD — 30 pts (most important)
    kw_score, kw_issues = _keyword_match_score(text_lower, jd_text)
    score += kw_score
    issues.extend(kw_issues)

    # 2. Formatting & parseability — 20 pts
    fmt_score = 20.0
    if not re.search(r"[\w\.-]+@[\w\.-]+\.\w+", resume_text):
        issues.append("No email address detected")
        fmt_score -= 7
    if not re.search(r"(\+?\d[\d\-\s\(\)]{8,}\d)", resume_text):
        issues.append("No phone number detected")
        fmt_score -= 5
    if resume_text.count("\t") > 10:
        issues.append("Table/column layout detected — may break ATS parsing")
        fmt_score -= 8
    word_count = len(resume_text.split())
    if word_count < 300:
        issues.append(f"Resume too short ({word_count} words)")
        fmt_score -= 5
    elif word_count > 1200:
        issues.append(f"Resume may be too long ({word_count} words) — aim for 1-2 pages")
        fmt_score -= 3
    score += max(0, fmt_score)

    # 3. Section completeness — 15 pts
    sec_score = 15.0
    missing = [s for s in REQUIRED_SECTIONS if s not in text_lower]
    if missing:
        issues.append(f"Missing required sections: {', '.join(missing)}")
        sec_score -= (5 * len(missing))
    optional_found = sum(1 for s in OPTIONAL_SECTIONS if s in text_lower)
    if optional_found == 0:
        issues.append("No summary, certifications, or projects section found")
        sec_score -= 5
    score += max(0, sec_score)

    # 4. Action verbs & bullet quality — 15 pts
    verb_score = 15.0
    verb_hits = sum(1 for v in STRONG_ACTION_VERBS if v in text_lower)
    weak_hits = [p for p in WEAK_PHRASES if p in text_lower]
    if verb_hits < 5:
        issues.append(f"Too few strong action verbs ({verb_hits}) — aim for 8+")
        verb_score -= 10
    elif verb_hits < 8:
        issues.append(f"Add more action verbs ({verb_hits} found, aim for 8+)")
        verb_score -= 5
    if weak_hits:
        issues.append(f"Passive language detected: '{weak_hits[0]}'")
        verb_score -= min(5, len(weak_hits) * 2)
    score += max(0, verb_score)

    # 5. Quantified achievements — 10 pts
    numbers = re.findall(r'\d+[\%\+x]?', resume_text)
    if len(numbers) < 3:
        issues.append("Too few quantified achievements — add % and numbers to bullets")
        score += 2
    elif len(numbers) < 6:
        issues.append("Add more quantified achievements to strengthen impact")
        score += 6
    else:
        score += 10

    # 6. LinkedIn/GitHub/Portfolio — 5 pts
    if re.search(r"linkedin\.com|github\.com|portfolio", text_lower):
        score += 5
    else:
        issues.append("No LinkedIn or GitHub URL — recommended for tech roles")

    # 7. Contact completeness bonus — 5 pts
    if re.search(r"[\w\.-]+@[\w\.-]+\.\w+", resume_text) and \
       re.search(r"(\+?\d[\d\-\s\(\)]{8,}\d)", resume_text):
        score += 5

    # Real ATS never give 100 — cap at 88
    score = round(min(88.0, max(0.0, score)), 1)
    return {"ats_score": score, "issues": issues}