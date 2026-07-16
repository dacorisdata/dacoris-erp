from sqlalchemy import String, Integer, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class Programme(Base):
    """A course / programme a student can enrol in (e.g. PhD in Data Science)."""

    __tablename__ = "programmes"

    id: Mapped[int] = mapped_column(primary_key=True)
    institution_id: Mapped[int] = mapped_column(ForeignKey("institutions.id"), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    level: Mapped[str] = mapped_column(String(30), default="PhD")  # PhD, Masters, etc.
    credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    institution = relationship("Institution", back_populates="programmes")
    students = relationship("Student", back_populates="programme")
    enrolments = relationship("Enrolment", back_populates="programme", cascade="all, delete-orphan")
