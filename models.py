from database import Model

import enum
from typing import Any, List
from datetime import datetime, date, time

from sqlalchemy import ForeignKey, String, Enum, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash


class Gender(enum.Enum):
    MALE = "male"
    FEMALE = "female"


class AppointmentStatus(enum.Enum):
    UPCOMING = "Upcoming"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class User(Model, UserMixin):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str]
    password: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    dob: Mapped[date]  # date of birth
    gender: Mapped[Gender] = mapped_column(Enum(Gender))
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]

    type: Mapped[str] = mapped_column(String(50), nullable=False)
    is_blacklisted: Mapped[bool] = mapped_column(default=False)

    @property
    def is_active(self) -> bool:
        return not self.is_blacklisted

    __mapper_args__ = {"polymorphic_identity": "user", "polymorphic_on": type}

    def __init__(
        self, username: str, password: str, email: str, dob: date, gender: Gender, **kw
    ):
        super().__init__(**kw)
        self.username = username
        self.password = password
        self.email = email
        self.dob = dob
        self.gender = gender
        self.created_at = self.updated_at = datetime.now()

    def __repr__(self) -> str:
        return f"<User @{self.username} - {self.email}>"


class Admin(User):
    __tablename__ = "admin"
    __mapper_args__ = {"polymorphic_identity": "admin"}

    id: Mapped[int] = mapped_column(ForeignKey("user.id"), primary_key=True)

    def __init__(
        self,
        username: str,
        password: str,
        email: str,
        dob: date,
        gender: Gender,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, dob, gender, **kw)

    def __repr__(self) -> str:
        return f"<Admin {super().__repr__()}>"


class DoctorAvailability(Model):
    __tablename__ = "doctor_availability"

    id: Mapped[int] = mapped_column(primary_key=True)

    date: Mapped[date]
    start_time: Mapped[time]
    end_time: Mapped[time]

    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"))
    doctor: Mapped["Doctor"] = relationship(back_populates="availability")


class Doctor(User):
    __tablename__ = "doctor"
    __mapper_args__ = {"polymorphic_identity": "doctor"}

    id: Mapped[int] = mapped_column(ForeignKey("user.id"), primary_key=True)
    availability: Mapped[List["DoctorAvailability"]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )
    experience: Mapped[int] = mapped_column()
    description: Mapped[str] = mapped_column()

    department_id: Mapped[int] = mapped_column(ForeignKey("department.id"))
    department: Mapped["Department"] = relationship(back_populates="doctors")

    appointments: Mapped[List["Appointment"]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )

    def __init__(
        self,
        department_id: int,
        username: str,
        password: str,
        email: str,
        dob: date,
        gender: Gender,
        description: str,
        experience: int,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, dob, gender, **kw)
        self.department_id = department_id
        self.description = description
        self.experience = experience

    def __repr__(self) -> str:
        # guard against department being None during certain operations
        dept_name = getattr(self.department, "name", None)
        return f"<Doctor {super().__repr__()} department={dept_name}>"


class Patient(User):
    __tablename__ = "patient"
    __mapper_args__ = {"polymorphic_identity": "patient"}

    id: Mapped[int] = mapped_column(ForeignKey("user.id"), primary_key=True)

    appointments: Mapped[List["Appointment"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )

    def __init__(
        self,
        username: str,
        password: str,
        email: str,
        dob: date,
        gender: Gender,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, dob, gender, **kw)

    def __repr__(self) -> str:
        return f"<Patient {super().__repr__()}>"


class Appointment(Model):
    __tablename__ = "appointment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
    status: Mapped[AppointmentStatus] = mapped_column(Enum(AppointmentStatus))

    availability_id: Mapped[int] = mapped_column(ForeignKey("doctor_availability.id"))
    date_time: Mapped[DoctorAvailability] = relationship()

    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"))
    doctor: Mapped["Doctor"] = relationship(back_populates="appointments")

    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"))
    patient: Mapped["Patient"] = relationship(back_populates="appointments")

    treatment: Mapped["Treatment"] = relationship(
        back_populates="appointment", uselist=False, cascade="all, delete-orphan"
    )

    def __init__(self, **kw: Any):
        super().__init__(**kw)
        self.created_at = self.updated_at = datetime.now()


class Treatment(Model):
    __tablename__ = "treatment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    diagnosis: Mapped[str]
    prescription: Mapped[str]
    notes: Mapped[str]
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]

    # single FK referencing appointment.id (unique to enforce 1:1 if desired)
    appointment_id: Mapped[int] = mapped_column(
        ForeignKey("appointment.id"), unique=True
    )
    # explicit foreign_keys + back_populates to avoid ambiguity
    appointment: Mapped["Appointment"] = relationship(
        back_populates="treatment", foreign_keys=[appointment_id]
    )

    medicines: Mapped[List["PrescriptionItem"]] = relationship(
        back_populates="treatment", cascade="all, delete-orphan"
    )

    def __init__(self, diagnosis: str, prescription: str, notes: str, **kw: Any):
        super().__init__(**kw)
        self.diagnosis = diagnosis
        self.prescription = prescription
        self.notes = notes
        self.created_at = self.updated_at = datetime.now()


class Department(Model):
    __tablename__ = "department"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    description: Mapped[str]

    doctors: Mapped[List["Doctor"]] = relationship(
        back_populates="department", cascade="all, delete-orphan"
    )

    def __init__(self, name: str, description: str, **kw: Any):
        super().__init__(**kw)
        self.name = name
        self.description = description


def _seed_departments(db: SQLAlchemy):
    if db.session.query(func.count(Department.id)).scalar() > 0:
        return
    departments = [
        Department("Cardiology", "Heart problem related"),
        Department("Pediatrics", "Children related issues"),
        Department("Immunology", "Infection based diseases"),
    ]
    db.session.add_all(departments)


def _seed_users(db: SQLAlchemy):
    _seed_departments(db)
    if db.session.query(func.count(User.id)).scalar() > 0:
        return

    users = [
        Admin(
            "HMS Admin",
            generate_password_hash("admin_password"),
            "admin@hms.com",
            date(2004, 8, 5),
            Gender.MALE,
        ),
        Doctor(
            1,
            "Adam Geller",
            generate_password_hash("geller_password"),
            "geller@hms.com",
            date(2004, 8, 5),
            Gender.MALE,
            "",
            10,
        ),
        Patient(
            "Frank Buffet",
            generate_password_hash("frank_password"),
            "frank@hms.com",
            date(2004, 8, 5),
            Gender.MALE,
        ),
    ]
    db.session.add_all(users)
    db.session.commit()


def _seed_appointments(db: SQLAlchemy):
    if db.session.query(func.count(Appointment.id)).scalar() > 0:
        return
    appointments = [
        Appointment(
            availability_id=1,
            doctor_id=2,
            patient_id=3,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            status=AppointmentStatus.UPCOMING,
        ),
    ]
    db.session.add_all(appointments)
    db.session.commit()


def _seed_availabilities(db: SQLAlchemy):
    if db.session.query(func.count(DoctorAvailability.id)).scalar() > 0:
        return

    # Assuming Doctor with id=2 exists from _seed_users (Dr. Geller)
    availabilities = [
        DoctorAvailability(
            date=date(2025, 12, 1),
            start_time=time(9, 0),
            end_time=time(10, 0),
            doctor_id=2,
        ),
        DoctorAvailability(
            date=date(2025, 12, 1),
            start_time=time(10, 0),
            end_time=time(11, 0),
            doctor_id=2,
        ),
        DoctorAvailability(
            date=date(2025, 12, 2),
            start_time=time(14, 0),
            end_time=time(15, 0),
            doctor_id=2,
        ),
    ]
    db.session.add_all(availabilities)
    db.session.commit()


class Medicine(Model):
    __tablename__ = "medicine"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)

    def __init__(self, name: str, **kw: Any):
        super().__init__(**kw)
        self.name = name


class PrescriptionItem(Model):
    __tablename__ = "prescription_item"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    treatment_id: Mapped[int] = mapped_column(ForeignKey("treatment.id"))
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicine.id"))

    morning: Mapped[bool] = mapped_column(default=False)
    afternoon: Mapped[bool] = mapped_column(default=False)
    night: Mapped[bool] = mapped_column(default=False)

    treatment: Mapped["Treatment"] = relationship(back_populates="medicines")
    medicine: Mapped["Medicine"] = relationship()

    def __init__(
        self,
        treatment_id: int,
        medicine_id: int,
        morning: bool,
        afternoon: bool,
        night: bool,
        **kw: Any,
    ):
        super().__init__(**kw)
        self.treatment_id = treatment_id
        self.medicine_id = medicine_id
        self.morning = morning
        self.afternoon = afternoon
        self.night = night


def _seed_medicines(db: SQLAlchemy):
    if db.session.query(func.count(Medicine.id)).scalar() > 0:
        return

    medicines = [
        Medicine("Paracetamol"),
        Medicine("Ibuprofen"),
        Medicine("Amoxicillin"),
        Medicine("Cetirizine"),
        Medicine("Metformin"),
        Medicine("Aspirin"),
    ]
    db.session.add_all(medicines)
    db.session.commit()


def seed_database(db: SQLAlchemy):
    _seed_users(db)
    _seed_availabilities(db)
    _seed_appointments(db)
    _seed_medicines(db)
