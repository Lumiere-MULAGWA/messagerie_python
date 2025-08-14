# from flask_sqlalchemy import SQLAlchemy
# from datetime import datetime



# db = SQLAlchemy()

# class DirectMessage(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     sender_uid = db.Column(db.String(120), nullable=False)
#     recipient_uid = db.Column(db.String(120), nullable=False)
#     content = db.Column(db.Text, nullable=False)
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# class Group(db.Model):
#     __tablename__ = "groups"
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(128), nullable=False)

#     members = db.relationship("GroupMember", backref="groups", cascade="all, delete-orphan")
#     messages = db.relationship("GroupMessage", backref="groups", cascade="all, delete-orphan")

# class GroupMember(db.Model):
#     __tablename__ = "group_members"
#     id = db.Column(db.Integer, primary_key=True)
#     group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
#     user_uid = db.Column(db.String(128), nullable=False)

# class GroupMessage(db.Model):
#     __tablename__ = "group_messages"
#     id = db.Column(db.Integer, primary_key=True)
#     group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
#     sender_uid = db.Column(db.String(128), nullable=False)
#     content = db.Column(db.Text, nullable=False)
#     timestamp = db.Column(db.DateTime, default=datetime.utcnow)

# class Status(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     user_uid = db.Column(db.String(120), nullable=False)
#     image_path = db.Column(db.String(255), nullable=False)
#     expire_at = db.Column(db.DateTime, nullable=False)
    
from .extensions import db
from datetime import datetime
from app.extensions import db
from flask_login import UserMixin

class User(UserMixin, db.Model):
    id = db.Column(db.String(150), primary_key=True)
    username = db.Column(db.String(150), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)


class DirectMessage(db.Model):
    __tablename__ = "direct_messages"
    id = db.Column(db.Integer, primary_key=True)
    sender_uid = db.Column(db.String(128), nullable=False, index=True)
    recipient_uid = db.Column(db.String(128), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

class Group(db.Model):
    __tablename__ = "groups"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)

class GroupMember(db.Model):
    __tablename__ = "group_members"
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    user_uid = db.Column(db.String(128), nullable=False, index=True)

class GroupMessage(db.Model):
    __tablename__ = "group_messages"
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False, index=True)
    sender_uid = db.Column(db.String(128), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

class Status(db.Model):
    __tablename__ = "status"
    id = db.Column(db.Integer, primary_key=True)
    user_uid = db.Column(db.String(128), nullable=False, index=True)
    image_path = db.Column(db.String(256), nullable=False)
    expire_at = db.Column(db.DateTime, nullable=False, index=True)
