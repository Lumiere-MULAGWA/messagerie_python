import os
from firebase_admin import credentials

# Flask
SECRET_KEY = os.environ.get("SECRET_KEY", "dev_key")

# Base SQLite locale
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'messagerie.db')}"
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Firebase
FIREBASE_CREDENTIALS_PATH = os.path.join("serviceAccountKey.json")

# Nom du bucket Storage (trouvé dans Firebase → Storage → URL du bucket)
FIREBASE_STORAGE_BUCKET = "messagerie-python.appspot.com"

# URL base de la Realtime DB (si besoin)
FIREBASE_DATABASE_URL = "https://messagerie-python-default-rtdb.firebaseio.com/"

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

