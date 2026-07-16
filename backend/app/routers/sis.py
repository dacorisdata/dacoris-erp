from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.auth import get_current_user, require_roles, hash_password
from app.models.user import User, UserRole
from app.models.sis import Student, StudentJourneyStage, StageStatus, STAGE_NAMES
from app.models.lms import Programme, DegreeLevel
from app.models.institution import Institution
from app.schemas.sis import (
    StudentOut, StudentDetailOut, JourneyStageOut,
    StudentCreate, StudentUpdate, JourneyStageUpdate, InstitutionBrief,
)
from app.services.journey import recompute_journey, ensure_journey_initialized

router = APIRouter(prefix="/api/v1/sis", tags=["SIS"])

# Roles allowed to register new students / edit student records day-to-day.
# super_admin: global; institution_admin: the "programme head" for their
# institution; staff: registry/admissions officers.
STUDENT_MANAGEMENT_ROLES = ("super_admin", "institution_admin", "staff")


def _enrich_student(student: Student) -> dict:
    d = {c.name: getattr(student, c.name) for c in student.__table__.columns}
    d["first_name"] = student.user.first_name if student.user else ""
    d["last_name"] = student.user.last_name if student.user else ""
    d["email"] = student.user.email if student.user else ""
    # Institution as both string and object
    if student.institution:
        d["institution_name"] = student.institution.name
        d["institution"] = {
            "id": student.institution.id,
            "name": student.institution.name,
            "short_code": student.institution.short_code,
        }
    # Programme
    if student.programme:
        d["programme_name"] = student.programme.name
        d["programme_level"] = student.programme.level
        d["degree_level"] = student.programme.level
        d["programme_code"] = student.programme.code
    # Aliases
    d["expected_graduation"] = d.get("expected_graduation_date")
    # Shift current_stage from 0-indexed to 1-indexed for frontend
    d["current_stage"] = (student.current_stage or 0) + 1
    return d


def _enrich_stage(stage: StudentJourneyStage) -> dict:
    d = {c.name: getattr(stage, c.name) for c in stage.__table__.columns}
    # Shift stage_number from 0-indexed to 1-indexed
    d["stage_number"] = (stage.stage_number or 0) + 1
    # Aliases
    d["started_at"] = d.get("start_date")
    d["completed_at"] = d.get("completion_date")
    # Normalize status — model uses "complete", frontend expects "completed"
    if d.get("status") == "complete":
        d["status"] = "completed"
    return d


@router.get("/students", response_model=List[StudentOut])
def list_students(
    institution_id: Optional[int] = None,
    cohort_year: Optional[int] = None,
    status: Optional[str] = None,
    level: Optional[str] = None,
    skip: int = 0,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.institution),
        joinedload(Student.programme),
    )
    if current_user.role not in ("super_admin",):
        q = q.filter(Student.institution_id == current_user.institution_id)
    if institution_id:
        q = q.filter(Student.institution_id == institution_id)
    if cohort_year:
        q = q.filter(Student.cohort_year == cohort_year)
    if status:
        q = q.filter(Student.status == status)
    if level and level != "all":
        q = q.join(Programme).filter(Programme.level == level)

    total = q.count()
    students = q.offset(skip).limit(limit).all()
    result = [StudentOut(**_enrich_student(s)) for s in students]
    # Return with total for pagination — wrap in dict for the frontend
    # (FastAPI response_model enforces List, so total is lost; use a workaround)
    return result


@router.get("/students/{student_id}", response_model=StudentDetailOut)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.institution),
        joinedload(Student.programme),
        joinedload(Student.journey_stages),
    ).filter(Student.id == student_id).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if current_user.role not in ("super_admin",) and student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    d = _enrich_student(student)
    d["journey_stages"] = [
        JourneyStageOut(**_enrich_stage(js))
        for js in sorted(student.journey_stages, key=lambda x: x.stage_number)
    ]
    return StudentDetailOut(**d)


@router.get("/stats")
def get_sis_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Student).options(
        joinedload(Student.institution),
        joinedload(Student.programme),
    )
    if current_user.role not in ("super_admin",):
        q = q.filter(Student.institution_id == current_user.institution_id)

    students = q.all()
    total = len(students)
    active = sum(1 for s in students if s.status == "active")
    at_risk = sum(1 for s in students if s.current_stage in (0, 1, 2))

    # Stage distribution — 1-indexed for frontend
    stages_dist = {}
    level_dist = {}
    inst_breakdown = {}

    for s in students:
        stage_key = str((s.current_stage or 0) + 1)
        stages_dist[stage_key] = stages_dist.get(stage_key, 0) + 1

        level = (s.programme.level if s.programme else None) or "unknown"
        level_dist[level] = level_dist.get(level, 0) + 1

        inst_name = s.institution.name if s.institution else "Unknown"
        inst_breakdown[inst_name] = inst_breakdown.get(inst_name, 0) + 1

    return {
        "total_students": total,
        "active_students": active,
        "at_risk_students": at_risk,
        "stages_distribution": stages_dist,
        "level_distribution": level_dist,
        "institution_breakdown": inst_breakdown,
    }


@router.get("/institutions", response_model=List[InstitutionBrief])
def list_institutions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    institutions = (
        db.query(Institution)
        .filter(Institution.is_active == True)
        .order_by(Institution.name)
        .all()
    )
    return [InstitutionBrief.model_validate(i) for i in institutions]


