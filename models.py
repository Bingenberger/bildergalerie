from datetime import datetime
import os

from flask_login import UserMixin

from extensions import db

# Association table for many-to-many relationship
image_tags = db.Table('image_tags',
    db.Column('image_id', db.Integer, db.ForeignKey('image.id'), index=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id'), index=True),
    db.Index('ix_image_tags_image_tag', 'image_id', 'tag_id'),
    db.Index('ix_image_tags_tag_image', 'tag_id', 'image_id')
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(255))
    # Erstzugang aus bootstrap.py: Einmal-Passwort, nur kurz gültig, danach Pflicht zur Änderung
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)
    bootstrap_expires_at = db.Column(db.Integer, nullable=True)
    # Wird beim Passwortwechsel erhöht; beendet alle anderen Sitzungen
    session_version = db.Column(db.Integer, nullable=False, default=0)

    def get_id(self):
        return f"{self.id}:{self.session_version or 0}"


class Image(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), index=True)
    tags = db.relationship('Tag', secondary=image_tags, backref=db.backref('images', lazy='dynamic'))
    style = db.Column(db.String(80), nullable=True, index=True)
    ai_tool = db.Column(db.String(50), nullable=True, index=True)
    prompt = db.Column(db.Text, nullable=True)
    upload_date = db.Column(db.DateTime, nullable=True, default=datetime.utcnow, index=True)
    reviewed = db.Column(db.Boolean, default=True, index=True)
    file_hash = db.Column(db.String(32), nullable=True, index=True)
    description = db.Column(db.Text, nullable=True)
    # Maße der Anzeigeversion (display/*.webp); bei Altdaten von migrate.py nachgetragen
    width = db.Column(db.Integer, nullable=True)
    height = db.Column(db.Integer, nullable=True)

    @property
    def webp_filename(self):
        return os.path.splitext(self.filename)[0] + '.webp'


class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True)

    def to_json(self):
        return {"value": self.name}


class ImageRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    tag_request = db.Column(db.String(100), unique=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class LoginAttempt(db.Model):
    """Fehlversuche je Benutzername (unbekannte Namen teilen sich einen Zähler)."""
    key = db.Column(db.String(80), primary_key=True)
    count = db.Column(db.Integer, nullable=False, default=0)
    window_start = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.Integer, nullable=False, default=0)
