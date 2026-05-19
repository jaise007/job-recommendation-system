"""
seed_data.py  –  Populate the database with realistic dummy data.

Run once (from the project root):
    python seed_data.py

============================================================
  LOGIN CREDENTIALS
============================================================
  SEEKERS
  -------
  alice@example.com   / Password@123
  bob@example.com     / Password@123
  carol@example.com   / Password@123

  RECRUITERS
  ----------
  techhire@example.com    / Recruiter@123
  findjobs@example.com    / Recruiter@123
  startuphr@example.com   / Recruiter@123
============================================================
"""

from app import create_app
from models import db, User, JobProfile, JobPosting, JobApplication, UserJobInteraction
from datetime import datetime, timedelta

app = create_app()

# ── Demo credentials ──────────────────────────────────────────────────────────
SEEKERS = [
    dict(username="alice_dev",   email="alice@example.com",    password="Password@123"),
    dict(username="bob_ml",      email="bob@example.com",      password="Password@123"),
    dict(username="carol_data",  email="carol@example.com",    password="Password@123"),
]

RECRUITERS = [
    dict(username="techhire",   email="techhire@example.com",   password="Recruiter@123"),
    dict(username="findjobs",   email="findjobs@example.com",   password="Recruiter@123"),
    dict(username="startuphr",  email="startuphr@example.com",  password="Recruiter@123"),
]

# ── Seeker profiles ───────────────────────────────────────────────────────────
SEEKER_PROFILES = [
    dict(
        skills="Python, Django, REST APIs, PostgreSQL, Docker",
        experience_years=3.0,
        preferred_location="Bangalore",
        resume_text=(
            "Full-stack Python developer with 3 years of hands-on experience building "
            "scalable web applications. Comfortable with Docker, CI/CD pipelines, and "
            "cloud deployments on AWS. Passionate about clean code and open-source."
        ),
    ),
    dict(
        skills="Machine Learning, TensorFlow, PyTorch, Scikit-learn, NLP, Python",
        experience_years=2.5,
        preferred_location="Hyderabad",
        resume_text=(
            "ML engineer specialising in NLP and computer vision models. Published "
            "two papers on transformer-based text classification. Experienced with "
            "MLflow, model serving, and real-time inference pipelines."
        ),
    ),
    dict(
        skills="Data Analysis, SQL, Tableau, Power BI, Excel, Python, Pandas",
        experience_years=4.0,
        preferred_location="Chennai",
        resume_text=(
            "Data analyst with 4 years of experience turning raw business data into "
            "actionable insights. Expert in building executive dashboards and writing "
            "complex SQL queries on large datasets."
        ),
    ),
]

# ── Job postings (2 per recruiter) ────────────────────────────────────────────
JOB_POSTINGS = [
    # TechHire postings
    dict(
        title="Senior Python Developer",
        description=(
            "We are looking for an experienced Python developer to join our core "
            "platform team. You will design and implement RESTful services, maintain "
            "CI/CD workflows, and mentor junior developers. Experience with "
            "microservices architecture and cloud platforms is a plus."
        ),
        required_skills="Python, REST APIs, Docker, PostgreSQL, AWS",
        location="Bangalore",
        experience_required=3.0,
    ),
    dict(
        title="Backend Engineer – Fintech",
        description=(
            "Build and maintain high-availability payment processing services. "
            "You will work closely with product and security teams to ensure "
            "PCI-DSS compliance and sub-100ms API response times."
        ),
        required_skills="Python, Django, PostgreSQL, Redis, Celery",
        location="Mumbai",
        experience_required=2.0,
    ),
    # FindJobs postings
    dict(
        title="Machine Learning Engineer",
        description=(
            "Join our AI team to develop recommendation and ranking models powering "
            "our job-matching engine. You will own the full lifecycle from data "
            "collection and feature engineering to production deployment."
        ),
        required_skills="Machine Learning, Python, Scikit-learn, TensorFlow, MLflow",
        location="Hyderabad",
        experience_required=2.0,
    ),
    dict(
        title="NLP Research Scientist",
        description=(
            "Research and implement state-of-the-art NLP models for resume parsing, "
            "job description extraction, and semantic similarity. Prior publication "
            "record or equivalent industrial R&D experience is preferred."
        ),
        required_skills="NLP, PyTorch, Transformers, Python, HuggingFace",
        location="Pune",
        experience_required=2.5,
    ),
    # StartupHR postings
    dict(
        title="Data Analyst",
        description=(
            "Analyse product and growth metrics to guide business decisions. You will "
            "partner with marketing, product, and ops teams to design KPI dashboards "
            "and run ad-hoc analyses on our data warehouse."
        ),
        required_skills="SQL, Python, Tableau, Power BI, Excel, Pandas",
        location="Chennai",
        experience_required=2.0,
    ),
    dict(
        title="Business Intelligence Developer",
        description=(
            "Design, develop, and maintain enterprise BI solutions. Responsibilities "
            "include ETL pipeline ownership, report development, and coaching "
            "non-technical stakeholders on self-service analytics."
        ),
        required_skills="SQL, Power BI, Tableau, Data Warehousing, ETL",
        location="Bangalore",
        experience_required=3.5,
    ),
]

