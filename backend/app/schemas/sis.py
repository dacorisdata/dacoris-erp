from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import date


class InstitutionBrief(BaseModel):
    id: int
    name: str
    short_code: str

    class Config:
        from_attributes = True


class StudentCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    gender: Optional[str] = None
    nationality: Optional[str] = None
    student_type: str = "local"
    programme_id: Optional[int] = None
    cohort_year: int
    enrolment_date: date
    study_mode: str = "full_time"
    # Only used/required for super_admin (who isn't tied to one institution);
    # institution_admin/staff always create students in their own institution.
    institution_id: Optional[int] = None

class StudentOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    student_number: str
    first_name: str
    last_name: str
    email: str
    gender: Optional[str] = None
    nationality: Optional[str] = None
    student_type: str
    cohort_year: int
    enrolment_date: date
    expected_graduation_date: Optional[date] = None
    expected_graduation: Optional[date] = None    # alias
    study_mode: str
    current_stage: int
    status: str
    # Institution — as both string and object for flexible frontend use
    institution_name: Optional[str] = None
    institution: Optional[Any] = None              # {id, name, short_code}
    institution_id: Optional[int] = None
    # Programme
    programme_id: Optional[int] = None
    programme_name: Optional[str] = None
    programme_level: Optional[str] = None
    programme_code: Optional[str] = None
    degree_level: Optional[str] = None             # alias for programme_level

    class Config:
        from_attributes = True

class JourneyStageOut(BaseModel):
    id: int
    stage_number: int
    stage_name: str
    status: str
    start_date: Optional[date] = None
    started_at: Optional[date] = None             # alias for start_date
    completion_date: Optional[date] = None
    completed_at: Optional[date] = None           # alias for completion_date
    expected_completion_date: Optional[date] = None
    notes: Optional[str] = None
    supervisor_comments: Optional[str] = None
    days_overdue: int = 0

    class Config:
        from_attributes = True

class StudentDetailOut(StudentOut):
    journey_stages: List[JourneyStageOut] = []


class StudentUpdate(BaseModel):
    """Partial update — only fields the caller sends are changed."""
    gender: Optional[str] = None
    nationality: Optional[str] = None
    student_type: Optional[str] = None
    programme_id: Optional[int] = None
    status: Optional[str] = None
    study_mode: Optional[str] = None
    expected_graduation_date: Optional[date] = None
    orcid: Optional[str] = None


class JourneyStageUpdate(BaseModel):
    """Manual progress update for a journey stage (stages that aren't purely
    derived from other records — e.g. Proposal Defense, Ethics, Thesis
    Defense). Stages that ARE derived (Coursework, Supervisor Assignment)
    get recomputed automatically instead — see app/services/journey.py."""
    status: Optional[str] = None            # not_started | in_progress | complete | overdue | blocked
    start_date: Optional[date] = None
    completion_date: Optional[date] = None
    expected_completion_date: Optional[date] = None
    notes: Optional[str] = None
    supervisor_comments: Optional[str] = None
