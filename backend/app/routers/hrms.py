from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from app.database import get_db
from app.auth import get_current_user, require_roles, hash_password
from app.models.user import User, UserRole
from app.models.institution import Institution
from app.models.hrms import Staff, SupervisorAssignment
from app.models.sis import Student
from app.services.journey import recompute_journey
from app.schemas.hrms import (
    StaffOut, SupervisorAssignmentOut,
    StaffCreate, StaffUpdate, SupervisorAssignmentCreate, SupervisorReassign,
)

router = APIRouter(prefix="/api/v1/hr", tags=["HRMS"])

# "Admin + department/programme heads" per the agreed permission model:
# super_admin (global) and institution_admin (the "Head of Postgraduate
# Studies" / programme-head role already used in this system's seed data)
# can add staff and assign/reassign supervisors.
STAFF_MANAGEMENT_ROLES = ("super_admin", "institution_admin")


def _enrich_staff(s: Staff) -> dict:
    d = {col.name: getattr(s, col.name) for col in s.__table__.columns}
    d["first_name"] = s.user.first_name if s.user else ""
    d["last_name"] = s.user.last_name if s.user else ""
    d["email"] = s.user.email if s.user else ""
    d["institution_name"] = s.institution.name if s.institution else ""
    d["institution"] = {
        "id": s.institution_id,
        "short_code": s.institution.short_code if s.institution else "",
        "name": s.institution.name if s.institution else "",
    }
    d["job_title"] = s.role_title  # alias
    d["title"] = None  # could be "Dr.", "Prof." — not stored yet
    d["can_supervise"] = s.staff_type == "academic" and s.is_active
    return d


def _enrich_assignment(a: SupervisorAssignment) -> dict:
    d = {col.name: getattr(a, col.name) for col in a.__table__.columns}
    if a.student and a.student.user:
        d["student_name"] = f"{a.student.user.first_name} {a.student.user.last_name}"
    if a.student and a.student.institution:
        d["institution_code"] = a.student.institution.short_code
    if a.student and a.student.programme:
        d["programme_code"] = a.student.programme.code
    if a.lead_supervisor and a.lead_supervisor.user:
        d["lead_supervisor_name"] = f"{a.lead_supervisor.user.first_name} {a.lead_supervisor.user.last_name}"
    if a.co_supervisor and a.co_supervisor.user:
        d["co_supervisor_name"] = f"{a.co_supervisor.user.first_name} {a.co_supervisor.user.last_name}"
    d["is_active"] = (a.status or "active") == "active"
    d["assigned_at"] = a.appointment_date
    return d


@router.get("/staff", response_model=List[StaffOut])
def list_staff(
    institution_id: Optional[int] = None,
    staff_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Staff).options(
        joinedload(Staff.user),
        joinedload(Staff.institution),
    )
    if current_user.role not in ("super_admin",):
        q = q.filter(Staff.institution_id == current_user.institution_id)
    if institution_id:
        q = q.filter(Staff.institution_id == institution_id)
    if staff_type:
        q = q.filter(Staff.staff_type == staff_type)
    return [StaffOut(**_enrich_staff(s)) for s in q.filter(Staff.is_active == True).all()]


@router.get("/supervisor-assignments", response_model=List[SupervisorAssignmentOut])
def list_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(SupervisorAssignment).options(
        joinedload(SupervisorAssignment.student).joinedload(Student.user),
        joinedload(SupervisorAssignment.student).joinedload(Student.institution),
        joinedload(SupervisorAssignment.student).joinedload(Student.programme),
        joinedload(SupervisorAssignment.lead_supervisor).joinedload(Staff.user),
        joinedload(SupervisorAssignment.co_supervisor).joinedload(Staff.user),
    )
    if current_user.role not in ("super_admin",):
        q = q.join(Student).filter(Student.institution_id == current_user.institution_id)
    return [SupervisorAssignmentOut(**_enrich_assignment(a)) for a in q.all()]


