import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'devkey')
    SQLALCHEMY_DATABASE_URI = os.getenv('SQLALCHEMY_DATABASE_URI', 'sqlite:///chat.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FIREBASE_WEB_API_KEY = os.getenv('FIREBASE_WEB_API_KEY')
    FIREBASE_PROJECT_ID = os.getenv('FIREBASE_PROJECT_ID')
    FIREBASE_SERVICE_ACCOUNT = os.getenv('FIREBASE_SERVICE_ACCOUNT', 'serviceAccountKey.json')
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')
    STATUS_TTL_SECONDS = int(os.getenv('STATUS_TTL_SECONDS', '180'))