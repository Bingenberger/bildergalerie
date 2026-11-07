import os
import json
import hashlib
import secrets
import time
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, make_response, current_app, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import or_
from sqlalchemy.orm import selectinload
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from extensions import db, login_manager, ai_manager
from models import User, Image, Tag, ImageRequest
from security import login_allowed, login_succeeded
from utils import (create_thumbnail, create_display_image,
                   extract_tag_from_filename, cleanup_orphaned_tags,
                   validate_image_upload, split_style_and_tags,
                   get_style_choices, normalize_style_name, display_size,
                   detected_extension)

MIN_PASSWORD_LENGTH = 12
# Vergleichswert, damit unbekannte Namen gleich lange prüfen wie bekannte
_DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(16))

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()[:50]
        password = request.form.get('password', '')[:256]
        user = User.query.filter_by(username=username).first() if username else None
        if not login_allowed(username, user is not None):
            flash('Zu viele Fehlversuche. Bitte in 15 Minuten erneut versuchen.')
            return render_template('login.html'), 429
        valid = check_password_hash(user.password if user and user.password else _DUMMY_HASH, password)
        expired = bool(user and user.bootstrap_expires_at and user.bootstrap_expires_at < time.time())
        if user and valid and not expired:
            login_succeeded(username)
            session.clear()  # neue Sitzung, neues CSRF-Token
            login_user(user)
            if user.must_change_password:
                return redirect(url_for('admin.change_password'))
            return redirect(url_for('public.index'))
        flash('Erstzugang abgelaufen. Bitte neu einrichten.' if expired and valid else 'Ungültige Anmeldedaten')
        return render_template('login.html'), 401
    return render_template('login.html')

@admin_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('public.index'))

