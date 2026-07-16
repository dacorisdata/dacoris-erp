from datetime import datetime
from io import BytesIO
from typing import BinaryIO, List, Optional, Tuple

import openpyxl

from app.models.grants import GrantOpportunity, GrantOpportunityStatus

# Excel columns from Funding_Opportunities template
COL_TITLE = 0
COL_ISSUED_BY = 1
COL_DEADLINE = 2
COL_DESCRIPTION = 3


def _cell_str(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%d %B %Y")
    text = str(value).strip()
    return text or None


def parse_grant_rows(
    file_obj: BinaryIO,
    *,
    default_source: Optional[str] = None,
) -> Tuple[List[dict], List[str]]:
    """Parse grant opportunities from an Excel workbook."""
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]

    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if not rows:
        return [], ["Workbook is empty"]

    source = default_source
    records: List[dict] = []
    errors: List[str] = []

    for idx, row in enumerate(rows):
        if not row or not any(row):
            continue

        title = _cell_str(row[COL_TITLE] if len(row) > COL_TITLE else None)
        if not title:
            continue

        upper_title = title.upper()
        if upper_title == "NAME OF ORGANIZATION":
            continue
        if upper_title == "SOURCE":
            if len(row) > COL_ISSUED_BY and row[COL_ISSUED_BY]:
                source = _cell_str(row[COL_ISSUED_BY])
            continue

        issued_by = _cell_str(row[COL_ISSUED_BY] if len(row) > COL_ISSUED_BY else None)
        deadline = _cell_str(row[COL_DEADLINE] if len(row) > COL_DEADLINE else None)
        description = _cell_str(row[COL_DESCRIPTION] if len(row) > COL_DESCRIPTION else None)

        records.append({
            "title": title,
            "issued_by": issued_by,
            "application_deadline": deadline,
            "description": description,
            "source": source,
        })

    if not records:
        errors.append("No grant opportunities found in file")

    return records, errors


def import_grants_from_excel(
    file_bytes: bytes,
    *,
    institution_id: Optional[int] = None,
    category_id: Optional[int] = None,
    default_source: Optional[str] = None,
    skip_duplicates: bool = True,
) -> Tuple[List[GrantOpportunity], int, List[str]]:
    """Parse Excel bytes and return unsaved GrantOpportunity ORM objects."""
    records, parse_errors = parse_grant_rows(BytesIO(file_bytes), default_source=default_source)
    if parse_errors and not records:
        return [], 0, parse_errors

    opportunities: List[GrantOpportunity] = []
    skipped = 0
    errors = list(parse_errors)

    seen_titles = set()
    for rec in records:
        key = (rec["title"].lower(), (rec["issued_by"] or "").lower())
        if key in seen_titles:
            skipped += 1
            continue
        seen_titles.add(key)

        opportunities.append(GrantOpportunity(
            institution_id=institution_id,
            category_id=category_id,
            title=rec["title"],
            issued_by=rec["issued_by"],
            application_deadline=rec["application_deadline"],
            description=rec["description"],
            source=rec["source"],
            status=GrantOpportunityStatus.active,
        ))

    return opportunities, skipped, errors
