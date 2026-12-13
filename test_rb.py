import json
import io, shutil, subprocess

import pytest
from pypdf import PdfReader

from rb import checklist, core, jd, letter, quality, render, score, skills, tailor, tracker

JD = """Backend Engineer
Requirements
- Strong Java and Spring Boot
- REST APIs, SQL, Kafka
Good to have
- Docker, Kubernetes
"""


def test_java_is_not_javascript():
    assert not skills.present("JavaScript only", "Java")


def test_jd_split():
    r = jd.parse(JD)
    assert {"Java", "Spring Boot", "Kafka"} <= set(r["required"])
    assert set(r["preferred"]) == {"Docker", "Kubernetes"}


def test_build_is_honest_and_parseable(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD, "Acme")
    text = score.extract((tmp_path / r["files"][0]).read_bytes(), "a.pdf")
    assert "Kafka" in r["missing_required"] and "Kafka" not in text
    assert all(r["checks"].values()), r["checks"]


def test_no_sentence_is_rewritten():
    profile = json.loads((core.ROOT / "profile.json").read_text(encoding="utf-8"))
    out = tailor.tailor(profile, jd.parse(JD))
    orig = {b for p in profile["projects"] for b in p["bullets"]}
    assert {b for p in out["projects"] for b in p["bullets"]} == orig


def test_empty_jd_gives_no_score():
    assert score.score("x", jd.parse("We want a great person"))["score"] is None


def test_any_one_of_is_one_requirement():
    r = jd.parse("Must have\n- Expertise in at least one of Django, Flask or FastAPI\n- Python, C++ or Rust\n- SQL")
    assert set(r["required"]) == {"Django / Flask / FastAPI", "Python / C++ / Rust", "SQL"}
    assert score.score("I used FastAPI and Python with SQL", r)["missing_required"] == []


def test_plain_list_stays_all_required():
    r = jd.parse("Requirements\n- Java, Spring Boot, SQL")
    assert set(r["required"]) == {"Java", "Spring Boot", "SQL"}


def test_best_stack_is_chosen():
    text = "Technical skills: any one stack\n- .NET: C#, SQL Server\n- Java: Java, Spring Boot, MySQL"
    r = jd.resolve(jd.parse(text), "Java Spring Boot MySQL")
    assert set(r["required"]) == {"Java", "Spring Boot", "MySQL"}


def test_batch_warning():
    assert any("2027" in w for w in jd.parse("Class of 2027 only. Java")["warnings"])


def test_either_or_in_preferred():
    assert jd.parse("Good to have\n- AWS or Azure, Docker")["preferred"] == ["AWS / Azure", "Docker"]


def test_pasted_terms_must_be_in_jd():
    r = jd.parse("Requirements\n- Java and Apache Camel", "Apache Camel, Kubernetes")
    assert "Apache Camel" in r["required"] and "Kubernetes" not in r["required"]
    assert any("Kubernetes" in w for w in r["warnings"])


