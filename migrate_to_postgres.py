"""
migrate_to_postgres.py
======================
One-shot script to:
  1. Install psycopg2-binary into the venv
  2. Connect to SQLite and dump all existing data
  3. Connect to PostgreSQL (job_recommender DB) and re-create all tables
  4. Import all data into PostgreSQL

Prerequisites (run ONCE in your terminal before this script):
  sudo su - postgres -c "createuser --superuser jaise && createdb -O jaise job_recommender && echo Done"

Run this script as:
  venv/bin/python migrate_to_postgres.py
"""

import subprocess
import sys
import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Step 1: Install psycopg2-binary into the venv ──────────────────────
print("📦 Installing psycopg2-binary …")
pip = os.path.join(PROJECT_DIR, 'venv', 'bin', 'pip')
result = subprocess.run([pip, 'install', 'psycopg2-binary==2.9.9', '-q'], capture_output=True, text=True)
if result.returncode != 0:
    print(f"  ❌ pip failed:\n{result.stderr}")
    sys.exit(1)
print("  ✅ psycopg2-binary installed")

# ── Step 2: Read ALL data from SQLite ──────────────────────────────────
print("\n📖 Reading data from SQLite …")

sys.path.insert(0, PROJECT_DIR)

# We need two separate app instances so we can run SQLite → Postgres
import importlib

# --- Load SQLite app ---
os.environ.pop('DATABASE_URL', None)   # make sure no override

from config import Config

SQLITE_URI  = f"sqlite:///{os.path.join(PROJECT_DIR, 'instance', 'job_recommender.db')}"
POSTGRES_URI = 'postgresql+psycopg2://jaise@/job_recommender?host=/var/run/postgresql'

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# ── Build SQLite app ────────────────────────────────────────────────────
sqlite_app = Flask(__name__ + '_sqlite')
sqlite_app.config['SQLALCHEMY_DATABASE_URI'] = SQLITE_URI
sqlite_app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
sqlite_app.config['SECRET_KEY'] = 'migration'

from models import db as _db

# Detach db from any prior app and bind to sqlite_app
_db.init_app(sqlite_app)

with sqlite_app.app_context():
    from models import User, JobProfile, JobPosting, UserJobInteraction, JobApplication

    users         = User.query.all()
    profiles      = JobProfile.query.all()
    postings      = JobPosting.query.all()
    interactions  = UserJobInteraction.query.all()
    applications  = JobApplication.query.all()

    # Serialise to plain dicts so they survive the app context switch
    def u2d(u):
        return dict(id=u.id, username=u.username, email=u.email,
                    password_hash=u.password_hash, role=u.role)

    def jp2d(p):
        return dict(id=p.id, user_id=p.user_id, skills=p.skills,
                    experience_years=p.experience_years,
                    preferred_location=p.preferred_location,
                    resume_text=p.resume_text,
                    resume_filename=p.resume_filename)

    def jpost2d(j):
        return dict(id=j.id, recruiter_id=j.recruiter_id, title=j.title,
                    description=j.description, required_skills=j.required_skills,
                    location=j.location, experience_required=j.experience_required,
                    created_at=j.created_at, is_active=j.is_active)

    def int2d(i):
        return dict(id=i.id, user_id=i.user_id, job_id=i.job_id,
                    label=i.label, created_at=i.created_at)

    def app2d(a):
        return dict(id=a.id, seeker_id=a.seeker_id, job_id=a.job_id,
                    cover_letter=a.cover_letter, status=a.status,
                    applied_at=a.applied_at)

    user_rows        = [u2d(u) for u in users]
    profile_rows     = [jp2d(p) for p in profiles]
    posting_rows     = [jpost2d(j) for j in postings]
    interaction_rows = [int2d(i) for i in interactions]
    application_rows = [app2d(a) for a in applications]

print(f"  Users: {len(user_rows)}  |  Profiles: {len(profile_rows)}  |  "
      f"Postings: {len(posting_rows)}  |  Interactions: {len(interaction_rows)}  |  "
      f"Applications: {len(application_rows)}")

# ── Step 3: Connect to PostgreSQL and create tables ─────────────────────
print("\n🐘 Connecting to PostgreSQL and creating tables …")

from sqlalchemy import create_engine, text

# Quick connectivity test
try:
    engine_test = create_engine(POSTGRES_URI)
    with engine_test.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("  ✅ PostgreSQL connection successful")
except Exception as e:
    print(f"\n  ❌ Cannot connect to PostgreSQL: {e}")
    print("\n  ➡  Make sure you ran the one-time setup command:")
    print('     sudo su - postgres -c "createuser --superuser jaise && createdb -O jaise job_recommender && echo Done"')
    sys.exit(1)

with sqlite_app.app_context():
    from sqlalchemy import create_engine as _ce
    pg_engine = _ce(POSTGRES_URI)
    # Create all tables using the same metadata from models
    from models import db as models_db
    models_db.metadata.create_all(pg_engine)
    pg_engine.dispose()
    print("  ✅ All tables created in PostgreSQL")


# ── Step 4: Insert data into PostgreSQL ─────────────────────────────────
print("\n📤 Migrating data to PostgreSQL …")

from sqlalchemy.dialects.postgresql import insert as pg_insert

engine = create_engine(POSTGRES_URI)

with engine.begin() as conn:
    from sqlalchemy import MetaData, Table

    meta = MetaData()
    meta.reflect(bind=engine)

    def migrate_table(table_name, rows, label):
        if not rows:
            print(f"  ⚠️  {label}: no rows to migrate")
            return
        tbl = Table(table_name, meta, autoload_with=engine)
        # Use INSERT ON CONFLICT DO NOTHING so re-runs are idempotent
        stmt = pg_insert(tbl).values(rows).on_conflict_do_nothing()
        conn.execute(stmt)
        print(f"  ✅ {label}: {len(rows)} rows inserted")

    migrate_table('user',                 user_rows,        'Users')
    migrate_table('job_profile',          profile_rows,     'Job Profiles')
    migrate_table('job_posting',          posting_rows,     'Job Postings')
    migrate_table('user_job_interaction', interaction_rows, 'Interactions')
    migrate_table('job_application',      application_rows, 'Applications')

    # Update all sequences so future INSERT auto-increments work correctly
    for table_name in ['user', 'job_profile', 'job_posting',
                       'user_job_interaction', 'job_application']:
        conn.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
            f"COALESCE(MAX(id), 1)) FROM \"{table_name}\""
        ))

print("\n✅ Migration complete!")
print("   The app is now configured to use PostgreSQL.")
print("   Restart the Flask server (python app.py) to connect to the new database.")
print(f"\n   Connection string: {POSTGRES_URI}")
