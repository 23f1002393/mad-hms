from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker

from datetime import date
from werkzeug.security import generate_password_hash


class Model(DeclarativeBase): ...


engine = create_engine("sqlite:///test.db")
db_session = scoped_session(sessionmaker(bind=engine))


def init_db(app):
    with app.app_context():
        import models

        Model.metadata.create_all(engine)

        if not db_session.scalar(
            select(models.Admin).where(models.Admin.email == "admin@hms.com")
        ):
            admin_user = models.Admin(
                username="HMS Admin",
                email="admin@hms.com",
                password=generate_password_hash("admin_password"),
                birthday=date(year=2004, month=8, day=5),
            )
            db_session.add(admin_user)
            db_session.commit()

            for department in [
                {"name": "Cardiology", "description": "Heart related treatments"},
                {"name": "Neurology", "description": "Brain and nervous system"},
                {"name": "Pediatrics", "description": "Child healthcare"},
                {"name": "Orthopedics", "description": "Bone and muscle care"},
                {"name": "Dermatology", "description": "Skin related treatments"},
            ]:
                dept = models.Department(
                    name=department["name"], description=department["description"]
                )
                db_session.add(dept)
            db_session.commit()
