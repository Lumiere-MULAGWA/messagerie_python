from asyncio.log import logger
from flask import Blueprint, render_template
from flask_login import login_required, current_user
# from firebase_admin import firestore
from firebase_admin import credentials, auth, firestore, storage

bp = Blueprint("contacts", __name__)
fs = firestore.client()
@bp.route("/", endpoint="list")
@login_required
def contacts():
    """Affiche tous les utilisateurs sauf l'utilisateur connecté."""
    contacts_list = []

    try:
        # On récupère tous les users depuis Firestore
        users_ref = fs.collection("users").stream()
        for user_doc in users_ref:
            uid = user_doc.id
            data = user_doc.to_dict()

            # On n'affiche pas l'utilisateur connecté
            if uid != current_user.id:
                contacts_list.append({
                    "uid": uid,
                    "email": data.get("email", ""),
                    "display_name": data.get("display_name", uid),
                    "online": data.get("online", False)
                })
    except Exception as e:
        print("Erreur lors de la récupération des contacts:", e)

    return render_template("contact.html", contacts=contacts_list)

@bp.route("/dashboard")
@login_required
def dashboard():
    fs = firestore.client()
    users = []
    for doc in fs.collection("users").stream():
        data = doc.to_dict()
        uid = doc.id
        if uid == current_user.id:
            continue
        users.append({
            "uid": uid,
            "display_name": data.get("display_name", uid),
            "email": data.get("email", "")
        })
    return render_template("dashboard.html", contacts=users)


@bp.route("/liste")
@login_required
def contactss():
    users = []
    try:
        docs = fs.collection("users").stream()  # stream() → itérable
        for doc in docs:
            data = doc.to_dict()
            uid = doc.id
            if uid != current_user.id:
                users.append({
                    "uid": uid,
                    "display_name": data.get("display_name", uid),
                    "email": data.get("email", ""),
                    "online": data.get("online", False)
                })
    except Exception as e:
        print("Erreur contacts:", e)
    logger.info(f"Contacts: {users}")
    print(f"Contacts: {users}")
    return render_template("contact.html", contacts=users)
