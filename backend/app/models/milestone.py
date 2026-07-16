from sqlalchemy import String, ForeignKey, DateTime, Text, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class Milestone(Base):
    """Records progress on journey stages 5-14 (proposal development through
    graduation). Stages 1-4 are derived purely from other tables (enrolment,
    profile, coursework, supervisor assignment) - see app/services/journey.py.
    This is what makes the journey dynamic: it is assembled at read-time from
    records across the system rather than stored as a single static list."""

    __tablename__ = "milestones"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    stage_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="not_started")  # not_started, in_progress, completed
    completed_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recorded_by_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    student = relationship("Student", back_populates="milestones")
