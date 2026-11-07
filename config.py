import os
from dotenv import load_dotenv

load_dotenv()


def _env_flag(name, default="false"):
    return os.environ.get(name, default).lower() == "true"


class Config:
    # Security
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SESSION_COOKIE_NAME = 'gallery_session'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get('SESSION_COOKIE_SAMESITE', 'Lax')
    SESSION_COOKIE_SECURE = _env_flag('SESSION_COOKIE_SECURE')
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = SESSION_COOKIE_SAMESITE
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///gallery.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Folder Structure
    UPLOAD_FOLDER = 'static/uploads'
    THUMBNAIL_FOLDER = 'static/thumbnails'
    DISPLAY_FOLDER = 'static/display'

    # Upload / moderation settings
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH_MB', '20')) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = tuple(
        ext.strip().lower()
        for ext in os.environ.get('ALLOWED_IMAGE_EXTENSIONS', 'png,jpg,jpeg,gif,webp').split(',')
        if ext.strip()
    )
    BOOTSTRAP_ADMIN = _env_flag('BOOTSTRAP_ADMIN')
    DEFAULT_ADMIN_USERNAME = os.environ.get('DEFAULT_ADMIN_USERNAME', 'admin')
    DEFAULT_ADMIN_PASSWORD = os.environ.get('DEFAULT_ADMIN_PASSWORD')
    IMAGE_REQUEST_COOLDOWN_SECONDS = int(os.environ.get('IMAGE_REQUEST_COOLDOWN_SECONDS', '10'))

    # Application settings
    SKIP_THUMBNAIL_CHECK = os.environ.get('SKIP_THUMBNAIL_CHECK', 'false').lower() == 'true'
    PORT = int(os.environ.get("PORT", 8081))
