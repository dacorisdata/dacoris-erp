from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
import uuid
from datetime import date
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.finance import StudentAccount, Transaction, FeeStructure
from app.models.sis import Student
from app.models.lms import Programme
from app.schemas.finance import StudentAccountOut, TransactionOut, TransactionCreate, FeeStructureOut

router = APIRouter(prefix="/api/v1/finance", tags=["Finance"])


def _enrich_account(a: StudentAccount) -> dict:
    d = {col.name: getattr(a, col.name) for col in a.__table__.columns}
    d["annual_fee"] = float(a.annual_fee or 0)
    d["scholarship_amount"] = float(a.scholarship_amount or 0)
    d["amount_paid"] = float(a.amount_paid or 0)
    # Computed totals
    total_fee = float(a.annual_fee or 0) * int(a.programme_duration_years or 1)
    net_payable = total_fee - float(a.scholarship_amount or 0)
    outstanding = max(0.0, net_payable - float(a.amount_paid or 0))
    d["total_annual_fee"] = total_fee
    d["total_paid"] = float(a.amount_paid or 0)
    d["outstanding_balance"] = outstanding
    # Student info
    if a.student:
        if a.student.user:
            d["student_name"] = f"{a.student.user.first_name} {a.student.user.last_name}"
        if a.student.institution:
            d["institution_code"] = a.student.institution.short_code
        if a.student.programme:
            d["degree_level"] = a.student.programme.level
    return d


def _enrich_txn(t: Transaction) -> dict:
    d = {col.name: getattr(t, col.name) for col in t.__table__.columns}
    d["amount"] = float(t.amount)
    d["reference_number"] = t.reference  # alias
    return d


def _enrich_fee(f: FeeStructure) -> dict:
    d = {}
    for col in f.__table__.columns:
        val = getattr(f, col.name)
        try:
            d[col.name] = float(val)
        except (TypeError, ValueError):
            d[col.name] = val
    d["programme_name"] = f.programme.name if f.programme else ""
    d["programme_code"] = f.programme.code if f.programme else ""
    d["degree_level"] = f.programme.level if f.programme else ""
    d["institution"] = {"id": f.institution_id, "short_code": f.institution.short_code if f.institution else ""}
    # Aliases for frontend
    d["tuition_fee"] = float(f.tuition or 0)
    d["research_fee"] = float(f.thesis_examination or 0)
    d["admin_fee"] = float(f.registration or 0)
    return d


@router.get("/accounts", response_model=List[StudentAccountOut])
def list_accounts(
    institution_id: Optional[int] = None,
    payment_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(StudentAccount).options(
        joinedload(StudentAccount.student).joinedload(Student.user),
        joinedload(StudentAccount.student).joinedload(Student.institution),
        joinedload(StudentAccount.student).joinedload(Student.programme),
    )
    if current_user.role not in ("super_admin",):
        q = q.join(Student).filter(Student.institution_id == current_user.institution_id)
    if institution_id:
        q = q.join(Student, isouter=True).filter(Student.institution_id == institution_id)
    if payment_status:
        q = q.filter(StudentAccount.payment_status == payment_status)
    return [StudentAccountOut(**_enrich_account(a)) for a in q.all()]


@router.get("/accounts/{account_id}/transactions", response_model=List[TransactionOut])
def list_transactions(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    txns = db.query(Transaction).filter(
        Transaction.account_id == account_id
    ).order_by(Transaction.transaction_date.desc()).all()
    return [TransactionOut(**_enrich_txn(t)) for t in txns]


@router.post("/accounts/{account_id}/transactions", response_model=TransactionOut)
def create_transaction(
    account_id: int,
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    account = db.query(StudentAccount).filter(StudentAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    txn_date = payload.transaction_date or date.today()
    txn = Transaction(
        account_id=account_id,
        amount=payload.amount,
        payment_method=payload.payment_method or "bank_transfer",
        reference=f"REF-{uuid.uuid4().hex[:12].upper()}",
        receipt_number=f"RCP-{uuid.uuid4().hex[:10].upper()}",
        academic_year=payload.academic_year or "",
        fee_type=payload.fee_type or "Tuition",
        transaction_date=txn_date,
        status="confirmed",
        notes=payload.notes,
    )
    account.amount_paid = float(account.amount_paid or 0) + payload.amount
    account.last_payment_date = txn_date
    net = float(account.annual_fee or 0) * int(account.programme_duration_years or 1) - float(account.scholarship_amount or 0)
    paid = float(account.amount_paid)
    account.payment_status = "cleared" if paid >= net else ("partial" if paid > 0 else "pending")
    account.finance_clearance = paid >= net
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return TransactionOut(**_enrich_txn(txn))


@router.get("/fee-structures", response_model=List[FeeStructureOut])
def list_fee_structures(
    institution_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(FeeStructure).options(
        joinedload(FeeStructure.programme),
        joinedload(FeeStructure.institution),
    )
    if current_user.role not in ("super_admin",):
        q = q.filter(FeeStructure.institution_id == current_user.institution_id)
    if institution_id:
        q = q.filter(FeeStructure.institution_id == institution_id)
    return [FeeStructureOut(**_enrich_fee(f)) for f in q.all()]


@router.get("/stats")
def get_finance_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(StudentAccount).options(joinedload(StudentAccount.student))
    if current_user.role not in ("super_admin",):
        q = q.join(Student).filter(Student.institution_id == current_user.institution_id)
    accounts = q.all()

    total_expected = sum(
        float(a.annual_fee or 0) * int(a.programme_duration_years or 1) - float(a.scholarship_amount or 0)
        for a in accounts
    )
    total_collected = sum(float(a.amount_paid or 0) for a in accounts)
    total_outstanding = max(0.0, total_expected - total_collected)
    fully_paid = sum(1 for a in accounts if a.finance_clearance)
    outstanding_accs = sum(1 for a in accounts if not a.finance_clearance and float(a.annual_fee or 0) > 0)

    return {
        "total_accounts": len(accounts),
        "total_expected": round(total_expected),
        "total_collected": round(total_collected),
        "total_outstanding": round(total_outstanding),
        "fully_paid_count": fully_paid,
        "outstanding_accounts": outstanding_accs,
        "collection_rate_pct": round(total_collected / total_expected * 100, 1) if total_expected > 0 else 0,
    }