@admin_bp.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        old_password = request.form.get('old_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if not check_password_hash(current_user.password, old_password or ''):
            flash('Altes Passwort ist falsch.', 'danger')
            return redirect(url_for('admin.change_password'))
        
        if new_password != confirm_password:
            flash('Neue Passwörter stimmen nicht überein.', 'danger')
            return redirect(url_for('admin.change_password'))

        if not new_password or len(new_password) < MIN_PASSWORD_LENGTH or new_password == old_password:
            flash(f'Das neue Passwort braucht mindestens {MIN_PASSWORD_LENGTH} Zeichen und muss sich vom alten unterscheiden.', 'danger')
            return redirect(url_for('admin.change_password'))

        user = current_user._get_current_object()
        user.password = generate_password_hash(new_password)
        user.must_change_password = False
        user.bootstrap_expires_at = None
        # Andere Sitzungen enden; diese bleibt angemeldet
        user.session_version = (user.session_version or 0) + 1
        db.session.commit()
        login_user(user)
        flash('Passwort erfolgreich geändert.', 'success')
        return redirect(url_for('public.index'))

    return render_template('change_password.html')

@admin_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        file = request.files.get('file')
        validation_error = validate_image_upload(file, current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
        if validation_error:
            return jsonify({"status": "error", "message": validation_error}), 400

        content = file.read()
        file_hash = hashlib.md5(content).hexdigest()  # nur zur Dubletten-Erkennung
        file.seek(0)

        existing_image = Image.query.filter_by(file_hash=file_hash).first()
        if existing_image:
            return jsonify({"status": "error", "message": "Dieses Bild existiert bereits!"}), 409

        # Dateiname: bereinigter Wortstamm (für Schlagwort und Sammelsuche) + zufälliger Anteil;
        # die Endung folgt dem erkannten Bildformat, nicht der hochgeladenen Endung.
        base_name = os.path.splitext(secure_filename(file.filename))[0][:80].strip('._-')
        if not base_name:
            base_name = "bild"
        extension = detected_extension(file)
        filename = f"{base_name}_{secrets.token_hex(6)}{extension}"
        while Image.query.filter_by(filename=filename).first():
            filename = f"{base_name}_{secrets.token_hex(6)}{extension}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)

        try:
            file.save(save_path)

            create_thumbnail(filename)
            create_display_image(filename)
            width, height = display_size(filename)

            auto_tag_name = extract_tag_from_filename(file.filename)
            img = Image(filename=filename, reviewed=False, file_hash=file_hash, width=width, height=height)

            if auto_tag_name:
                tag = Tag.query.filter_by(name=auto_tag_name).first()
                if not tag:
                    tag = Tag(name=auto_tag_name)
                    db.session.add(tag)
                img.tags.append(tag)

            db.session.add(img)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Fehler beim Upload von {file.filename}: {e}")
            for folder, name in ((current_app.config['UPLOAD_FOLDER'], filename),
                                 (current_app.config['THUMBNAIL_FOLDER'], os.path.splitext(filename)[0] + '.webp'),
                                 (current_app.config['DISPLAY_FOLDER'], os.path.splitext(filename)[0] + '.webp')):
                if os.path.exists(os.path.join(folder, name)):
                    os.remove(os.path.join(folder, name))
            return jsonify({"status": "error", "message": "Upload fehlgeschlagen."}), 500

        return jsonify({"status": "success", "image_id": img.id}), 200
    
    return render_template('upload.html')

@admin_bp.route('/admin/fix_uploads', methods=['GET', 'POST'])
@admin_bp.route('/admin/repair_filename_tags', methods=['GET', 'POST'])
@login_required
def fix_uploads():
    if request.method == 'POST':
        file = request.files.get('file')
        validation_error = validate_image_upload(file, current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
        if validation_error:
            return jsonify({"status": "error", "message": validation_error}), 400

        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)

        existing_image = Image.query.filter_by(file_hash=file_hash).first()
        if existing_image:
            correct_tag_name = extract_tag_from_filename(file.filename)
            broken_tag_name = extract_tag_from_filename(secure_filename(file.filename))
            
            changed = False
            if correct_tag_name:
                correct_tag = Tag.query.filter_by(name=correct_tag_name).first()
                if not correct_tag:
                    correct_tag = Tag(name=correct_tag_name)
                    db.session.add(correct_tag)
                if correct_tag not in existing_image.tags:
                    existing_image.tags.append(correct_tag)
                    changed = True
            
            if broken_tag_name and broken_tag_name != correct_tag_name:
                broken_tag = Tag.query.filter_by(name=broken_tag_name).first()
                if broken_tag and broken_tag in existing_image.tags:
                    existing_image.tags.remove(broken_tag)
                    changed = True
            
            if changed:
                db.session.commit()
                cleanup_orphaned_tags()
                return jsonify({"status": "success", "message": "Fehlende Tags aus dem Original-Dateinamen ergänzt."}), 200
            return jsonify({"status": "success", "message": "Kein fehlender Dateinamen-Tag gefunden."}), 200
        return jsonify({"status": "error", "message": "Vorhandenes Bild zu dieser Datei nicht gefunden."}), 404
                 
    return render_template('fix_uploads.html')

@admin_bp.route('/upload_review', methods=['GET', 'POST'])
@login_required
def upload_review():
    page = request.values.get('page', 1, type=int)
    per_page = 100
    image_page = Image.query.filter_by(reviewed=False).order_by(Image.id.asc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )
    images = image_page.items
    style_choices = get_style_choices()
    
    if not images and request.method == 'GET':
        flash("Keine neuen Bilder zum Überprüfen.", "info")
        return redirect(url_for('public.index'))

    if request.method == 'POST':
        image_ids = [int(image_id) for image_id in request.form.getlist('image_ids') if image_id.isdigit()]
        images = Image.query.filter(Image.id.in_(image_ids)).order_by(Image.id.asc()).all()

        if not images:
            flash("Keine Bilder auf dieser Seite zum Speichern gefunden.", "warning")
            return redirect(url_for('admin.upload_review'))

        count = 0
        for img in images:
            count += 1
            raw_tags = request.form.get(f'tags_{img.id}', '')
            existing_tag_names = [tag.name for tag in img.tags]
            img.style = normalize_style_name(request.form.get(f'style_{img.id}', ''))
            img.ai_tool = request.form.get(f'ai_tool_{img.id}')
            img.prompt = request.form.get(f'prompt_{img.id}', '').strip()
            img.description = request.form.get(f'description_{img.id}', '').strip()
            
            new_tag_names = []
            try:
                 tag_data = json.loads(raw_tags)
                 if isinstance(tag_data, list):
                     new_tag_names = [t.get('value', '').strip().lower() for t in tag_data if isinstance(t, dict) and t.get('value')]
            except json.JSONDecodeError:
                 new_tag_names = [t.strip().lower() for t in raw_tags.split(',') if t.strip()]

            if not new_tag_names:
                new_tag_names = existing_tag_names

            extracted_style, filtered_tag_names = split_style_and_tags(new_tag_names, img.style)
            img.style = extracted_style
            img.tags = []

            for name in filtered_tag_names:
                tag = Tag.query.filter_by(name=name).first()
                if not tag:
                    tag = Tag(name=name)
                    db.session.add(tag)
                img.tags.append(tag)
            
            img.reviewed = True

        db.session.commit()
        cleanup_orphaned_tags()
        flash(f"{count} Bilder erfolgreich gespeichert.", "success")
        return redirect(url_for('admin.upload_review'))

    return render_template(
        'upload_review.html',
        images=images,
        image_page=image_page,
        style_choices=style_choices,
        per_page=per_page,
    )

@admin_bp.route('/edit_tags/<int:image_id>', methods=['POST'])
@login_required
def edit_tags(image_id):
    img = Image.query.get_or_404(image_id)
    tag_string = request.form.get('tags', '')
    img.style = normalize_style_name(request.form.get('style'))
    img.ai_tool = request.form.get('ai_tool')
    img.prompt = request.form.get('prompt')
    img.description = request.form.get('description')
    img.tags = []

    tag_names = []
    try:
        tag_data = json.loads(tag_string)
        if isinstance(tag_data, list):
            tag_names = [t.get('value', '').strip().lower() for t in tag_data if isinstance(t, dict) and t.get('value')]
    except json.JSONDecodeError:
        tag_names = [t.strip().lower() for t in tag_string.split(',') if t.strip()]

    extracted_style, filtered_tag_names = split_style_and_tags(tag_names, img.style)
    img.style = extracted_style

    for name in filtered_tag_names:
        tag = Tag.query.filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)
        img.tags.append(tag)

    page = request.form.get('page', 1, type=int)
    search_query = request.form.get('search_query', '')
    db.session.commit()
    cleanup_orphaned_tags()
    return redirect(url_for('public.index', page=page, search=search_query, _anchor=f"img{img.id}"))

@admin_bp.route('/batch_edit', methods=['GET', 'POST'])
@login_required
def batch_edit():
    if request.method == 'POST':
        image_ids = request.form.getlist('image_ids')
        action = request.form.get('action')
        page = request.form.get('page', 1, type=int)
        search_query = request.form.get('search_query', '').strip()
        per_page = request.form.get('per_page', 100, type=int)
        
        if not image_ids:
            flash("Keine Bilder ausgewählt.", "warning")
            return redirect(url_for('admin.batch_edit', page=page, search=search_query, per_page=per_page))

        if action == 'delete':
            count = 0
            for img_id in image_ids:
                img = Image.query.get(img_id)
                if img:
                    try:
                        paths = [
                            os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename),
                            os.path.join(current_app.config['THUMBNAIL_FOLDER'], img.webp_filename),
                            os.path.join(current_app.config['DISPLAY_FOLDER'], img.webp_filename)
                        ]
                        for p in paths:
                            if os.path.exists(p):
                                os.remove(p)
                    except Exception as e:
                        current_app.logger.error(f"Error deleting file for image {img_id}: {e}")
                    
                    db.session.delete(img)
                    count += 1
            db.session.commit()
            cleanup_orphaned_tags()
            flash(f"{count} Bilder gelöscht.", "success")
            return redirect(url_for('admin.batch_edit', page=page, search=search_query, per_page=per_page))

        # Update Logic
        new_tag_string = request.form.get('tags', '')
        new_style = normalize_style_name(request.form.get('style'))
        new_ai_tool = request.form.get('ai_tool')
        new_prompt = request.form.get('prompt')
        new_description = request.form.get('description')

        new_tag_names = []
        try:
             tag_data = json.loads(new_tag_string)
             if isinstance(tag_data, list):
                 new_tag_names = [t.get('value', '').strip().lower() for t in tag_data if isinstance(t, dict) and t.get('value')]
        except json.JSONDecodeError:
             new_tag_names = [t.strip().lower() for t in new_tag_string.split(',') if t.strip()]

        extracted_style, filtered_tag_names = split_style_and_tags(new_tag_names, new_style)

        tags_to_add = []
        for name in filtered_tag_names:
            tag = Tag.query.filter_by(name=name).first()
            if not tag:
                tag = Tag(name=name)
                db.session.add(tag)
            tags_to_add.append(tag)

        count = 0
        for img_id in image_ids:
            img = Image.query.get(img_id)
            if img:
                count += 1
                for tag in tags_to_add:
                    if tag not in img.tags:
                        img.tags.append(tag)

                if extracted_style is not None:
                    img.style = extracted_style
                
                if new_ai_tool:
                    img.ai_tool = new_ai_tool
                if new_prompt and new_prompt.strip():
                     img.prompt = new_prompt
                if new_description and new_description.strip():
                    img.description = new_description

        db.session.commit()
        cleanup_orphaned_tags()
        flash(f"{count} Bilder aktualisiert.", "success")
        return redirect(url_for('admin.batch_edit', page=page, search=search_query, per_page=per_page))

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 100, type=int)
    per_page = min(max(per_page, 25), 250)
    search_query = request.args.get('search', '').strip()
    style_choices = get_style_choices()

    query = Image.query.options(selectinload(Image.tags))
    if search_query:
        query = query.outerjoin(Image.tags).filter(
            or_(
                Image.filename.contains(search_query),
                Image.description.contains(search_query),
                Image.style.contains(search_query),
                Tag.name.contains(search_query),
            )
        ).distinct()

    images = query.order_by(Image.id.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )
    return render_template(
        'batch_edit.html',
        images=images,
        search_query=search_query,
        per_page=per_page,
        style_choices=style_choices,
    )

