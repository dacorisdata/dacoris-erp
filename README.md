# DACORIS ERP System

Postgraduate Research Management — SIS, LMS, Finance & HR Management System.

## Stack

- **Frontend**: Next.js 14 (JS), MUI v5
- **Backend**: Python FastAPI, SQLAlchemy, Alembic
- **Database**: PostgreSQL 16
- **Proxy**: Nginx
- **Container**: Docker Compose

## Quick Start

```bash
cd dacoris-erp

# Copy env (edit if needed)
cp .env.example .env

# Build & start all services
docker-compose up --build
```

Wait ~30–60 seconds for the backend to seed data. Then open **http://localhost**.

## Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Super Admin | admin@dacoris.com | Admin@1234 |
| Student (Stephen Gaita) | stephen.gaita@ascensiondynamics.co | Student@1234 |
| Staff | Any staff email from seed | Staff@1234 |

Staff emails follow the pattern `firstname.lastname@<domain>` where domain is `ascensiondynamics.co`, `helix.com`, or `dacoris.com`.

## Services & Ports

| Service | Port | URL |
|---------|------|-----|
| Nginx (entry point) | 80 | http://localhost |
| Next.js | 3000 | http://localhost:3000 (direct) |
| FastAPI | 8000 | http://localhost:8000 (direct) |
| PostgreSQL | 5432 | localhost:5432 |

All traffic goes through Nginx:
- `/api/` → FastAPI backend
- `/` → Next.js frontend

## API Documentation

FastAPI auto-docs: **http://localhost/api/docs**

## RMS Integration API

External API for connecting your Research Management System (RMS):

```
GET /api/v1/rms/students         - List all students
GET /api/v1/rms/students/{number}/journey  - Student journey
GET /api/v1/rms/supervisors      - List supervisors
GET /api/v1/rms/programmes       - List programmes
GET /api/v1/rms/health           - Health check
```

**Authentication**: `X-API-Key: <your-institution-api-key>`

API keys are printed to backend logs on first seed. Check with:
```bash
docker-compose logs backend | grep "API Key"
```

## Development

Hot-reload is enabled for both frontend and backend:
- Frontend source is mounted at `./frontend/src`
- Backend source is mounted at `./backend`

To reset the database:
```bash
docker-compose down -v   # removes postgres_data volume
docker-compose up --build
```

## Seed Data

| Institution | Code | Domain | Students | Staff |
|-------------|------|--------|----------|-------|
| Ascension Dynamics | AD | ascensiondynamics.co | 5 | 5 |
| Helix | HX | helix.com | 5 | 5 |
| DACORIS | DC | dacoris.com | 5 | 5 |

Includes Stephen Gaita (stephen.gaita@ascensiondynamics.co).

## CRUD & Dynamic Journey

The system supports full create/update flows on top of the original read-only views, gated by role
(FastAPI's built-in Swagger UI at `/api/docs` documents every endpoint and its request/response schema):

- **Students**: `POST /api/v1/sis/students` (add a new student — creates their login + profile + seeds their
  journey), `PUT /api/v1/sis/students/{id}` (update profile). Allowed roles: `super_admin`, `institution_admin`,
  `staff`.
- **Course enrolment**: `POST /api/v1/lms/students/{id}/enrolments` — students can enrol themselves, or
  staff/supervisors/admins can enrol on their behalf. `PUT /api/v1/lms/enrolments/{id}` records completion/grade.
- **Programme/course catalogue**: `POST /api/v1/lms/programmes` and `POST /api/v1/lms/programmes/{id}/courses`.
  Allowed roles: `super_admin`, `institution_admin`.
- **Staff**: `POST /api/v1/hr/staff` (add a new staff member — administrative, technical, or academic/
  supervisor-capable), `PUT /api/v1/hr/staff/{id}`. Allowed roles: `super_admin`, `institution_admin`.
- **Supervisors**: `POST /api/v1/hr/supervisor-assignments` (assign a lead/co-supervisor to a student who
  doesn't have one yet) and `PUT /api/v1/hr/supervisor-assignments/{id}/reassign` (change lead/co-supervisor on
  an existing assignment, keeping an audit trail in its notes). Allowed roles: `super_admin`, `institution_admin`
  — i.e. admins and department/programme heads.

**Permission model**: `institution_admin` in the seed data (e.g. "Head of Postgraduate Studies") is this
system's programme-head role. Combined with `super_admin`, that's the "admin + department/programme heads" tier
that can manage staff and supervisors; `staff` (registrars/coordinators) can additionally register students and
handle enrolments day to day.

**The journey is computed, not static.** Each student has their own 14 `StudentJourneyStage` rows, and two of
them are derived automatically from other modules rather than edited by hand:

- *Coursework* — derived from `Enrolment` records (LMS): completes once enough course credit is marked
  `completed`.
- *Supervisor Assignment* — derived from `SupervisorAssignment` records (HR): completes as soon as a lead
  supervisor is assigned.

Assigning a supervisor, enrolling in a course, or marking coursework complete all trigger
`app/services/journey.py::recompute_journey()`, which re-derives those two stages and advances
`current_stage` to the first incomplete stage. The remaining stages (Proposal Development onward) are
recorded manually by staff/supervisors via `PUT /api/v1/sis/students/{id}/journey/{stage_number}` as those
real-world milestones occur — this is what makes the journey "built from information across the system as the
candidate progresses" rather than a fixed checklist.

No new database tables or migrations were needed for this work — the existing schema already had everything
required; it only added endpoints, request schemas, and the journey-recompute service.

## 14-Stage Research Journey

1. Admission & Enrolment
2. Researcher Profile
3. Coursework
4. Supervisor Assignment
5. Proposal Development
6. Proposal Defense
7. Ethics & Data Plan
8. **Data Collection**
9. Data Analysis
10. Thesis Writing
11. Publication Compliance
12. Thesis Defense
13. Corrections & Deposit
14. Graduation Clearance
