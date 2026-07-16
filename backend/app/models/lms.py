from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey, Enum as SAEnum, Text, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base

class DegreeLevel(str, enum.Enum):
    undergraduate = "undergraduate"
    msc = "msc"
    mphil = "mphil"
    phd = "phd"
    professional_doctorate = "professional_doctorate"

class CourseType(str, enum.Enum):
    core = "core"
    elective = "elective"

class EnrolmentStatus(str, enum.Enum):
    enrolled = "enrolled"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    withdrawn = "withdrawn"

class Programme(Base):
    __tablename__ = "programmes"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    level = Column(SAEnum(DegreeLevel), nullable=False)
    department = Column(String(150))
    duration_years = Column(Integer, default=2)
    total_credits = Column(Integer, default=120)
    publication_requirement = Column(Integer, default=1)
    min_coursework_units = Column(Integer, default=8)
    ethics_required = Column(Boolean, default=True)
    dmp_required = Column(Boolean, default=True)
    thesis_required = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    institution = relationship("Institution", back_populates="programmes")
    students = relationship("Student", back_populates="programme")
    courses = relationship("Course", back_populates="programme")
    rules = relationship("ProgrammeRule", back_populates="programme")
    fee_structures = relationship("FeeStructure", back_populates="programme")


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    programme_id = Column(Integer, ForeignKey("programmes.id"), nullable=False)
    code = Column(String(50), nullable=False)
    name = Column(String(200), nullable=False)
    credits = Column(Integer, default=10)
    year_of_study = Column(Integer, default=1)
    semester = Column(Integer, default=1)
    course_type = Column(SAEnum(CourseType), default=CourseType.core)
    is_active = Column(Boolean, default=True)

    programme = relationship("Programme", back_populates="courses")
    enrolments = relationship("Enrolment", back_populates="course")


class Enrolment(Base):
    __tablename__ = "enrolments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    academic_year = Column(String(20))   # e.g. "2025/2026"
    semester = Column(Integer, default=1)
    mark = Column(Float, nullable=True)
    grade = Column(String(5), nullable=True)
    status = Column(SAEnum(EnrolmentStatus), default=EnrolmentStatus.enrolled)
    enrolled_at = Column(DateTime(timezone=True), server_default=func.now())

    student = relationship("Student", back_populates="enrolments")
    course = relationship("Course", back_populates="enrolments")


class ProgrammeRule(Base):
    __tablename__ = "programme_rules"

    id = Column(Integer, primary_key=True, index=True)
    programme_id = Column(Integer, ForeignKey("programmes.id"), nullable=False)
    rule_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    min_value = Column(Integer, default=0)
    acceptable_evidence = Column(Text)
    is_mandatory = Column(Boolean, default=True)
    managed_by = Column(String(150))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    programme = relationship("Programme", back_populates="rules")
