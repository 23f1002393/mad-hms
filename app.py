import os
import secrets

from flask_restful import Api
from flask import Flask, render_template

from api.department import DepartmentResource
from api.doctor import DoctorResource
from api.patient import PatientResource

from database import init_db
from routes.auth import login_manager

from routes.auth import router as auth_bp
from routes.admin import router as admin_bp
from routes.doctor import router as doctor_bp
from routes.patient import router as patient_bp

app = Flask(__name__)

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

api = Api(app)
api.add_resource(DoctorResource, "/api/doctors", "/api/doctors/<int:id>")
api.add_resource(PatientResource, "/api/patients", "/api/patients/<int:id>")
api.add_resource(DepartmentResource, "/api/departments", "/api/departments/<int:id>")

if __name__ == "__main__":
    app.run()
