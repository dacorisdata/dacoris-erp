"""
Seed script — runs once on container startup. Safe to re-run (checks existence first).
Populates: 3 institutions, programmes, 5 students per institution, staff, fee structures.
"""
import hashlib, uuid, os, sys
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.auth import hash_password
from app.models.user import User, UserRole
from app.models.institution import Institution, APIKey
from app.models.sis import Student, StudentJourneyStage, STAGE_NAMES
from app.models.lms import Programme, Course, Enrolment, ProgrammeRule, DegreeLevel
from app.models.finance import FeeStructure, StudentAccount, Transaction
from app.models.hrms import Staff, SupervisorAssignment
from app.models.grants import GrantOpportunity
from app.services.grants_import import import_grants_from_excel
from app.services.grants import auto_retire_expired_opportunities

Base.metadata.create_all(bind=engine)

def make_api_key(name: str):
    raw = f"dacoris-{name}-{uuid.uuid4().hex}"
    return raw, hashlib.sha256(raw.encode()).hexdigest()

INSTITUTIONS_DATA = [
    {"name": "Ascension Dynamics", "short_code": "AD", "domain": "ascensiondynamics.co", "country": "Kenya",       "city": "Nairobi"},
    {"name": "Helix",              "short_code": "HX", "domain": "helix.com",            "country": "Nigeria",     "city": "Lagos"},
    {"name": "DACORIS",            "short_code": "DC", "domain": "dacoris.com",           "country": "South Africa","city": "Johannesburg"},
]

PROGRAMMES_DATA = {
    "AD": [
        {"code":"AD-MSC-IS","name":"MSc in Information Systems Research","level":DegreeLevel.msc,"dept":"Information Systems","duration":2,"pub_req":1,"credits":120},
        {"code":"AD-MSC-DS","name":"MSc in Data Science Research",       "level":DegreeLevel.msc,"dept":"Computer Science",   "duration":2,"pub_req":1,"credits":120},
        {"code":"AD-PHD-IS","name":"PhD in Information Systems",          "level":DegreeLevel.phd,"dept":"Information Systems","duration":4,"pub_req":2,"credits":360},
        {"code":"AD-PHD-CS","name":"PhD in Computer Science",             "level":DegreeLevel.phd,"dept":"Computer Science",   "duration":4,"pub_req":2,"credits":360},
    ],
    "HX": [
        {"code":"HX-MSC-BIO","name":"MSc in Biomedical Sciences Research",   "level":DegreeLevel.msc,"dept":"Biomedical Sciences", "duration":2,"pub_req":1,"credits":120},
        {"code":"HX-MSC-ENV","name":"MSc in Environmental Science Research", "level":DegreeLevel.msc,"dept":"Environmental Science","duration":2,"pub_req":1,"credits":120},
        {"code":"HX-PHD-BIO","name":"PhD in Biomedical Sciences",             "level":DegreeLevel.phd,"dept":"Biomedical Sciences", "duration":4,"pub_req":2,"credits":360},
        {"code":"HX-PHD-ENV","name":"PhD in Environmental Science",           "level":DegreeLevel.phd,"dept":"Environmental Science","duration":4,"pub_req":2,"credits":360},
    ],
    "DC": [
        {"code":"DC-MSC-RM","name":"MSc in Research Management",         "level":DegreeLevel.msc,"dept":"Research Management", "duration":2,"pub_req":1,"credits":120},
        {"code":"DC-MSC-PM","name":"MSc in Project Management Research", "level":DegreeLevel.msc,"dept":"Project Management",  "duration":2,"pub_req":1,"credits":120},
        {"code":"DC-PHD-RM","name":"PhD in Research Management",          "level":DegreeLevel.phd,"dept":"Research Management", "duration":4,"pub_req":2,"credits":360},
        {"code":"DC-PHD-KM","name":"PhD in Knowledge Management",         "level":DegreeLevel.phd,"dept":"Knowledge Management","duration":4,"pub_req":2,"credits":360},
    ],
}

