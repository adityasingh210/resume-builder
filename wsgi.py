"""Render entry point (gunicorn wsgi:app): password in front, profile from the environment."""
import hmac, os

from flask import request

from app import app
from rb import core

PASSWORD = os.environ["APP_PASSWORD"]  # without a password the server must not start
if not PASSWORD:
    raise SystemExit("APP_PASSWORD is empty")
core.HOSTED = True
if os.environ.get("PROFILE_JSON"):
    core.PROFILE.write_text(os.environ["PROFILE_JSON"], encoding="utf-8")


@app.before_request
def login():
    given = request.authorization.password if request.authorization else None
    if not hmac.compare_digest((given or "").encode(), PASSWORD.encode()):
        return "Login required", 401, {"WWW-Authenticate": 'Basic realm="Resume Builder"'}
