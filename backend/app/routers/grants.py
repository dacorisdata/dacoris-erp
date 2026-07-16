from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models.grants import GrantCategory, GrantOpportunity, GrantOpportunityStatus
from app.models.user import User
from app.schemas.grants import (
    GrantCategoryCreate,
    GrantCategoryOut,
    GrantCategoryUpdate,
    GrantImportResult,
    GrantBatchAction,
    GrantBatchResult,
    GrantOpportunityCreate,
    GrantOpportunityOut,
    GrantOpportunityUpdate,
)
from app.services.grants_import import import_grants_from_excel
from app.services.grants import auto_retire_expired_opportunities

router = APIRouter(prefix="/api/v1/grants", tags=["Grants"])

GRANTS_MANAGEMENT_ROLES = ("super_admin", "institution_admin", "grants_manager")


def _scope_opportunities(q, current_user: User):
    if current_user.role == "super_admin":
        return q
    inst_id = current_user.institution_id
    return q.filter(or_(GrantOpportunity.institution_id.is_(None), GrantOpportunity.institution_id == inst_id))


def _scope_categories(q, current_user: User):
    if current_user.role == "super_admin":
        return q
    inst_id = current_user.institution_id
    return q.filter(or_(GrantCategory.institution_id.is_(None), GrantCategory.institution_id == inst_id))


def _resolve_institution_id(current_user: User, institution_id: Optional[int]) -> Optional[int]:
    if current_user.role == "super_admin":
        return institution_id
    return current_user.institution_id


def _check_opportunity_access(opp: GrantOpportunity, current_user: User):
    if current_user.role == "super_admin":
        return
    if opp.institution_id is not None and opp.institution_id != current_user.institution_id:
        raise HTTPException(status_code=403, detail="Access denied")


def _enrich_opportunity(opp: GrantOpportunity) -> dict:
    d = {col.name: getattr(opp, col.name) for col in opp.__table__.columns}
    d["status"] = opp.status.value if opp.status else "active"
    d["category_name"] = opp.category.name if opp.category else None
    return d


def _enrich_category(cat: GrantCategory, opportunity_count: int = 0) -> dict:
    return {
        "id": cat.id,
        "institution_id": cat.institution_id,
        "name": cat.name,
        "description": cat.description,
        "is_active": cat.is_active,
        "opportunity_count": opportunity_count,
    }


