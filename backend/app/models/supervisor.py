from sqlalchemy import String, Boolean, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class SupervisorAssignment(Base):
    """Assignment of a Staff member as a Student's supervisor. Reassignment is
    modelled by ending the active assignment (is_active=False, ended_at set)
    and creating a new active row - preserving full history."""

    __tablename__ = "supervisor_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), nullable=False)

    role: Mapped[str] = mapped_column(String(20), default="main")  # main, co_supervisor
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    assigned_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    assigned_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    student = relationship("Student", back_populates="supervisor_assignments")
    staff = relationship("Staff", back_populates="supervisor_assignments")
