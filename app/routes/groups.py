from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Group, GroupMember, GroupMessage
from firebase_admin import firestore

bp = Blueprint("groups", __name__, url_prefix="/group")

@bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        members = request.form.getlist("members")
        if not name:
            flash("Nom requis", "danger")
            return redirect(url_for("groups.create"))
        g = Group(name=name)
        db.session.add(g)
        db.session.flush()
        all_uids = set(members + [current_user.id])
        for uid in all_uids:
            db.session.add(GroupMember(group_id=g.id, user_uid=uid))
        db.session.commit()
        flash("Groupe créé", "success")
        return redirect(url_for("groups.view", group_id=g.id))
    fs = firestore.client()
    users = [ {"uid": d.id, "display_name": d.to_dict().get("display_name", d.id)} for d in fs.collection("users").stream() if d.id != current_user.id ]
    return render_template("group_create.html", users=users)

@bp.route("/<int:group_id>", methods=["GET", "POST"])
@login_required
def view(group_id):
    group = Group.query.get_or_404(group_id)
    member = GroupMember.query.filter_by(group_id=group_id, user_uid=current_user.id).first()
    if not member:
        abort(403)
    if request.method == "POST":
        content = (request.form.get("content") or "").strip()
        if content:
            gm = GroupMessage(group_id=group_id, sender_uid=current_user.id, content=content)
            db.session.add(gm)
            db.session.commit()
        return redirect(url_for("groups.view", group_id=group_id))
    msgs = GroupMessage.query.filter_by(group_id=group_id).order_by(GroupMessage.timestamp.asc()).all()
    return render_template("group_chat.html", group=group, msgs=msgs)
