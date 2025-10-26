from datetime import date

from sqlalchemy import select

from database import db_session
from models import Department, Doctor

from flask_restful import Resource
from flask_login import login_required
from flask import request, abort, redirect, url_for
from werkzeug.security import generate_password_hash


class DoctorResource(Resource):
    @login_required
    def get(self, id: int | None = None):
        offset = request.args.get("offset", 1, type=int)
        limit = request.args.get("limit", 10, type=int)

        if id is not None:
            doctor = db_session.execute(
                select(Doctor).where(Doctor.id == id)
            ).scalar_one_or_none()
            if doctor is None:
                return abort(404, description="Doctor not found")

            return {
                "id": doctor.id,
                "username": doctor.username,
                "email": doctor.email,
                "birthday": doctor.birthday.isoformat(),
                "department_id": doctor.department_id,
            }

        total = len(db_session.execute(select(Doctor)).scalars().all())
        doctors = [
            {
                "id": doctor.id,
                "username": doctor.username,
                "email": doctor.email,
                "birthday": doctor.birthday.isoformat(),
                "department_id": doctor.department_id,
            }
            for doctor in db_session.execute(select(Doctor).offset(offset).limit(limit))
            .scalars()
            .all()
        ]

        return {"offset": offset, "limit": limit, "total": total, "doctors": doctors}

    @login_required
    def post(self):
        email = request.form.get("email")
        password = request.form.get("password")
        username = request.form.get("username")
        birthday = request.form.get("birthday")
        department = request.form.get("department")

        if (
            email is None
            or password is None
            or username is None
            or birthday is None
            or department is None
        ):
            return abort(422, description="Missing required fields")

        birthday = date.fromisoformat(birthday)

        department_id = db_session.execute(
            select(Department).where(Department.name == department)
        ).scalar_one()
        if department_id is None:
            return abort(422, description="Invalid department")

        department_id = department_id.id

        user = Doctor(
            department_id, username, generate_password_hash(password), email, birthday
        )
        db_session.add(user)
        db_session.commit()

        return redirect(url_for("auth.login"))