STUDENTS_DATA = {
    "AD": [
        ("Stephen","Gaita",  "Male","Kenyan","local","AD-MSC-IS",2025,2,"stephen.gaita"),
        ("Amara",  "Osei",   "Female","Ghanaian","international","AD-MSC-IS",2025,4,"amara.osei"),
        ("David",  "Mwangi", "Male","Kenyan","local","AD-MSC-DS",2025,5,"david.mwangi"),
        ("Robert", "Otieno", "Male","Kenyan","local","AD-PHD-IS",2025,5,"robert.otieno"),
        ("Aisha",  "Njeri",  "Female","Kenyan","local","AD-PHD-CS",2025,7,"aisha.njeri"),
    ],
    "HX": [
        ("Emeka",  "Okafor",  "Male","Nigerian","local","HX-MSC-BIO",2025,5,"emeka.okafor"),
        ("Chidinma","Eze",    "Female","Nigerian","local","HX-MSC-ENV",2025,4,"chidinma.eze"),
        ("Kwame",  "Mensah",  "Male","Ghanaian","international","HX-MSC-BIO",2025,5,"kwame.mensah"),
        ("Chidi",  "Nwosu",   "Male","Nigerian","local","HX-PHD-BIO",2025,7,"chidi.nwosu"),
        ("Femi",   "Ogundimu","Male","Nigerian","local","HX-PHD-ENV",2025,8,"femi.ogundimu"),
    ],
    "DC": [
        ("Sipho",  "Dlamini","Male","South African","local","DC-MSC-RM",2025,5,"sipho.dlamini"),
        ("Zanele", "Mokoena","Female","South African","local","DC-MSC-PM",2025,4,"zanele.mokoena"),
        ("Thabo",  "Sithole","Male","South African","local","DC-MSC-RM",2025,6,"thabo.sithole"),
        ("Siyabonga","Ndlovu","Male","South African","local","DC-PHD-RM",2025,7,"siyabonga.ndlovu"),
        ("Bongani","Khumalo","Male","South African","local","DC-PHD-KM",2025,8,"bongani.khumalo"),
    ],
}

STAFF_DATA = {
    "AD": [
        ("James","Ndungu","institution_admin","Head of Postgraduate Studies","Information Systems","academic","Research Management","full_time","2018-03-01"),
        ("Mary","Waithaka","supervisor","Lead Supervisor","Information Systems","academic","Information Systems","full_time","2015-07-01"),
        ("Peter","Mutiso","supervisor","Lead Supervisor","Computer Science","academic","Data Science","full_time","2016-02-01"),
        ("Joseph","Otieno","staff","Finance Officer","Finance","administrative","Financial Management","full_time","2017-05-01"),
        ("Joyce","Wanjiru","staff","Postgraduate Coordinator","Postgraduate Office","administrative","Academic Administration","full_time","2019-03-01"),
        ("Grace","Kimani","grants_manager","Grants Manager","Research Office","administrative","Grant Management","full_time","2020-01-15"),
    ],
    "HX": [
        ("Adewale","Okonkwo","institution_admin","Head of Postgraduate Studies","Biomedical Sciences","academic","Biomedical Research","full_time","2016-04-01"),
        ("Ngozi","Adeyemi","supervisor","Lead Supervisor","Biomedical Sciences","academic","Molecular Biology","full_time","2014-09-01"),
        ("Emeka","Obiora","supervisor","Lead Supervisor","Environmental Science","academic","Environmental Management","full_time","2015-03-01"),
        ("Chukwudi","Osei","staff","Finance Officer","Finance","administrative","Financial Management","full_time","2017-08-01"),
        ("Amaka","Igwe","staff","Postgraduate Coordinator","Postgraduate Office","administrative","Academic Administration","full_time","2018-02-01"),
        ("Fatima","Bello","grants_manager","Grants Manager","Research Office","administrative","Grant Management","full_time","2020-04-01"),
    ],
    "DC": [
        ("Thandi","Nkosi","institution_admin","Head of Postgraduate Studies","Research Management","academic","Research Policy","full_time","2015-06-01"),
        ("Johan","vanRensburg","supervisor","Lead Supervisor","Research Management","academic","Research Management","full_time","2013-02-01"),
        ("Nompumelelo","Dube","supervisor","Lead Supervisor","Knowledge Management","academic","Knowledge Systems","full_time","2014-08-01"),
        ("Craig","Botha","staff","Finance Officer","Finance","administrative","Financial Management","full_time","2017-02-01"),
        ("Nokwanda","Mthethwa","staff","Postgraduate Coordinator","Postgraduate Office","administrative","Academic Administration","full_time","2018-09-01"),
        ("Lerato","Mahlangu","grants_manager","Grants Manager","Research Office","administrative","Grant Management","full_time","2020-06-01"),
    ],
}

