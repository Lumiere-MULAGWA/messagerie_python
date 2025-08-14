import os
from datetime import datetime, timedelta
from io import BytesIO
import requests
from PIL import Image

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from firebase_admin import credentials, firestore, initialize_app, auth as admin_auth

from app.config import Config
from models import db, Message, Group, GroupMember, Status

# --- App & Firebase ---
app = Flask(__name__)
app.config.from_object(Config)

# DB
db.init_app(app)
with app.app_context():
    db.create_all()

# Firebase Admin
cred = credentials.Certificate(app.config['FIREBASE_SERVICE_ACCOUNT'])
firebase_app = initialize_app(cred)
fs = firestore.client()

# Login Manager (wrapper mince pour session)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

class FirebaseUser(UserMixin):
    def __init__(self, uid, email, display_name=None):
        self.id = uid
        self.email = email
        self.display_name = display_name or email.split('@')[0]

@login_manager.user_loader
def load_user(uid):
    try:
        user = admin_auth.get_user(uid)
        return FirebaseUser(uid=user.uid, email=user.email or 'unknown@example.com', display_name=user.display_name)
    except Exception:
        return None

# --- Utils ---

def ensure_firestore_profile(uid: str, email: str, display_name: str):
    doc_ref = fs.collection('users').document(uid)
    doc = doc_ref.get()
    data = {
        'email': email,
        'display_name': display_name,
        'last_seen': firestore.SERVER_TIMESTAMP,
        'online': True,
    }
    if doc.exists:
        doc_ref.update(data)
    else:
        doc_ref.set(data)

