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
    def __init__(self, uid, email):
        self.id = uid
        self.email = email

# Flask-Login user_loader
login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = "auth.login"

@login_manager.user_loader
def load_user(user_id):
    fs = firestore.client()
    doc = fs.collection("users").document(user_id).get()
    if doc.exists:
        data = doc.to_dict()
        return User(uid=user_id, email=data.get("email"))
    return None

# ===================== ROUTES =====================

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
            # save profile to firestore
            fs = firestore.client()
            fs.collection("users").document(user.uid).set({
                "email": email,
                "display_name": display_name
            })
            flash("Compte créé. Connectez-vous.", "success")
            return redirect(url_for("auth.login"))
        except Exception as e:
            flash(f"Erreur inscription: {e}", "danger")
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if not email or not password:
            flash("Email et mot de passe requis.", "danger")
            return redirect(url_for("auth.login"))

        
        api_key = os.environ.get('FIREBASE_WEB_API_KEY')

        try:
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
            user = User(uid=uid, email=email)
            login_user(user)

            flash("Connecté avec succès.", "success")
            # Dans auth.py, fonction login()
            return redirect(url_for("contacts.dashboard"))  # Au lieu de contacts.dashboard

        except Exception as e:
            flash(f"Erreur login: {e}", "danger")
            return redirect(url_for("auth.login"))

    return render_template("login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Déconnecté.", "info")
    return redirect(url_for("auth.login"))


@bp.before_request
def check_session():
    if request.endpoint in ['auth.login', 'static']:
        return
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login', next=request.url))