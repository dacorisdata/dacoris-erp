from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Institution(Base):
    __tablename__ = "institutions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    short_code = Column(String(10), unique=True, nullable=False)  # AD, HX, DC
    domain = Column(String(100), unique=True, nullable=False)
    country = Column(String(100))
    city = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    users = relationship("User", back_populates="institution")
    students = relationship("Student", back_populates="institution")
    programmes = relationship("Programme", back_populates="institution")
    staff = relationship("Staff", back_populates="institution")
    api_keys = relationship("APIKey", back_populates="institution")
    fee_structures = relationship("FeeStructure", back_populates="institution")
    grant_categories = relationship("GrantCategory", back_populates="institution")
    grant_opportunities = relationship("GrantOpportunity", back_populates="institution")


class APIKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=False)
    name = Column(String(100), nullable=False)
    key_prefix = Column(String(10), nullable=False)   # first 8 chars for display
    key_hash = Column(String(200), nullable=False, unique=True)
    permissions = Column(Text, default="read")        # comma-separated: read,write
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_used_at = Column(DateTime(timezone=True), nullable=True)

    institution = relationship("Institution", back_populates="api_keys")
