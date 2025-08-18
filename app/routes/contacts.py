from asyncio.log import logger
from datetime import datetime , timedelta
import logging
from flask import Blueprint, flash, render_template
from flask_login import login_required, current_user
# from firebase_admin import firestore
from firebase_admin import credentials, auth, firestore, storage
from google.cloud.firestore_v1.base_query import FieldFilter

from app.routes.chat import get_chat_id

bp = Blueprint("contacts", __name__)
fs = firestore.client()
@bp.route("/", endpoint="list")
@login_required
def contacts():
    try:
        current_uid = current_user.id
        contacts_list = []
        
        # Récupère tous les utilisateurs sauf l'actuel
        users_ref = fs.collection("users").stream()
        
        for user in users_ref:
            user_id = user.id
            if user_id != current_uid:
                user_data = user.to_dict()
                chat_id = get_chat_id(current_uid, user_id)
                
                # Compter les messages non lus pour cette conversation
                unread_count = fs.collection("conversations").document(chat_id)\
                              .collection("messages")\
                              .where("read", "==", False)\
                              .where("sender_id", "==", user_id)\
                              .count().get()[0][0].value
                
                contacts_list.append({
                    "uid": user_id,
                    "display_name": user_data.get("display_name", user_id),
                    "email": user_data.get("email", ""),
                    "is_online": user_data.get("is_online", False),
                    "last_seen": user_data.get("last_seen"),
                    "unread_count": unread_count
                })
                contacts_list.sort(key=lambda x: (-x['unread_count'], -x['is_online']))

        return render_template("contact.html", contacts=contacts_list)
    
    except Exception as e:
        logging.error(f"Erreur list_contacts: {e}")
        flash("Erreur de chargement des contacts", "danger")
        return render_template("contacts.html", contacts=[])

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
        docs = fs.collection("users").stream()  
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
