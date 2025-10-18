from sqlalchemy import create_engine, select, insert
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker

from datetime import date
from werkzeug.security import generate_password_hash


class Model(DeclarativeBase): ...


engine = create_engine("sqlite:///test.db")
db_session = scoped_session(sessionmaker(bind=engine))


def init_db(app):
    with app.app_context():
        from server import models

        Model.metadata.create_all(engine)

        if not db_session.scalar(
            select(models.User).where(models.User.email == "admin@hms.com")
        ):
            roles = [models.Role(name=name) for name in ["admin", "doctor", "patient"]]
            db_session.add_all(roles)
            db_session.commit()

            admin_user = models.User(
                username="HMS Admin",
                email="admin@hms.com",
                password=generate_password_hash("admin_password"),
                birthday=date(year=2004, month=8, day=5),
            )
            db_session.add(admin_user)
            db_session.commit()

            db_session.execute(
                insert(models.user_role).values(
                    {"user_id": admin_user.id, "role_id": roles[0].id}
                )
            )
            db_session.commit()
