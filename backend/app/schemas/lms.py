from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import date


class ProgrammeCreate(BaseModel):
    code: str
    name: str
    level: str  # undergraduate | msc | mphil | phd | professional_doctorate
    department: Optional[str] = None
    duration_years: int = 2
    total_credits: int = 120
    publication_requirement: int = 1
    min_coursework_units: int = 8
    ethics_required: bool = True
    dmp_required: bool = True
    thesis_required: bool = True


class CourseCreate(BaseModel):
    code: str
    name: str
    credits: int = 10
    year_of_study: int = 1
    semester: int = 1
    course_type: str = "core"  # core | elective


class EnrolmentCreate(BaseModel):
    course_id: int
    academic_year: Optional[str] = None
    semester: int = 1


class EnrolmentUpdate(BaseModel):
    status: Optional[str] = None  # enrolled | in_progress | completed | failed | withdrawn
    mark: Optional[float] = None
    grade: Optional[str] = None

class ProgrammeOut(BaseModel):
    id: int
    code: str
    name: str
    level: str
    degree_level: Optional[str] = None     # alias for level
    mode: Optional[str] = None             # not in model, default full_time
    description: Optional[str] = None     # not in model, derived
    department: Optional[str] = None
    duration_years: int
    total_credits: int
    publication_requirement: int
    is_active: bool
    institution_name: Optional[str] = None
    institution: Optional[Any] = None     # {id, name, short_code}

    class Config:
        from_attributes = True

class CourseOut(BaseModel):
    id: int
    code: str
    name: str
    credits: int
    year_of_study: int
    semester: Optional[int] = None
    course_type: str
    programme_code: Optional[str] = None

    class Config:
        from_attributes = True

class EnrolmentOut(BaseModel):
    id: int
    course_name: Optional[str] = None
    course_code: Optional[str] = None
    academic_year: Optional[str] = None
    semester: Optional[int] = None
    mark: Optional[float] = None
    grade: Optional[str] = None
    status: str

    class Config:
        from_attributes = True

class ProgrammeRuleOut(BaseModel):
    id: int
    rule_type: str
    description: str
    min_value: int
    min_credits: Optional[int] = None     # alias for min_value
    max_credits: Optional[int] = None     # not in model
    minimum_stage: Optional[int] = None   # not in model
    acceptable_evidence: Optional[str] = None
    is_mandatory: bool
    is_required: Optional[bool] = None    # alias for is_mandatory
    managed_by: Optional[str] = None

    class Config:
        from_attributes = True
