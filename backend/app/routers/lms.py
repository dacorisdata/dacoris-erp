from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.auth import get_current_user, require_roles
from app.models.user import User
from app.models.sis import Student
from app.models.lms import Programme, Course, Enrolment, ProgrammeRule
from app.services.journey import recompute_journey
from app.schemas.lms import (
    ProgrammeOut, CourseOut, EnrolmentOut, ProgrammeRuleOut,
    ProgrammeCreate, CourseCreate, EnrolmentCreate, EnrolmentUpdate,
)

router = APIRouter(prefix="/api/v1/lms", tags=["LMS"])

# Catalogue management (creating programmes/courses) is an institution-level
# admin action. Enrolling is opened up separately below (students can
# self-enrol; staff/admin can enrol on a student's behalf).
PROGRAMME_MANAGEMENT_ROLES = ("super_admin", "institution_admin")
ENROLMENT_STAFF_ROLES = ("super_admin", "institution_admin", "staff", "supervisor")


def _enrich_programme(p: Programme) -> dict:
    d = {c.name: getattr(p, c.name) for c in p.__table__.columns}
    d["institution_name"] = p.institution.name if p.institution else ""
    d["institution"] = {
        "id": p.institution_id,
        "name": p.institution.name if p.institution else "",
        "short_code": p.institution.short_code if p.institution else "",
    }
    d["degree_level"] = str(p.level) if p.level else ""
    d["mode"] = "full_time"
    d["description"] = f"{p.name} — {p.department or 'General'} | {p.duration_years} years"
    return d


def _enrich_rule(r: ProgrammeRule) -> dict:
    d = {c.name: getattr(r, c.name) for c in r.__table__.columns}
    d["min_credits"] = r.min_value
    d["max_credits"] = None
    d["minimum_stage"] = None
    d["is_required"] = r.is_mandatory
    return d


@router.get("/programmes", response_model=List[ProgrammeOut])
def list_programmes(
    institution_id: Optional[int] = None,
    level: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Programme).options(joinedload(Programme.institution))
    if current_user.role not in ("super_admin",):
        q = q.filter(Programme.institution_id == current_user.institution_id)
    if institution_id:
        q = q.filter(Programme.institution_id == institution_id)
    if level:
        q = q.filter(Programme.level == level)
    return [ProgrammeOut(**_enrich_programme(p)) for p in q.filter(Programme.is_active == True).all()]


