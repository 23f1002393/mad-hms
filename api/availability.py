from flask_restful import Resource
from flask import request, abort
from flask_login import login_required, current_user
from models import DoctorAvailability, Appointment, AppointmentStatus
from database import db
from sqlalchemy import select
from datetime import datetime, date

class AvailabilityResource(Resource):
    @login_required
    def post(self):
        """
        Add availability slot
        ---
        tags:
          - Availability
        parameters:
          - in: body
            name: body
            schema:
              type: object
              required:
                - date
                - start_time
                - end_time
              properties:
                date:
                  type: string
                  format: date
                start_time:
                  type: string
                  format: time
                end_time:
                  type: string
                  format: time
        responses:
          201:
            description: Availability added
          400:
            description: Invalid input or overlap
          403:
            description: Unauthorized
        """
        if current_user.type != 'doctor':
            abort(403)
            
        data = request.json
        try:
            avail_date = datetime.strptime(data.get('date'), '%Y-%m-%d').date()
            start_time = datetime.strptime(data.get('start_time'), '%H:%M').time()
            end_time = datetime.strptime(data.get('end_time'), '%H:%M').time()
        except (ValueError, TypeError):
            abort(400, description="Invalid date/time format")
            
        if avail_date < date.today():
            abort(400, description="Cannot add availability in the past")
        if start_time >= end_time:
            abort(400, description="Start time must be before end time")
            
        # Check overlap
        overlap = db.session.execute(
            select(DoctorAvailability).where(
                DoctorAvailability.doctor_id == current_user.id,
                DoctorAvailability.date == avail_date,
                DoctorAvailability.start_time < end_time,
                DoctorAvailability.end_time > start_time
            )
        ).scalar()
        
        if overlap:
            abort(400, description="Time slot overlaps")
            
        new_avail = DoctorAvailability(
            date=avail_date,
            start_time=start_time,
            end_time=end_time,
            doctor_id=current_user.id
        )
        db.session.add(new_avail)
        db.session.commit()
        
        return {'message': 'Availability added', 'id': new_avail.id}, 201

    @login_required
    def delete(self, id):
        """
        Remove availability slot
        ---
        tags:
          - Availability
        parameters:
          - name: id
            in: path
            type: integer
            required: true
            description: The ID of the availability slot
        responses:
          200:
            description: Availability deleted
          400:
            description: Cannot delete booked availability
          403:
            description: Unauthorized
          404:
            description: Availability not found
        """
        if current_user.type != 'doctor':
            abort(403)
            
        avail = db.session.get(DoctorAvailability, id)
        if not avail:
            abort(404)
        if avail.doctor_id != current_user.id:
            abort(403)
            
        # Check if booked
        booked = db.session.execute(
            select(Appointment).where(
                Appointment.availability_id == id,
                Appointment.status != AppointmentStatus.CANCELLED
            )
        ).scalar()
        
        if booked:
            abort(400, description="Cannot delete booked availability")
            
        db.session.delete(avail)
        db.session.commit()
        
        return {'message': 'Availability deleted'}
