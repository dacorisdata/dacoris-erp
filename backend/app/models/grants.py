from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum as SAEnum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.database import Base


class GrantOpportunityStatus(str, enum.Enum):
    active = "active"
    retired = "retired"


class GrantCategory(Base):
    __tablename__ = "grant_categories"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    institution = relationship("Institution", back_populates="grant_categories")
    opportunities = relationship("GrantOpportunity", back_populates="category")


class GrantOpportunity(Base):
    __tablename__ = "grant_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    institution_id = Column(Integer, ForeignKey("institutions.id"), nullable=True)
    category_id = Column(Integer, ForeignKey("grant_categories.id"), nullable=True)
    title = Column(String(500), nullable=False)
    issued_by = Column(String(300), nullable=True)
    application_deadline = Column(String(300), nullable=True)
    description = Column(Text, nullable=True)
    source = Column(String(500), nullable=True)
    status = Column(SAEnum(GrantOpportunityStatus), default=GrantOpportunityStatus.active)
    retired_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    institution = relationship("Institution", back_populates="grant_opportunities")
    category = relationship("GrantCategory", back_populates="opportunities")
