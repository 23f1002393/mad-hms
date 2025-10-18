from flask import Blueprint, render_template

router = Blueprint("patient", __name__, url_prefix="/patient")


@router.route("dashboard")
def dashboard():
    return render_template("patient/home.html")
