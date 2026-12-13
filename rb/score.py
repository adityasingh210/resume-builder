"""Deterministic JD match score on the TEXT a parser would extract. Not any vendor's real ATS score."""
import io, re

from docx import Document
from pypdf import PdfReader

from . import skills

HEADINGS = ["education", "skills", "projects|experience"]
ANY_HEADING = re.compile(r"^(summary|profile|objective|education|(technical )?skills|projects|(work )?experience|"
                         r"achievements.*|certifications.*)\s*:?$", re.I)


def extract(data, filename):
    if filename.lower().endswith(".pdf"):
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(io.BytesIO(data)).pages)
    if filename.lower().endswith(".docx"):
        d = Document(io.BytesIO(data))
        cells = [c.text for t in d.tables for r in t.rows for c in r.cells]
        return "\n".join([p.text for p in d.paragraphs] + cells)
    return data.decode("utf-8", "ignore")


def outside_skills_section(text):
    """Lines that are not inside a Skills section: where a skill counts as 'used', not just listed."""
    keep, in_skills = [], False
    for line in text.splitlines():
        if ANY_HEADING.match(line.strip()):
            in_skills = "skills" in line.lower()
            continue
        if not in_skills:
            keep.append(line)
    return "\n".join(keep)


def score(text, jd):
    flat = re.sub(r"\s+", " ", text)          # PDF line wraps must not split "Spring Boot"
    used = re.sub(r"\s+", " ", outside_skills_section(text))
    req, pref = jd["required"], jd["preferred"]
    hit_req = [s for s in req if skills.present(flat, s)]
    hit_pref = [s for s in pref if skills.present(flat, s)]
    proven = [s for s in hit_req if skills.present(used, s)]

    checks = {
        "Text can be extracted": len(flat) > 300,
        "Email found": bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", flat)),
        "Phone found": bool(re.search(r"\+?\d[\d\s-]{8,}\d", flat)),
        **{f"{h.split('|')[0].title()} section": bool(re.search(rf"^.*\b({h})\b\s*:?$", text, re.I | re.M)) for h in HEADINGS},
        "Length 250 to 800 words": 250 <= len(flat.split()) <= 800,
    }
    warnings = list(jd.get("warnings", []))
    for s in hit_req + hit_pref:
        n = sum(len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(a)}(?![A-Za-z0-9+#])", flat, re.I)) for a in skills.aliases(s))
        if n > 12:
            warnings.append(f"'{s}' appears {n} times; reads like keyword stuffing.")

    parts = {}
    if req:
        parts["Required skills"] = (50, len(hit_req) / len(req))
        parts["Required skills shown in projects"] = (20, len(proven) / len(req))
    if pref:
        parts["Preferred skills"] = (15, len(hit_pref) / len(pref))
    parts["Parsing checks"] = (15, sum(checks.values()) / len(checks))
    total = None
    if req or pref:
        total = round(100 * sum(w * r for w, r in parts.values()) / sum(w for w, _ in parts.values()))
    else:
        warnings.append("No known skills found in this JD, so no score. Add the terms to rb/skills.py.")

    return {
        "score": total,
        "breakdown": {k: f"{round(r * 100)}% (weight {w})" for k, (w, r) in parts.items()},
        "required_matched": f"{len(hit_req)}/{len(req)}",
        "matched": hit_req + hit_pref,
        "missing_required": [s for s in req if s not in hit_req],
        "missing_preferred": [s for s in pref if s not in hit_pref],
        "listed_but_not_shown": [s for s in hit_req if s not in proven],
        "checks": checks,
        "warnings": warnings,
    }
