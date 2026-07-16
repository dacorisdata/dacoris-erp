from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey, Enum as SAEnum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base

class StudentStatus(str, enum.Enum):
    active = "active"
    suspended = "suspended"
    deferred = "deferred"
    graduated = "graduated"
    withdrawn = "withdrawn"

class StudyMode(str, enum.Enum):
    full_time = "full_time"
    part_time = "part_time"

class StudentType(str, enum.Enum):
    local = "local"
    international = "international"

class StageStatus(str, enum.Enum):
    not_started = "not_started"
    in_progress = "in_progress"
    complete = "complete"
    overdue = "overdue"
    blocked = "blocked"

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    programme_id = Column(Integer, ForeignKey("programmes.id"), nullable=True)
    student_number = Column(String(50), unique=True, nullable=False)
    gender = Column(String(20))
    nationality = Column(String(100))
    student_type = Column(SAEnum(StudentType), default=StudentType.local)
    cohort_year = Column(Integer, nullable=False)
    enrolment_date = Column(Date, nullable=False)
    expected_graduation_date = Column(Date, nullable=True)
    study_mode = Column(SAEnum(StudyMode), default=StudyMode.full_time)
    current_stage = Column(Integer, default=0)   # 0–13 matching STAGE_NAMES
    status = Column(SAEnum(StudentStatus), default=StudentStatus.active)
    orcid = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="student_profile")
    institution = relationship("Institution", back_populates="students")
    programme = relationship("Programme", back_populates="students")
    journey_stages = relationship("StudentJourneyStage", back_populates="student", cascade="all, delete-orphan")
    enrolments = relationship("Enrolment", back_populates="student")
    account = relationship("StudentAccount", back_populates="student", uselist=False)
    supervisor_assignment = relationship("SupervisorAssignment", back_populates="student", uselist=False)


STAGE_NAMES = [
    "Admission & Enrolment", "Researcher Profile", "Coursework",
    "Supervisor Assignment", "Proposal Development", "Proposal Defense",
    "Ethics & Data Plan", "Data Collection", "Data Analysis",
    "Thesis Writing", "Publication Compliance", "Thesis Defense",
    "Corrections & Deposit", "Graduation Clearance"
]

class StudentJourneyStage(Base):
    __tablename__ = "student_journey_stages"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    stage_number = Column(Integer, nullable=False)   # 0–13
    stage_name = Column(String(100), nullable=False)
    status = Column(SAEnum(StageStatus), default=StageStatus.not_started)
    start_date = Column(Date, nullable=True)
    completion_date = Column(Date, nullable=True)
    expected_completion_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    supervisor_comments = Column(Text, nullable=True)
    days_overdue = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    student = relationship("Student", back_populates="journey_stages")
