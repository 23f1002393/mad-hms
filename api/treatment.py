from flask_restful import Resource
from flask import request, abort
from flask_login import login_required, current_user
from models import Appointment, Treatment, PrescriptionItem, AppointmentStatus
from database import db
from sqlalchemy import select


class TreatmentResource(Resource):
    @login_required
    def put(self, appointment_id):
        """
        Update treatment details
        ---
        tags:
          - Treatment
        parameters:
          - name: appointment_id
            in: path
            type: integer
            required: true
            description: The ID of the appointment
          - in: body
            name: body
            schema:
              type: object
              required:
                - diagnosis
                - prescription
              properties:
                diagnosis:
                  type: string
                prescription:
                  type: string
                notes:
                  type: string
                completed:
                  type: boolean
                medicines:
                  type: array
                  items:
                    type: object
                    properties:
                      medicine_id:
                        type: integer
                      morning:
                        type: boolean
                      afternoon:
                        type: boolean
                      night:
                        type: boolean
        responses:
          200:
            description: Treatment updated
          403:
            description: Unauthorized
          404:
            description: Appointment not found
        """
        if current_user.type != 'doctor':
            abort(403)

        appointment = db.session.get(Appointment, appointment_id)
        if not appointment:
            abort(404)
        if appointment.doctor_id != current_user.id:
            abort(403)

        data = request.json
        diagnosis = data.get('diagnosis')
        prescription = data.get('prescription')
        notes = data.get('notes')

        if appointment.treatment:
            appointment.treatment.diagnosis = diagnosis
            appointment.treatment.prescription = prescription
            appointment.treatment.notes = notes
            # Clear medicines to re-add
            for item in appointment.treatment.medicines:
                db.session.delete(item)
        else:
            new_treatment = Treatment(
                diagnosis=diagnosis,
                prescription=prescription,
                notes=notes,
                appointment_id=appointment.id
            )
            db.session.add(new_treatment)
            db.session.flush()
            appointment.treatment = new_treatment

        # Process medicines
        medicines = data.get('medicines', [])
        for med in medicines:
            presc_item = PrescriptionItem(
                treatment_id=appointment.treatment.id,
                medicine_id=med['medicine_id'],
                morning=med.get('morning', False),
                afternoon=med.get('afternoon', False),
                night=med.get('night', False)
            )
            db.session.add(presc_item)

        if data.get('completed') and appointment.status != AppointmentStatus.CANCELLED:
            appointment.status = AppointmentStatus.COMPLETED

        db.session.commit()
        return {'message': 'Treatment updated'}
