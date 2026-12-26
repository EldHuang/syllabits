from datetime import datetime, time
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from flask_sqlalchemy import SQLAlchemy
from enum import StrEnum
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Float, Time, CheckConstraint, Enum, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from flask_login import UserMixin


class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
ph = PasswordHasher()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    api_token: Mapped[str] = mapped_column(String, nullable=True)
    friend_code: Mapped[str] = mapped_column(String, unique=True, nullable=False)

    first_n: Mapped[str | None] = mapped_column(String(50))
    last_n: Mapped[str | None] = mapped_column(String(50))
    nickname: Mapped[str | None] = mapped_column(String(50))

    friends: Mapped[list["Friend"]] = relationship(
        back_populates="user", foreign_keys="Friend.user_id"
    )
    incoming_friends: Mapped[list["Friend"]] = relationship(
        back_populates="friend", foreign_keys="Friend.friend_id"
    )
    courses: Mapped[list["Course"]] = relationship(
        back_populates="user", foreign_keys="Course.user_id"
    )
    user_settings: Mapped["UserSettings"] = relationship(
        back_populates="user", uselist=False, foreign_keys="UserSettings.user_id"
    )

    def check_password(self, password: str) -> bool:
        try:
            ph.verify(self.password, password)
            return True
        except VerifyMismatchError:
            return False

class ThemeMode(StrEnum):
    LIGHT = "light"
    DARK = "dark"


class UserSettings(db.Model):
    __tablename__ = "user_settings"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_settings_user"),
        CheckConstraint("theme IN ('light', 'dark')", name="ck_user_settings_theme"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    theme: Mapped[ThemeMode] = mapped_column(
        Enum(
            ThemeMode,
            values_callable=lambda e: [x.value for x in e],
            native_enum=False,
            validate_strings=True,
        ),
        default=ThemeMode.LIGHT,
        nullable=False,
    )

    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    friends_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    email_time: Mapped[time] = mapped_column(Time, default=time(8, 30), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="America/Los_Angeles", nullable=False)

    user: Mapped["User"] = relationship(back_populates="user_settings")


class Friend(db.Model):
    __tablename__ = "friends"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    friend_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    date_accepted: Mapped[datetime | None] = mapped_column(DateTime)

    user: Mapped["User"] = relationship(
        back_populates="friends", foreign_keys=[user_id]
    )
    friend: Mapped["User"] = relationship(
        back_populates="incoming_friends", foreign_keys=[friend_id]
    )


class Course(db.Model):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    class_name: Mapped[str] = mapped_column(String, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    term_start: Mapped[datetime | None] = mapped_column(DateTime)
    term_end: Mapped[datetime | None] = mapped_column(DateTime)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    period: Mapped[int | None] = mapped_column(Integer)

    user: Mapped["User"] = relationship(foreign_keys=[user_id], back_populates="courses")
    grades: Mapped[list["Grades"]] = relationship(back_populates="course")
    assignments: Mapped[list["Assignments"]] = relationship(back_populates="course")


class Grades(db.Model):
    __tablename__ = "grades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    letter_grade: Mapped[str] = mapped_column(String, nullable=False)
    percent_grade: Mapped[float | int] = mapped_column(Float, nullable=False)
    date_recorded: Mapped[datetime | None] = mapped_column(DateTime)

    course: Mapped["Course"] = relationship(foreign_keys=[course_id], back_populates="grades")


class Assignments(db.Model):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    assignment_name: Mapped[str] = mapped_column(String, nullable=False)
    due_date: Mapped[datetime | None] = mapped_column(DateTime)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)

    course: Mapped["Course"] = relationship(foreign_keys=[course_id], back_populates="assignments")