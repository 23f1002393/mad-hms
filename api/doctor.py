from datetime import date

from sqlalchemy import select

from database import db
from models import Department, Doctor

from flask_restful import Resource
from flask_login import login_required, current_user
from flask import request, abort, redirect, url_for
from werkzeug.security import generate_password_hash


class DoctorResource(Resource):
    @login_required
    def get(self, id: int | None = None):
        """
        Get doctor details or list all doctors
        ---
        tags:
          - Doctors
        parameters:
          - name: id
            in: path
            type: integer
            required: false
            description: The ID of the doctor to retrieve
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
            description: Doctor details or list of doctors
            schema:
              type: object
              properties:
                id:
                  type: integer
                username:
                  type: string
                email:
                  type: string
                birthday:
                  type: string
                department_id:
                  type: integer
          404:
            description: Doctor not found
        """
        offset = request.args.get("offset", 1, type=int)
        limit = request.args.get("limit", 10, type=int)

        if id is not None:
            doctor = db.session.execute(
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

        total = len(db.session.execute(select(Doctor)).scalars().all())
        doctors = [
            {
                "id": doctor.id,
                "username": doctor.username,
                "email": doctor.email,
                "birthday": doctor.birthday.isoformat(),
                "department_id": doctor.department_id,
            }
            for doctor in db.session.execute(select(Doctor).offset(offset).limit(limit))
            .scalars()
            .all()
        ]

        return {"offset": offset, "limit": limit, "total": total, "doctors": doctors}

    @login_required
    def post(self):
        """
        Create a new doctor
        ---
        tags:
          - Doctors
        parameters:
          - in: body
            name: body
            schema:
              type: object
              required:
                - username
                - email
                - password
                - birthday
                - department
              properties:
                username:
                  type: string
                email:
                  type: string
                password:
                  type: string
                birthday:
                  type: string
                  format: date
                department:
                  type: string
                  description: Department name or ID
                gender:
                  type: string
                  enum: [male, female]
                description:
                  type: string
                experience:
                  type: integer
        responses:
          201:
            description: Doctor created
          400:
            description: Invalid input
          422:
            description: Missing required fields
        """
        # ... existing post logic ...
        # Need to update to return JSON and handle JSON input if desired, 
        # but plan says "Update post to return JSON".
        # For now, I'll keep it compatible with form data if needed, or switch to JSON.
        # Given the refactor goal, I should probably switch to JSON or support both.
        # Let's support JSON for consistency with new resources.
        
        data = request.json or request.form
        email = data.get("email")
        password = data.get("password")
        username = data.get("username")
        birthday = data.get("birthday")
        department = data.get("department")
        gender_str = data.get("gender", "male").upper() # Default to male if not provided
        description = data.get("description", "")
        experience = data.get("experience", 0)

        if not all([email, password, username, birthday, department]):
            return abort(422, description="Missing required fields")

        try:
            birthday = date.fromisoformat(birthday)
        except ValueError:
            return abort(400, description="Invalid date format")
            
        try:
            from models import Gender
            gender = Gender[gender_str]
        except KeyError:
            return abort(400, description="Invalid gender")

        department_obj = db.session.execute(
            select(Department).where(Department.name == department)
        ).scalar_one_or_none()
        
        # Fallback if department ID is sent
        if not department_obj and str(department).isdigit():
             department_obj = db.session.get(Department, int(department))

        if department_obj is None:
            return abort(422, description="Invalid department")

        user = Doctor(
            department_id=department_obj.id,
            username=username,
            password=generate_password_hash(password),
            email=email,
            dob=birthday,
            gender=gender,
            description=description,
            experience=int(experience)
        )
        db.session.add(user)
        db.session.commit()

        return {'message': 'Doctor created', 'id': user.id}, 201

    @login_required
    def put(self, id):
        """
        Update doctor profile
        ---
        tags:
          - Doctors
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the doctor to update
          - in: body
            name: body
            schema:
              type: object
              properties:
                username:
                  type: string
                email:
                  type: string
                description:
                  type: string
                experience:
                  type: integer
        responses:
          200:
            description: Doctor updated
          403:
            description: Unauthorized
          404:
            description: Doctor not found
        """
        if current_user.type not in ['admin', 'doctor']:
            abort(403)
        if current_user.type == 'doctor' and current_user.id != id:
            abort(403)
            
        doctor = db.session.get(Doctor, id)
        if not doctor:
            abort(404)
            
        data = request.json
        if 'username' in data: doctor.username = data['username']
        if 'email' in data: doctor.email = data['email']
        if 'experience' in data: doctor.experience = int(data['experience'])
        if 'description' in data: doctor.description = data['description']
        
        db.session.commit()
        return {'message': 'Doctor updated'}

    @login_required
    def delete(self, id):
        """
        Delete a doctor
        ---
        tags:
          - Doctors
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the doctor to delete
        responses:
          200:
            description: Doctor deleted
          403:
            description: Unauthorized
          404:
            description: Doctor not found
        """
        if current_user.type != 'admin':
            abort(403)
            
        doctor = db.session.get(Doctor, id)
        if not doctor:
            abort(404)
            
        db.session.delete(doctor)
        db.session.commit()
        return {'message': 'Doctor deleted'}

    @login_required
    def patch(self, id):
        """
        Blacklist or whitelist a doctor
        ---
        tags:
          - Doctors
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the doctor
          - in: body
            name: body
            schema:
              type: object
              required:
                - action
              properties:
                action:
                  type: string
                  enum: [blacklist, whitelist]
        responses:
          200:
            description: Doctor status updated
          400:
            description: Invalid action
          403:
            description: Unauthorized
          404:
            description: Doctor not found
        """
        if current_user.type != 'admin':
            abort(403)
            
        doctor = db.session.get(Doctor, id)
        if not doctor:
            abort(404)
            
        action = request.json.get('action')
        if action == 'blacklist':
            doctor.is_blacklisted = True
        elif action == 'whitelist':
            doctor.is_blacklisted = False
        else:
            abort(400, description="Invalid action")
            
        db.session.commit()
        return {'message': f'Doctor {action}ed'}
