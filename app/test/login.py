import firebase_admin
from firebase_admin import credentials
from firebase_admin import auth

     # Chemin vers votre fichier de configuration (google-services.json ou firebase_admin.json)
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
try:
         user = auth.get_user_by_email('user@example.com')
         print(f"Utilisateur trouvé: {user.uid}")
         print(f"Nom d'affichage: {user.display_name}")

except auth.UserNotFoundError:
         print("Utilisateur non trouvé.")
except Exception as e:
         print(f"Erreur lors de la récupération de l'utilisateur : {e}")