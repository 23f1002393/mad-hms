from flask_restful import Resource
from flask import request, abort
from flask_login import login_required, current_user
from models import Appointment, AppointmentStatus, DoctorAvailability, Patient
from database import db
from sqlalchemy import select
from datetime import datetime

class AppointmentResource(Resource):
    @login_required
    def get(self):
        """
        List appointments
        ---
        tags:
          - Appointments
        responses:
          200:
            description: List of appointments
            schema:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                  doctor_id:
                    type: integer
                  patient_id:
                    type: integer
                  status:
                    type: string
                  date:
                    type: string
                  start_time:
                    type: string
        """
        # List appointments logic (can be filtered by user type)
        if current_user.type == 'doctor':
            query = select(Appointment).where(Appointment.doctor_id == current_user.id)
        elif current_user.type == 'patient':
            query = select(Appointment).where(Appointment.patient_id == current_user.id)
        else: # Admin
            query = select(Appointment)
            
        appointments = db.session.execute(query).scalars().all()
        return [{
            'id': appt.id,
            'doctor_id': appt.doctor_id,
            'patient_id': appt.patient_id,
            'status': appt.status.value,
            'date': appt.date_time.date.isoformat() if appt.date_time else None,
            'start_time': appt.date_time.start_time.isoformat() if appt.date_time else None
        } for appt in appointments]

    @login_required
    def post(self):
        """
        Book an appointment
        ---
        tags:
          - Appointments
        parameters:
          - in: body
            name: body
            schema:
              type: object
              required:
                - availability_id
              properties:
                availability_id:
                  type: integer
        responses:
          201:
            description: Appointment booked
          400:
            description: Slot already booked or invalid input
          403:
            description: Unauthorized
          404:
            description: Availability not found
        """
        if current_user.type != 'patient':
            abort(403, description="Only patients can book appointments")
            
        availability_id = request.json.get('availability_id')
        if not availability_id:
            abort(400, description="Availability ID required")
            
        availability = db.session.get(DoctorAvailability, availability_id)
        if not availability:
            abort(404, description="Availability not found")
            
        # Check if already booked
        existing = db.session.execute(
            select(Appointment).where(
                Appointment.availability_id == availability_id,
                Appointment.status != AppointmentStatus.CANCELLED
            )
        ).scalar()
        
        if existing:
            abort(400, description="Slot already booked")
            
        new_appt = Appointment(
            availability_id=availability_id,
            doctor_id=availability.doctor_id,
            patient_id=current_user.id,
            status=AppointmentStatus.UPCOMING
        )
        db.session.add(new_appt)
        db.session.commit()
        
        return {'message': 'Appointment booked successfully', 'id': new_appt.id}, 201

    @login_required
    def patch(self, id):
        """
        Cancel or complete an appointment
        ---
        tags:
          - Appointments
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the appointment
          - in: body
            name: body
            schema:
              type: object
              required:
                - action
              properties:
                action:
                  type: string
                  enum: [cancel, complete]
        responses:
          200:
            description: Appointment status updated
          400:
            description: Invalid action or cannot cancel
          403:
            description: Unauthorized
          404:
            description: Appointment not found
        """
        appointment = db.session.get(Appointment, id)
        if not appointment:
            abort(404, description="Appointment not found")
            
        action = request.json.get('action')
        
        if action == 'cancel':
            if current_user.type not in ['doctor', 'admin', 'patient']:
                abort(403)
            if current_user.type == 'patient' and appointment.patient_id != current_user.id:
                abort(403)
                
            if appointment.status == AppointmentStatus.UPCOMING:
                appointment.status = AppointmentStatus.CANCELLED
                db.session.commit()
                return {'message': 'Appointment cancelled'}
            else:
                abort(400, description="Cannot cancel this appointment")
                
        elif action == 'complete':
            if current_user.type != 'doctor':
                abort(403)
            if appointment.doctor_id != current_user.id:
                abort(403)
                
            appointment.status = AppointmentStatus.COMPLETED
            db.session.commit()
            return {'message': 'Appointment completed'}
            
        abort(400, description="Invalid action")