@router.get("/programmes/{prog_id}/courses", response_model=List[CourseOut])
def list_courses(
    prog_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    courses = db.query(Course).options(joinedload(Course.programme)).filter(Course.programme_id == prog_id).all()
    result = []
    for c in courses:
        d = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        d["programme_code"] = c.programme.code if c.programme else ""
        result.append(CourseOut(**d))
    return result


@router.get("/programmes/{prog_id}/rules", response_model=List[ProgrammeRuleOut])
def list_rules(
    prog_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rules = db.query(ProgrammeRule).filter(ProgrammeRule.programme_id == prog_id).all()
    return [ProgrammeRuleOut(**_enrich_rule(r)) for r in rules]


@router.get("/students/{student_id}/enrolments", response_model=List[EnrolmentOut])
def list_student_enrolments(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    enrolments = db.query(Enrolment).options(joinedload(Enrolment.course)).filter(
        Enrolment.student_id == student_id
    ).all()
    result = []
    for e in enrolments:
        d = {col.name: getattr(e, col.name) for col in e.__table__.columns}
        d["course_name"] = e.course.name if e.course else ""
        d["course_code"] = e.course.code if e.course else ""
        result.append(EnrolmentOut(**d))
    return result


@router.get("/stats")
def get_lms_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pq = db.query(Programme)
    if current_user.role not in ("super_admin",):
        pq = pq.filter(Programme.institution_id == current_user.institution_id)
    programmes = pq.filter(Programme.is_active == True).all()

    eq = db.query(Enrolment)
    if current_user.role not in ("super_admin",):
        eq = eq.join(Course).filter(Course.institution_id == current_user.institution_id)
    total_enrolments = eq.count()
    active_enrolments = eq.filter(Enrolment.status.in_(["enrolled", "in_progress"])).count()

    msc = sum(1 for p in programmes if str(p.level) == "msc")
    phd = sum(1 for p in programmes if str(p.level) == "phd")

    return {
        "total_programmes": len(programmes),
        "msc_programmes": msc,
        "phd_programmes": phd,
        "other_programmes": len(programmes) - msc - phd,
        "total_enrolments": total_enrolments,
        "active_enrolments": active_enrolments,
        "total_courses": db.query(Course).count(),
    }


@router.post("/programmes", response_model=ProgrammeOut, status_code=201)
def create_programme(
    payload: ProgrammeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PROGRAMME_MANAGEMENT_ROLES)),
):
    if current_user.role == "super_admin" and not current_user.institution_id:
        raise HTTPException(status_code=400, detail="super_admin must operate via an institution-scoped account for now")
    if db.query(Programme).filter(Programme.code == payload.code).first():
        raise HTTPException(status_code=409, detail="Programme code already exists")

    programme = Programme(institution_id=current_user.institution_id, **payload.model_dump())
    db.add(programme)
    db.commit()
    db.refresh(programme)
    return ProgrammeOut(**_enrich_programme(programme))


@router.post("/programmes/{prog_id}/courses", response_model=CourseOut, status_code=201)
def create_course(
    prog_id: int,
    payload: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*PROGRAMME_MANAGEMENT_ROLES)),
):
    programme = db.query(Programme).filter(Programme.id == prog_id).first()
    if not programme:
        raise HTTPException(status_code=404, detail="Programme not found")
    if current_user.role != "super_admin" and programme.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    course = Course(institution_id=programme.institution_id, programme_id=programme.id, **payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    d = {col.name: getattr(course, col.name) for col in course.__table__.columns}
    d["programme_code"] = programme.code
    return CourseOut(**d)


@router.post("/students/{student_id}/enrolments", response_model=EnrolmentOut, status_code=201)
def enrol_student(
    student_id: int,
    payload: EnrolmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Enrol a student in a course. Students can enrol themselves; staff,
    supervisors, and admins can enrol on a student's behalf."""
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    is_self = current_user.student_profile is not None and current_user.student_profile.id == student_id
    if not is_self and current_user.role not in ENROLMENT_STAFF_ROLES:
        raise HTTPException(status_code=403, detail="Not authorized to enrol this student")
    if current_user.role != "super_admin" and current_user.institution_id != student.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    course = db.query(Course).filter(Course.id == payload.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.institution_id != student.institution_id:
        raise HTTPException(status_code=400, detail="Course belongs to a different institution")

    existing = db.query(Enrolment).filter(
        Enrolment.student_id == student_id, Enrolment.course_id == payload.course_id
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Student is already enrolled in this course")

    enrolment = Enrolment(
        student_id=student_id,
        course_id=payload.course_id,
        academic_year=payload.academic_year or f"{student.cohort_year}/{student.cohort_year + 1}",
        semester=payload.semester,
        status="enrolled",
    )
    db.add(enrolment)
    db.flush()

    recompute_journey(db, student)
    db.commit()
    db.refresh(enrolment)

    d = {col.name: getattr(enrolment, col.name) for col in enrolment.__table__.columns}
    d["course_name"] = course.name
    d["course_code"] = course.code
    return EnrolmentOut(**d)


@router.put("/enrolments/{enrolment_id}", response_model=EnrolmentOut)
def update_enrolment(
    enrolment_id: int,
    payload: EnrolmentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ENROLMENT_STAFF_ROLES)),
):
    """Update an enrolment's status/mark/grade (e.g. mark a course completed).
    Marking coursework complete is what drives the Coursework journey stage
    forward automatically."""
    enrolment = db.query(Enrolment).options(joinedload(Enrolment.student), joinedload(Enrolment.course)).filter(
        Enrolment.id == enrolment_id
    ).first()
    if not enrolment:
        raise HTTPException(status_code=404, detail="Enrolment not found")
    if current_user.role != "super_admin" and enrolment.student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(enrolment, field, value)

    recompute_journey(db, enrolment.student)
    db.commit()
    db.refresh(enrolment)

    d = {col.name: getattr(enrolment, col.name) for col in enrolment.__table__.columns}
    d["course_name"] = enrolment.course.name if enrolment.course else ""
    d["course_code"] = enrolment.course.code if enrolment.course else ""
    return EnrolmentOut(**d)