# ── Applications: which seeker applies to which job index, with cover letter ──
APPLICATIONS = [
    # alice applies to jobs[0] and jobs[1]
    dict(seeker_idx=0, job_idx=0, status="accepted",
         cover_letter=(
             "Dear Hiring Team,\n\nI am excited to apply for the Senior Python Developer "
             "role. With 3 years of production Python experience and a track record of "
             "shipping scalable REST APIs on AWS, I believe I am a strong fit for your "
             "platform team. I look forward to the opportunity to discuss how I can "
             "contribute.\n\nBest regards,\nAlice"
         )),
    dict(seeker_idx=0, job_idx=1, status="pending",
         cover_letter=(
             "Dear Hiring Team,\n\nThe Backend Engineer – Fintech position aligns "
             "perfectly with my experience in high-throughput Django services and "
             "PostgreSQL optimisation. I am eager to bring my skills to your payment "
             "platform.\n\nKind regards,\nAlice"
         )),
    # bob applies to jobs[2] and jobs[3]
    dict(seeker_idx=1, job_idx=2, status="pending",
         cover_letter=(
             "Hello,\n\nAs an ML engineer with hands-on experience building "
             "recommendation systems, the ML Engineer role at FindJobs is a dream "
             "position. I have deployed end-to-end pipelines using Scikit-learn and "
             "MLflow and am passionate about improving job-matching quality.\n\nBob"
         )),
    dict(seeker_idx=1, job_idx=3, status="rejected",
         cover_letter=(
             "Hi,\n\nI would love to join your NLP Research team. My work on "
             "transformer-based text classification and two published papers demonstrate "
             "my research rigour and practical impact.\n\nThanks,\nBob"
         )),
    # carol applies to jobs[4] and jobs[5]
    dict(seeker_idx=2, job_idx=4, status="accepted",
         cover_letter=(
             "Dear Team,\n\nFour years of data analysis experience using SQL, Tableau, "
             "and Python make me confident I can deliver immediate value as your Data "
             "Analyst. I thrive on translating complex data into clear narratives for "
             "stakeholders.\n\nCarol"
         )),
    dict(seeker_idx=2, job_idx=5, status="pending",
         cover_letter=(
             "Hello,\n\nI am very interested in the BI Developer role. My expertise in "
             "Power BI report development and ETL pipeline management directly matches "
             "your requirements. I would welcome the chance to discuss further.\n\nCarol"
         )),
]


