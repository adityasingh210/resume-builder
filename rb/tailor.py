"""Reorder the true facts in profile.json for one JD. Never writes or edits a sentence."""
import copy
from . import skills


def weight(text, jd):
    return (3 * sum(skills.present(text, s) for s in jd["required"])
            + sum(skills.present(text, s) for s in jd["preferred"]))


def tailor(profile, jd):
    p = copy.deepcopy(profile)
    wanted = jd["required"] + jd["preferred"]
    for group, items in p["skills"].items():
        items.sort(key=lambda i: not any(skills.present(i, s) for s in wanted))
    p["skills"] = dict(sorted(p["skills"].items(), key=lambda kv: -weight(", ".join(kv[1]), jd)))
    for proj in p["projects"]:
        # first bullet explains what the project is, so it stays first
        proj["bullets"][1:] = sorted(proj["bullets"][1:], key=lambda b: -weight(b, jd))
    p["projects"].sort(key=lambda pr: -weight(pr["tech"] + " " + " ".join(pr["bullets"]), jd))
    for job in p.get("experience", []):  # jobs stay in date order, only their bullets move
        job["bullets"].sort(key=lambda b: -weight(b, jd))
    return p


def drop_weakest_bullet(p, jd):
    """For the one-page fit. Keeps at least 2 bullets per project."""
    options = [(weight(b, jd), -pi, -bi, pi, bi)
               for pi, pr in enumerate(p["projects"]) if len(pr["bullets"]) > 2
               for bi, b in enumerate(pr["bullets"]) if bi > 0]
    if not options:
        return False
    *_, pi, bi = min(options)
    del p["projects"][pi]["bullets"][bi]
    return True
