# Resume Builder + JD Match Score (v1)

    pip install -r requirements.txt
    python app.py            # http://127.0.0.1:5000

CLI: `python cli.py build jd.txt CompanyName` or `python cli.py check resume.pdf jd.txt`

- No API key needed. Optional Gemini keyword extraction: set `GEMINI_API_KEY`
  (PowerShell: `$env:GEMINI_API_KEY="..."`). Free tier content may be used by Google; only the JD is sent.
- Edit `profile.json` for your facts. The tool only reorders them; it never writes new claims.
  `profile.json` holds your phone and email, so it is in .gitignore.
- A JD skill not detected? Paste an AI's answer in the extra box, or add one line in `rb/skills.py`.
- Google AI Mode has no official API, so the app only makes prompts and links that you open yourself.
- The score is this tool's JD match measure, not a real ATS score.
- Tests: `pip install pytest && python -m pytest -q`
- Every build is saved in `out/<date>_<company>/` with the JD, resume and report.

## Windows
Double-click `run.bat`.

## Tabs
- **Build / Check:** tailored PDF and DOCX, preview, project picker, writing suggestions, cover letter,
  referral, recruiter and follow-up drafts.
- **Applications:** status, notes, CSV export, delete.
- **Skill gaps:** skills most often missing across your JDs.
- **Profile:** edit your facts; the previous version is kept in `profile.backup.json`.

Updating from an older copy: keep your own `profile.json` and `out/` folder.

## Templates
Modern, Classic and Compact are all single column; the choice changes the look, not the score.
Every build also writes a `.tex` file: upload it to Overleaf, or run `pdflatex` on it.
Add internships as `"experience": [{"title", "company", "dates", "bullets"}]` in `profile.json`.

## Apply se pehle
One-time prep list plus a per-application checklist, with AI prompts to copy.
An application marked Applied shows a follow-up reminder after 7 days (only when you open the app).

## Hosting
`profile.json` is not in git; without it the app starts from `profile.example.json`.
On Vercel set `PROFILE_JSON` (sensitive) and keep deployment protection on for all deployments: the app has no login of its own.
Saved applications and ticks do not survive there; use it on your laptop to keep history.

Tests expect your own `profile.json`, so they fail on a fresh clone until you add it.
