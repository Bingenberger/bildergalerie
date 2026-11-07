import os
import json
import zipfile
import tempfile
import time
from flask import Blueprint, render_template, request, jsonify, send_file, flash, redirect, url_for, after_this_request, current_app, session
from flask_login import current_user
from extensions import db
from models import Image, Tag, ImageRequest
from utils import get_style_choices

MAX_COLLECT_TERMS = 200
MAX_ZIP_IMAGES = 200


def visible_images():
    """Nicht freigegebene Bilder sehen nur Angemeldete."""
    query = Image.query
    if not current_user.is_authenticated:
        query = query.filter(Image.reviewed.is_(True))
    return query

public_bp = Blueprint('public', __name__)

@public_bp.route('/')
def index():
    search_query = request.args.get('search')
    search_scope = request.args.get('scope', 'both')
    filter_styles_json = request.args.get('filter_tags')
    
    page = request.args.get('page', 1, type=int)
    per_page = 24

    query = visible_images()
    needs_distinct = False

    # 1. Filter by specific tags (AND)
    filter_styles = []
    if filter_styles_json:
        try:
            tag_data = json.loads(filter_styles_json)
            if isinstance(tag_data, list):
                filter_styles = [str(t.get('value', '')).strip().lower() for t in tag_data if isinstance(t, dict) and 'value' in t]
                if filter_styles:
                    query = query.filter(Image.style.in_(filter_styles))
        except json.JSONDecodeError:
            pass

    # 2. Text Search
    from sqlalchemy import or_
    if search_query:
        try:
             tag_data = json.loads(search_query)
             if isinstance(tag_data, list):
                 search_terms = [str(t.get('value', '')) for t in tag_data if isinstance(t, dict) and 'value' in t]
                 query = query.join(Image.tags).filter(Tag.name.in_(search_terms))
                 search_query = " ".join(search_terms)
                 needs_distinct = True
             else:
                 raise ValueError("Not a list")
        except (json.JSONDecodeError, ValueError):
            if search_scope == 'description':
                query = query.filter(Image.description.contains(search_query))
            elif search_scope == 'tags':
                query = query.join(Image.tags).filter(Tag.name.contains(search_query))
                needs_distinct = True
            else: # both
                query = query.join(Image.tags, isouter=True).filter(
                    or_(
                        Image.description.contains(search_query),
                        Image.style.contains(search_query),
                        Tag.name.contains(search_query)
                    )
                )
                needs_distinct = True

    if needs_distinct:
        query = query.distinct()

    query = query.order_by(Image.id.desc())
    images = query.paginate(page=page, per_page=per_page, error_out=False)
    
    request_count = 0
    if current_user.is_authenticated:
        request_count = ImageRequest.query.count()

    return render_template('index.html', images=images, 
                           search_query=search_query, 
                           search_scope=search_scope,
                           filter_tags=filter_styles_json,
                           style_choices=get_style_choices(),
                           request_count=request_count)

@public_bp.route('/autocomplete/tags')
def autocomplete_tags():
    term = request.args.get('term', '').lower()
    style_only = request.args.get('style_only', 'false') == 'true'

    if style_only:
        styles = [style for style in get_style_choices() if term in style.lower()]
        return jsonify(styles[:20])

    query = Tag.query.filter(Tag.name.contains(term))
    tags = query.limit(20).all()
    return jsonify([tag.name for tag in tags])

@public_bp.route('/api/tags')
def search_tags():
    query = request.args.get('query', '').lower()
    if len(query) < 3:
        return jsonify([])
    tags = Tag.query.filter(Tag.name.contains(query)).all()
    return jsonify([tag.name for tag in tags])

