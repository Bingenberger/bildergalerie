from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from ai_manager import AIManager

db = SQLAlchemy()
login_manager = LoginManager()
ai_manager = AIManager()  # bleibt ohne GALLERY_AI_KEY_FILE ausgeschaltet
