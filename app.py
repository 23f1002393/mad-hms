import os
import secrets

from flask import Flask, render_template

from server.database import init_db
from server.routes.auth import router as auth_bp
from server.routes.admin import router as admin_bp
from server.routes.doctor import router as doctor_bp
from server.routes.patient import router as patient_bp

app = Flask(__name__)

app.config.update(
    {
        "DEBUG": True,
        "SECRET_KEY": os.environ.get("SECRET_KEY", secrets.token_urlsafe()),
        "SQLALCHEMY_DATABASE_URI": "sqlite:///test.db",
    }
)

init_db(app)


@app.route("/")
def index():
    return render_template("index.html")


app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(doctor_bp)
app.register_blueprint(patient_bp)

if __name__ == "__main__":
    app.run()