# --- Auth ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        # Firebase REST signInWithPassword
        try:
            api_key = app.config['FIREBASE_WEB_API_KEY']
            url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
            payload = {"email": email, "password": password, "returnSecureToken": True}
            r = requests.post(url, json=payload, timeout=10)
            r.raise_for_status()
            data = r.json()
            id_token = data['idToken']
            user_info = admin_auth.verify_id_token(id_token)
            uid = user_info['uid']
            fb_user = admin_auth.get_user(uid)
            user = FirebaseUser(uid=uid, email=fb_user.email or email, display_name=fb_user.display_name or email)
            login_user(user)
            ensure_firestore_profile(uid, user.email, user.display_name)
            flash('Connecté !', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            flash(f"Connexion échouée: {e}", 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        display_name = request.form.get('display_name') or email
        try:
            user = admin_auth.create_user(email=email, password=password, display_name=display_name)
            ensure_firestore_profile(user.uid, email, display_name)
            flash('Compte créé, vous pouvez vous connecter.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f"Inscription échouée: {e}", 'danger')
    return render_template('login.html', register=True)

@app.route('/logout')
@login_required
def logout():
    # Mise à jour Firestore (offline)
    try:
        fs.collection('users').document(current_user.id).update({
            'online': False,
            'last_seen': firestore.SERVER_TIMESTAMP
        })
    except Exception:
        pass
    logout_user()
    return redirect(url_for('login'))

# --- Pages ---
@app.route('/')
@login_required
def dashboard():
    # Mes groupes + dernier messages
    groups = Group.query.join(GroupMember).filter(GroupMember.member_uid == current_user.id).all()
    last_directs = (Message.query
                    .filter(((Message.sender_uid == current_user.id) | (Message.recipient_uid == current_user.id)) & (Message.group_id == None))
                    .order_by(Message.created_at.desc())
                    .limit(20).all())
    return render_template('dashboard.html', groups=groups, last_directs=last_directs)

@app.route('/contacts')
@login_required
def contacts():
    # Tous les utilisateurs Firestore (sauf moi)
    docs = fs.collection('users').order_by('display_name').stream()
    users = []
    for d in docs:
        u = d.to_dict()
        if d.id != current_user.id:
            users.append({'uid': d.id, **u})
    return render_template('contacts.html', users=users)

# --- 1–1 Chat ---
@app.route('/chat/<uid>', methods=['GET', 'POST'])
@login_required
def chat(uid):
    # POST = envoyer message
    if request.method == 'POST':
        content = request.form.get('content')
        if content:
            m = Message(sender_uid=current_user.id, recipient_uid=uid, content=content)
            db.session.add(m)
            db.session.commit()
        return redirect(url_for('chat', uid=uid))

    # GET = afficher conversation
    msgs = (Message.query
            .filter(
                ((Message.sender_uid == current_user.id) & (Message.recipient_uid == uid)) |
                ((Message.sender_uid == uid) & (Message.recipient_uid == current_user.id))
            )
            .order_by(Message.created_at.asc())
            .all())

    # Récup info destinataire depuis Firestore
    try:
        user_doc = fs.collection('users').document(uid).get()
        peer = user_doc.to_dict() if user_doc.exists else {'display_name': uid, 'email': ''}
    except Exception:
        peer = {'display_name': uid, 'email': ''}

    return render_template('chat.html', msgs=msgs, peer=peer, peer_uid=uid)

# --- Groupes ---
@app.route('/group/create', methods=['GET', 'POST'])
@login_required
def group_create():
    if request.method == 'POST':
        name = request.form.get('name')
        members = request.form.getlist('members')  # récupère tous les UID sélectionnés
        if name and members:
            g = Group(name=name, owner_uid=current_user.id)
            db.session.add(g)
            db.session.flush()  # pour avoir l'ID du groupe

            # ajouter moi-même
            gm_self = GroupMember(group_id=g.id, member_uid=current_user.id)
            db.session.add(gm_self)

            # ajouter les autres membres
            for m in members:
                gm = GroupMember(group_id=g.id, member_uid=m)
                db.session.add(gm)

            db.session.commit()
            flash('Groupe créé !', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Nom et membres obligatoires', 'danger')

    # récupérer tous les utilisateurs sauf moi
    docs = fs.collection('users').order_by('display_name').stream()
    users = [{'uid': d.id, **d.to_dict()} for d in docs if d.id != current_user.id]
    return render_template('group_create.html', users=users)

@app.route('/group/<int:group_id>', methods=['GET', 'POST'])
@login_required
def group_chat(group_id):
    group = Group.query.get_or_404(group_id)

    # vérifier que je suis membre
    if not GroupMember.query.filter_by(group_id=group_id, member_uid=current_user.id).first():
        abort(403)

    if request.method == 'POST':
        content = request.form.get('content')
        if content:
            m = Message(sender_uid=current_user.id, group_id=group_id, content=content)
            db.session.add(m)
            db.session.commit()
        return redirect(url_for('group_chat', group_id=group_id))

    msgs = Message.query.filter_by(group_id=group_id).order_by(Message.created_at.asc()).all()
    return render_template('group_chat.html', group=group, msgs=msgs)

# --- Statuts (photos éphémères) ---
@app.route('/status/upload', methods=['GET', 'POST'])
@login_required
def status_upload():
    if request.method == 'POST':
        if 'photo' not in request.files:
            flash('Pas de fichier sélectionné', 'danger')
            return redirect(request.url)
        file = request.files['photo']
        if file.filename == '':
            flash('Pas de fichier sélectionné', 'danger')
            return redirect(request.url)
        
        # sauvegarder fichier
        img = Image.open(file.stream)
        filename = f"{current_user.id}_{int(datetime.utcnow().timestamp())}.jpg"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        img.save(filepath)

        expire_at = datetime.utcnow() + timedelta(seconds=app.config['STATUS_TTL_SECONDS'])
        s = Status(user_uid=current_user.id, image_path=filename, expire_at=expire_at)
        db.session.add(s)
        db.session.commit()

        flash('Statut posté !', 'success')
        return redirect(url_for('dashboard'))
    return render_template('status_upload.html')

@app.route('/status')
@login_required
def status_list():
    now = datetime.utcnow()
    statuses = Status.query.filter(Status.expire_at > now).all()
    return render_template('status_list.html', statuses=statuses)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --- Nettoyage statuts expirés ---
@app.before_request
def cleanup_statuses():
    now = datetime.utcnow()
    expired = Status.query.filter(Status.expire_at <= now).all()
    for s in expired:
        try:
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], s.image_path))
        except FileNotFoundError:
            pass
        db.session.delete(s)
    db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
