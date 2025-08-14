from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from firebase_admin import firestore
from datetime import datetime
import logging
from ..extensions import db  # Si vous utilisez SQLAlchemy en parallèle

# Initialisation du Blueprint
bp = Blueprint("chat", __name__, url_prefix="/chat")
fs = firestore.client()  # Client Firestore

def get_chat_id(user1_id, user2_id):
    """Génère un ID de conversation unique et stable"""
    return f"{min(user1_id, user2_id)}_{max(user1_id, user2_id)}"

def get_user_data(uid):
    """Récupère les données d'un utilisateur"""
    user_ref = fs.collection("users").document(uid)
    user = user_ref.get()
    return user.to_dict() if user.exists else None

def save_message(chat_id, sender_id, content):
    """Enregistre un message dans Firestore"""
    messages_ref = fs.collection("conversations").document(chat_id)\
                   .collection("messages")
    messages_ref.add({
        "sender_id": sender_id,
        "content": content,
        "timestamp": datetime.now(),
        "read": False
    })

def get_conversation_messages(chat_id):
    """Récupère les messages d'une conversation"""
    try:
        messages_ref = fs.collection("conversations").document(chat_id)\
                       .collection("messages")\
                       .order_by("timestamp", direction=firestore.Query.ASCENDING)
        return [dict(id=doc.id, **doc.to_dict()) for doc in messages_ref.stream()]
    except Exception as e:
        logging.error(f"Erreur Firestore: {e}")
        return []

def mark_messages_as_read(chat_id, messages, current_user_id):
    """Marque les messages comme lus"""
    unread_messages = [
        msg for msg in messages 
        if not msg.get("read") and msg["sender_id"] != current_user_id
    ]
    
    if unread_messages:
        batch = fs.batch()
        for msg in unread_messages:
            msg_ref = fs.collection("conversations").document(chat_id)\
                       .collection("messages").document(msg["id"])
            batch.update(msg_ref, {"read": True})
        batch.commit()

@bp.route("/with/<uid>", methods=["GET", "POST"])
@login_required
def chat_with(uid):
    try:
        # 1. Vérification du contact
        contact_data = get_user_data(uid)
        if not contact_data:
            flash("Contact introuvable", "danger")
            return redirect(url_for("contacts.list"))
        
        chat_id = get_chat_id(current_user.id, uid)
        
        # 2. Traitement des messages POST
        if request.method == "POST":
            message_content = (request.form.get("content") or "").strip()
            if message_content:
                save_message(chat_id, current_user.id, message_content)
                return redirect(url_for("chat.chat_with", uid=uid))

        # 3. Récupération des messages
        messages = get_conversation_messages(chat_id)
        
        # 4. Marquage des messages comme lus
        mark_messages_as_read(chat_id, messages, current_user.id)

        return render_template("chat.html",
                            contact=contact_data,
                            messages=messages,
                            current_user_id=current_user.id)

    except Exception as e:
        logging.error(f"Erreur dans chat_with: {e}")
        flash("Une erreur est survenue", "danger")
        return redirect(url_for("main.index"))