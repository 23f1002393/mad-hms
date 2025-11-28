from flask import request
from flask_restful import Resource
from flask_login import current_user, login_required
from sqlalchemy import select
from database import db
from models import Appointment, Treatment, PrescriptionItem, AppointmentStatus
from datetime import datetime

class TreatmentResource(Resource):
    @login_required
    def put(self, id):
        if current_user.type != 'doctor':
            return {'description': 'Unauthorized'}, 403

        appointment = db.session.execute(
            select(Appointment).where(Appointment.id == id)
        ).scalar()

        if not appointment:
            return {'description': 'Appointment not found'}, 404

        if appointment.doctor_id != current_user.id:
            return {'description': 'Unauthorized'}, 403

        data = request.get_json()
        diagnosis = data.get('diagnosis')
        prescription = data.get('prescription')
        notes = data.get('notes')
        medicines_data = data.get('medicines', [])
        completed = data.get('completed', False)

        if appointment.treatment:
            appointment.treatment.diagnosis = diagnosis
            appointment.treatment.prescription = prescription
            appointment.treatment.notes = notes
            appointment.treatment.updated_at = datetime.now()
            
            # Clear existing medicines
            # We need to be careful with iterating while deleting if using the relationship list directly
            # But SQLAlchemy handles this usually if we delete the objects.
            # Safer to iterate over a copy or query them.
            # appointment.treatment.medicines is a list.
            for item in list(appointment.treatment.medicines):
                db.session.delete(item)
        else:
            new_treatment = Treatment(
                diagnosis=diagnosis,
                prescription=prescription,
                notes=notes,
                appointment_id=appointment.id
            )
            db.session.add(new_treatment)
            appointment.treatment = new_treatment
            # IMPORTANT: Flush to get the ID for new_treatment
            db.session.flush()

        # Add new medicines
        for med in medicines_data:
            presc_item = PrescriptionItem(
                treatment_id=appointment.treatment.id,
                medicine_id=int(med['medicine_id']),
                morning=med['morning'],
                afternoon=med['afternoon'],
                night=med['night']
            )
            db.session.add(presc_item)

        if completed and appointment.status != AppointmentStatus.CANCELLED:
            appointment.status = AppointmentStatus.COMPLETED

        try:
            db.session.commit()
            return {'description': 'Treatment updated successfully'}, 200
        except Exception as e:
            db.session.rollback()
            return {'description': str(e)}, 500