def test_tracker_and_gaps(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    a = core.build(JD, "=Acme")
    core.build(JD, "=Acme")  # same JD twice counts once in gaps
    tracker.update(a["folder"], "Applied", "ref: x")
    assert any(r["status"] == "Applied" for r in tracker.applications())
    assert tracker.gaps()["jobs"] == 1 and ("Kafka", 1) in tracker.gaps()["missing"]
    assert "'=Acme" in tracker.to_csv() and ",'," not in tracker.to_csv()
    for bad in ("..", "../x", "", "nope"):
        with pytest.raises(ValueError):
            tracker.delete(bad)
    tracker.delete(a["folder"])
    assert len(tracker.applications()) == 1


def test_drafts_claim_only_matched_skills(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD, "Acme")
    d = letter.drafts(core.load_profile(), r, "Acme", "SDE")
    assert "Acme" in d["Cover letter"] and not any("Kafka" in t or "Kubernetes" in t for t in d.values())


def test_project_picker(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    name = core.load_profile()["projects"][1]["name"]
    r = core.build(JD, include=[name])
    assert len(r["bullets"]) == 3
    with pytest.raises(ValueError):
        core.build(JD, include=[""])


def test_profile_validation_and_backup(tmp_path, monkeypatch):
    good = core.load_profile()
    monkeypatch.setattr(core, "PROFILE", tmp_path / "profile.json")
    core.save_profile(good)
    with pytest.raises(ValueError):
        core.save_profile({"name": "x"})
    core.save_profile(good)
    assert (tmp_path / "profile.backup.json").exists() and core.load_profile() == good


def test_quality_checks():
    assert quality.glued_words("payments withRSA keys") == ["withRSA"]
    assert quality.bullets_of("• Built a thing that\nworks well\nPROJECTS") == ["Built a thing that works well"]
    assert any("Weak opening" in n for n in quality.review(["Worked on 3 APIs"]))


@pytest.mark.parametrize("template", list(render.TEMPLATES))
@pytest.mark.parametrize("order", list(render.ORDERS))
def test_every_template_is_one_page_and_readable(tmp_path, monkeypatch, template, order):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD, template=template, order=order)
    data = (tmp_path / r["files"][0]).read_bytes()
    assert len(PdfReader(io.BytesIO(data)).pages) == 1 and all(r["checks"].values()), r["checks"]
    text = score.extract(data, "a.pdf")
    assert "github.com/sudarshan2357/hopsettle" in text and "CGPA: 8.13" in text and not quality.glued_words(text)
    assert (text.index("TECHNICAL SKILLS") < text.index("EDUCATION")) == (order == "skills")


def test_links_are_clickable_and_cgpa_can_be_hidden(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD, cgpa=False)
    reader = PdfReader(tmp_path / r["files"][0])
    uris = {a.get_object()["/A"]["/URI"] for page in reader.pages for a in page.get("/Annots", [])}
    assert {"mailto:sudarshan.9884@gmail.com", "https://travixy.netlify.app"} <= uris
    assert "CGPA" not in score.extract((tmp_path / r["files"][0]).read_bytes(), "a.pdf")


def test_experience_section(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    prof = core.load_profile()
    prof["experience"] = [{"title": "Intern", "company": "X & Co", "dates": "2025", "bullets": ["Wrote 3 Java services_v2 at 100%"]}]
    core.validate_profile(prof)
    path = tmp_path / "p.json"
    path.write_text(json.dumps(prof), encoding="utf-8")
    r = core.build(JD, profile_path=path)
    assert "EXPERIENCE" in score.extract((tmp_path / r["files"][0]).read_bytes(), "a.pdf")


@pytest.mark.skipif(not shutil.which("pdflatex"), reason="pdflatex not installed")
def test_latex_compiles_and_reads_back(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD)
    tex = tmp_path / r["files"][2]
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex.name], cwd=tex.parent, check=True, capture_output=True)
    text = score.extract(tex.with_suffix(".pdf").read_bytes(), "a.pdf")
    assert "Spring Boot" in text and "@Transactional" in text and not quality.glued_words(text), text


@pytest.mark.skipif(not shutil.which("soffice"), reason="LibreOffice not installed")
@pytest.mark.parametrize("template", list(render.TEMPLATES))
def test_word_file_is_one_page(tmp_path, monkeypatch, template):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD, template=template)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp_path / "w", tmp_path / r["files"][1]],
                   check=True, capture_output=True)
    assert len(PdfReader(next((tmp_path / "w").glob("*.pdf"))).pages) == 1


def test_checklist_ticks_and_follow_up(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    checklist.tick("", "intro", True)
    assert [i["id"] for i in checklist.get()["items"] if i["done"]] == ["intro"]
    folder = core.build(JD, label="Acme", role="Backend Engineer")["folder"]
    data = checklist.get(folder)
    assert data["company"] == "Acme" and any("Missing" in h for h in data["hints"]) and not any(i["done"] for i in data["items"])
    checklist.tick(folder, "applied", True)
    row = tracker.applications()[0]
    assert row["status"] == "Applied" and row["follow_up"] is False
    meta = json.loads((tmp_path / folder / "meta.json").read_text())
    meta["applied_on"] = "2000-01-01"
    (tmp_path / folder / "meta.json").write_text(json.dumps(meta))
    assert tracker.applications()[0]["follow_up"] is True
    checklist.tick(folder, "follow", True)
    assert tracker.applications()[0]["follow_up"] is False
    for bad in [(folder, "nope"), ("..", "jd"), ("", "jd")]:
        with pytest.raises(ValueError):
            checklist.tick(*bad, True)


def test_connection_note_fits_linkedin_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "OUT", tmp_path)
    r = core.build(JD)
    drafts = letter.drafts(core.load_profile(), r, "A Very Long Company Name Private Limited " * 3, "Associate Software Development Engineer - Backend Platform")
    assert len(drafts["Connection note (LinkedIn, 200 characters tak)"]) <= 200


def test_fresh_clone_uses_example_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "PROFILE", tmp_path / "profile.json")
    monkeypatch.setattr(core, "OUT", tmp_path)
    core.validate_profile(core.load_profile())
    assert core.load_profile()["name"] == "Your Name" and core.build(JD)["files"]


def test_other_sites_cannot_post(monkeypatch):
    import app as web
    client = web.app.test_client()
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 403
    assert client.post("/checklist", headers={"Origin": "https://evil.example"}).status_code == 403
    monkeypatch.setattr(core, "HOSTED", True)
    assert client.get("/", headers={"Host": "x.vercel.app"}).status_code == 200
    assert client.post("/checklist", headers={"Host": "x.vercel.app", "Origin": "https://evil.example"}).status_code == 403
