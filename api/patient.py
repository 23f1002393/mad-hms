from datetime import date

from sqlalchemy import insert, select

from models import Patient
from database import db

from flask_restful import Resource
from flask import request, abort, redirect, url_for
from werkzeug.security import generate_password_hash
from flask_login import login_required, current_user


class PatientResource(Resource):
    def get(self, id: int | None = None):
        """
        Get patient details or list all patients
        ---
        tags:
          - Patients
        parameters:
          - name: id
            in: path
            type: integer
            required: false
            description: The ID of the patient to retrieve
        responses:
          200:
            description: Patient details or list of patients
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
          404:
            description: Patient not found
        """
        if id is not None:
            patient = db.session.get(Patient, id)
            if patient is None:
                return abort(404, description="Patient not found")
            return {
                "id": patient.id,
                "username": patient.username,
                "email": patient.email,
                "dob": patient.dob.isoformat(),
            }
        else:
            patients = db.session.execute(select(Patient)).scalars().all()
            return [
                {
                    "id": patient.id,
                    "username": patient.username,
                    "email": patient.email,
                    "dob": patient.dob.isoformat(),
                }
                for patient in patients
            ]

    @login_required
    def put(self, id):
        """
        Update patient profile
        ---
        tags:
          - Patients
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the patient to update
          - in: body
            name: body
            schema:
              type: object
              properties:
                username:
                  type: string
                email:
                  type: string
                dob:
                  type: string
                  format: date
        responses:
          200:
            description: Patient updated
          403:
            description: Unauthorized
          404:
            description: Patient not found
        """
        if current_user.type not in ['admin', 'patient']:
            abort(403)
        if current_user.type == 'patient' and current_user.id != id:
            abort(403)

        patient = db.session.get(Patient, id)
        if not patient:
            abort(404)

        data = request.json
        if 'username' in data:
            patient.username = data['username']
        if 'email' in data:
            patient.email = data['email']
        if 'dob' in data:
            patient.dob = date.fromisoformat(data['dob'])

        db.session.commit()
        return {'message': 'Patient updated'}

    @login_required
    def delete(self, id):
        """
        Delete a patient
        ---
        tags:
          - Patients
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the patient to delete
        responses:
          200:
            description: Patient deleted
          403:
            description: Unauthorized
          404:
            description: Patient not found
        """
        if current_user.type != 'admin':
            abort(403)

        patient = db.session.get(Patient, id)
        if not patient:
            abort(404)

        # Delete appointments first
        from models import Appointment
        db.session.query(Appointment).filter(
            Appointment.patient_id == id).delete()

        db.session.delete(patient)
        db.session.commit()
        return {'message': 'Patient deleted'}

    @login_required
    def patch(self, id):
        """
        Blacklist or whitelist a patient
        ---
        tags:
          - Patients
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the patient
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
            description: Patient status updated
          400:
            description: Invalid action
          403:
            description: Unauthorized
          404:
            description: Patient not found
        """
        if current_user.type != 'admin':
            abort(403)

        patient = db.session.get(Patient, id)
        if not patient:
            abort(404)

        action = request.json.get('action')
        if action == 'blacklist':
            patient.is_blacklisted = True
        elif action == 'whitelist':
            patient.is_blacklisted = False
        else:
            abort(400, description="Invalid action")

        db.session.commit()
        return {'message': f'Patient {action}ed'}
