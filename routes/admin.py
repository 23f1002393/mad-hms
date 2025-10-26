from flask import Blueprint, render_template

router = Blueprint("admin", __name__, url_prefix="/admin")


@router.route("dashboard")
def dashboard():
    return render_template("admin/home.html")
