import os
from flask import Flask, jsonify, request
from extensions import db, login_manager, ai_manager
from config import Config
from blueprints.public import public_bp
from blueprints.admin import admin_bp
from models import User
from werkzeug.security import generate_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from whitenoise import WhiteNoise
from security import generate_csrf_token, protect_from_csrf

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get('SECRET_KEY'):
        raise RuntimeError("SECRET_KEY ist nicht gesetzt. Bitte in der Umgebung oder .env hinterlegen.")

    # Initialize Extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'admin.login'
    
    # Initialize AI Manager (client is lazy-loaded anyway)
    # ai_manager is already initialized in extensions.py

    # Register Blueprints
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    # Middlewares
    app.wsgi_app = ProxyFix(
        app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
    )
    app.wsgi_app = WhiteNoise(app.wsgi_app, root='static/')

    @app.context_processor
    def inject_csrf_token():
        return {'csrf_token': generate_csrf_token}

    @app.before_request
    def csrf_protect():
        return protect_from_csrf()

    @app.errorhandler(413)
    def request_entity_too_large(_error):
        message = "Die Datei ist zu groß."
        if request.path.startswith('/api/') or request.is_json:
            return jsonify({"status": "error", "message": message}), 413
        return message, 413

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # App Initialization (Database & Folders)
    with app.app_context():
        # Ensure folders exist
        for folder in [app.config['UPLOAD_FOLDER'], 
                       app.config['THUMBNAIL_FOLDER'], 
                       app.config['DISPLAY_FOLDER']]:
            if not os.path.exists(folder):
                os.makedirs(folder)

        # Create Database
        db.create_all()
        from utils import ensure_style_schema
        ensure_style_schema()

        # Bootstrap Admin only when explicitly configured
        admin_username = app.config['DEFAULT_ADMIN_USERNAME']
        admin_password = app.config['DEFAULT_ADMIN_PASSWORD']
        if app.config['BOOTSTRAP_ADMIN'] and admin_password:
            if not User.query.filter_by(username=admin_username).first():
                admin = User(
                    username=admin_username,
                    password=generate_password_hash(admin_password),
                )
                db.session.add(admin)
                db.session.commit()
                app.logger.info("Bootstrap-Admin '%s' erstellt.", admin_username)
        elif User.query.count() == 0:
            app.logger.warning(
                "Kein Benutzer vorhanden. Lege einen Admin ueber DEFAULT_ADMIN_PASSWORD/BOOTSTRAP_ADMIN "
                "oder das Update-Skript an."
            )

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=app.config['PORT'], debug=True)
