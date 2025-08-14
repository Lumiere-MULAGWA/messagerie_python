from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, current_app
from flask_login import login_required, current_user
from firebase_admin import credentials, firestore, storage
from app.init import User
from ..extensions import db
from ..models import Status
from datetime import datetime, timedelta
import os
from PIL import Image
from werkzeug.utils import secure_filename

bp = Blueprint("status", __name__, url_prefix="/status")

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        # Vérification du fichier
        if 'photo' not in request.files:
            flash("Aucun fichier sélectionné", "danger")
            return redirect(request.url)
        
        file = request.files['photo']
        
        if file.filename == '':
            flash("Aucune image sélectionnée", "danger")
            return redirect(request.url)
            
        if not allowed_file(file.filename):
            flash("Format de fichier non supporté", "danger")
            return redirect(request.url)

        try:
            # Traitement de l'image
            img = Image.open(file.stream)
            
            # Conversion en RGB si nécessaire
            if img.mode != 'RGB':
                img = img.convert('RGB')
                
            img.thumbnail((1280, 1280))
            
            # Génération du nom de fichier sécurisé
            ts = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
            ext = secure_filename(file.filename).rsplit('.', 1)[1].lower()
            filename = f"{current_user.id}_{ts}.{ext}"
            
            # Création du dossier si inexistant
            os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            
            # Sauvegarde de l'image
            img.save(path, quality=85)
            
            # Enregistrement en base
            expire_at = datetime.utcnow() + timedelta(
                seconds=current_app.config.get("STATUS_TTL_SECONDS", 180)
            )
            
            caption = request.form.get('caption', '')
            
            s = Status(
                user_uid=current_user.id,
                image_path=filename,
                expire_at=expire_at
            )
            
            db.session.add(s)
            db.session.commit()
            
            flash("Statut publié avec succès", "success")
            return redirect(url_for("status.list"))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Erreur lors du traitement de l'image: {str(e)}", "danger")
            return redirect(request.url)
    
    return render_template("status_upload.html")

@bp.route("/")
@login_required
def list():
    # cleanup expired
    now = datetime.utcnow()
    expired = Status.query.filter(Status.expire_at <= now).all()
    for e in expired:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], e.image_path))
        except Exception:
            pass
        db.session.delete(e)
    db.session.commit()

    # fecht name user in statuses a partir de firebase
    fs = firestore.client()
    users = fs.collection("users").stream()
    user_dict = {user.id: user.to_dict().get("display_name", user.id) for user in users}
    statuses = Status.query.filter(Status.expire_at > now).order_by(Status.expire_at.desc()).all()
    return render_template("status_list.html", statuses=statuses ,name=user_dict.get(current_user.id, current_user.id))

@bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)
