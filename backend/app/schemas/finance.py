from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import date

class StudentAccountOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None
    institution_code: Optional[str] = None
    degree_level: Optional[str] = None
    # Raw model fields
    annual_fee: float
    programme_duration_years: int
    scholarship_amount: float
    amount_paid: float
    payment_status: str
    finance_clearance: bool
    last_payment_date: Optional[date] = None
    # Computed / aliased for frontend
    total_annual_fee: Optional[float] = None
    total_paid: Optional[float] = None
    outstanding_balance: Optional[float] = None

    class Config:
        from_attributes = True

class TransactionCreate(BaseModel):
    amount: float
    payment_method: str = "bank_transfer"
    academic_year: Optional[str] = None
    fee_type: Optional[str] = None
    transaction_date: Optional[date] = None
    notes: Optional[str] = None

class TransactionOut(BaseModel):
    id: int
    amount: float
    currency: str
    payment_method: str
    reference: str
    reference_number: Optional[str] = None   # alias for reference
    receipt_number: Optional[str] = None
    academic_year: Optional[str] = None
    fee_type: Optional[str] = None
    status: str
    transaction_date: date
    notes: Optional[str] = None

    class Config:
        from_attributes = True

class FeeStructureOut(BaseModel):
    id: int
    institution_id: int
    institution: Optional[Any] = None
    programme_id: int
    programme_name: Optional[str] = None
    programme_code: Optional[str] = None
    degree_level: Optional[str] = None
    academic_year: str
    currency: str
    tuition: float
    registration: float
    thesis_examination: float
    library: float
    technology_levy: float
    # Aliased for frontend
    tuition_fee: Optional[float] = None
    research_fee: Optional[float] = None
    admin_fee: Optional[float] = None

    class Config:
        from_attributes = True