@admin_bp.route('/admin/requests/download')
@login_required
def download_requests():
    requests = ImageRequest.query.order_by(ImageRequest.timestamp.desc()).all()
    content = "# Offene Bildwünsche\n\n"
    if not requests:
        content += "Aktuell keine offenen Wünsche.\n"
    else:
        content += "| Wunsch | Datum |\n| :--- | :--- |\n"
        for req in requests:
            date_str = req.timestamp.strftime('%Y-%m-%d %H:%M')
            content += f"| {req.tag_request} | {date_str} |\n"
    
    response = make_response(content)
    response.headers['Content-Disposition'] = 'attachment; filename=wuensche.md'
    response.mimetype = 'text/markdown'
    return response

@admin_bp.route('/api/generate_ai_metadata/<int:image_id>', methods=['POST'])
@login_required
def generate_ai_metadata(image_id):
    if not ai_manager.enabled:
        return jsonify({'status': 'error', 'message': 'KI-Metadaten sind nicht eingerichtet.'}), 503
    img = Image.query.get_or_404(image_id)
    thumbnail_path = os.path.join(current_app.config['THUMBNAIL_FOLDER'], img.webp_filename)
    display_path = os.path.join(current_app.config['DISPLAY_FOLDER'], img.webp_filename)
    original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
    
    image_path = original_path
    if os.path.exists(thumbnail_path):
        image_path = thumbnail_path
    elif os.path.exists(display_path):
        image_path = display_path

    if not os.path.exists(image_path):
         return jsonify({'status': 'error', 'message': 'Bilddatei nicht gefunden.'}), 404

    result = ai_manager.analyze_image(image_path)
    if not result:
        return jsonify({'status': 'error', 'message': 'Fehler bei der KI-Analyse.'}), 500

    return jsonify({
        'status': 'success', 
        'description': result.get('description', ''),
        'tags': result.get('tags', [])
    })

