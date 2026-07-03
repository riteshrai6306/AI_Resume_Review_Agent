#to parse the JD of a particualar role
def parse_jd(jd_text: str) -> str:
    cleaned = jd_text.strip()
    if len(cleaned) < 20:
        raise ValueError("Job description too short — please paste the full JD")
    return cleaned