def seed():
    with app.app_context():
        # --- Create tables if needed ---
        db.create_all()

        # --- Clear existing seed data (idempotent) ---
        all_emails = [u["email"] for u in SEEKERS + RECRUITERS]
        existing_users = User.query.filter(User.email.in_(all_emails)).all()
        if existing_users:
            print("⚠️  Seed data already exists – clearing and re-seeding …")
            existing_ids = [u.id for u in existing_users]

            # Delete child records first to respect FK constraints
            JobApplication.query.filter(
                (JobApplication.seeker_id.in_(existing_ids)) |
                (JobApplication.job_id.in_(
                    db.session.query(JobPosting.id).filter(JobPosting.recruiter_id.in_(existing_ids))
                ))
            ).delete(synchronize_session=False)

            UserJobInteraction.query.filter(
                (UserJobInteraction.user_id.in_(existing_ids)) |
                (UserJobInteraction.job_id.in_(
                    db.session.query(JobPosting.id).filter(JobPosting.recruiter_id.in_(existing_ids))
                ))
            ).delete(synchronize_session=False)

            JobPosting.query.filter(JobPosting.recruiter_id.in_(existing_ids)).delete(synchronize_session=False)
            JobProfile.query.filter(JobProfile.user_id.in_(existing_ids)).delete(synchronize_session=False)

            for u in existing_users:
                db.session.delete(u)
            db.session.commit()

        # --- Create Recruiters ---
        recruiter_objs = []
        for r in RECRUITERS:
            user = User(username=r["username"], email=r["email"], role="recruiter")
            user.set_password(r["password"])
            db.session.add(user)
            recruiter_objs.append(user)

        db.session.commit()

        # --- Create Job Postings (2 per recruiter) ---
        job_objs = []
        base_time = datetime.utcnow() - timedelta(days=30)
        for i, jp in enumerate(JOB_POSTINGS):
            recruiter = recruiter_objs[i // 2]
            posting = JobPosting(
                recruiter_id=recruiter.id,
                title=jp["title"],
                description=jp["description"],
                required_skills=jp["required_skills"],
                location=jp["location"],
                experience_required=jp["experience_required"],
                created_at=base_time + timedelta(days=i * 3),
                is_active=True,
            )
            db.session.add(posting)
            job_objs.append(posting)

        db.session.commit()

        # --- Create Seekers & their Profiles ---
        seeker_objs = []
        for s, profile in zip(SEEKERS, SEEKER_PROFILES):
            user = User(username=s["username"], email=s["email"], role="seeker")
            user.set_password(s["password"])
            db.session.add(user)
            db.session.flush()  # get user.id

            jp = JobProfile(
                user_id=user.id,
                skills=profile["skills"],
                experience_years=profile["experience_years"],
                preferred_location=profile["preferred_location"],
                resume_text=profile["resume_text"],
            )
            db.session.add(jp)
            seeker_objs.append(user)

        db.session.commit()

        # --- Create Applications ---
        apply_time = datetime.utcnow() - timedelta(days=10)
        for i, app_data in enumerate(APPLICATIONS):
            application = JobApplication(
                seeker_id=seeker_objs[app_data["seeker_idx"]].id,
                job_id=job_objs[app_data["job_idx"]].id,
                cover_letter=app_data["cover_letter"],
                status=app_data["status"],
                applied_at=apply_time + timedelta(days=i),
            )
            db.session.add(application)

        # --- Add some UserJobInteractions (for LR model training data) ---
        interactions = [
            (0, 0, 1), (0, 1, 1), (0, 2, 0), (0, 3, 0),
            (1, 2, 1), (1, 3, 1), (1, 0, 0), (1, 4, 0),
            (2, 4, 1), (2, 5, 1), (2, 1, 0), (2, 3, 0),
        ]
        for s_idx, j_idx, label in interactions:
            interaction = UserJobInteraction(
                user_id=seeker_objs[s_idx].id,
                job_id=job_objs[j_idx].id,
                label=label,
            )
            db.session.add(interaction)

        db.session.commit()

        print("\n✅  Seed complete!")
        print("\n══════════════════════════════════════════")
        print("  LOGIN CREDENTIALS")
        print("══════════════════════════════════════════")
        print("\n  SEEKERS  (role: Job Seeker)")
        print("  ─────────────────────────────────────")
        for s in SEEKERS:
            print(f"  Email   : {s['email']}")
            print(f"  Password: {s['password']}")
            print()
        print("  RECRUITERS  (role: Recruiter)")
        print("  ─────────────────────────────────────")
        for r in RECRUITERS:
            print(f"  Email   : {r['email']}")
            print(f"  Password: {r['password']}")
            print()
        print("══════════════════════════════════════════\n")


if __name__ == "__main__":
    seed()
