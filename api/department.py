from models import Department
from database import db

from sqlalchemy import select

from flask import request
from flask_restful import Resource
from flask_login import login_required


class DepartmentResource(Resource):
    @login_required
    def get(self, id: int | None = None):
        """
        Get department details or list all departments
        ---
        tags:
          - Departments
        parameters:
          - name: id
            in: path
            type: integer
            required: false
            description: The ID of the department to retrieve
          - name: offset
            in: query
            type: integer
            default: 1
            description: Pagination offset
          - name: limit
            in: query
            type: integer
            default: 10
            description: Pagination limit
        responses:
          200:
            description: Department details or list of departments
            schema:
              type: object
              properties:
                id:
                  type: integer
                name:
                  type: string
                description:
                  type: string
          404:
            description: Department not found
        """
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
        """
        Create a new department
        ---
        tags:
          - Departments
        parameters:
          - in: formData
            name: name
            type: string
            required: true
            description: Department name
          - in: formData
            name: description
            type: string
            required: true
            description: Department description
        responses:
          201:
            description: Department created
          400:
            description: Missing required fields
        """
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
