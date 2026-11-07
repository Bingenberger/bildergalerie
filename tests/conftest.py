import io
import os
import re
import sqlite3
import sys
from pathlib import Path

import pytest
from PIL import Image as PILImage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("SECRET_KEY_FILE", "")


class Settings:
    """Konfiguration für einen Testlauf mit eigenem Datenverzeichnis."""

    def __init__(self, base):
        from config import Config
        self.base = base
        self.DB_DIR = base / "db"
        self.MEDIA_DIR = base / "media"
        self.UPLOAD_FOLDER = str(self.MEDIA_DIR / "uploads")
        self.THUMBNAIL_FOLDER = str(self.MEDIA_DIR / "thumbnails")
        self.DISPLAY_FOLDER = str(self.MEDIA_DIR / "display")
        self.overrides = {
            "SECRET_KEY": "test-" + "x" * 40, "TESTING": True,
            "DB_DIR": self.DB_DIR, "MEDIA_DIR": self.MEDIA_DIR,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(self.DB_DIR / "gallery.db"),
            "UPLOAD_FOLDER": self.UPLOAD_FOLDER, "THUMBNAIL_FOLDER": self.THUMBNAIL_FOLDER,
            "DISPLAY_FOLDER": self.DISPLAY_FOLDER, "API_TOKEN": "", "PUBLIC": True,
            "BASE_URL": Config.BASE_URL,
        }


def png_bytes(size=(64, 48), color=(200, 30, 30), fmt="PNG"):
    buffer = io.BytesIO()
    PILImage.new("RGB", size, color).save(buffer, fmt)
    return buffer.getvalue()


@pytest.fixture
def settings(tmp_path):
    return Settings(tmp_path)


@pytest.fixture
def make_app(settings):
    import migrate
    from app import create_app
    from extensions import db

    created = []

    def factory(**overrides):
        migrate.migrate(log=lambda *_: None, settings=settings)
        app = create_app(overrides={**settings.overrides, **overrides})
        created.append(app)
        return app

    yield factory
    for app in created:
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client, path="/login"):
    page = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf-token" content="([^"]+)"', page).group(1)


def add_image(app, name="Apfel", reviewed=True, tags=("apfel", "obst"), style="aquarell",
              description="Ein Apfel auf einem Tisch", files=True):
    """Bild-Datensatz samt Original, Vorschau und Anzeigeversion anlegen."""
    from extensions import db
    from models import Image, Tag
    import secrets
    with app.app_context():
        filename = f"{name}_{secrets.token_hex(4)}.png"
        if files:
            data = png_bytes()
            Path(app.config["UPLOAD_FOLDER"], filename).write_bytes(data)
            webp = filename.rsplit(".", 1)[0] + ".webp"
            for folder in (app.config["THUMBNAIL_FOLDER"], app.config["DISPLAY_FOLDER"]):
                PILImage.new("RGB", (64, 48)).save(Path(folder, webp), "WEBP")
        image = Image(filename=filename, reviewed=reviewed, style=style, description=description, width=64, height=48)
        for tag_name in tags:
            tag = Tag.query.filter_by(name=tag_name).first() or Tag(name=tag_name)
            image.tags.append(tag)
        db.session.add(image)
        db.session.commit()
        return image.id, filename


def create_user(app, username="lehrkraft", password="ein-langes-passwort", **fields):
    from werkzeug.security import generate_password_hash
    from extensions import db
    from models import User
    with app.app_context():
        user = User(username=username, password=generate_password_hash(password), **fields)
        db.session.add(user)
        db.session.commit()
        return user.id


def login(client, username="lehrkraft", password="ein-langes-passwort"):
    token = csrf(client)
    return client.post("/login", data={"username": username, "password": password, "csrf_token": token})


def legacy_database(path, extra_sql=""):
    """Datenbank der Vor-Plattform-Version wie auf pix.foerster.rocks (create_all + ALTER TABLE)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.executescript("""
        CREATE TABLE user (id INTEGER NOT NULL, username VARCHAR(50), password VARCHAR(100),
            PRIMARY KEY (id), UNIQUE (username));
        CREATE TABLE image (id INTEGER NOT NULL, filename VARCHAR(100), ai_tool TEXT, prompt TEXT,
            upload_date DATETIME, reviewed BOOLEAN DEFAULT 1, file_hash VARCHAR(32), description TEXT,
            PRIMARY KEY (id));
        CREATE TABLE tag (id INTEGER NOT NULL, name VARCHAR(50), PRIMARY KEY (id), UNIQUE (name));
        CREATE TABLE image_tags (image_id INTEGER, tag_id INTEGER,
            FOREIGN KEY(image_id) REFERENCES image (id), FOREIGN KEY(tag_id) REFERENCES tag (id));
        CREATE TABLE image_request (id INTEGER NOT NULL, tag_request VARCHAR(100), timestamp DATETIME,
            PRIMARY KEY (id), UNIQUE (tag_request));
        CREATE INDEX ix_image_reviewed_id ON image (reviewed, id);
        INSERT INTO user VALUES (1, 'admin', 'pbkdf2:sha256:600000$x$y');
        INSERT INTO image (id, filename, reviewed, description) VALUES (311, 'Apfel_f807ab63.png', 1, 'Ein Apfel');
        INSERT INTO image (id, filename, reviewed, description) VALUES (312, 'Geheim_00000001.png', 0, 'neu');
        INSERT INTO tag VALUES (7, 'apfel');
        INSERT INTO image_tags VALUES (311, 7);
    """ + extra_sql)
    connection.commit()
    connection.close()
