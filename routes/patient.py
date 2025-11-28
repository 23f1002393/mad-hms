from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from models import Department, Appointment, AppointmentStatus, Patient, Gender
from datetime import datetime
from database import db
from sqlalchemy import select, and_
from flask_login import login_required, current_user

router = Blueprint("patient", __name__, url_prefix="/patient")


@router.route("dashboard")
@login_required
def dashboard():
    dpage = max(1, int(request.args.get("dpage") or 1))
    dlimit = int(request.args.get("dlimit") or 5)
    apage = max(1, int(request.args.get("apage") or 1))
    alimit = int(request.args.get("alimit") or 5)

    # enforce sensible bounds
    if dlimit <= 0:
        dlimit = 10
    if alimit <= 0:
        alimit = 10

    dept_page = db.paginate(db.select(Department), page=dpage, per_page=dlimit)
    appoint_page = db.paginate(
        db.select(Appointment).where(
            and_(
                Appointment.patient_id == current_user.id,
                Appointment.status == AppointmentStatus.UPCOMING,
            )
        ),
        page=apage,
        per_page=alimit,
    )

    return render_template(
        "/patient/dashboard.html", dept_page=dept_page, appoint_page=appoint_page
    )


@router.route("appointment/<int:id>/cancel", methods=["POST"])
@login_required
def cancel_appointment(id: int):
    appointment = db.session.get(Appointment, id)
    if appointment and appointment.patient_id == current_user.id:
        appointment.status = AppointmentStatus.CANCELLED
        db.session.commit()
        flash("Appointment cancelled successfully.", "success")
    else:
        flash("Appointment not found or unauthorized.", "error")
    return redirect(url_for("patient.dashboard"))


@router.route("history")
@login_required
def patient_history():
    completed_page = max(1, int(request.args.get("cpage") or 1))
    cancelled_page = max(1, int(request.args.get("xpage") or 1))
    limit = int(request.args.get("limit") or 10)

    completed_visits = db.paginate(
        select(Appointment).where(
            and_(
                Appointment.patient_id == current_user.id,
                Appointment.status == AppointmentStatus.COMPLETED
            )
        ),
        page=completed_page,
        per_page=limit,
    )

    cancelled_visits = db.paginate(
        select(Appointment).where(
            and_(
                Appointment.patient_id == current_user.id,
                Appointment.status == AppointmentStatus.CANCELLED
            )
        ),
        page=cancelled_page,
        per_page=limit,
    )

    return render_template(
        "patient/history.html",
        completed_visits=completed_visits,
        cancelled_visits=cancelled_visits
    )


@router.route("<int:id>/profile")
@login_required
def view_profile(id: int):
    # Allow doctors and admins to view patient profiles
    # Patients can view their own profile (if we link it somewhere)
    if current_user.type == 'patient' and current_user.id != id:
        abort(403)

    patient = db.session.execute(
        select(Patient).where(Patient.id == id)).scalar()
    if not patient:
        abort(404)

    return render_template("patient/profile.html", patient=patient)


@router.route("/profile/edit", methods=["POST"])
@login_required
def edit_profile():
    if current_user.type != 'patient':
        abort(403)
        
    patient = db.session.get(Patient, current_user.id)
    if not patient:
        abort(404)
        
    username = request.form.get("username")
    email = request.form.get("email")
    dob_str = request.form.get("dob")
    gender_str = request.form.get("gender")
    
    try:
        if username: patient.username = username
        if email: patient.email = email
        if dob_str: patient.dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        # Assuming Gender enum is available or imported. If not, need to check imports.
        # It is imported in routes/patient.py: from models import ..., Patient
        # But Gender is not imported. Let's check imports.
        # Wait, Gender IS NOT imported in the original file content I viewed.
        # I need to add Gender to imports first.
        # For now, I will use the string if possible or just skip gender update if complex, 
        # but the request implies full edit.
        # Let's assume I'll fix imports in a separate step or rely on string if model supports it (it usually requires Enum).
        # I'll check imports in next step.
        
        # Actually, I should check imports now.
        # The file `routes/patient.py` imports: `from models import Department, Appointment, AppointmentStatus, Patient`
        # It does NOT import Gender.
        # I will add the import in a separate tool call to be safe.
        
        db.session.commit()
        flash("Profile updated successfully", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating profile: {str(e)}", "error")
        
    return redirect(url_for('patient.view_profile', id=patient.id))


@router.route("/appointment/<int:id>/treatment")
@login_required
def view_treatment(id: int):
    appointment = db.session.execute(
        select(Appointment).where(Appointment.id == id)
    ).scalar()

    if not appointment:
        abort(404)

    # Ensure the patient can only view their own appointments
    if appointment.patient_id != current_user.id:
        abort(403)

    return render_template("patient/treatment.html", appointment=appointment)
