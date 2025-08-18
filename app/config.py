import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent

class Config:
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY') or 'dev-key-very-secret'
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/instance/app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = 86400  
    UPLOAD_FOLDER = BASE_DIR / 'uploads' / 'status'
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True) 
    STATUS_TTL_SECONDS = 180
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  