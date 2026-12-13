"""Each folder in out/ is one application."""
import csv, io, json, shutil
from collections import Counter
from datetime import date

from . import core

STATUSES = ["Draft", "Applied", "Online test", "Interview", "Offer", "Rejected", "No reply"]


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _folder(name):
    """Only a direct child of out/ is accepted."""
    d = core.OUT / name
    if not name or name in (".", "..") or "/" in name or "\\" in name or not d.is_dir():
        raise ValueError("Unknown application.")
    return d


FOLLOW_UP_DAYS = 7


def mark_applied(meta):
    meta["status"] = "Applied"
    meta.setdefault("applied_on", date.today().isoformat())


def follow_up_due(meta):
    """Applied a week or more ago, still no reply, and the follow-up box is not ticked."""
    if meta.get("status") != "Applied" or "follow" in meta.get("checks", []):
        return False
    try:
        return (date.today() - date.fromisoformat(meta["applied_on"])).days >= FOLLOW_UP_DAYS
    except (KeyError, TypeError, ValueError):
        return False


def applications():
    rows = []
    if not core.OUT.is_dir():
        return rows
    for d in sorted(core.OUT.iterdir(), reverse=True):
        report = _read(d / "report.json", None) if d.is_dir() else None
        if report is None:
            continue
        meta = _read(d / "meta.json", {})
        rows.append({"folder": d.name, "company": meta.get("company", ""), "role": meta.get("role", ""),
                     "date": meta.get("date", d.name[:10]), "status": meta.get("status", "Draft"),
                     "note": meta.get("note", ""), "follow_up": follow_up_due(meta), "score": report.get("score"), "files": report.get("files", [])})
    return rows


def update(folder, status, note):
    if status not in STATUSES:
        raise ValueError("Unknown status.")
    d = _folder(folder)
    meta = _read(d / "meta.json", {})
    if status == "Applied":
        mark_applied(meta)
    meta.update(status=status, note=note[:500])
    (d / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def delete(folder):
    shutil.rmtree(_folder(folder))


def to_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    cols = ["date", "company", "role", "status", "score", "note", "folder"]
    w.writerow(cols)
    for r in applications():
        # a leading =,+,-,@ would be run as a formula by Excel
        w.writerow(["'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v for v in (r[c] for c in cols)])
    return buf.getvalue()


def gaps():
    """Which missing skills come up most across the JDs you built for."""
    missing, total = Counter(), 0
    seen = set()
    for r in applications():
        d = core.OUT / r["folder"]
        jd = (d / "jd.txt").read_text(encoding="utf-8") if (d / "jd.txt").exists() else r["folder"]
        if jd in seen:  # rebuilding for the same JD must not count twice
            continue
        seen.add(jd)
        total += 1
        report = _read(d / "report.json", {})
        missing.update(set(report.get("missing_required", []) + report.get("missing_preferred", [])))
    return {"jobs": total, "missing": missing.most_common(12)}
