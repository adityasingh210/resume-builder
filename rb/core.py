import json, os, re, time
from pathlib import Path

from . import jd as jdmod, latex, quality, render, score, tailor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
PROFILE = ROOT / "profile.json"
HOSTED = bool(os.environ.get("VERCEL"))
if HOSTED:  # only /tmp is writable there, and it is wiped whenever the server restarts
    OUT, PROFILE = Path("/tmp/out"), Path("/tmp/profile.json")
    if os.environ.get("PROFILE_JSON") and not PROFILE.exists():
        PROFILE.write_text(os.environ["PROFILE_JSON"], encoding="utf-8")


def _profile_path():
    """profile.json is private and not in git; a fresh clone starts from the example."""
    return PROFILE if PROFILE.exists() else ROOT / "profile.example.json"


def load_profile(path=None):
    return json.loads(Path(path or _profile_path()).read_text(encoding="utf-8"))


def validate_profile(p):
    """Raises ValueError with a readable message if the shape would break the builder."""
    text = lambda v: isinstance(v, str) and v.strip() != ""
    texts = lambda v: isinstance(v, list) and all(text(x) for x in v)
    if not isinstance(p, dict):
        raise ValueError("Profile must be a JSON object.")
    for key in ("name", "summary"):
        if not text(p.get(key)):
            raise ValueError(f"'{key}' must be non-empty text.")
    for key in ("contact", "achievements"):
        if not texts(p.get(key)):
            raise ValueError(f"'{key}' must be a list of text.")
    if not isinstance(p.get("skills"), dict) or not all(texts(v) for v in p["skills"].values()):
        raise ValueError("'skills' must map a group name to a list of text.")
    edu = p.get("education")
    if not isinstance(edu, list) or not all(isinstance(e, dict) and all(text(e.get(k)) for k in ("school", "degree", "dates")) for e in edu):
        raise ValueError("Each education entry needs school, degree and dates.")
    jobs = p.get("experience", [])
    if not isinstance(jobs, list) or not all(
            isinstance(x, dict) and all(text(x.get(k)) for k in ("title", "company", "dates"))
            and texts(x.get("bullets")) and x["bullets"] for x in jobs):
        raise ValueError("Each experience entry needs title, company, dates and bullets.")
    projects = p.get("projects")
    if not isinstance(projects, list) or not projects or not all(
            isinstance(x, dict) and text(x.get("name")) and text(x.get("tech")) and texts(x.get("bullets")) and x["bullets"]
            and texts(x.get("links", [])) for x in projects):
        raise ValueError("Each project needs name, tech and at least one bullet.")


def save_profile(p):
    validate_profile(p)
    if PROFILE.exists():
        PROFILE.with_name("profile.backup.json").write_text(PROFILE.read_text(encoding="utf-8"), encoding="utf-8")
    PROFILE.write_text(json.dumps(p, indent=2, ensure_ascii=False), encoding="utf-8")


def build(jd_text, label="", extra="", profile_path=None, role="", include=None,
          template="modern", order="education", cgpa=True):
    """Writes one folder per application, so you can find the exact resume you sent.
    include: project names to keep (None keeps all)."""
    profile = load_profile(profile_path)
    if include is not None:
        profile["projects"] = [pr for pr in profile["projects"] if pr["name"] in include]
        if not profile["projects"]:
            raise ValueError("Select at least one project.")
    if template not in render.TEMPLATES or order not in render.ORDERS:
        raise ValueError("Unknown template or section order.")
    if not cgpa:
        for e in profile["education"]:
            e.pop("cgpa", None)
    jd = jdmod.resolve(jdmod.parse(jd_text, extra), json.dumps(profile))
    p = tailor.tailor(profile, jd)
    p.update(template=template, order=order)
    data, pages, dropped = render.pdf(p, jd)
    safe = re.sub(r"\W+", "_", label).strip("_")[:40] or "application"
    folder = f"{time.strftime('%Y-%m-%d_%H%M%S')}_{safe}"
    dest, n = OUT / folder, 1
    while dest.exists():
        n += 1
        dest = OUT / f"{folder}_{n}"
    folder = dest.name
    dest.mkdir(parents=True)
    stem = re.sub(r"\W+", "_", profile["name"]) + "_Resume"
    (dest / f"{stem}.pdf").write_bytes(data)
    render.docx(p, dest / f"{stem}.docx")
    (dest / f"{stem}.tex").write_text(latex.tex(p), encoding="utf-8")
    result = score.score(score.extract(data, "x.pdf"), jd)
    if dropped:
        result["warnings"].append(f"Removed {dropped} least relevant bullet(s) to fit one page.")
    if pages > 1:
        result["warnings"].append("Still longer than one page; shorten profile.json.")
    result["files"] = [f"{folder}/{stem}.pdf", f"{folder}/{stem}.docx", f"{folder}/{stem}.tex"]
    result["folder"] = folder
    result["bullets"] = [b for x in p.get("experience", []) + p["projects"] for b in x["bullets"]]  # no contact details
    result["quality"] = quality.review(result["bullets"])
    (dest / "jd.txt").write_text(jd_text, encoding="utf-8")
    (dest / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (dest / "meta.json").write_text(json.dumps({"company": label.strip(), "role": role.strip(),
                                                "date": time.strftime("%Y-%m-%d"), "status": "Draft", "note": ""}), encoding="utf-8")
    return result
