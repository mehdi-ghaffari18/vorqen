import hmac
import secrets
from flask import request, session, jsonify

CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


def get_csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def csrf_is_valid():
    if request.method in SAFE_METHODS:
        return True
    expected = session.get("csrf_token")
    supplied = request.headers.get(CSRF_HEADER, "")
    if not expected or not supplied:
        return False
    return hmac.compare_digest(expected, supplied)