def _resolve_institution_id(payload_institution_id: Optional[int], current_user: User) -> int:
    # UserRole subclasses str, so this comparison matches the convention used
    # everywhere else in this file (`current_user.role not in ("super_admin",)`).
    if current_user.role in ("super_admin",):
        if not payload_institution_id:
            raise HTTPException(status_code=400, detail="institution_id is required for super_admin")
        return payload_institution_id
    if not current_user.institution_id:
        raise HTTPException(status_code=400, detail="Current user has no institution assigned")
    return current_user.institution_id


def _next_student_number(db: Session, institution: Institution) -> str:
    count = db.query(Student).filter(Student.institution_id == institution.id).count()
    return f"{institution.short_code}-STU-{count + 1:03d}"


@router.post("/students", response_model=StudentDetailOut, status_code=201)
def create_student(
    payload: StudentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STUDENT_MANAGEMENT_ROLES)),
):
    """Add a new student. Creates the login (User) and Student profile, seeds
    all 14 journey stages, and immediately recomputes derived stage status."""
    institution_id = _resolve_institution_id(payload.institution_id, current_user)
    institution = db.query(Institution).filter(Institution.id == institution_id).first()
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="A user with this email already exists")

    programme = None
    if payload.programme_id:
        programme = db.query(Programme).filter(
            Programme.id == payload.programme_id, Programme.institution_id == institution.id
        ).first()
        if not programme:
            raise HTTPException(status_code=404, detail="Programme not found in this institution")

    if programme and programme.level in (DegreeLevel.phd, DegreeLevel.professional_doctorate):
        student_role = UserRole.phd_candidate
    elif programme and programme.level == DegreeLevel.undergraduate:
        student_role = UserRole.undergraduate
    else:
        student_role = UserRole.postgraduate_student

    user = User(
        institution_id=institution.id,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=student_role,
    )
    db.add(user)
    db.flush()

    student = Student(
        user_id=user.id,
        institution_id=institution.id,
        programme_id=programme.id if programme else None,
        student_number=_next_student_number(db, institution),
        gender=payload.gender,
        nationality=payload.nationality,
        student_type=payload.student_type,
        cohort_year=payload.cohort_year,
        enrolment_date=payload.enrolment_date,
        expected_graduation_date=(
            date(payload.cohort_year + programme.duration_years, 11, 30) if programme else None
        ),
        study_mode=payload.study_mode,
        current_stage=0,
        status="active",
    )
    db.add(student)
    db.flush()

    ensure_journey_initialized(db, student)
    recompute_journey(db, student)
    db.commit()

    student = db.query(Student).options(
        joinedload(Student.user), joinedload(Student.institution),
        joinedload(Student.programme), joinedload(Student.journey_stages),
    ).filter(Student.id == student.id).first()

    d = _enrich_student(student)
    d["journey_stages"] = [
        JourneyStageOut(**_enrich_stage(js))
        for js in sorted(student.journey_stages, key=lambda x: x.stage_number)
    ]
    return StudentDetailOut(**d)


@router.put("/students/{student_id}", response_model=StudentDetailOut)
def update_student(
    student_id: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STUDENT_MANAGEMENT_ROLES)),
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if current_user.role != UserRole.super_admin and student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    if payload.programme_id is not None:
        programme = db.query(Programme).filter(
            Programme.id == payload.programme_id, Programme.institution_id == student.institution_id
        ).first()
        if not programme:
            raise HTTPException(status_code=404, detail="Programme not found in this institution")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(student, field, value)

    recompute_journey(db, student)
    db.commit()

    student = db.query(Student).options(
        joinedload(Student.user), joinedload(Student.institution),
        joinedload(Student.programme), joinedload(Student.journey_stages),
    ).filter(Student.id == student.id).first()
    d = _enrich_student(student)
    d["journey_stages"] = [
        JourneyStageOut(**_enrich_stage(js))
        for js in sorted(student.journey_stages, key=lambda x: x.stage_number)
    ]
    return StudentDetailOut(**d)


@router.put("/students/{student_id}/journey/{stage_number}", response_model=JourneyStageOut)
def update_journey_stage(
    student_id: int,
    stage_number: int,  # 1-indexed, matching what the frontend/API display everywhere else
    payload: JourneyStageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("super_admin", "institution_admin", "staff", "supervisor")),
):
    """Manually record progress on a journey stage that isn't auto-derived
    (Proposal Development, Proposal Defense, Ethics & Data Plan, Data
    Collection/Analysis, Thesis Writing, Publication Compliance, Thesis
    Defense, Corrections & Deposit, Graduation Clearance). Coursework and
    Supervisor Assignment are computed automatically and will overwrite
    manual edits here — update the underlying Enrolment/SupervisorAssignment
    record instead."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if current_user.role != UserRole.super_admin and student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    zero_indexed = stage_number - 1
    if zero_indexed in (2, 3):
        raise HTTPException(
            status_code=400,
            detail="This stage is derived automatically from Enrolment/SupervisorAssignment records and cannot be edited directly.",
        )
    if not (0 <= zero_indexed < len(STAGE_NAMES)):
        raise HTTPException(status_code=400, detail=f"stage_number must be between 1 and {len(STAGE_NAMES)}")

    stage = db.query(StudentJourneyStage).filter(
        StudentJourneyStage.student_id == student.id,
        StudentJourneyStage.stage_number == zero_indexed,
    ).first()
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates:
        status_map = {"completed": "complete"}  # accept frontend's "completed" alias
        updates["status"] = status_map.get(updates["status"], updates["status"])
    for field, value in updates.items():
        setattr(stage, field, value)

    recompute_journey(db, student)
    db.commit()
    db.refresh(stage)
    return JourneyStageOut(**_enrich_stage(stage))
