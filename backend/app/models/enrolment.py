from sqlalchemy import String, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class Enrolment(Base):
    """A student's enrolment in a programme/course. Students can enrol in
    new courses over time; multiple enrolments per student are allowed."""

    __tablename__ = "enrolments"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    programme_id: Mapped[int] = mapped_column(ForeignKey("programmes.id"), nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="enrolled")  # enrolled, completed, withdrawn
    enrolled_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student = relationship("Student", back_populates="enrolments")
    programme = relationship("Programme", back_populates="enrolments")
