from flask import Blueprint, render_template, redirect, url_for, abort, session, request

from server.models import User, Role, user_role
from server.database import db_session

from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import select

router = Blueprint("auth", __name__, url_prefix="/auth")


@router.route("login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if any(field is None for field in [email, password]):
            return abort(422)

        user = db_session.scalar(select(User).where(User.email == email))
        if not user or not check_password_hash(user.password, password):
            return abort(403)

        session["current_user"] = {"name": user.username, "email": user.email}
        return redirect(url_for(f"{user.roles[0].name}.dashboard"))

    return render_template("auth/login.html")


@router.route("register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        username = request.form.get("username")
        birthday = request.form.get("birthday")
        role = request.form.get("role")

        if any(
            field is None for field in [email, password, username, birthday, role]
        ) or role not in ("admin", "doctor", "patient"):
            return abort(422)

        birthday = date.fromisoformat(birthday)
        user = User(username, generate_password_hash(password), email, birthday)

        db_session.add(user)
        db_session.commit()

        role = db_session.scalar(select(Role).where(Role.name == role))
        db_session.execute(user_role.insert().values(user_id=user.id, role_id=role.id))
        db_session.commit()

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@router.route("logout")
def logout():
    session.pop("current_user")
    return redirect("/")