FEE_BASE = {
    "AD": {"msc":{"tuition":280000,"reg":15000,"thesis":25000,"lib":8000,"tech":7000},
            "phd":{"tuition":350000,"reg":20000,"thesis":35000,"lib":8000,"tech":7000}},
    "HX": {"msc":{"tuition":240000,"reg":12000,"thesis":22000,"lib":6000,"tech":5000},
            "phd":{"tuition":320000,"reg":18000,"thesis":30000,"lib":6000,"tech":5000}},
    "DC": {"msc":{"tuition":310000,"reg":18000,"thesis":28000,"lib":9000,"tech":8000},
            "phd":{"tuition":380000,"reg":22000,"thesis":40000,"lib":9000,"tech":8000}},
}

def seed():
    db: Session = SessionLocal()
    try:
        if db.query(Institution).count() > 0:
            print("Database already seeded — skipping.")
            return

        print("Seeding database...")

        # ── Institutions + API keys ───────────────────────────────────────────
        institution_map = {}
        for data in INSTITUTIONS_DATA:
            inst = Institution(**data)
            db.add(inst)
            db.flush()
            raw_key, key_hash = make_api_key(data["short_code"])
            api_key = APIKey(
                institution_id=inst.id,
                name=f"{data['name']} RMS Integration Key",
                key_prefix=raw_key[:8],
                key_hash=key_hash,
                permissions="read",
            )
            db.add(api_key)
            institution_map[data["short_code"]] = inst
            print(f"  Institution: {data['name']} | API Key: {raw_key}")

        db.flush()

        # ── Super admin user ──────────────────────────────────────────────────
        super_admin = User(
            email="admin@dacoris.com",
            hashed_password=hash_password("Admin@1234"),
            first_name="System",
            last_name="Administrator",
            role=UserRole.super_admin,
            institution_id=None,
        )
        db.add(super_admin)

        # ── Programmes ────────────────────────────────────────────────────────
        programme_map = {}
        for code, progs in PROGRAMMES_DATA.items():
            inst = institution_map[code]
            for p in progs:
                prog = Programme(
                    institution_id=inst.id,
                    code=p["code"], name=p["name"], level=p["level"],
                    department=p["dept"], duration_years=p["duration"],
                    publication_requirement=p["pub_req"], total_credits=p["credits"],
                    min_coursework_units=8 if p["level"]==DegreeLevel.msc else 4,
                )
                db.add(prog)
                db.flush()
                programme_map[p["code"]] = prog

                # Fee structure for 2025/2026
                level_key = "msc" if p["level"] == DegreeLevel.msc else "phd"
                fees = FEE_BASE[code][level_key]
                db.add(FeeStructure(
                    institution_id=inst.id, programme_id=prog.id,
                    academic_year="2025/2026", currency="KES",
                    tuition=fees["tuition"], registration=fees["reg"],
                    thesis_examination=fees["thesis"], library=fees["lib"],
                    technology_levy=fees["tech"],
                ))

                # Sample courses
                course_templates = [
                    ("RES6001","Research Methods and Design",15,1,1,"core"),
                    ("RES6002","Academic Writing and Ethics",10,1,1,"core"),
                    ("RES6003","Literature Review",15,1,2,"core"),
                    ("RES6004","Data Methods",15,1,2,"core"),
                ] if p["level"] == DegreeLevel.msc else [
                    ("PHD7001","Advanced Research Methodology",20,1,1,"core"),
                    ("PHD7002","Ethics in Research",10,1,1,"core"),
                ]
                for ccode, cname, credits, yr, sem, ctype in course_templates:
                    db.add(Course(
                        institution_id=inst.id, programme_id=prog.id,
                        code=f"{p['code'][:6]}-{ccode}", name=cname,
                        credits=credits, year_of_study=yr, semester=sem, course_type=ctype,
                    ))

                # Programme rules
                rules = [
                    ("Publication", f"Minimum {p['pub_req']} publication(s) required", p["pub_req"], "DOI / Acceptance Letter", True),
                    ("Ethics", "IRB/Ethics approval before data collection", 1, "Ethics Clearance Certificate", True),
                    ("Finance", "All fees cleared before graduation", 0, "Finance Clearance Letter", True),
                    ("Thesis", "Final thesis submitted to repository", 1, "Repository Record", True),
                ]
                for rtype, rdesc, rmin, revid, rmand in rules:
                    db.add(ProgrammeRule(programme_id=prog.id, rule_type=rtype,
                                        description=rdesc, min_value=rmin,
                                        acceptable_evidence=revid, is_mandatory=rmand))

        db.flush()

        # ── Staff ─────────────────────────────────────────────────────────────
        staff_map = {}
        staff_counter = {code: 1 for code in ["AD","HX","DC"]}
        for inst_code, staff_list in STAFF_DATA.items():
            inst = institution_map[inst_code]
            domain = inst.domain
            for first, last, role_key, role_title, dept, stype, spec, etype, jdate in staff_list:
                email = f"{first.lower()}.{last.lower()}@{domain}"
                user = User(
                    institution_id=inst.id,
                    email=email,
                    hashed_password=hash_password("Staff@1234"),
                    first_name=first, last_name=last,
                    role=getattr(UserRole, role_key, UserRole.staff),
                )
                db.add(user)
                db.flush()
                n = staff_counter[inst_code]
                staff_num = f"{inst_code}-STF-{n:03d}"
                staff_counter[inst_code] += 1
                staff_obj = Staff(
                    user_id=user.id, institution_id=inst.id,
                    staff_number=staff_num, department=dept,
                    role_title=role_title, staff_type=stype,
                    specialization=spec, employment_type=etype,
                    join_date=date.fromisoformat(jdate),
                    max_msc_students=6, max_phd_students=4,
                )
                db.add(staff_obj)
                db.flush()
                staff_map[f"{inst_code}-{n}"] = staff_obj

        db.flush()

        # ── Students ──────────────────────────────────────────────────────────
        student_counter = {code: 1 for code in ["AD","HX","DC"]}
        for inst_code, students in STUDENTS_DATA.items():
            inst = institution_map[inst_code]
            domain = inst.domain
            # lead supervisor = staff index 2 (first supervisor), co = index 3
            lead_sup = staff_map.get(f"{inst_code}-2")
            co_sup   = staff_map.get(f"{inst_code}-3")

            for first, last, gender, nationality, stype, prog_code, cohort, stage, email_prefix in students:
                email = f"{email_prefix}@{domain}"
                user = User(
                    institution_id=inst.id,
                    email=email,
                    hashed_password=hash_password("Student@1234"),
                    first_name=first, last_name=last,
                    role=UserRole.postgraduate_student,
                )
                db.add(user)
                db.flush()

                n = student_counter[inst_code]
                student_counter[inst_code] += 1
                prog = programme_map.get(prog_code)
                enrol_date = date(cohort, 2, 1)
                duration = prog.duration_years if prog else 2
                grad_date = date(cohort + duration, 11, 30)

                student = Student(
                    user_id=user.id,
                    institution_id=inst.id,
                    programme_id=prog.id if prog else None,
                    student_number=f"{inst_code}-STU-{n:03d}",
                    gender=gender,
                    nationality=nationality,
                    student_type=stype,
                    cohort_year=cohort,
                    enrolment_date=enrol_date,
                    expected_graduation_date=grad_date,
                    current_stage=stage,
                    status="active",
                )
                db.add(student)
                db.flush()

                # Journey stages
                for i, sname in enumerate(STAGE_NAMES):
                    if i < stage:
                        st = "complete"
                        start = date(cohort, 2, 1) + timedelta(days=i * 60)
                        comp  = start + timedelta(days=55)
                    elif i == stage:
                        st = "in_progress"
                        start = date(cohort, 2, 1) + timedelta(days=i * 60)
                        comp  = None
                    else:
                        st, start, comp = "not_started", None, None
                    db.add(StudentJourneyStage(
                        student_id=student.id, stage_number=i, stage_name=sname,
                        status=st, start_date=start, completion_date=comp,
                        expected_completion_date=date(cohort, 2, 1) + timedelta(days=(i+1)*60),
                    ))

                # Fee account
                level_key = "msc" if (prog and prog.level == DegreeLevel.msc) else "phd"
                fees = FEE_BASE[inst_code][level_key]
                annual = sum(fees.values())
                paid = int(annual * min(stage / 13, 1.0) * 0.85)
                account = StudentAccount(
                    student_id=student.id,
                    annual_fee=annual,
                    programme_duration_years=duration,
                    scholarship_amount=80000 if n % 3 == 0 else 0,
                    amount_paid=paid,
                    payment_status="cleared" if paid >= annual else ("partial" if paid > 0 else "pending"),
                    finance_clearance=paid >= annual,
                    last_payment_date=date(cohort, 6, 15) if paid > 0 else None,
                )
                db.add(account)
                db.flush()

                # One sample transaction
                if paid > 0:
                    db.add(Transaction(
                        account_id=account.id,
                        amount=paid,
                        payment_method="bank_transfer",
                        reference=f"REF-{inst_code}-{n:06d}",
                        receipt_number=f"RCP-{inst_code}-{n:07d}",
                        academic_year=f"{cohort}/{cohort+1}",
                        fee_type="Tuition",
                        transaction_date=date(cohort, 3, 15),
                        status="confirmed",
                    ))

                # Supervisor assignment
                if lead_sup:
                    db.add(SupervisorAssignment(
                        student_id=student.id,
                        lead_supervisor_id=lead_sup.id,
                        co_supervisor_id=co_sup.id if co_sup else None,
                        appointment_date=date(cohort, 3, 1),
                        status="active",
                    ))

        # ── Grant opportunities (global catalog from Excel) ───────────────────
        data_path = os.path.join(os.path.dirname(__file__), "app", "data", "Funding_Opportunities_June_July.xlsx")
        if os.path.exists(data_path):
            with open(data_path, "rb") as f:
                opportunities, skipped, errors = import_grants_from_excel(f.read(), institution_id=None)
            for opp in opportunities:
                db.add(opp)
            db.flush()
            retired = auto_retire_expired_opportunities(db)
            print(f"  Grants: imported {len(opportunities)} opportunities ({skipped} skipped in file, {retired} auto-retired as expired)")
            if errors:
                print(f"  Grants import notes: {errors}")
        else:
            print(f"  Grants: seed file not found at {data_path}")

        db.commit()
        print("✓ Seed complete.")

    except Exception as e:
        db.rollback()
        print(f"✗ Seed failed: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed()
