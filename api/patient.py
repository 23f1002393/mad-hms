from datetime import date

from sqlalchemy import insert, select

from models import Patient
from database import db_session

from flask_restful import Resource
from flask import request, abort, redirect, url_for
from werkzeug.security import generate_password_hash


class PatientResource(Resource):
    def get(self, id: int | None = None):
        if id is not None:
            patient = db_session.get(Patient, id)
            if patient is None:
                return abort(404, description="Patient not found")
            return {
                "id": patient.id,
                "username": patient.username,
                "email": patient.email,
                "birthday": patient.birthday.isoformat(),
            }
        else:
            patients = db_session.execute(select(Patient)).scalars().all()
            return [
                {
                    "id": patient.id,
                    "username": patient.username,
                    "email": patient.email,
                    "birthday": patient.birthday.isoformat(),
                }
                for patient in patients
            ]
