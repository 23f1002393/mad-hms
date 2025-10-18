from server.database import Model

from typing import List
from datetime import datetime, date

from sqlalchemy import ForeignKey, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship


user_role = Table(
    "user_role",
    Model.metadata,
    Column("user_id", ForeignKey("user.id"), primary_key=True),
    Column("role_id", ForeignKey("role.id"), primary_key=True),
)


class User(Model):
    __tablename__ = "user"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column()
    password: Mapped[str] = mapped_column()
    email: Mapped[str] = mapped_column(unique=True)
    birthday: Mapped[date] = mapped_column()
    created_at: Mapped[datetime] = mapped_column()
    updated_at: Mapped[datetime] = mapped_column()
    roles: Mapped[List["Role"]] = relationship(
        secondary=user_role, back_populates="users"
    )

    def __init__(self, username: str, password: str, email: str, birthday: date, **kw):
        super().__init__(**kw)
        self.username = username
        self.password = password
        self.email = email
        self.birthday = birthday
        self.created_at = self.updated_at = datetime.now()


class Role(Model):
    __tablename__ = "role"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    users: Mapped[List["User"]] = relationship(
        secondary=user_role, back_populates="roles"
    )
