from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey, Enum as SAEnum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base

class StaffType(str, enum.Enum):
    academic = "academic"
    administrative = "administrative"
    technical = "technical"

class EmploymentType(str, enum.Enum):
    full_time = "full_time"
    part_time = "part_time"
    contract = "contract"
    visiting = "visiting"

class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    staff_number = Column(String(50), unique=True, nullable=False)
    department = Column(String(150))
    role_title = Column(String(150))
    staff_type = Column(SAEnum(StaffType), default=StaffType.academic)
    specialization = Column(String(200))
    employment_type = Column(SAEnum(EmploymentType), default=EmploymentType.full_time)
    join_date = Column(Date, nullable=True)
    max_msc_students = Column(Integer, default=6)
    max_phd_students = Column(Integer, default=4)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="staff_profile")
    institution = relationship("Institution", back_populates="staff")
    lead_assignments = relationship("SupervisorAssignment", foreign_keys="SupervisorAssignment.lead_supervisor_id", back_populates="lead_supervisor")
    co_assignments = relationship("SupervisorAssignment", foreign_keys="SupervisorAssignment.co_supervisor_id", back_populates="co_supervisor")


class SupervisorAssignment(Base):
    __tablename__ = "supervisor_assignments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), unique=True, nullable=False)
    lead_supervisor_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    co_supervisor_id = Column(Integer, ForeignKey("staff.id"), nullable=True)
    appointment_date = Column(Date, nullable=True)
    conflict_declared = Column(Boolean, default=False)
    status = Column(String(50), default="active")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    student = relationship("Student", back_populates="supervisor_assignment")
    lead_supervisor = relationship("Staff", foreign_keys=[lead_supervisor_id], back_populates="lead_assignments")
    co_supervisor = relationship("Staff", foreign_keys=[co_supervisor_id], back_populates="co_assignments")
