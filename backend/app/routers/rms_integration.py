"""
RMS Integration endpoints — secured with X-API-Key header (per-institution API key).
These are the endpoints the Research Management System calls to pull live data.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.auth import get_institution_from_api_key
from app.models.sis import Student, StudentJourneyStage, STAGE_NAMES
from app.models.hrms import SupervisorAssignment, Staff
from app.models.lms import Programme

router = APIRouter(prefix="/api/v1/rms", tags=["RMS Integration"])

@router.get("/students")
def rms_get_students(
    cohort_year: Optional[int] = None,
    degree_level: Optional[str] = None,
    stage: Optional[int] = None,
    skip: int = 0,
    limit: int = Query(default=100, le=500),
    institution=Depends(get_institution_from_api_key),
    db: Session = Depends(get_db),
):
    q = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.programme),
        joinedload(Student.journey_stages),
    ).filter(Student.institution_id == institution.id)

    if cohort_year:
        q = q.filter(Student.cohort_year == cohort_year)
    if stage is not None:
        q = q.filter(Student.current_stage == stage)
    if degree_level:
        q = q.join(Programme).filter(Programme.level == degree_level)

    students = q.offset(skip).limit(limit).all()
    return [
        {
            "student_number": s.student_number,
            "full_name": f"{s.user.first_name} {s.user.last_name}" if s.user else "",
            "email": s.user.email if s.user else "",
            "programme": s.programme.name if s.programme else "",
            "degree_level": s.programme.level if s.programme else "",
            "cohort_year": s.cohort_year,
            "current_stage": s.current_stage,
            "current_stage_name": STAGE_NAMES[s.current_stage] if s.current_stage < len(STAGE_NAMES) else "",
            "expected_graduation_date": str(s.expected_graduation_date) if s.expected_graduation_date else None,
            "status": s.status,
            "orcid": s.orcid,
            "institution": institution.short_code,
        }
        for s in students
    ]

@router.get("/students/{student_number}/journey")
def rms_get_student_journey(
    student_number: str,
    institution=Depends(get_institution_from_api_key),
    db: Session = Depends(get_db),
):
    student = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.programme),
        joinedload(Student.journey_stages),
    ).filter(Student.student_number == student_number, Student.institution_id == institution.id).first()

    if not student:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Student not found")

    return {
        "student_number": student.student_number,
        "full_name": f"{student.user.first_name} {student.user.last_name}" if student.user else "",
        "current_stage": student.current_stage,
        "stages": [
            {
                "stage_number": stage.stage_number,
                "stage_name": stage.stage_name,
                "status": stage.status,
                "start_date": str(stage.start_date) if stage.start_date else None,
                "completion_date": str(stage.completion_date) if stage.completion_date else None,
                "days_overdue": stage.days_overdue,
            }
            for stage in sorted(student.journey_stages, key=lambda x: x.stage_number)
        ],
    }

@router.get("/supervisors")
def rms_get_supervisors(
    institution=Depends(get_institution_from_api_key),
    db: Session = Depends(get_db),
):
    staff_list = db.query(Staff).options(joinedload(Staff.user)).filter(
        Staff.institution_id == institution.id,
        Staff.is_active == True
    ).all()
    return [
        {
            "staff_number": s.staff_number,
            "full_name": f"{s.user.first_name} {s.user.last_name}" if s.user else "",
            "email": s.user.email if s.user else "",
            "role": s.role_title,
            "department": s.department,
            "specialization": s.specialization,
            "active_msc_slots": s.max_msc_students,
            "active_phd_slots": s.max_phd_students,
        }
        for s in staff_list if s.staff_type == "academic"
    ]

@router.get("/programmes")
def rms_get_programmes(
    institution=Depends(get_institution_from_api_key),
    db: Session = Depends(get_db),
):
    progs = db.query(Programme).filter(
        Programme.institution_id == institution.id,
        Programme.is_active == True
    ).all()
    return [
        {
            "code": p.code,
            "name": p.name,
            "level": p.level,
            "department": p.department,
            "duration_years": p.duration_years,
            "publication_requirement": p.publication_requirement,
        }
        for p in progs
    ]

@router.get("/health")
def rms_health(institution=Depends(get_institution_from_api_key)):
    return {"status": "ok", "institution": institution.name, "short_code": institution.short_code}
