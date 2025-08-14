import firebase_admin
from firebase_admin import credentials
from firebase_admin import auth

     # Chemin vers votre fichier de configuration (google-services.json ou firebase_admin.json)
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
try:
         user = auth.create_user(
             email='user@example.com',
             email_verified=False,
             password='123456',
             display_name='Nevile Godard',
             disabled=False
         )
         print(f"Utilisateur créé avec l'UID : {user.uid}")
except Exception as e:
         print(f"Erreur lors de la création de l'utilisateur : {e}")