@router.get("/stats")
def get_hr_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Staff)
    if current_user.role not in ("super_admin",):
        q = q.filter(Staff.institution_id == current_user.institution_id)
    staff_list = q.filter(Staff.is_active == True).all()

    supervisors = [s for s in staff_list if s.staff_type == "academic"]
    total_supervisors = len(supervisors)

    aq = db.query(SupervisorAssignment).filter(SupervisorAssignment.status == "active")
    if current_user.role not in ("super_admin",):
        aq = aq.join(Student).filter(Student.institution_id == current_user.institution_id)
    active_assignments = aq.count()

    avg_load = round(active_assignments / total_supervisors, 1) if total_supervisors > 0 else 0

    return {
        "total_staff": len(staff_list),
        "academic_staff": len(supervisors),
        "administrative_staff": sum(1 for s in staff_list if s.staff_type == "administrative"),
        "total_supervisors": total_supervisors,
        "active_assignments": active_assignments,
        "avg_supervisor_load": avg_load,
    }


def _resolve_institution_id(payload_institution_id: Optional[int], current_user: User) -> int:
    if current_user.role in ("super_admin",):
        if not payload_institution_id:
            raise HTTPException(status_code=400, detail="institution_id is required for super_admin")
        return payload_institution_id
    if not current_user.institution_id:
        raise HTTPException(status_code=400, detail="Current user has no institution assigned")
    return current_user.institution_id


def _next_staff_number(db: Session, institution: Institution) -> str:
    count = db.query(Staff).filter(Staff.institution_id == institution.id).count()
    return f"{institution.short_code}-STF-{count + 1:03d}"


@router.post("/staff", response_model=StaffOut, status_code=201)
def create_staff(
    payload: StaffCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_MANAGEMENT_ROLES)),
):
    """Add a new staff member (administrative, technical, or academic/
    supervisor-capable), creating their login in the same step."""
    institution_id = _resolve_institution_id(payload.institution_id, current_user)
    institution = db.query(Institution).filter(Institution.id == institution_id).first()
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")

    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="A user with this email already exists")

    role = getattr(UserRole, payload.user_role, None)
    if role is None or role not in (UserRole.institution_admin, UserRole.supervisor, UserRole.staff):
        raise HTTPException(status_code=400, detail="user_role must be one of: institution_admin, supervisor, staff")

    user = User(
        institution_id=institution.id,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        first_name=payload.first_name,
        last_name=payload.last_name,
        role=role,
    )
    db.add(user)
    db.flush()

    staff = Staff(
        user_id=user.id,
        institution_id=institution.id,
        staff_number=_next_staff_number(db, institution),
        department=payload.department,
        role_title=payload.role_title,
        staff_type=payload.staff_type,
        specialization=payload.specialization,
        employment_type=payload.employment_type,
        join_date=payload.join_date,
        max_msc_students=payload.max_msc_students,
        max_phd_students=payload.max_phd_students,
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)

    staff = db.query(Staff).options(joinedload(Staff.user), joinedload(Staff.institution)).filter(
        Staff.id == staff.id
    ).first()
    return StaffOut(**_enrich_staff(staff))


@router.put("/staff/{staff_id}", response_model=StaffOut)
def update_staff(
    staff_id: int,
    payload: StaffUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_MANAGEMENT_ROLES)),
):
    staff = db.query(Staff).filter(Staff.id == staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff not found")
    if current_user.role != "super_admin" and staff.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(staff, field, value)
    db.commit()

    staff = db.query(Staff).options(joinedload(Staff.user), joinedload(Staff.institution)).filter(
        Staff.id == staff_id
    ).first()
    return StaffOut(**_enrich_staff(staff))


@router.post("/supervisor-assignments", response_model=SupervisorAssignmentOut, status_code=201)
def assign_supervisor(
    payload: SupervisorAssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_MANAGEMENT_ROLES)),
):
    """Assign a lead (and optional co-) supervisor to a student who doesn't
    have an active assignment yet. Use PUT .../reassign for students that
    already have one — this keeps a single row per student with a notes
    trail, matching the existing one-assignment-per-student schema."""
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if current_user.role != "super_admin" and student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    existing = db.query(SupervisorAssignment).filter(
        SupervisorAssignment.student_id == payload.student_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Student already has a supervisor assignment — use PUT /supervisor-assignments/{id}/reassign",
        )

    lead = db.query(Staff).filter(Staff.id == payload.lead_supervisor_id, Staff.staff_type == "academic").first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead supervisor not found (must be academic staff)")
    if payload.co_supervisor_id:
        co = db.query(Staff).filter(Staff.id == payload.co_supervisor_id, Staff.staff_type == "academic").first()
        if not co:
            raise HTTPException(status_code=404, detail="Co-supervisor not found (must be academic staff)")

    assignment = SupervisorAssignment(
        student_id=payload.student_id,
        lead_supervisor_id=payload.lead_supervisor_id,
        co_supervisor_id=payload.co_supervisor_id,
        appointment_date=payload.appointment_date or datetime.now(timezone.utc).date(),
        status="active",
        notes=payload.notes,
    )
    db.add(assignment)
    db.flush()

    recompute_journey(db, student)
    db.commit()
    db.refresh(assignment)

    assignment = db.query(SupervisorAssignment).options(
        joinedload(SupervisorAssignment.student).joinedload(Student.user),
        joinedload(SupervisorAssignment.student).joinedload(Student.institution),
        joinedload(SupervisorAssignment.student).joinedload(Student.programme),
        joinedload(SupervisorAssignment.lead_supervisor).joinedload(Staff.user),
        joinedload(SupervisorAssignment.co_supervisor).joinedload(Staff.user),
    ).filter(SupervisorAssignment.id == assignment.id).first()
    return SupervisorAssignmentOut(**_enrich_assignment(assignment))