@public_bp.route('/api/request_image', methods=['POST'])
def request_image():
    import re
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('tag'), str):
        return jsonify({'status': 'error', 'message': 'Kein Begriff eingegeben.'}), 400

    last_request_at = session.get('last_image_request_at', 0)
    cooldown = current_app.config['IMAGE_REQUEST_COOLDOWN_SECONDS']
    now = time.time()
    if now - last_request_at < cooldown:
        wait_seconds = max(1, int(cooldown - (now - last_request_at)))
        return jsonify({
            'status': 'error',
            'message': f'Bitte warte {wait_seconds} Sekunden vor dem nächsten Wunsch.'
        }), 429
    
    tag_name = data['tag'].strip().lower()
    
    if len(tag_name) < 3:
        return jsonify({'status': 'error', 'message': 'Begriff zu kurz (min. 3 Zeichen).'}), 400
    if len(tag_name) > 30:
        return jsonify({'status': 'error', 'message': 'Begriff zu lang (max. 30 Zeichen).'}), 400
    if not re.match(r'^[\w\s\-äöüÄÖÜß]+$', tag_name):
         return jsonify({'status': 'error', 'message': 'Ungültige Zeichen enthalten.'}), 400

    if Tag.query.filter_by(name=tag_name).first():
        return jsonify({'status': 'exists', 'message': 'Dazu gibt es schon Bilder!'})

    if ImageRequest.query.filter_by(tag_request=tag_name).first():
        return jsonify({'status': 'exists', 'message': 'Dieser Wunsch wurde schon gemeldet.'})

    if ImageRequest.query.count() >= current_app.config['MAX_OPEN_IMAGE_REQUESTS']:
        return jsonify({'status': 'error', 'message': 'Die Wunschliste ist gerade voll. Bitte später erneut versuchen.'}), 429

    new_request = ImageRequest(tag_request=tag_name)
    db.session.add(new_request)
    db.session.commit()
    session['last_image_request_at'] = now
    
    return jsonify({'status': 'success', 'message': 'Wunsch gespeichert!'})

@public_bp.route('/download/<filename>')
def download(filename):
    from api import send_media
    return send_media('UPLOAD_FOLDER', filename, as_attachment=True)

@public_bp.route('/license')
def license():
    return render_template('license.html')

@public_bp.route('/collect', methods=['GET', 'POST'])
def collect():
    style_choices = get_style_choices()
    
    if request.method == 'POST':
        wordlist = request.form.get('wordlist', '')
        selected_styles = [style.strip().lower() for style in request.form.getlist('styles') if style.strip()]

        lines = [line.strip()[:60] for line in wordlist.split('\n') if line.strip()][:MAX_COLLECT_TERMS]
        found_images = []
        not_found = []
        seen_ids = set()
        
        for term in lines:
            parts = term.split()
            if parts and parts[0].lower() in ['der', 'die', 'das', 'ein', 'eine'] and len(parts) > 1:
                term = " ".join(parts[1:])
            
            search_term = term.replace(' ', '_')
            try:
                escaped = search_term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
                query = visible_images().filter(Image.filename.ilike(f"{escaped}%", escape='\\'))
                if selected_styles:
                    query = query.filter(Image.style.in_(selected_styles))
                
                matches = query.all()
                if matches:
                    for img in matches:
                        if img.id not in seen_ids:
                            found_images.append(img)
                            seen_ids.add(img.id)
                else:
                    not_found.append(term)
            except Exception as e:
                current_app.logger.error(f"Error searching for {term}: {e}")
                not_found.append(term)
        
        return render_template('collect_results.html', images=found_images, not_found=not_found)
        
    return render_template('collect.html', style_tags=style_choices)

@public_bp.route('/collect/download', methods=['POST'])
def collect_download():
    image_ids = [int(i) for i in request.form.getlist('image_ids') if i.isdigit()][:MAX_ZIP_IMAGES]
    if not image_ids:
        flash("Keine Bilder zum Download ausgewählt.", "warning")
        return redirect(url_for('public.collect'))
        
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
    zip_path = temp_file.name
    temp_file.close()
    
    try:
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for img_id in image_ids:
                img = visible_images().filter(Image.id == img_id).first()
                if img:
                    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], img.filename)
                    if os.path.exists(file_path):
                        zipf.write(file_path, arcname=img.filename)
                        
        @after_this_request
        def remove_file(response):
            try:
                os.remove(zip_path)
            except Exception as e:
                current_app.logger.error(f"Error removing temp zip: {e}")
            return response
            
        return send_file(zip_path, as_attachment=True, download_name='bilder_sammlung.zip')
        
    except Exception as e:
        current_app.logger.error(f"Error creating zip: {e}")
        flash("Fehler beim Erstellen der ZIP-Datei.", "danger")
        return redirect(url_for('public.collect'))
