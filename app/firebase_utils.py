import pyrebase
from app.config import FIREBASE_CONFIG

firebase = pyrebase.initialize_app(FIREBASE_CONFIG)
auth = firebase.auth()
db_firestore = firebase.database()

def register_user(email, password, display_name):
    user = auth.create_user_with_email_and_password(email, password)
    uid = user['localId']

    db_firestore.child("users").child(uid).set({
        "display_name": display_name,
        "email": email
    })
    return uid

def login_user(email, password):
    return auth.sign_in_with_email_and_password(email, password)

def get_all_users():
    users = db_firestore.child("users").get()
    if not users.each():
        return []
    return [u.val() for u in users.each()]
