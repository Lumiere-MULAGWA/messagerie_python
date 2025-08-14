# import os
# from pathlib import Path
# from dotenv import load_dotenv

# # Chemin absolu pour éviter les problèmes de chemins relatifs
# BASE_DIR = Path(__file__).parent.parent
# load_dotenv(BASE_DIR / '.env')

# class Config:
#     # Sécurité Flask
#     SECRET_KEY = os.environ['FLASK_SECRET_KEY']  # Obligatoire
#     SESSION_COOKIE_SECURE = True
#     PERMANENT_SESSION_LIFETIME = 86400  # 1 jour en secondes

#     # Base de données
#     SQLALCHEMY_DATABASE_URI = os.getenv(
#         'SQLALCHEMY_DATABASE_URI',
#         f"sqlite:///{BASE_DIR / 'instance' / 'chat.db'}"
#     )
#     SQLALCHEMY_TRACK_MODIFICATIONS = False

#     # Firebase
#     FIREBASE_CONFIG = {
#         'apiKey': os.environ['FIREBASE_WEB_API_KEY'],
#         'projectId': os.environ['FIREBASE_PROJECT_ID'],
#         'serviceAccount': BASE_DIR / os.getenv('FIREBASE_SERVICE_ACCOUNT', 'serviceAccountKey.json')
#     }

#     # Uploads
#     UPLOAD_FOLDER = BASE_DIR / 'uploads' / 'status'
#     UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)  # Crée le dossier si inexistant
#     STATUS_TTL_SECONDS = 120
#     MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB

#     # Initialisation automatique des dossiers nécessaires
#     (BASE_DIR / 'instance').mkdir(exist_ok=True)
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

class Config:
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or 'dev-key-very-secret'
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/instance/app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = 86400  # 1 day in seconds
    UPLOAD_FOLDER = BASE_DIR / 'uploads' / 'status'
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)  # Crée le dossier si inexistant
    STATUS_TTL_SECONDS = 180
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB