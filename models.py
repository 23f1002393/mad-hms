from database import Model

from typing import Any, List
from datetime import datetime, date

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from flask_login import UserMixin


class User(Model, UserMixin):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str]
    password: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    birthday: Mapped[date]
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]

    type: Mapped[str] = mapped_column(String(50), nullable=False)

    __mapper_args__ = {"polymorphic_identity": "user", "polymorphic_on": type}

    def __init__(self, username: str, password: str, email: str, birthday: date, **kw):
        super().__init__(**kw)
        self.username = username
        self.password = password
        self.email = email
        self.birthday = birthday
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
        birthday: date,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, birthday, **kw)

    def __repr__(self) -> str:
        return f"<Admin {super().__repr__()}>"


class Doctor(User):
    __tablename__ = "doctor"
    __mapper_args__ = {"polymorphic_identity": "doctor"}

    id: Mapped[int] = mapped_column(ForeignKey("user.id"), primary_key=True)

    department_id: Mapped[int] = mapped_column(ForeignKey("department.id"))
    department: Mapped["Department"] = relationship(back_populates="doctors")

    appointments: Mapped[List["Appointment"]] = relationship(back_populates="doctor")

    def __init__(
        self,
        department_id: int,
        username: str,
        password: str,
        email: str,
        birthday: date,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, birthday, **kw)
        self.department_id = department_id

    def __repr__(self) -> str:
        # guard against department being None during certain operations
        dept_name = getattr(self.department, "name", None)
        return f"<Doctor {super().__repr__()} department={dept_name}>"


class Patient(User):
    __tablename__ = "patient"
    __mapper_args__ = {"polymorphic_identity": "patient"}

    id: Mapped[int] = mapped_column(ForeignKey("user.id"), primary_key=True)

    appointments: Mapped[List["Appointment"]] = relationship(back_populates="patient")

    def __init__(
        self,
        username: str,
        password: str,
        email: str,
        birthday: date,
        **kw: Any,
    ) -> None:
        super().__init__(username, password, email, birthday, **kw)

    def __repr__(self) -> str:
        return f"<Patient {super().__repr__()}>"


class Appointment(Model):
    __tablename__ = "appointment"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[datetime]
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]

    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctor.id"))
    doctor: Mapped["Doctor"] = relationship(back_populates="appointments")

    patient_id: Mapped[int] = mapped_column(ForeignKey("patient.id"))
    patient: Mapped["Patient"] = relationship(back_populates="appointments")

    treatment: Mapped["Treatment"] = relationship(
        back_populates="appointment", uselist=False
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

    doctors: Mapped[List["Doctor"]] = relationship(back_populates="department")

    def __init__(self, name: str, description: str, **kw: Any):
        super().__init__(**kw)
        self.name = name
        self.description = description
