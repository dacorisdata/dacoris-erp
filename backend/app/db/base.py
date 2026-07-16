"""
Import all models here so Base.metadata is aware of them (used by both
Base.metadata.create_all() on startup and by Alembic's autogenerate).
"""
from app.db.base_class import Base  # noqa: F401
from app.models.institution import Institution  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.student import Student  # noqa: F401
from app.models.staff import Staff  # noqa: F401
from app.models.programme import Programme  # noqa: F401
from app.models.enrolment import Enrolment  # noqa: F401
from app.models.supervisor import SupervisorAssignment  # noqa: F401
from app.models.milestone import Milestone  # noqa: F401
