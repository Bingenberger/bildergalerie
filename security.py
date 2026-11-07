import secrets
from hmac import compare_digest

from flask import jsonify, request, session


SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


def generate_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def _csrf_error_response():
    if request.is_json or request.path.startswith("/api/"):
        return jsonify(
            {"status": "error", "message": "Ungültiger oder fehlender Sicherheits-Token."}
        ), 400
    return "Ungültiger oder fehlender Sicherheits-Token.", 400


def protect_from_csrf():
    if request.method in SAFE_METHODS or request.endpoint == "static":
        return None

    session_token = session.get("_csrf_token")
    request_token = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")

    if not session_token or not request_token:
        return _csrf_error_response()

    if not compare_digest(session_token, request_token):
        return _csrf_error_response()

    return None

