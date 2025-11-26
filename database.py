from sqlalchemy.orm import DeclarativeBase

from flask import Flask
from flask_sqlalchemy import SQLAlchemy


class Model(DeclarativeBase): ...


db = SQLAlchemy(model_class=Model)


def init_db(app: Flask):
    db.init_app(app)
    with app.app_context():
        import models

        db.create_all()
        models.seed_database(db)