@router.put("/supervisor-assignments/{assignment_id}/reassign", response_model=SupervisorAssignmentOut)
def reassign_supervisor(
    assignment_id: int,
    payload: SupervisorReassign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*STAFF_MANAGEMENT_ROLES)),
):
    assignment = db.query(SupervisorAssignment).options(
        joinedload(SupervisorAssignment.student),
        joinedload(SupervisorAssignment.lead_supervisor).joinedload(Staff.user),
        joinedload(SupervisorAssignment.co_supervisor).joinedload(Staff.user),
    ).filter(SupervisorAssignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Supervisor assignment not found")
    if current_user.role != "super_admin" and assignment.student.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")

    audit_lines = []
    if payload.lead_supervisor_id and payload.lead_supervisor_id != assignment.lead_supervisor_id:
        lead = db.query(Staff).filter(Staff.id == payload.lead_supervisor_id, Staff.staff_type == "academic").first()
        if not lead:
            raise HTTPException(status_code=404, detail="New lead supervisor not found (must be academic staff)")
        prev_name = f"{assignment.lead_supervisor.user.first_name} {assignment.lead_supervisor.user.last_name}" if assignment.lead_supervisor and assignment.lead_supervisor.user else "none"
        audit_lines.append(f"Lead reassigned from {prev_name} to {lead.user.first_name} {lead.user.last_name}")
        assignment.lead_supervisor_id = payload.lead_supervisor_id

    if payload.co_supervisor_id is not None:
        if payload.co_supervisor_id != 0:
            co = db.query(Staff).filter(Staff.id == payload.co_supervisor_id, Staff.staff_type == "academic").first()
            if not co:
                raise HTTPException(status_code=404, detail="New co-supervisor not found (must be academic staff)")
            audit_lines.append(f"Co-supervisor set to {co.user.first_name} {co.user.last_name}")
            assignment.co_supervisor_id = payload.co_supervisor_id
        else:
            audit_lines.append("Co-supervisor removed")
            assignment.co_supervisor_id = None

    if payload.reason:
        audit_lines.append(f"Reason: {payload.reason}")

    if audit_lines:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        entry = f"[{stamp}] " + "; ".join(audit_lines)
        assignment.notes = f"{assignment.notes}\n{entry}" if assignment.notes else entry

    db.commit()
    db.refresh(assignment)

    assignment = db.query(SupervisorAssignment).options(
        joinedload(SupervisorAssignment.student).joinedload(Student.user),
        joinedload(SupervisorAssignment.student).joinedload(Student.institution),
        joinedload(SupervisorAssignment.student).joinedload(Student.programme),
        joinedload(SupervisorAssignment.lead_supervisor).joinedload(Staff.user),
        joinedload(SupervisorAssignment.co_supervisor).joinedload(Staff.user),
    ).filter(SupervisorAssignment.id == assignment_id).first()
    return SupervisorAssignmentOut(**_enrich_assignment(assignment))
