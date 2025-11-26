from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from models import Department, Appointment, AppointmentStatus, Patient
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
    page = max(1, int(request.args.get("page") or 1))
    limit = int(request.args.get("limit") or 10)

    visits = db.paginate(
        select(Appointment).where(
            Appointment.patient_id == current_user.id
            and Appointment.status != AppointmentStatus.UPCOMING,
        ),
        page=page,
        per_page=limit,
    )
    return render_template("patient/history.html", visits=visits)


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