@router.get("/opportunities", response_model=List[GrantOpportunityOut])
def list_opportunities(
    status: Optional[str] = None,
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auto_retire_expired_opportunities(db)
    q = db.query(GrantOpportunity).options(joinedload(GrantOpportunity.category))
    q = _scope_opportunities(q, current_user)

    if status:
        q = q.filter(GrantOpportunity.status == status)
    if category_id:
        q = q.filter(GrantOpportunity.category_id == category_id)
    if search:
        term = f"%{search}%"
        q = q.filter(or_(
            GrantOpportunity.title.ilike(term),
            GrantOpportunity.issued_by.ilike(term),
            GrantOpportunity.description.ilike(term),
        ))

    rows = q.order_by(GrantOpportunity.created_at.desc()).offset(skip).limit(limit).all()
    return [GrantOpportunityOut(**_enrich_opportunity(o)) for o in rows]


@router.get("/opportunities/{opportunity_id}", response_model=GrantOpportunityOut)
def get_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auto_retire_expired_opportunities(db)
    opp = db.query(GrantOpportunity).options(
        joinedload(GrantOpportunity.category)
    ).filter(GrantOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Grant opportunity not found")
    _check_opportunity_access(opp, current_user)
    return GrantOpportunityOut(**_enrich_opportunity(opp))


@router.post("/opportunities", response_model=GrantOpportunityOut, status_code=201)
def create_opportunity(
    payload: GrantOpportunityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    inst_id = _resolve_institution_id(current_user, payload.institution_id)
    if payload.category_id:
        cat = db.query(GrantCategory).filter(GrantCategory.id == payload.category_id).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found")
        if cat.institution_id is not None and inst_id is not None and cat.institution_id != inst_id:
            raise HTTPException(status_code=400, detail="Category does not belong to this institution")

    opp = GrantOpportunity(
        institution_id=inst_id,
        category_id=payload.category_id,
        title=payload.title,
        issued_by=payload.issued_by,
        application_deadline=payload.application_deadline,
        description=payload.description,
        source=payload.source,
        status=GrantOpportunityStatus.active,
    )
    db.add(opp)
    db.commit()
    db.refresh(opp)
    return GrantOpportunityOut(**_enrich_opportunity(opp))


@router.put("/opportunities/{opportunity_id}", response_model=GrantOpportunityOut)
def update_opportunity(
    opportunity_id: int,
    payload: GrantOpportunityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    opp = db.query(GrantOpportunity).filter(GrantOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Grant opportunity not found")
    _check_opportunity_access(opp, current_user)

    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"]:
        cat = db.query(GrantCategory).filter(GrantCategory.id == data["category_id"]).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found")

    if "status" in data:
        status_val = data.pop("status")
        if status_val == "retired":
            opp.status = GrantOpportunityStatus.retired
            opp.retired_at = datetime.now(timezone.utc)
        elif status_val == "active":
            opp.status = GrantOpportunityStatus.active
            opp.retired_at = None
        else:
            raise HTTPException(status_code=400, detail="Invalid status")

    for key, value in data.items():
        setattr(opp, key, value)

    db.commit()
    db.refresh(opp)
    return GrantOpportunityOut(**_enrich_opportunity(opp))


def _get_accessible_opportunities(
    db: Session,
    ids: List[int],
    current_user: User,
) -> List[GrantOpportunity]:
    if not ids:
        return []
    q = db.query(GrantOpportunity).filter(GrantOpportunity.id.in_(ids))
    q = _scope_opportunities(q, current_user)
    return q.all()


@router.post("/opportunities/{opportunity_id}/retire", response_model=GrantOpportunityOut)
def retire_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    opp = db.query(GrantOpportunity).filter(GrantOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Grant opportunity not found")
    _check_opportunity_access(opp, current_user)

    opp.status = GrantOpportunityStatus.retired
    opp.retired_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(opp)
    return GrantOpportunityOut(**_enrich_opportunity(opp))


@router.post("/opportunities/{opportunity_id}/reactivate", response_model=GrantOpportunityOut)
def reactivate_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    opp = db.query(GrantOpportunity).filter(GrantOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Grant opportunity not found")
    _check_opportunity_access(opp, current_user)

    opp.status = GrantOpportunityStatus.active
    opp.retired_at = None
    db.commit()
    db.refresh(opp)
    return GrantOpportunityOut(**_enrich_opportunity(opp))


@router.delete("/opportunities/{opportunity_id}", status_code=204)
def delete_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    opp = db.query(GrantOpportunity).filter(GrantOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=404, detail="Grant opportunity not found")
    _check_opportunity_access(opp, current_user)
    db.delete(opp)
    db.commit()


@router.post("/opportunities/batch-retire", response_model=GrantBatchResult)
def batch_retire_opportunities(
    payload: GrantBatchAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    if not payload.ids:
        raise HTTPException(status_code=400, detail="No opportunity IDs provided")

    opportunities = _get_accessible_opportunities(db, payload.ids, current_user)
    found_ids = {o.id for o in opportunities}
    skipped = len(payload.ids) - len(found_ids)
    errors = []

    now = datetime.now(timezone.utc)
    affected = 0
    for opp in opportunities:
        if opp.status == GrantOpportunityStatus.retired:
            skipped += 1
            continue
        opp.status = GrantOpportunityStatus.retired
        opp.retired_at = now
        affected += 1

    if affected:
        db.commit()

    missing = set(payload.ids) - found_ids
    if missing:
        errors.append(f"{len(missing)} opportunity(s) not found or access denied")

    return GrantBatchResult(affected=affected, skipped=skipped, errors=errors)


@router.post("/opportunities/batch-delete", response_model=GrantBatchResult)
def batch_delete_opportunities(
    payload: GrantBatchAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    if not payload.ids:
        raise HTTPException(status_code=400, detail="No opportunity IDs provided")

    opportunities = _get_accessible_opportunities(db, payload.ids, current_user)
    found_ids = {o.id for o in opportunities}
    skipped = len(payload.ids) - len(found_ids)
    errors = []

    for opp in opportunities:
        db.delete(opp)

    if opportunities:
        db.commit()

    missing = set(payload.ids) - found_ids
    if missing:
        errors.append(f"{len(missing)} opportunity(s) not found or access denied")

    return GrantBatchResult(affected=len(opportunities), skipped=skipped, errors=errors)


@router.get("/categories", response_model=List[GrantCategoryOut])
def list_categories(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(GrantCategory)
    q = _scope_categories(q, current_user)
    if not include_inactive:
        q = q.filter(GrantCategory.is_active == True)

    categories = q.order_by(GrantCategory.name).all()
    counts = dict(
        db.query(GrantOpportunity.category_id, func.count(GrantOpportunity.id))
        .filter(GrantOpportunity.status == GrantOpportunityStatus.active)
        .group_by(GrantOpportunity.category_id)
        .all()
    )

    return [
        GrantCategoryOut(**_enrich_category(c, counts.get(c.id, 0)))
        for c in categories
    ]


@router.post("/categories", response_model=GrantCategoryOut, status_code=201)
def create_category(
    payload: GrantCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    inst_id = _resolve_institution_id(current_user, payload.institution_id)
    existing = db.query(GrantCategory).filter(
        GrantCategory.name == payload.name,
        GrantCategory.institution_id == inst_id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Category with this name already exists")

    cat = GrantCategory(
        institution_id=inst_id,
        name=payload.name,
        description=payload.description,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return GrantCategoryOut(**_enrich_category(cat))


@router.put("/categories/{category_id}", response_model=GrantCategoryOut)
def update_category(
    category_id: int,
    payload: GrantCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    cat = db.query(GrantCategory).filter(GrantCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    if current_user.role != "super_admin" and cat.institution_id not in (None, current_user.institution_id):
        raise HTTPException(status_code=403, detail="Access denied")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(cat, key, value)

    db.commit()
    db.refresh(cat)
    count = db.query(GrantOpportunity).filter(
        GrantOpportunity.category_id == cat.id,
        GrantOpportunity.status == GrantOpportunityStatus.active,
    ).count()
    return GrantCategoryOut(**_enrich_category(cat, count))


@router.post("/import", response_model=GrantImportResult)
async def import_opportunities(
    file: UploadFile = File(...),
    category_id: Optional[int] = None,
    institution_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*GRANTS_MANAGEMENT_ROLES)),
):
    if not file.filename or not file.filename.lower().endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Please upload an Excel file (.xlsx)")

    inst_id = _resolve_institution_id(current_user, institution_id)
    content = await file.read()

    opportunities, skipped, errors = import_grants_from_excel(
        content,
        institution_id=inst_id,
        category_id=category_id,
    )

    if category_id:
        cat = db.query(GrantCategory).filter(GrantCategory.id == category_id).first()
        if not cat:
            raise HTTPException(status_code=404, detail="Category not found")

    existing_keys = {
        (o.title.lower(), (o.issued_by or "").lower())
        for o in db.query(GrantOpportunity.title, GrantOpportunity.issued_by).all()
    }

    imported = 0
    for opp in opportunities:
        key = (opp.title.lower(), (opp.issued_by or "").lower())
        if key in existing_keys:
            skipped += 1
            continue
        existing_keys.add(key)
        db.add(opp)
        imported += 1

    db.commit()
    auto_retire_expired_opportunities(db)
    return GrantImportResult(imported=imported, skipped=skipped, errors=errors)


@router.get("/stats")
def get_grants_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    auto_retire_expired_opportunities(db)
    q = db.query(GrantOpportunity)
    q = _scope_opportunities(q, current_user)
    total = q.count()
    active = q.filter(GrantOpportunity.status == GrantOpportunityStatus.active).count()
    retired = q.filter(GrantOpportunity.status == GrantOpportunityStatus.retired).count()

    cat_q = db.query(GrantCategory).filter(GrantCategory.is_active == True)
    cat_q = _scope_categories(cat_q, current_user)
    categories = cat_q.count()

    return {
        "total_opportunities": total,
        "active_opportunities": active,
        "retired_opportunities": retired,
        "categories": categories,
    }
