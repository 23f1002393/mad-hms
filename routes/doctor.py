from datetime import date, datetime
from database import db

from models import Doctor, Appointment, DoctorAvailability, AppointmentStatus, Patient, Treatment, Medicine, PrescriptionItem
from sqlalchemy import select, and_, not_

from flask import Blueprint, render_template, abort, request, flash, redirect, url_for
from flask_login import login_required, current_user

router = Blueprint("doctor", __name__, url_prefix="/doctor")


@router.route("dashboard")
@login_required
def dashboard():
    # Availability Pagination
    avail_page = request.args.get('avail_page', 1, type=int)
    avail_per_page = 5
    availabilities = db.paginate(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == current_user.id,
            DoctorAvailability.date >= date.today()
        ).order_by(DoctorAvailability.date, DoctorAvailability.start_time),
        page=avail_page,
        per_page=avail_per_page,
        error_out=False
    )

    # Assigned Patients Pagination
    # Patients who have at least one appointment with this doctor
    pat_page = request.args.get('pat_page', 1, type=int)
    pat_per_page = 5
    assigned_patients = db.paginate(
        select(Patient).join(Appointment).where(
            Appointment.doctor_id == current_user.id
        ).distinct(),
        page=pat_page,
        per_page=pat_per_page,
        error_out=False
    )

    # Upcoming Appointments Pagination
    appt_page = request.args.get('appt_page', 1, type=int)
    appt_per_page = 5
    upcoming_appointments = db.paginate(
        select(Appointment).join(DoctorAvailability).where(
            Appointment.doctor_id == current_user.id,
            Appointment.status == AppointmentStatus.UPCOMING
        ).order_by(DoctorAvailability.date, DoctorAvailability.start_time),
        page=appt_page,
        per_page=appt_per_page,
        error_out=False
    )

    medicines = db.session.execute(select(Medicine)).scalars().all()

    return render_template(
        "doctor/dashboard.html",
        availabilities=availabilities,
        assigned_patients=assigned_patients,
        upcoming_appointments=upcoming_appointments,
        today=date.today(),
        medicines=medicines
    )


@router.route("/availability/add", methods=["POST"])
@login_required
def add_availability():
    if current_user.type != 'doctor':
        abort(403)

    try:
        avail_date = datetime.strptime(
            request.form.get('date'), '%Y-%m-%d').date()
        start_time = datetime.strptime(
            request.form.get('start_time'), '%H:%M').time()
        end_time = datetime.strptime(
            request.form.get('end_time'), '%H:%M').time()

        if avail_date < date.today():
            flash("Cannot add availability in the past.", "error")
        elif start_time >= end_time:
            flash("Start time must be before end time.", "error")
        else:
            # Check for overlap
            overlap = db.session.execute(
                select(DoctorAvailability).where(
                    DoctorAvailability.doctor_id == current_user.id,
                    DoctorAvailability.date == avail_date,
                    DoctorAvailability.start_time < end_time,
                    DoctorAvailability.end_time > start_time
                )
            ).scalar()

            if overlap:
                flash("This time slot overlaps with an existing availability.", "error")
            else:
                new_avail = DoctorAvailability(
                    date=avail_date,
                    start_time=start_time,
                    end_time=end_time,
                    doctor_id=current_user.id
                )
                db.session.add(new_avail)
                db.session.commit()
                flash("Availability added successfully.", "success")

    except ValueError:
        flash("Invalid date or time format.", "error")
    except Exception as e:
        flash(f"An error occurred: {str(e)}", "error")

    return redirect(url_for('doctor.dashboard'))


@router.route("/availability/<int:id>/delete", methods=["POST"])
@login_required
def delete_availability(id: int):
    if current_user.type != 'doctor':
        abort(403)

    availability = db.session.execute(
        select(DoctorAvailability).where(DoctorAvailability.id == id)
    ).scalar()

    if not availability:
        abort(404)

    if availability.doctor_id != current_user.id:
        abort(403)

    # Check if booked
    booked = db.session.execute(
        select(Appointment).where(
            Appointment.availability_id == id,
            Appointment.status != AppointmentStatus.CANCELLED
        )
    ).scalar()

    if booked:
        flash("Cannot delete availability that has been booked.", "error")
    else:
        db.session.delete(availability)
        db.session.commit()
        flash("Availability deleted successfully.", "success")

    return redirect(url_for('doctor.dashboard'))


