import re
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.grants import GrantOpportunity, GrantOpportunityStatus

_WEEKDAY_PREFIX = re.compile(
    r"^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+",
    re.IGNORECASE,
)
_DAY_MONTH_YEAR = re.compile(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})")
_MONTH_DAY_YEAR = re.compile(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})")

_DATE_FORMATS = (
    "%d %B %Y",
    "%d %b %Y",
    "%B %d %Y",
    "%B %d, %Y",
    "%b %d %Y",
    "%b %d, %Y",
)


def _normalize_deadline_text(text: str) -> str:
    cleaned = (
        text.replace("\u202f", " ")
        .replace("\u00a0", " ")
        .replace("\u2013", "-")
        .replace("\u2014", "-")
        .strip()
    )
    cleaned = _WEEKDAY_PREFIX.sub("", cleaned)
    cleaned = re.sub(r"\s*\([^)]*\)", "", cleaned)
    cleaned = re.sub(r",\s*\d{1,2}:\d{2}.*$", "", cleaned)
    cleaned = re.sub(r"\s+-\s+.*$", "", cleaned)
    cleaned = re.sub(r"\s+at\s+.*$", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip(" .")


def parse_application_deadline(deadline: Optional[str]) -> Optional[date]:
    """Best-effort parse of free-text application deadlines."""
    if not deadline:
        return None
    if isinstance(deadline, datetime):
        return deadline.date()

    cleaned = _normalize_deadline_text(str(deadline))

    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass

    match = _DAY_MONTH_YEAR.search(cleaned)
    if match:
        try:
            return datetime.strptime(
                f"{match.group(1)} {match.group(2)} {match.group(3)}",
                "%d %B %Y",
            ).date()
        except ValueError:
            pass

    match = _MONTH_DAY_YEAR.search(cleaned)
    if match:
        try:
            return datetime.strptime(
                f"{match.group(1)} {match.group(2)} {match.group(3)}",
                "%B %d %Y",
            ).date()
        except ValueError:
            pass

    return None


def auto_retire_expired_opportunities(
    db: Session,
    *,
    today: Optional[date] = None,
) -> int:
    """Retire active opportunities whose parsed deadline is before today."""
    today = today or date.today()
    now = datetime.now(timezone.utc)

    active = db.query(GrantOpportunity).filter(
        GrantOpportunity.status == GrantOpportunityStatus.active,
        GrantOpportunity.application_deadline.isnot(None),
        GrantOpportunity.application_deadline != "",
    ).all()

    retired_count = 0
    for opp in active:
        deadline_date = parse_application_deadline(opp.application_deadline)
        if deadline_date is not None and deadline_date < today:
            opp.status = GrantOpportunityStatus.retired
            opp.retired_at = now
            retired_count += 1

    if retired_count:
        db.commit()

    return retired_count
