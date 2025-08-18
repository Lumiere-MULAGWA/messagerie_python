# app/blueprints/auth.py
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user, UserMixin
from firebase_admin import auth as fb_auth, firestore
import requests
import os

import app

bp = Blueprint("auth", __name__)

# Flask-Login User class
class User(UserMixin):
    def __init__(self, uid, email, is_online=True, display_name=None):
        self.id = uid
        self.email = email
        self.is_online = is_online
        self.display_name = display_name or email.split('@')[0] 
    
    def __repr__(self):
        return f"User(id={self.id}, email={self.email}, is_online={self.is_online}) , dsisplay_name={self.display_name})"

# Flask-Login user_loader
login_manager = LoginManager()
# login_manager.init_app(app)
#login_manager.login_view = "auth.login"

# @login_manager.user_loader
# def load_user(user_id):
#     fs = firestore.client()
#     doc = fs.collection("users").document(user_id).get()
#     if doc.exists:
#         data = doc.to_dict()
#         return User(uid=user_id, email=data.get("email"))
#     return None

# ===================== ROUTES =====================
@login_manager.user_loader
# def load_user(user_id):
#     fs = firestore.client()
#     doc = fs.collection("users").document(user_id).get()
#     if doc.exists:
#         data = doc.to_dict()
#         return User(uid=user_id, email=data.get("email"))
#     return None
@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        display_name = request.form.get("name")

        if not email or not password or not display_name:
            flash("Tous les champs sont obligatoires.", "danger")
            return redirect(url_for("auth.register"))

        try:
            user = fb_auth.create_user(email=email, password=password, display_name=display_name)
           
            fs = firestore.client()
            fs.collection("users").document(user.uid).set({
                "email": email,
                "display_name": display_name
            })
            flash("Compte créé. Connectez-vous.", "success")
            return redirect(url_for("auth.register"))   
        except Exception as e:
            flash(f"Erreur inscription: {e}", "danger")
    return render_template("register.html")
@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email").strip()
        password = request.form.get("password")

        if not email or not password:
            flash("Email et mot de passe requis.", "danger")
            return redirect(url_for("auth.login"))

        api_key = os.environ.get('FIREBASE_WEB_API_KEY')

        try:
            # 1. Authentification Firebase
            r = requests.post(
                f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}",
                json={"email": email, "password": password, "returnSecureToken": True},
                timeout=10
            )
            data = r.json()

            if "error" in data:
                flash("Identifiants invalides.", "danger")
                return redirect(url_for("auth.login"))

            uid = data["localId"]
            fs = firestore.client()

            # 2. Récupération des données utilisateur existantes
            user_ref = fs.collection("users").document(uid)
            user_data = user_ref.get().to_dict() or {}
            
            # 3. Mise à jour du statut
            user_ref.update({
                "is_online": True,
                "last_seen": firestore.SERVER_TIMESTAMP,
                "email": email  # Mise à jour de l'email si changé
            })

            # 4. Création de l'objet User avec toutes les propriétés
            user = User(
                uid=uid,
                email=email,
                is_online=True,
                display_name=user_data.get("display_name")
            )

            login_user(user)
            flash("Connecté avec succès.", "success")
            return redirect(url_for("contacts.dashboard")) 

        except requests.exceptions.RequestException as e:
            flash("Erreur de connexion au serveur d'authentification", "danger")
        except Exception as e:
            flash(f"Erreur inattendue: {str(e)}", "danger")
        
        return redirect(url_for("auth.login"))

    return render_template("login.html")

@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Déconnecté.", "info")
    return redirect(url_for("auth.login"))

@login_manager.user_loader
def load_user(user_id):
    fs = firestore.client()
    doc = fs.collection("users").document(user_id).get()
    if doc.exists:
        data = doc.to_dict()
        return User(
            uid=user_id,
            email=data.get("email"),
            is_online=data.get("is_online", False),
            display_name=data.get("display_name")
        )
@bp.before_app_request
def update_last_seen():
    if current_user.is_authenticated:
        try:
            fs = firestore.client()
            fs.collection("users").document(current_user.id).update({
                "last_seen": firestore.SERVER_TIMESTAMP
            })
        except Exception as e:
            app.logger.error(f"Failed to update last_seen: {str(e)}")


# @bp.before_request
# def check_session():
#     if request.endpoint in ['auth.login', 'static']:
#         return
#     if not current_user.is_authenticated:
#         return redirect(url_for('auth.register', next=request.url))