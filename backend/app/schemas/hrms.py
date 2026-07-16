from pydantic import BaseModel, EmailStr
from typing import Optional, Any
from datetime import date, datetime


class StaffCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    # Determines the linked User.role: institution_admin (programme head),
    # supervisor (can be assigned to students), or staff (admin/support).
    user_role: str = "staff"
    department: Optional[str] = None
    role_title: Optional[str] = None
    staff_type: str = "administrative"       # academic | administrative | technical
    specialization: Optional[str] = None
    employment_type: str = "full_time"
    join_date: Optional[date] = None
    max_msc_students: int = 6
    max_phd_students: int = 4
    # Only used/required for super_admin; institution_admin always creates
    # staff within their own institution.
    institution_id: Optional[int] = None


class StaffUpdate(BaseModel):
    department: Optional[str] = None
    role_title: Optional[str] = None
    staff_type: Optional[str] = None
    specialization: Optional[str] = None
    employment_type: Optional[str] = None
    max_msc_students: Optional[int] = None
    max_phd_students: Optional[int] = None
    is_active: Optional[bool] = None


class SupervisorAssignmentCreate(BaseModel):
    student_id: int
    lead_supervisor_id: int
    co_supervisor_id: Optional[int] = None
    appointment_date: Optional[date] = None
    notes: Optional[str] = None


class SupervisorReassign(BaseModel):
    """Reassign lead and/or co-supervisor for a student that already has an
    assignment record. Only the fields provided are changed; the previous
    supervisor name is preserved in `notes` for an audit trail."""
    lead_supervisor_id: Optional[int] = None
    co_supervisor_id: Optional[int] = None
    reason: Optional[str] = None

class StaffOut(BaseModel):
    id: int
    staff_number: str
    first_name: str
    last_name: str
    email: str
    title: Optional[str] = None
    role_title: Optional[str] = None
    job_title: Optional[str] = None   # alias for role_title
    department: Optional[str] = None
    staff_type: str
    specialization: Optional[str] = None
    employment_type: str
    join_date: Optional[date] = None
    max_msc_students: int
    max_phd_students: int
    can_supervise: bool = False
    institution_name: Optional[str] = None
    institution: Optional[Any] = None   # {id, short_code, name}

    class Config:
        from_attributes = True

class SupervisorAssignmentOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None
    institution_code: Optional[str] = None
    programme_code: Optional[str] = None
    lead_supervisor_name: Optional[str] = None
    co_supervisor_name: Optional[str] = None
    appointment_date: Optional[date] = None
    assigned_at: Optional[date] = None     # alias for appointment_date
    status: str
    is_active: bool = False
    conflict_declared: bool

    class Config:
        from_attributes = True
