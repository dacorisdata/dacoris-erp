from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class GrantCategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    institution_id: Optional[int] = None


class GrantCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class GrantCategoryOut(BaseModel):
    id: int
    institution_id: Optional[int] = None
    name: str
    description: Optional[str] = None
    is_active: bool
    opportunity_count: int = 0

    class Config:
        from_attributes = True


class GrantOpportunityCreate(BaseModel):
    title: str
    issued_by: Optional[str] = None
    application_deadline: Optional[str] = None
    description: Optional[str] = None
    source: Optional[str] = None
    category_id: Optional[int] = None
    institution_id: Optional[int] = None


class GrantOpportunityUpdate(BaseModel):
    title: Optional[str] = None
    issued_by: Optional[str] = None
    application_deadline: Optional[str] = None
    description: Optional[str] = None
    source: Optional[str] = None
    category_id: Optional[int] = None
    status: Optional[str] = None


class GrantOpportunityOut(BaseModel):
    id: int
    institution_id: Optional[int] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    title: str
    issued_by: Optional[str] = None
    application_deadline: Optional[str] = None
    description: Optional[str] = None
    source: Optional[str] = None
    status: str
    retired_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class GrantImportResult(BaseModel):
    imported: int
    skipped: int
    errors: List[str] = []


class GrantBatchAction(BaseModel):
    ids: List[int]


class GrantBatchResult(BaseModel):
    affected: int
    skipped: int = 0
    errors: List[str] = []
