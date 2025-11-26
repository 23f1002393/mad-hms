from models import Department
from database import db

from sqlalchemy import select

from flask import request
from flask_restful import Resource
from flask_login import login_required


class DepartmentResource(Resource):
    @login_required
    def get(self, id: int | None = None):
        offset = request.args.get("offset", 1, type=int)
        limit = request.args.get("limit", 10, type=int)

        if id is not None:
            department = db.session.execute(
                select(Department).where(Department.id == id)
            ).scalar_one_or_none()
            if department is None:
                return {"message": "Department not found"}, 404

            return {
                "id": department.id,
                "name": department.name,
                "description": department.description,
            }

        total = len(db.session.execute(select(Department)).scalars().all())
        departments = [
            {
                "id": department.id,
                "name": department.name,
                "description": department.description,
            }
            for department in db.session.execute(
                select(Department).offset(offset).limit(limit)
            )
            .scalars()
            .all()
        ]

        return {
            "offset": offset,
            "limit": limit,
            "total": total,
            "departments": departments,
        }

    @login_required
    def post(self):
        name = request.form.get("name")
        description = request.form.get("description")

        if not name or not description:
            return {"message": "Name and description are required"}, 400

        new_department = Department(name=name, description=description)
        db.session.add(new_department)
        db.session.commit()

        return {
            "id": new_department.id,
            "name": new_department.name,
            "description": new_department.description,
        }, 201