@admin_bp.route('/api/generate_ai_metadata_batch', methods=['POST'])
@login_required
def generate_ai_metadata_batch():
    if not ai_manager.enabled:
        return jsonify({'status': 'error', 'message': 'KI-Metadaten sind nicht eingerichtet.'}), 503
    data = request.get_json(silent=True) or {}
    image_ids = [i for i in data.get('image_ids', []) if isinstance(i, int)][:100]
    count = 0
    
    for img_id in image_ids:
        img = Image.query.get(img_id)
        if img:
            thumbnail_path = os.path.join(current_app.config['THUMBNAIL_FOLDER'], img.webp_filename)
            display_path = os.path.join(current_app.config['DISPLAY_FOLDER'], img.webp_filename)
            original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
            
            image_path = original_path
            if os.path.exists(thumbnail_path):
                image_path = thumbnail_path
            elif os.path.exists(display_path):
                image_path = display_path
                
            if os.path.exists(image_path):
                res = ai_manager.analyze_image(image_path)
                if res:
                    if not img.description: 
                        img.description = res.get('description', '')[:200]
                    
                    new_tags = res.get('tags', [])
                    for t_name in new_tags:
                        tag = Tag.query.filter_by(name=t_name).first()
                        if not tag:
                            tag = Tag(name=t_name)
                            db.session.add(tag)
                        if tag not in img.tags:
                            img.tags.append(tag)
                    count += 1
    
    db.session.commit()
    return jsonify({'status': 'success', 'processed': count})
