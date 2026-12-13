"""Run: python app.py  then open http://127.0.0.1:5000"""
import threading, webbrowser
from urllib.parse import urlsplit

from flask import Flask, Response, jsonify, request, send_from_directory
from rb import checklist, core, jd, letter, quality, score, tracker

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.before_request
def local_only():
    # blocks other websites from reaching this local server
    # hosted: who may open the site is decided by the host's login protection, not here
    if not core.HOSTED and request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        return "forbidden", 403
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
        return "forbidden", 403


@app.get("/")
def index():
    return send_from_directory(core.ROOT, "index.html")


@app.errorhandler(ValueError)
def bad_input(e):
    return jsonify(error=str(e)), 400


@app.post("/build")
def build():
    f = request.form
    text = f.get("jd", "").strip()
    if not text:
        return jsonify(error="Paste a job description first."), 400
    include = f.getlist("project") if "project" in f else None
    result = core.build(text, f.get("label", ""), f.get("extra", ""), role=f.get("role", ""), include=include,
                        template=f.get("template", "modern"), order=f.get("order", "education"), cgpa=f.get("cgpa", "1") == "1")
    result["drafts"] = letter.drafts(core.load_profile(), result, f.get("label", ""), f.get("role", ""))
    return jsonify(result)


@app.post("/check")
def check():
    text, f = request.form.get("jd", "").strip(), request.files.get("resume")
    if not text or not f or not f.filename.lower().endswith((".pdf", ".docx", ".txt")):
        return jsonify(error="Need a JD and a PDF, DOCX or TXT resume."), 400
    try:
        resume = score.extract(f.read(), f.filename)
    except Exception:
        return jsonify(error="Could not read that file."), 400
    result = score.score(resume, jd.resolve(jd.parse(text, request.form.get("extra", "")), resume))
    result["quality"] = quality.review(quality.bullets_of(resume))
    glued = quality.glued_words(resume)
    if glued:
        result["warnings"].append("Words stuck together in this file (a parser may miss them): " + ", ".join(glued[:8]))
    return jsonify(result)


@app.get("/out/<path:name>")
def download(name):
    # ?view=1 shows the PDF inside the page instead of downloading it
    return send_from_directory(core.OUT, name, as_attachment=not (name.endswith(".pdf") and "view" in request.args))


@app.get("/profile")
def get_profile():
    return jsonify(core.load_profile())


@app.post("/profile")
def set_profile():
    core.save_profile(request.get_json(silent=True))
    return jsonify(ok=True)


@app.get("/applications")
def applications():
    return jsonify(rows=tracker.applications(), statuses=tracker.STATUSES, gaps=tracker.gaps())


@app.post("/applications/update")
def update_application():
    f = request.form
    tracker.update(f.get("folder", ""), f.get("status", ""), f.get("note", ""))
    return jsonify(ok=True)


@app.post("/applications/delete")
def delete_application():
    tracker.delete(request.form.get("folder", ""))
    return jsonify(ok=True)


@app.get("/checklist")
def get_checklist():
    return jsonify(checklist.get(request.args.get("folder", "")))


@app.post("/checklist")
def tick_checklist():
    f = request.form
    checklist.tick(f.get("folder", ""), f.get("item", ""), f.get("done") == "1")
    return jsonify(ok=True)


@app.get("/applications.csv")
def export_csv():
    return Response(tracker.to_csv(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=applications.csv"})


if __name__ == "__main__":
    threading.Timer(1, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    app.run(host="127.0.0.1", port=5000)
