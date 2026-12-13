"""Drafts built only from profile facts and skills that matched. You edit and send them yourself."""
import re

from . import skills


def _sentence(project):
    name, first = project["name"].split(" - ")[0], project["bullets"][0]
    word = first.split()[0]
    if word.lower().endswith("ed") or word.lower() == "built":
        return f"In {name}, I {first[0].lower()}{first[1:]}"
    return f"{name}: {first}"


def drafts(profile, result, company, role):
    company, role = company.strip() or "[Company]", role.strip() or "Software Engineer"
    known = str(profile)
    have = []
    for label in result["matched"]:
        part = next((p for p in label.split(" / ") if skills.present(known, p)), None)
        if part and part not in have:
            have.append(part)
    stack = ", ".join(have[:5]) or "[your main skills]"
    # order projects the way the tailored resume ordered them
    order = {b: i for i, b in enumerate(result["bullets"])}
    projects = sorted((p for p in profile["projects"] if p["bullets"][0] in order), key=lambda p: order[p["bullets"][0]])
    edu = profile["education"][0]
    links = [c for c in profile["contact"] if re.search(r"github|linkedin", c, re.I)]
    who = f'{edu["degree"]} from {edu["school"]} ({edu["dates"]})'
    body = "\n\n".join(_sentence(p) for p in projects[:2])
    note = (f"Hi, I am {profile['name']}, a fresher ({', '.join(have[:2]) or 'software'}). I am applying for "
            f"{role} at {company} and would value a referral or advice.")
    return {
        "Connection note (LinkedIn, 200 characters tak)": note if len(note) <= 200 else note[:197].rsplit(" ", 1)[0] + "...",
        "Cover letter": f"Dear {company} hiring team,\n\nI am applying for the {role} role. I studied {who}, and my work "
                        f"matches your needs in {stack}.\n\n{body}\n\nI would welcome a chance to discuss how I can contribute. "
                        f"My resume is attached.\n\nRegards,\n{profile['name']}\n{' | '.join(profile['contact'][:3])}",
        "Referral message": f"Hi [Name], I am {profile['name']}, a fresher working with {stack}. I saw the {role} opening at "
                            f"{company} and it matches my projects. Would you be comfortable referring me? I can send my resume "
                            f"and the job link. Totally fine if not.\n{' | '.join(links)}",
        "Recruiter email": f"Subject: Application for {role} - {profile['name']}\n\nHi [Name],\n\nI have applied for the {role} "
                           f"role at {company}. I work with {stack}. {_sentence(projects[0]) if projects else ''}\n\n"
                           f"Resume attached. Happy to share more.\n\nRegards,\n{profile['name']}",
        "Follow-up (after 7 days)": f"Hi [Name], I applied for the {role} role at {company} last week and wanted to check if "
                                    f"there is any update. Thank you for your time.\n{profile['name']}",
    }
