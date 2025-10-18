from flask import Blueprint, render_template

router = Blueprint("doctor", __name__, url_prefix="/doctor")


@router.route("dashboard")
def dashboard():
    return render_template("doctor/home.html")
