import os
import secrets

from flask_restful import Api
from werkzeug.exceptions import Unauthorized
from flask import Flask, render_template, redirect, url_for, flash, request

from api.department import DepartmentResource
from api.doctor import DoctorResource
from api.patient import PatientResource

from database import init_db
from routes.auth import login_manager

from routes.auth import router as auth_bp
from routes.admin import router as admin_bp
from routes.doctor import router as doctor_bp
from routes.patient import router as patient_bp
from routes.department import router as department_bp

from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)
csrf = CSRFProtect(app)
from flasgger import Swagger
swagger = Swagger(app)

app.config.update(
    {
        "DEBUG": True,
        "SECRET_KEY": os.environ.get("SECRET_KEY", secrets.token_urlsafe()),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///test.db",
    }
)

init_db(app)
login_manager.init_app(app)


@app.route("/")
def index():
    return render_template("index.html")


app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(doctor_bp)
app.register_blueprint(patient_bp)
app.register_blueprint(department_bp)

from api.appointment import AppointmentResource
from api.availability import AvailabilityResource
from api.treatment import TreatmentResource

api = Api(app)
api.add_resource(DoctorResource, "/api/doctors", "/api/doctors/<int:id>")
api.add_resource(PatientResource, "/api/patients", "/api/patients/<int:id>")
api.add_resource(DepartmentResource, "/api/departments", "/api/departments/<int:id>")
api.add_resource(AppointmentResource, "/api/appointments", "/api/appointments/<int:id>")
api.add_resource(AvailabilityResource, "/api/availability", "/api/availability/<int:id>")
api.add_resource(TreatmentResource, "/api/treatment/<int:appointment_id>")


@app.errorhandler(Unauthorized)
def handle_unauthorized(error: Unauthorized):
    flash("Please login to access dashboard!", category="message")
    return redirect(url_for("auth.login", next=request.full_path))


if __name__ == "__main__":
    app.run()
