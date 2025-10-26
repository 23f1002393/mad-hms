from sqlalchemy import select
from database import db_session
from models import User, Patient

from flask_wtf.form import FlaskForm
from wtforms import StringField, PasswordField, DateField
from wtforms.validators import DataRequired, Email, Length
from flask import Blueprint, render_template, redirect, flash, abort, url_for
from flask_login import LoginManager, login_user, logout_user, login_required

router = Blueprint("auth", __name__, url_prefix="/auth")


login_manager = LoginManager()


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])


class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    birthday = DateField("Date of Birth", validators=[DataRequired()])


@login_manager.user_loader
def load_user(id: int) -> User | None:
    return db_session.execute(select(User).where(User.id == id)).scalar_one_or_none()


@router.route("login", methods=("GET", "POST"))
def login():
    form = LoginForm(meta={"csrf": True})

    if form.validate_on_submit():
        user = db_session.execute(
            select(User).where(User.email == form.email.data)
        ).scalar_one_or_none()
        if user is None:
            flash("User with this email does not exist.", category="error")
            abort(422)
        login_user(user)
        flash("Logged in successfully.", category="success")
        return redirect(f"/{user.type}/dashboard")

    return render_template("auth/login.html", form=form)


@router.route("register", methods=("GET", "POST"))
def register():
    form = RegistrationForm(meta={"csrf": True})
    if form.validate_on_submit():
        if (
            form.password.data is None
            or form.email.data is None
            or form.username.data is None
            or form.birthday.data is None
        ):
            flash("Please fill out all required fields.", category="error")
            abort(422)

        existing_user = db_session.execute(
            select(User).where(User.email == form.email.data)
        ).scalar_one_or_none()

        if existing_user:
            flash("User with this email already exists.", category="error")
            abort(409, "User with this email already exists.")

        new_user = Patient(
            username=form.username.data,
            password=form.password.data,
            email=form.email.data,
            birthday=form.birthday.data,
        )

        db_session.add(new_user)
        db_session.commit()

        flash("Registration successful. Please log in.", category="success")
        return redirect(url_for("auth.login"))

    return render_template("patient/register.html", form=form)


@login_required
@router.route("logout")
def logout():
    logout_user()
    return redirect("/")
