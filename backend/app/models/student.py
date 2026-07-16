from sqlalchemy import String, ForeignKey, DateTime, Date, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), nullable=False)
    programme_id: Mapped[int | None] = mapped_column(ForeignKey("programmes.id"), nullable=True)

    student_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    enrolment_date: Mapped[object] = mapped_column(Date, server_default=func.current_date())
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="student_profile")
    institution = relationship("Institution")
    programme = relationship("Programme", back_populates="students")

    enrolments = relationship("Enrolment", back_populates="student", cascade="all, delete-orphan")
    supervisor_assignments = relationship(
        "SupervisorAssignment", back_populates="student", cascade="all, delete-orphan"
    )
    milestones = relationship("Milestone", back_populates="student", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
