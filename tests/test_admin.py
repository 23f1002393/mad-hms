import unittest
from app import app
from flask import request
from database import db
from models import User, Admin, Doctor, Patient, Gender, Department, DoctorAvailability
from werkzeug.security import generate_password_hash
from datetime import date, time

class AdminTestCase(unittest.TestCase):
    def setUp(self):
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
        app.config["WTF_CSRF_ENABLED"] = False
        app.config["WTF_CSRF_METHODS"] = []  # Disable CSRF for all methods
        app.config["TESTING"] = True
        self.app = app.test_client()
        self.ctx = app.app_context()
        self.ctx.push()
        
        print(f"DB URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
        db.create_all()
        print(f"Dept Count: {db.session.query(Department).count()}")
        
        # Create Admin
        admin = Admin("Test Admin", generate_password_hash("password"), "test_admin@test.com", date(1990, 1, 1), Gender.MALE)
        db.session.add(admin)
        
        # Create Department
        dept = Department("Test Cardiology", "Heart stuff")
        db.session.add(dept)
        
        # Create Doctor
        doctor = Doctor(1, "Dr. Test", generate_password_hash("password"), "test_doctor@test.com", date(1980, 1, 1), Gender.MALE, "Desc", 5)
        doctor.department = dept
        db.session.add(doctor)
        
        # Create Patient
        patient = Patient("Patient Test", generate_password_hash("password"), "test_patient@test.com", date(2000, 1, 1), Gender.FEMALE)
        db.session.add(patient)
        
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, email, password):
        # Manually log in by setting the session
        with self.app.session_transaction() as sess:
            user = db.session.execute(db.select(User).where(User.email == email)).scalar_one()
            sess['_user_id'] = str(user.id)
            sess['_fresh'] = True
        return self.app.get("/admin/dashboard")

    def test_admin_dashboard_access(self):
        response = self.login("test_admin@test.com", "password")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin Dashboard", response.data)

    def test_doctor_management(self):
        self.login("test_admin@test.com", "password")
        
        # List doctors
        response = self.app.get("/admin/doctors")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Dr. Test", response.data)
        
        # Create doctor
        # Get the department ID we created
        dept = db.session.execute(db.select(Department).where(Department.name == "Test Cardiology")).scalar_one()
        
        response = self.app.post("/admin/doctors/new", data=dict(
            username="Dr. New",
            email="new@test.com",
            password="password",
            dob="1985-01-01",
            gender="MALE",
            department_id=dept.id,
            experience=2,
            description="New Desc"
        ), follow_redirects=True)
        self.assertIn(b"Doctor created successfully", response.data)
        
        # Blacklist doctor
        doctor = db.session.execute(db.select(Doctor).where(Doctor.email == "test_doctor@test.com")).scalar_one()
        response = self.app.post(f"/admin/doctors/{doctor.id}/blacklist", follow_redirects=True)
        self.assertIn(b"Doctor blacklisted successfully", response.data)
        
        # Verify blacklist flag
        self.assertTrue(doctor.is_blacklisted)

    def test_patient_management(self):
        self.login("test_admin@test.com", "password")
        
        # List patients
        response = self.app.get("/admin/patients")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Patient Test", response.data)
        
        # Blacklist patient
        patient = db.session.execute(db.select(Patient).where(Patient.email == "test_patient@test.com")).scalar_one()
        response = self.app.post(f"/admin/patients/{patient.id}/blacklist", follow_redirects=True)
        self.assertIn(b"Patient blacklisted successfully", response.data)

if __name__ == "__main__":
    unittest.main()
