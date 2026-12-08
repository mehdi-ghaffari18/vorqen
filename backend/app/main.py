import os
import secrets
from flask import Flask, jsonify
from flask_cors import CORS
from .database import init_db
from .routes import api
from .auth import auth
from .csrf import csrf_is_valid, get_csrf_token

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
SECRET_FILE = os.path.join(DATA_DIR, "session.key")


def load_session_secret():
    if os.environ.get("VORQEN_ENV") == "production":
        env_secret = os.environ.get("VORQEN_SECRET_KEY", "")
        if len(env_secret) < 64:
            raise RuntimeError("VORQEN_SECRET_KEY must be set (64+ chars) in production")
        return env_secret

    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(SECRET_FILE):
        secret = secrets.token_hex(32)

        fd = os.open(
            SECRET_FILE,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600
        )

        with os.fdopen(fd, "w") as file:
            file.write(secret)

    with open(SECRET_FILE, "r") as file:
        secret = file.read().strip()

    if len(secret) < 64:
        raise RuntimeError("Invalid session secret")

    return secret


def create_app():
    app = Flask(__name__)

    app.secret_key = load_session_secret()

    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("VORQEN_ENV") == "production",
        PERMANENT_SESSION_LIFETIME=3600
    )

    CORS(app, resources={
        r"/api/*": {
            "allow_headers": ["Content-Type", "X-CSRF-Token"],
            "origins": [
                "http://127.0.0.1:5500",
                "http://localhost:5500"
            ]
        }
    })

    init_db()

    app.register_blueprint(api, url_prefix="/api")
    app.register_blueprint(auth, url_prefix="/api/auth")

    @app.get("/api/auth/csrf")
    def csrf_token():
        return jsonify({"csrf_token": get_csrf_token()})

    @app.before_request
    def enforce_csrf():
        if not csrf_is_valid():
            return jsonify({"error": "CSRF token missing or invalid"}), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found"}), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
