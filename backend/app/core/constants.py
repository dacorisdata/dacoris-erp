"""
Shared enums / constants used across models, schemas, and services.
"""

# ---- Roles -----------------------------------------------------------------
ROLE_SUPER_ADMIN = "super_admin"
ROLE_PROGRAMME_HEAD = "programme_head"
ROLE_STAFF = "staff"
ROLE_STUDENT = "student"

ALL_ROLES = [ROLE_SUPER_ADMIN, ROLE_PROGRAMME_HEAD, ROLE_STAFF, ROLE_STUDENT]

# Roles allowed to manage staff records and assign/reassign supervisors.
STAFF_MANAGEMENT_ROLES = [ROLE_SUPER_ADMIN, ROLE_PROGRAMME_HEAD]

# Roles allowed to create/manage students day-to-day (admissions/registry).
STUDENT_MANAGEMENT_ROLES = [ROLE_SUPER_ADMIN, ROLE_PROGRAMME_HEAD, ROLE_STAFF]

# Roles allowed to manage the programme/course catalogue.
PROGRAMME_MANAGEMENT_ROLES = [ROLE_SUPER_ADMIN, ROLE_PROGRAMME_HEAD]

# ---- The 14-stage research journey -----------------------------------------
# Each stage has a code (used as Milestone.stage_code for stages 5-14, and as
# a lookup key for the derived stages 1-4) plus a human label.
JOURNEY_STAGES: list[dict] = [
    {"order": 1, "code": "admission_enrolment", "label": "Admission & Enrolment", "derived": True},
    {"order": 2, "code": "researcher_profile", "label": "Researcher Profile", "derived": True},
    {"order": 3, "code": "coursework", "label": "Coursework", "derived": True},
    {"order": 4, "code": "supervisor_assignment", "label": "Supervisor Assignment", "derived": True},
    {"order": 5, "code": "proposal_development", "label": "Proposal Development", "derived": False},
    {"order": 6, "code": "proposal_defense", "label": "Proposal Defense", "derived": False},
    {"order": 7, "code": "ethics_data_plan", "label": "Ethics & Data Plan", "derived": False},
    {"order": 8, "code": "data_collection", "label": "Data Collection", "derived": False},
    {"order": 9, "code": "data_analysis", "label": "Data Analysis", "derived": False},
    {"order": 10, "code": "thesis_writing", "label": "Thesis Writing", "derived": False},
    {"order": 11, "code": "publication_compliance", "label": "Publication Compliance", "derived": False},
    {"order": 12, "code": "thesis_defense", "label": "Thesis Defense", "derived": False},
    {"order": 13, "code": "corrections_deposit", "label": "Corrections & Deposit", "derived": False},
    {"order": 14, "code": "graduation_clearance", "label": "Graduation Clearance", "derived": False},
]

JOURNEY_STAGE_CODES = [s["code"] for s in JOURNEY_STAGES]

# ---- Misc enums --------------------------------------------------------------
STUDENT_STATUS = ["active", "suspended", "graduated", "withdrawn"]
ENROLMENT_STATUS = ["enrolled", "completed", "withdrawn"]
SUPERVISOR_ROLE = ["main", "co_supervisor"]
MILESTONE_STATUS = ["not_started", "in_progress", "completed"]
