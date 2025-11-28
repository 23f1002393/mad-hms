from sqlalchemy import select
from database import db
from models import User, Patient, Gender

from flask_wtf.form import FlaskForm
from wtforms import StringField, PasswordField, DateField
from wtforms.validators import DataRequired, Email, Length, AnyOf
from flask import Blueprint, render_template, redirect, flash, url_for, request
from flask_login import LoginManager, login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash

router = Blueprint("auth", __name__, url_prefix="/auth")


login_manager = LoginManager()
login_manager.login_view = "auth.login"


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])


class RegistrationForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    dob = DateField("Date of Birth", validators=[DataRequired()])
    gender = StringField(
        "Gender", validators=[DataRequired(), AnyOf(["male", "female"])]
    )


@login_manager.user_loader
def load_user(id: int) -> User | None:
    return db.session.execute(select(User).where(User.id == id)).scalar_one_or_none()


@router.route("login", methods=("GET", "POST"))
def login():
    form = LoginForm(meta={"csrf": True})

    if form.validate_on_submit():
        user = db.session.execute(
            select(User).where(User.email == form.email.data)
        ).scalar_one_or_none()
        if user is None:
            flash("User with this email does not exist.", category="error")
            return redirect(url_for("auth.login"), code=422)
        # verify password before logging in
        if not check_password_hash(user.password, form.password.data):
            flash("Invalid credentials.", category="error")
            return redirect(url_for("auth.login"), code=422)

        if user.is_blacklisted:
            flash(
                "Your account has been blacklisted. Please contact administrator.",
                category="error",
            )
            return redirect(url_for("auth.login"))

        login_user(user)
        flash("Logged in successfully.", category="success")

        next_page = request.args.get("next")
        if not next_page or not next_page.startswith("/"):
            next_page = f"/{user.type}/dashboard"

        return redirect(next_page)

    return render_template("auth/login.html", form=form)


@router.route("register", methods=("GET", "POST"))
def register():
    form = RegistrationForm(meta={"csrf": True})
    if form.validate_on_submit():
        if (
            form.password.data is None
            or form.email.data is None
            or form.username.data is None
            or form.dob.data is None
            or form.gender.data is None
        ):
            flash("Please fill out all required fields.", category="error")
            return redirect(url_for("auth.register"), code=422)

        existing_user = db.session.execute(
            select(User).where(User.email == form.email.data)
        ).scalar_one_or_none()

        if existing_user:
            flash("User with this email already exists.", category="error")
            return redirect(url_for("auth.register"), code=409)

        # store password as a hash
        new_user = Patient(
            username=form.username.data,
            password=generate_password_hash(form.password.data),
            email=form.email.data,
            dob=form.dob.data,
            gender=Gender.MALE if form.gender.data == "male" else Gender.FEMALE,
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful. Please log in.", category="success")
        return redirect(url_for("auth.login"))

    return render_template("patient/register.html", form=form)


@login_required
@router.route("logout")
def logout():
    logout_user()
    flash("User logged out successfully!", category="message")
    return redirect("/")
