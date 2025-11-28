from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy import select, or_
from database import db
from models import User, Doctor, Patient, Appointment, Department, Gender
from werkzeug.security import generate_password_hash
from datetime import datetime

router = Blueprint("admin", __name__, url_prefix="/admin")

@router.before_request
@login_required
def before_request():
    if current_user.type != "admin":
        flash("You are not authorized to access this page.", "error")
        return redirect("/")

@router.route("/dashboard")
def dashboard():
    return render_template("admin/dashboard.html")

@router.route("/doctors")
def doctors():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "")
    
    query = select(Doctor).order_by(Doctor.id)
    
    if search:
        query = query.where(Doctor.username.ilike(f"%{search}%"))
        
    pagination = db.paginate(query, page=page, per_page=10)
    return render_template("admin/doctors.html", pagination=pagination, search=search)

@router.route("/doctors/new", methods=["GET", "POST"])
def new_doctor():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        dob_str = request.form.get("dob")
        gender_str = request.form.get("gender")
        department_id = request.form.get("department_id")
        experience = request.form.get("experience")
        description = request.form.get("description")

        if not all([username, email, password, dob_str, gender_str, department_id, experience]):
            flash("Please fill all required fields", "error")
            return redirect(url_for("admin.doctors"))

        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            gender = Gender[gender_str.upper()]
            
            doctor = Doctor(
                username=username,
                email=email,
                password=generate_password_hash(password),
                dob=dob,
                gender=gender,
                department_id=int(department_id),
                experience=int(experience),
                description=description or ""
            )
            db.session.add(doctor)
            db.session.commit()
            flash("Doctor created successfully", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error creating doctor: {str(e)}", "error")
        
        return redirect(url_for("admin.doctors"))
    
    departments = db.session.execute(select(Department)).scalars().all()
    return render_template("admin/doctor_form.html", departments=departments)

@router.route("/doctors/<int:id>/edit", methods=["POST"])
def edit_doctor(id):
    doctor = db.session.get(Doctor, id)
    if not doctor:
        flash("Doctor not found", "error")
        return redirect(url_for("admin.doctors"))

    username = request.form.get("username")
    email = request.form.get("email")
    dob_str = request.form.get("dob")
    gender_str = request.form.get("gender")
    department_id = request.form.get("department_id")
    experience = request.form.get("experience")
    description = request.form.get("description")

    try:
        if username: doctor.username = username
        if email: doctor.email = email
        if dob_str: doctor.dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        if gender_str: doctor.gender = Gender[gender_str.upper()]
        if department_id: doctor.department_id = int(department_id)
        if experience: doctor.experience = int(experience)
        if description is not None: doctor.description = description
        
        db.session.commit()
        flash("Doctor updated successfully", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating doctor: {str(e)}", "error")

    return redirect(url_for("admin.doctors"))

@router.route("/doctors/<int:id>/delete", methods=["POST"])
def delete_doctor(id):
    doctor = db.session.get(Doctor, id)
    if doctor:
        db.session.delete(doctor)
        db.session.commit()
        flash("Doctor deleted successfully", "success")
    else:
        flash("Doctor not found", "error")
    return redirect(url_for("admin.doctors"))

@router.route("/doctors/<int:id>/blacklist", methods=["POST"])
def blacklist_doctor(id):
    doctor = db.session.get(Doctor, id)
    if doctor:
        doctor.is_blacklisted = not doctor.is_blacklisted
        db.session.commit()
        status = "blacklisted" if doctor.is_blacklisted else "whitelisted"
        flash(f"Doctor {status} successfully", "success")
    else:
        flash("Doctor not found", "error")
    return redirect(url_for("admin.doctors"))


@router.route("/patients")
def patients():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "")
    
    query = select(Patient).order_by(Patient.id)
    
    if search:
        query = query.where(Patient.username.ilike(f"%{search}%"))
        
    pagination = db.paginate(query, page=page, per_page=10)
    return render_template("admin/patients.html", pagination=pagination, search=search)


@router.route("/patients/<int:id>/edit", methods=["POST"])
def edit_patient(id):
    patient = db.session.get(Patient, id)
    if not patient:
        flash("Patient not found", "error")
        return redirect(url_for("admin.patients"))

    username = request.form.get("username")
    email = request.form.get("email")
    dob_str = request.form.get("dob")
    gender_str = request.form.get("gender")

    try:
        if username:
            patient.username = username
        if email:
            patient.email = email
        if dob_str:
            patient.dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        if gender_str:
            patient.gender = Gender[gender_str.upper()]

        db.session.commit()
        flash("Patient updated successfully", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating patient: {str(e)}", "error")

    return redirect(url_for("admin.patients"))


@router.route("/patients/<int:id>/delete", methods=["POST"])
def delete_patient(id):
    patient = db.session.get(Patient, id)
    if patient:
        db.session.delete(patient)
        db.session.commit()
        flash("Patient deleted successfully", "success")
    else:
        flash("Patient not found", "error")
    return redirect(url_for("admin.patients"))


@router.route("/patients/<int:id>/blacklist", methods=["POST"])
def blacklist_patient(id):
    patient = db.session.get(Patient, id)
    if patient:
        patient.is_blacklisted = not patient.is_blacklisted
        db.session.commit()
        status = "blacklisted" if patient.is_blacklisted else "whitelisted"
        flash(f"Patient {status} successfully", "success")
    else:
        flash("Patient not found", "error")
    return redirect(url_for("admin.patients"))


from models import User, Doctor, Patient, Appointment, Department, Gender, DoctorAvailability

# ... (imports remain the same)

@router.route("/appointments")
def appointments():
    page = request.args.get("page", 1, type=int)
    query = select(Appointment).join(DoctorAvailability).where(Appointment.status == "UPCOMING").order_by(DoctorAvailability.date, DoctorAvailability.start_time)
    pagination = db.paginate(query, page=page, per_page=10)
    return render_template("admin/appointments.html", pagination=pagination)


@router.route("/patients/<int:id>/history")
def patient_history(id):
    patient = db.session.get(Patient, id)
    if not patient:
        flash("Patient not found", "error")
        return redirect(url_for("admin.patients"))
    
    # Reusing the logic from doctor's view but for admin (read-only)
    appointments = db.session.execute(
        select(Appointment)
        .where(Appointment.patient_id == id)
        .order_by(Appointment.created_at.desc())
    ).scalars().all()
    
    return render_template("admin/patient_history.html", patient=patient, appointments=appointments)
