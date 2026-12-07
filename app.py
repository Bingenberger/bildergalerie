"""Bildergalerie: KI-generierte Bilder mit Schlagworten, öffentliche Suche und JSON-API v1.

Start ohne Schreibzugriffe: Schema und Medienordner legt `python migrate.py` an,
den ersten Zugang `python bootstrap.py <name>`.
"""
import os

from flask import Flask, jsonify, redirect, request, url_for
from flask_login import current_user
from PIL import Image as PILImage
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config, read_secret_file, secret_key
from extensions import ai_manager, db, login_manager
from security import enforce_visibility, generate_csrf_token, protect_from_csrf

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
       "script-src 'self' 'unsafe-inline'; font-src 'self' data:; connect-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def create_app(config_class=Config, overrides=None):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config.update(overrides or {})
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = secret_key()
    if "API_TOKEN" not in (overrides or {}):
        app.config["API_TOKEN"] = read_secret_file("GALLERY_API_TOKEN_FILE")
    PILImage.MAX_IMAGE_PIXELS = app.config["MAX_IMAGE_PIXELS"]

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "admin.login"
    login_manager.login_message = "Bitte melden Sie sich an."
    ai_manager.init_app(app)

    from api import api_bp
    from blueprints.admin import admin_bp
    from blueprints.public import public_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    @app.context_processor
    def inject_globals():
        return {"csrf_token": generate_csrf_token, "gallery_public": app.config["PUBLIC"],
                "ai_enabled": ai_manager.enabled}

    @app.before_request
    def guards():
        response = enforce_visibility() or protect_from_csrf()
        if response is not None:
            return response
        if (current_user.is_authenticated and current_user.must_change_password
                and request.endpoint not in ("admin.change_password", "admin.logout", "static",
                                             "health_live", "health_ready")):
            return redirect(url_for("admin.change_password"))
        return None

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Content-Security-Policy", CSP)
        # Öffentliche Galerie: API und Bilder dürfen auch Browser fremder Seiten lesen (z. B. die
        # HTML-Fassung von abgen). Nur anonym und ohne Anmeldedaten – „*“ schließt Cookies aus.
        if (app.config["PUBLIC"] and not current_user.is_authenticated
                and request.path.startswith(("/api/v1/", "/media/"))):
            response.headers["Access-Control-Allow-Origin"] = "*"
        if current_user.is_authenticated:
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = "Cookie"
        return response

    @app.errorhandler(413)
    def request_entity_too_large(_error):
        message = "Die Datei ist zu groß."
        if request.path.startswith("/api/") or request.is_json:
            return jsonify({"status": "error", "message": message}), 413
        return message, 413

    @login_manager.user_loader
    def load_user(user_id):
        from models import User
        try:
            raw_id, version = user_id.split(":", 1)
            user = db.session.get(User, int(raw_id))
        except (ValueError, TypeError):
            return None
        if user is None or str(user.session_version or 0) != version:
            return None
        return user

    @app.get("/health/live", endpoint="health_live")
    def health_live():
        return jsonify({"status": "ok"})

    @app.get("/health/ready", endpoint="health_ready")
    def health_ready():
        import migrate
        checks = {"database": False, "media": False}
        try:
            checks["database"] = migrate.is_current(os.path.join(app.config["DB_DIR"], "gallery.db"))
        except Exception:  # noqa: BLE001 - Readiness meldet nur gesund/ungesund
            checks["database"] = False
        checks["media"] = all(os.path.isdir(folder) and os.access(folder, os.W_OK)
                              for folder in (app.config["UPLOAD_FOLDER"], app.config["THUMBNAIL_FOLDER"],
                                             app.config["DISPLAY_FOLDER"]))
        healthy = all(checks.values())
        status = "ok" if healthy else ("migration-required" if not checks["database"] else "unavailable")
        return jsonify({"status": status, **checks}), 200 if healthy else 503

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", "8081")), debug=False)
