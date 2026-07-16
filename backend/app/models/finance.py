from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey, Enum as SAEnum, Numeric, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base

class PaymentStatus(str, enum.Enum):
    pending = "pending"
    partial = "partial"
    cleared = "cleared"
    overdue = "overdue"

class PaymentMethod(str, enum.Enum):
    bank_transfer = "bank_transfer"
    mpesa = "mpesa"
    eft = "eft"
    cash = "cash"
    online_portal = "online_portal"
    cheque = "cheque"

class TransactionStatus(str, enum.Enum):
    pending = "pending"
    confirmed = "confirmed"
    failed = "failed"
    reversed = "reversed"

class FeeStructure(Base):
    __tablename__ = "fee_structures"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    programme_id = Column(Integer, ForeignKey("programmes.id"), nullable=False)
    academic_year = Column(String(20), nullable=False)
    currency = Column(String(10), default="KES")
    tuition = Column(Numeric(12, 2), nullable=False)
    registration = Column(Numeric(12, 2), default=0)
    thesis_examination = Column(Numeric(12, 2), default=0)
    library = Column(Numeric(12, 2), default=0)
    technology_levy = Column(Numeric(12, 2), default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    institution = relationship("Institution", back_populates="fee_structures")
    programme = relationship("Programme", back_populates="fee_structures")

    @property
    def total_annual(self):
        return (self.tuition or 0) + (self.registration or 0) + \
               (self.thesis_examination or 0) + (self.library or 0) + \
               (self.technology_levy or 0)


class StudentAccount(Base):
    __tablename__ = "student_accounts"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), unique=True, nullable=False)
    annual_fee = Column(Numeric(12, 2), nullable=False)
    programme_duration_years = Column(Integer, default=2)
    scholarship_amount = Column(Numeric(12, 2), default=0)
    amount_paid = Column(Numeric(12, 2), default=0)
    payment_status = Column(SAEnum(PaymentStatus), default=PaymentStatus.pending)
    finance_clearance = Column(Boolean, default=False)
    last_payment_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    student = relationship("Student", back_populates="account")
    transactions = relationship("Transaction", back_populates="account")

    @property
    def total_programme_fee(self):
        return float(self.annual_fee or 0) * int(self.programme_duration_years or 1)

    @property
    def net_payable(self):
        return self.total_programme_fee - float(self.scholarship_amount or 0)

    @property
    def outstanding_balance(self):
        return self.net_payable - float(self.amount_paid or 0)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("student_accounts.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(10), default="KES")
    payment_method = Column(SAEnum(PaymentMethod), default=PaymentMethod.bank_transfer)
    reference = Column(String(100), unique=True, nullable=False)
    receipt_number = Column(String(100), nullable=True)
    academic_year = Column(String(20))
    fee_type = Column(String(100))   # Tuition, Registration, etc.
    status = Column(SAEnum(TransactionStatus), default=TransactionStatus.confirmed)
    transaction_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    notes = Column(Text, nullable=True)
    account = relationship("StudentAccount", back_populates="transactions")
