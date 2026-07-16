"""
Dynamic research-journey computation.

The 14-stage journey (app.models.sis.STAGE_NAMES) is NOT a static, one-size
list — each student gets their own StudentJourneyStage rows, and two of
those stages are *derived* at write-time from records living in other
modules (LMS enrolments, HR supervisor assignments) rather than edited by
hand:

  - Stage index 2 "Coursework"            <- app.models.lms.Enrolment
  - Stage index 3 "Supervisor Assignment"  <- app.models.hrms.SupervisorAssignment

The remaining stages (Proposal Development onward) are recorded manually by
staff/supervisors via PUT /sis/students/{id}/journey/{stage_number}, since
they correspond to real-world milestones (a defense, an ethics approval)
that don't have a dedicated system-of-record in this prototype yet.

After any of the above changes, call `recompute_journey(db, student)` to:
  1. Re-derive the status of the two derived stages.
  2. Advance `student.current_stage` to the first stage that isn't complete.

This is what makes the journey "dynamic, built from information across the
system as the candidate progresses" rather than a fixed static list.
"""
from datetime import date

from sqlalchemy.orm import Session, joinedload

from app.models.sis import Student, StudentJourneyStage, StageStatus, STAGE_NAMES
from app.models.lms import Enrolment
from app.models.hrms import SupervisorAssignment

COURSEWORK_STAGE_INDEX = 2
SUPERVISOR_STAGE_INDEX = 3


def ensure_journey_initialized(db: Session, student: Student) -> None:
    """Create the 14 StudentJourneyStage rows for a brand-new student if they
    don't exist yet (idempotent)."""
    existing = {s.stage_number for s in student.journey_stages}
    for i, name in enumerate(STAGE_NAMES):
        if i in existing:
            continue
        db.add(StudentJourneyStage(
            student_id=student.id,
            stage_number=i,
            stage_name=name,
            status=StageStatus.complete if i == 0 else StageStatus.not_started,
            start_date=student.enrolment_date if i == 0 else None,
            completion_date=student.enrolment_date if i == 0 else None,
        ))
    db.flush()


def _derive_coursework_status(db: Session, student: Student):
    enrolments = db.query(Enrolment).filter(Enrolment.student_id == student.id).all()
    if not enrolments:
        return StageStatus.not_started, None
    completed_credits = sum(
        (e.course.credits if e.course else 0) for e in enrolments if str(e.status) in ("completed", "EnrolmentStatus.completed")
    )
    min_required = (student.programme.min_coursework_units if student.programme else 8) or 8
    if completed_credits >= min_required:
        return StageStatus.complete, date.today()
    if any(str(e.status) in ("enrolled", "in_progress", "EnrolmentStatus.enrolled", "EnrolmentStatus.in_progress") for e in enrolments):
        return StageStatus.in_progress, None
    return StageStatus.not_started, None


def _derive_supervisor_status(db: Session, student: Student):
    assignment = db.query(SupervisorAssignment).filter(
        SupervisorAssignment.student_id == student.id
    ).first()
    if assignment and assignment.lead_supervisor_id and (assignment.status or "active") == "active":
        return StageStatus.complete, assignment.appointment_date or date.today()
    return StageStatus.not_started, None


def recompute_journey(db: Session, student: Student) -> Student:
    ensure_journey_initialized(db, student)

    stages = {s.stage_number: s for s in db.query(StudentJourneyStage).filter(
        StudentJourneyStage.student_id == student.id
    ).all()}

    coursework_status, coursework_completed = _derive_coursework_status(db, student)
    stage = stages[COURSEWORK_STAGE_INDEX]
    if stage.status != coursework_status:
        if coursework_status == StageStatus.in_progress and not stage.start_date:
            stage.start_date = date.today()
        if coursework_status == StageStatus.complete:
            stage.completion_date = coursework_completed
        stage.status = coursework_status

    supervisor_status, supervisor_completed = _derive_supervisor_status(db, student)
    stage = stages[SUPERVISOR_STAGE_INDEX]
    if stage.status != supervisor_status:
        if supervisor_status == StageStatus.complete:
            stage.start_date = stage.start_date or supervisor_completed
            stage.completion_date = supervisor_completed
        stage.status = supervisor_status

    # Advance current_stage to the first stage that isn't complete.
    ordered = sorted(stages.values(), key=lambda s: s.stage_number)
    next_incomplete = next((s.stage_number for s in ordered if s.status != StageStatus.complete), len(STAGE_NAMES) - 1)
    student.current_stage = next_incomplete

    db.flush()
    db.refresh(student)
    return student
