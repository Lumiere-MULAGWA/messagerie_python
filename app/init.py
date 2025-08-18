import os
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, firestore, storage
from flask import Flask ,redirect, url_for 
from .config import Config
from .extensions import db, login_manager
from app.extensions import db, login_manager
from flask_login import LoginManager , UserMixin
from datetime import datetime, timedelta

class User(UserMixin):
    def __init__(self, uid, email, is_online=True, display_name=None):
        self.id = uid
        self.email = email
        self.is_online = is_online
        self.display_name = display_name or email.split('@')[0] 
    
    def __repr__(self):
        return f"User(id={self.id}, email={self.email}, is_online={self.is_online}), display_name={self.display_name})"


def create_app():
    app = Flask(__name__)
    
    # Configuration obligatoire pour SQLAlchemy
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///messagerie.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config.from_object(Config)

    # Initialisez les extensions avec l'app
    db.init_app(app)
    login_manager.init_app(app)
    
    login_manager.login_view = 'auth.login'
    @login_manager.user_loader
    def load_user(user_id):
        from firebase_admin import auth
        try:
            user_record = auth.get_user(user_id)
            return User(uid=user_id, email=user_record.email)
        except:
            return None
    if not firebase_admin._apps:
        # Chemin vers votre fichier de credentials
        cred_path = os.path.join(os.path.dirname(__file__), '..', 'serviceAccountKey.json')
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    
    # Importez les modèles APRÈS avoir créé db
    from . import models
    
    # Créez les tables de la base de données
    with app.app_context():
        db.create_all()

    # register blueprints
    from .routes.auth import bp as auth_bp
    from .routes.contacts import bp as contacts_bp
    from .routes.chat import bp as chat_bp
    from .routes.groups import bp as groups_bp
    from .routes.status import bp as status_bp
    from .routes.main import bp as main_bp

    app.register_blueprint(auth_bp,url_prefix="/auth")
    app.register_blueprint(contacts_bp, url_prefix='/contacts')
    app.register_blueprint(chat_bp)
    app.register_blueprint(groups_bp)
    app.register_blueprint(status_bp)
    app.register_blueprint(main_bp, url_prefix='/')

    @app.template_filter('timesince')
    def timesince_filter(dt):
        if not dt:
            return "Jamais connecté"
            
        now = datetime.utcnow()
        diff = now - dt
        
        if diff < timedelta(minutes=1):
            return "À l'instant"
        elif diff < timedelta(hours=1):
            minutes = diff.seconds // 60
            return f"Il y a {minutes} minute{'s' if minutes > 1 else ''}"
        elif diff < timedelta(days=1):
            hours = diff.seconds // 3600
            return f"Il y a {hours} heure{'s' if hours > 1 else ''}"
        elif diff < timedelta(days=30):
            days = diff.days
            return f"Il y a {days} jour{'s' if days > 1 else ''}"
        elif diff < timedelta(days=365):
            months = diff.days // 30
            return f"Il y a {months} mois"
        else:
            return dt.strftime('le %d/%m/%Y')
   
    @app.route("/")
    def index():
        return redirect(url_for('auth.login'))

    return app
