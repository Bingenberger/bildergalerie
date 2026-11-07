"""Einstellungen ausschließlich aus der Umgebung; Secrets nur als Datei (*_FILE).

Container-Vertrag: Datenbank und Medien liegen in getrennten Volumes
(GALLERY_DB_DIR, GALLERY_MEDIA_DIR), das Root-Dateisystem bleibt schreibgeschützt.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def env_flag(name, default=False):
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "ja", "on")


def read_secret_file(variable):
    """Inhalt der Datei aus <variable> (leer, wenn nicht gesetzt oder leer)."""
    path = os.environ.get(variable, "").strip()
    if not path:
        return ""
    with open(path, encoding="utf-8") as stream:
        return stream.read().strip()


def secret_key():
    key = read_secret_file("SECRET_KEY_FILE")
    if len(key) < 32:
        raise RuntimeError("SECRET_KEY_FILE fehlt oder enthält weniger als 32 Zeichen.")
    return key


class Config:
    BASE_URL = os.environ.get("BASE_URL", "http://localhost:8081").rstrip("/")
    SECRET_KEY = None  # wird in create_app() aus SECRET_KEY_FILE gelesen

    # Sitzungen: Secure-Cookie automatisch hinter HTTPS
    SESSION_COOKIE_NAME = "gallery_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = BASE_URL.startswith("https://")
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    PERMANENT_SESSION_LIFETIME = 8 * 60 * 60

    # Daten (zwei Volumes)
    DB_DIR = Path(os.environ.get("GALLERY_DB_DIR", str(ROOT / "data" / "db")))
    MEDIA_DIR = Path(os.environ.get("GALLERY_MEDIA_DIR", str(ROOT / "data" / "media")))
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + str(DB_DIR / "gallery.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"timeout": 15}}
    UPLOAD_FOLDER = str(MEDIA_DIR / "uploads")
    THUMBNAIL_FOLDER = str(MEDIA_DIR / "thumbnails")
    DISPLAY_FOLDER = str(MEDIA_DIR / "display")

    # Öffentlichkeit: true = Galerie ohne Anmeldung durchsuchbar (wie bisher pix.foerster.rocks).
    # false = HTML, API und Medien nur für Angemeldete bzw. mit API-Token; /license bleibt öffentlich.
    PUBLIC = env_flag("GALLERY_PUBLIC", True)
    API_TOKEN = ""  # aus GALLERY_API_TOKEN_FILE, siehe create_app()

    # Uploads
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "20")) * 1024 * 1024
    MAX_IMAGE_PIXELS = 40_000_000
    ALLOWED_IMAGE_EXTENSIONS = ("png", "jpg", "jpeg", "gif", "webp")
    IMAGE_REQUEST_COOLDOWN_SECONDS = int(os.environ.get("IMAGE_REQUEST_COOLDOWN_SECONDS", "10"))
    MAX_OPEN_IMAGE_REQUESTS = 500

    # Anmeldung
    LOGIN_MAX_FAILURES = 5
    LOGIN_LOCK_SECONDS = 15 * 60

    # KI-Metadaten (Gemini über Vertex AI): standardmäßig aus.
    # GALLERY_AI_KEY_FILE = Pfad zu einem Service-Account-JSON (nie im Image).
    AI_KEY_FILE = os.environ.get("GALLERY_AI_KEY_FILE", "").strip()

    # Lizenzhinweis für die API (die ausführliche Fassung steht unter /license)
    LICENSE_NOTE = os.environ.get(
        "GALLERY_LICENSE_NOTE",
        "KI-generiert, CC0 1.0 (gemeinfrei), Namensnennung nicht erforderlich",
    )

    # Hinter genau einem Reverse-Proxy (Plattform: Caddy; Standalone: Host-Proxy auf Loopback)
    TRUST_PROXY = env_flag("GALLERY_TRUST_PROXY", True)