@router.route("<int:id>/profile")
@login_required
def view_doctor_profile(id: int):
    doctor = db.session.execute(select(Doctor).where(Doctor.id == id)).scalar()
    if doctor is None:
        abort(404)

    # Appointments Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 5
    appointments = db.paginate(
        select(Appointment).where(Appointment.doctor_id ==
                                  id).order_by(Appointment.created_at.desc()),
        page=page,
        per_page=per_page,
        error_out=False
    )

    # Availability Pagination
    avail_page = request.args.get('avail_page', 1, type=int)
    per_page_avail = 5

    # Subquery to find booked availability IDs (excluding cancelled appointments)
    booked_subquery = select(Appointment.availability_id).where(
        Appointment.status != AppointmentStatus.CANCELLED
    )

    availabilities = db.paginate(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == id,
            DoctorAvailability.date >= date.today(),
            not_(DoctorAvailability.id.in_(booked_subquery))
        ).order_by(DoctorAvailability.date, DoctorAvailability.start_time),
        page=avail_page,
        per_page=per_page_avail,
        error_out=False
    )

    return render_template(
        "doctor/profile.html",
        doctor=doctor,
        appointments=appointments,
        availabilities=availabilities
    )


@router.route("/profile/edit", methods=["POST"])
@login_required
def edit_profile():
    if current_user.type != 'doctor':
        abort(403)
        
    doctor = db.session.get(Doctor, current_user.id)
    if not doctor:
        abort(404)
        
    username = request.form.get("username")
    email = request.form.get("email")
    experience = request.form.get("experience")
    description = request.form.get("description")
    
    try:
        if username: doctor.username = username
        if email: doctor.email = email
        if experience: doctor.experience = int(experience)
        if description is not None: doctor.description = description
        
        db.session.commit()
        flash("Profile updated successfully", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating profile: {str(e)}", "error")
        
    return redirect(url_for('doctor.view_doctor_profile', id=doctor.id))


@router.route("/book/<int:availability_id>", methods=["POST"])
@login_required
def book_appointment(availability_id: int):
    if current_user.type != 'patient':
        flash("Only patients can book appointments.", "error")
        return redirect(request.referrer or url_for('doctor.dashboard'))

    availability = db.session.execute(
        select(DoctorAvailability).where(
            DoctorAvailability.id == availability_id)
    ).scalar()

    if not availability:
        flash("Availability slot not found.", "error")
        return redirect(request.referrer)

    # Check if already booked
    existing_appointment = db.session.execute(
        select(Appointment).where(
            Appointment.availability_id == availability_id,
            Appointment.status != AppointmentStatus.CANCELLED
        )
    ).scalar()

    if existing_appointment:
        flash("This slot is already booked.", "error")
        return redirect(url_for('doctor.view_doctor_profile', id=availability.doctor_id))

    # Create appointment
    # We need to find the patient instance for the current user
    patient = db.session.execute(
        select(Patient).where(Patient.id == current_user.id)
    ).scalar()

    if not patient:
        # Should technically not happen if type check passed and data is consistent
        flash("Patient record not found.", "error")
        return redirect(url_for('doctor.view_doctor_profile', id=availability.doctor_id))

    new_appointment = Appointment(
        availability_id=availability_id,
        doctor_id=availability.doctor_id,
        patient_id=patient.id,
        status=AppointmentStatus.UPCOMING
    )

    db.session.add(new_appointment)
    db.session.commit()

    flash("Appointment booked successfully!", "success")
    return redirect(url_for('doctor.view_doctor_profile', id=availability.doctor_id))


@router.route("/appointment/<int:id>/cancel", methods=["POST"])
@login_required
def cancel_appointment(id: int):
    if current_user.type not in ['doctor', 'admin']:
        abort(403)

    appointment = db.session.execute(
        select(Appointment).where(Appointment.id == id)).scalar()
    if not appointment:
        abort(404)

    if appointment.status == AppointmentStatus.UPCOMING:
        appointment.status = AppointmentStatus.CANCELLED
        db.session.commit()
        flash("Appointment cancelled successfully.", "success")
    else:
        flash("Cannot cancel this appointment.", "error")

    return redirect(request.referrer or url_for('doctor.dashboard'))


@router.route("history")
@login_required
def doctor_history():
    if current_user.type != 'doctor':
        abort(403)

    page = request.args.get('page', 1, type=int)
    per_page = 10

    appointments = db.paginate(
        select(Appointment).where(
            Appointment.doctor_id == current_user.id,
            Appointment.status != AppointmentStatus.UPCOMING
        ).order_by(Appointment.created_at.desc()),
        page=page,
        per_page=per_page,
        error_out=False
    )

    medicines = db.session.execute(select(Medicine)).scalars().all()

    return render_template("doctor/history.html", appointments=appointments, medicines=medicines)


@router.route("/appointment/<int:id>/treatment", methods=["GET", "POST"])
@login_required
def update_treatment(id: int):
    if current_user.type != 'doctor':
        abort(403)

    appointment = db.session.execute(
        select(Appointment).where(Appointment.id == id)
    ).scalar()

    if not appointment:
        abort(404)

    if appointment.doctor_id != current_user.id:
        abort(403)

    if request.method == "GET":
        medicines = db.session.execute(select(Medicine)).scalars().all()
        return render_template("doctor/treatment.html", appointment=appointment, medicines=medicines)

    diagnosis = request.form.get('diagnosis')
    prescription = request.form.get('prescription')
    notes = request.form.get('notes')
    action = request.form.get('action', 'save')

    if appointment.treatment:
        appointment.treatment.diagnosis = diagnosis
        appointment.treatment.prescription = prescription
        appointment.treatment.notes = notes
        appointment.treatment.updated_at = datetime.now()
        
        # Clear existing medicines to replace with new selection (simple approach)
        # In a real app, you might want to diff them, but for this form which submits the whole state, replacing is fine.
        # However, since we are using a dynamic list in UI, we need to parse the form data carefully.
        # Let's assume the form sends lists of values.
        
        # Actually, to support multiple medicines, we need to handle list inputs.
        # But for now, let's assume the user adds medicines one by one or we parse a specific structure.
        # Given the request "from a select ... and add checkbox inputs", let's try to handle a list of medicines.
        
        # We'll clear existing and re-add.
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
        appointment.treatment = new_treatment
        
    # Process Medicines
    # We expect form data like:
    # medicine_ids = ['1', '3']
    # dosage_morning_1 = 'on'
    # dosage_afternoon_1 = 'on'
    # ...
    
    medicine_ids = request.form.getlist('medicine_ids[]')
    
    for med_id in medicine_ids:
        morning = request.form.get(f'morning_{med_id}') == 'on'
        afternoon = request.form.get(f'afternoon_{med_id}') == 'on'
        night = request.form.get(f'night_{med_id}') == 'on'
        
        presc_item = PrescriptionItem(
            treatment_id=appointment.treatment.id,
            medicine_id=int(med_id),
            morning=morning,
            afternoon=afternoon,
            night=night
        )
        db.session.add(presc_item)

    if (action == 'complete' or request.form.get('completed')) and appointment.status != AppointmentStatus.CANCELLED:
        appointment.status = AppointmentStatus.COMPLETED

    db.session.commit()
    flash("Treatment details updated successfully.", "success")

    return redirect(request.referrer or url_for('doctor.doctor_history'))


@router.route("/patient/<int:patient_id>/history")
@login_required
def patient_history(patient_id: int):
    if current_user.type != 'doctor':
        abort(403)

    patient = db.session.get(Patient, patient_id)
    if not patient:
        abort(404)

    page = request.args.get('page', 1, type=int)
    per_page = 10

    appointments = db.paginate(
        select(Appointment).where(
            Appointment.doctor_id == current_user.id,
            Appointment.patient_id == patient_id,
            Appointment.status != AppointmentStatus.UPCOMING
        ).order_by(Appointment.created_at.desc()),
        page=page,
        per_page=per_page,
        error_out=False
    )

    medicines = db.session.execute(select(Medicine)).scalars().all()

    return render_template("doctor/history.html", appointments=appointments, patient=patient, medicines=medicines)
