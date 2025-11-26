from flask import Blueprint, render_template, abort, request
from models import Department, Doctor
from database import db
from sqlalchemy import select
from flask_login import login_required

router = Blueprint("department", __name__, url_prefix="/department")


@router.route("<int:id>/profile")
@login_required
def view_department_profile(id: int):
    department = db.session.execute(
        select(Department).where(Department.id == id)
    ).scalar()
    if department is None:
        return abort(404, f"department with {id} not found")

    page = request.args.get("page", 1, type=int)
    per_page = 5
    doctors = db.paginate(
        select(Doctor).where(Doctor.department_id == id),
        page=page,
        per_page=per_page,
    )

    return render_template(
        "department/profile.html", department=department, doctors=doctors
    )
