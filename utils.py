import os
import re
from PIL import Image as PILImage
from flask import current_app
from sqlalchemy import func
from extensions import db
from models import Image, Tag


STYLE_SUFFIX = '-stil'

def create_thumbnail(filename):
    """Erstellt ein WebP-Thumbnail für das angegebene Bild."""
    try:
        source_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        base_name = os.path.splitext(filename)[0]
        dest_path = os.path.join(current_app.config['THUMBNAIL_FOLDER'], base_name + '.webp')
        
        if not os.path.exists(source_path):
            current_app.logger.error(f"Quelldatei nicht gefunden: {source_path}")
            return

        with PILImage.open(source_path) as img:
            img.thumbnail((400, 400)) # Maximale Größe 400x400
            img.save(dest_path, 'WEBP', quality=80)
    except Exception as e:
        current_app.logger.error(f"Fehler beim Erstellen des Thumbnails für {filename}: {e}")

def create_display_image(filename):
    """Erstellt eine optimierte WebP-Version für die Anzeige."""
    try:
        source_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        base_name = os.path.splitext(filename)[0]
        dest_path = os.path.join(current_app.config['DISPLAY_FOLDER'], base_name + '.webp')

        if not os.path.exists(source_path):
            current_app.logger.error(f"Quelldatei nicht gefunden: {source_path}")
            return

        with PILImage.open(source_path) as img:
            img.thumbnail((1920, 1920)) 
            img.save(dest_path, 'WEBP', quality=85)
    except Exception as e:
        current_app.logger.error(f"Fehler beim Erstellen des Display-Bildes für {filename}: {e}")


# Dateisignaturen der erlaubten Formate -> Pillow-Formatname und gespeicherte Endung
SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "PNG", ".png"),
    (b"\xff\xd8\xff", "JPEG", ".jpg"),
    (b"GIF87a", "GIF", ".gif"),
    (b"GIF89a", "GIF", ".gif"),
)


def sniff_format(head):
    for signature, pil_format, extension in SIGNATURES:
        if head.startswith(signature):
            return pil_format, extension
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "WEBP", ".webp"
    return None, None


def detected_extension(file_storage):
    file_storage.stream.seek(0)
    head = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    return sniff_format(head)[1] or ".png"


def display_size(filename):
    """Maße der Anzeigeversion (None, None, wenn sie fehlt)."""
    path = os.path.join(current_app.config['DISPLAY_FOLDER'], os.path.splitext(filename)[0] + '.webp')
    try:
        with PILImage.open(path) as img:
            return img.size
    except (OSError, ValueError):
        return None, None


def allowed_image_extension(filename, allowed_extensions):
    if '.' not in filename:
        return False
    return filename.rsplit('.', 1)[1].lower() in allowed_extensions


def validate_image_upload(file_storage, allowed_extensions):
    """Prueft Erweiterung und Bildlesbarkeit."""
    if not file_storage or not file_storage.filename:
        return "Keine Datei ausgewählt."

    if not allowed_image_extension(file_storage.filename, allowed_extensions):
        allowed = ", ".join(f".{ext}" for ext in allowed_extensions)
        return f"Ungültiger Dateityp. Erlaubt sind: {allowed}."

    file_storage.stream.seek(0)
    expected_format, _ = sniff_format(file_storage.stream.read(16))
    file_storage.stream.seek(0)
    if expected_format is None:
        return "Die Datei ist kein unterstütztes Bild (PNG, JPEG, GIF oder WebP)."

    try:
        with PILImage.open(file_storage.stream) as img:
            if img.format != expected_format:
                return "Dateiinhalt und Bildformat passen nicht zusammen."
            width, height = img.size
            if width * height > current_app.config.get('MAX_IMAGE_PIXELS', 40_000_000):
                return "Das Bild ist zu groß oder potenziell schädlich."
            img.verify()
    except PILImage.DecompressionBombError:
        return "Das Bild ist zu groß oder potenziell schädlich."
    except Exception:
        return "Die Datei ist kein gültiges Bild."
    finally:
        file_storage.stream.seek(0)


def is_style_tag(tag_name):
    return bool(tag_name) and tag_name.strip().lower().endswith(STYLE_SUFFIX)


def normalize_style_name(style_name):
    if not style_name:
        return None
    style_name = style_name.strip().lower()
    return style_name or None


def extract_style_from_tag_names(tag_names):
    style_names = sorted(
        {
            normalize_style_name(name)
            for name in tag_names
            if is_style_tag(name)
        }
    )
    return style_names[0] if style_names else None


def split_style_and_tags(tag_names, style_override=None):
    normalized_tags = []
    seen = set()
    for name in tag_names:
        normalized = normalize_style_name(name)
        if not normalized or is_style_tag(normalized):
            continue
        if normalized not in seen:
            normalized_tags.append(normalized)
            seen.add(normalized)

    style_name = normalize_style_name(style_override) or extract_style_from_tag_names(tag_names)
    return style_name, normalized_tags


def get_style_choices():
    rows = (
        db.session.query(Image.style)
        .filter(Image.style.isnot(None))
        .filter(Image.style != '')
        .distinct()
        .order_by(func.lower(Image.style))
        .all()
    )
    return [row[0] for row in rows if row[0]]


def extract_tag_from_filename(filename):
    """Extracts a tag from the filename by removing extension and UUID suffix."""
    base_name = os.path.splitext(filename)[0]
    parts = base_name.split('_')
    
    if len(parts) > 1:
        last_part = parts[-1]
        if re.match(r'^[a-fA-F0-9]+$', last_part) or re.match(r'^\d+$', last_part):
            parts.pop()
    
    tag_name = " ".join(parts).strip().lower()
    return tag_name

def cleanup_orphaned_tags():
    """Löscht Tags, die keinem Bild mehr zugeordnet sind."""
    try:
        orphaned_tags = Tag.query.filter(~Tag.images.any()).all()
        for tag in orphaned_tags:
            db.session.delete(tag)
        if orphaned_tags:
            db.session.commit()
            current_app.logger.info(f"Bereinigt: {len(orphaned_tags)} verwaiste Tags gelöscht.")
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Fehler bei der Tag-Bereinigung: {e}")
