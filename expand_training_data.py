"""
expand_training_data.py
=======================
Adds more job postings and per-seeker interactions so the LR model
has enough labeled samples to learn accurate relevance patterns.

Target after running:
  - 40+ job postings across 8 domains
  - 18-22 interactions per seeker (mixed positive/negative)

Idempotent — safe to re-run; existing rows are skipped.

Run:
    venv/bin/python expand_training_data.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models import db, User, JobPosting, UserJobInteraction
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta

app = create_app()

# ── Extra Job Postings ─────────────────────────────────────────────────
# Grouped by domain so it's easy to map to seeker profiles

EXTRA_JOBS = [
    # ── Python / Backend / DevOps (relevant to alice_dev, jaise) ──────
    dict(title="Python Backend Developer",
         description="Build scalable REST APIs using FastAPI and async Python. Work with Redis caching, Celery task queues, and PostgreSQL. Deploy on Kubernetes.",
         required_skills="Python, FastAPI, Redis, PostgreSQL, Celery, Docker",
         location="Bangalore", experience_required=2.0),

    dict(title="Django Full-Stack Engineer",
         description="Own end-to-end development of a SaaS product — Django backend, React frontend, CI/CD pipelines on GitHub Actions. Strong code review culture.",
         required_skills="Django, Python, React, PostgreSQL, REST APIs, GitHub Actions",
         location="Remote", experience_required=3.0),

    dict(title="Cloud & DevOps Engineer",
         description="Design and maintain AWS infrastructure using Terraform. Build Docker-based microservices, manage EKS clusters, and implement GitOps workflows.",
         required_skills="AWS, Docker, Kubernetes, Terraform, Python, CI/CD",
         location="Hyderabad", experience_required=3.5),

    dict(title="API Integration Specialist",
         description="Integrate third-party APIs (payments, logistics, CRM) into our Flask-based platform. Write comprehensive tests and API documentation.",
         required_skills="Python, Flask, REST APIs, PostgreSQL, pytest, Swagger",
         location="Chennai", experience_required=2.0),

    dict(title="Site Reliability Engineer",
         description="Maintain 99.9% uptime for our distributed services. Write runbooks, configure Prometheus/Grafana dashboards, and automate incident response with Python scripts.",
         required_skills="Python, Linux, Docker, Kubernetes, Prometheus, Grafana",
         location="Bangalore", experience_required=4.0),

    dict(title="Junior Python Developer",
         description="Join our growing team to build internal tools and automation scripts. Great for candidates with 0-1 years experience eager to learn best practices.",
         required_skills="Python, REST APIs, SQL, Git",
         location="Pune", experience_required=0.5),

    dict(title="Backend Lead – E-Commerce",
         description="Lead a team of 5 backend engineers building our order management system. Architect microservices in Python, set technical direction, and mentor juniors.",
         required_skills="Python, Django, Microservices, PostgreSQL, Redis, Leadership",
         location="Mumbai", experience_required=5.0),

    # ── Machine Learning / AI / NLP (relevant to bob_ml) ─────────────
    dict(title="AI Research Engineer",
         description="Conduct applied research on large language models. Fine-tune transformer architectures for domain-specific tasks, publish internal tech reports.",
         required_skills="PyTorch, Transformers, NLP, Python, HuggingFace, CUDA",
         location="Bangalore", experience_required=2.0),

    dict(title="Computer Vision Engineer",
         description="Build real-time object detection and image segmentation pipelines for our autonomous robotics platform. Optimize models for edge deployment.",
         required_skills="Python, PyTorch, OpenCV, TensorFlow, ONNX, Docker",
         location="Pune", experience_required=3.0),

    dict(title="ML Platform Engineer",
         description="Build internal ML infrastructure — feature stores, model registries, and automated retraining pipelines. Bridge the gap between research and production.",
         required_skills="Python, MLflow, Kubeflow, Docker, Kubernetes, Spark",
         location="Hyderabad", experience_required=3.0),

    dict(title="Conversational AI Developer",
         description="Design and train dialogue systems and chatbots. Integrate LLMs with retrieval-augmented generation (RAG) pipelines and deploy on cloud.",
         required_skills="NLP, Python, LangChain, HuggingFace, Transformers, FastAPI",
         location="Remote", experience_required=2.5),

    dict(title="Recommendation Systems Engineer",
         description="Build and improve collaborative and content-based filtering systems that power our product recommendations reaching 10M+ users.",
         required_skills="Python, Machine Learning, Scikit-learn, Spark, SQL, A/B Testing",
         location="Bangalore", experience_required=3.0),

    dict(title="Deep Learning Research Intern",
         description="Work alongside senior researchers on cutting-edge DL projects. Reproduce SOTA papers, run ablations, and contribute to model development.",
         required_skills="Python, PyTorch, Deep Learning, NLP, Research, Jupyter",
         location="Hyderabad", experience_required=0.5),

    dict(title="MLOps Engineer",
         description="Streamline the ML lifecycle from experiment tracking to production deployment. Implement drift detection, model monitoring, and automated rollbacks.",
         required_skills="MLflow, Python, Docker, Kubernetes, Airflow, Machine Learning",
         location="Bangalore", experience_required=2.5),

    # ── Data Analytics / BI (relevant to carol_data) ──────────────────
    dict(title="Senior Data Analyst – Growth",
         description="Own growth analytics end-to-end. Build funnels, cohort analyses, and retention dashboards. Partner with marketing to design and evaluate experiments.",
         required_skills="SQL, Python, Tableau, A/B Testing, Excel, pandas",
         location="Chennai", experience_required=3.0),

    dict(title="BI Developer – Supply Chain",
         description="Build Power BI reports and dashboards for supply chain ops. Write complex DAX expressions, maintain the data warehouse, and present insights to leadership.",
         required_skills="Power BI, DAX, SQL, Data Warehousing, ETL, Excel",
         location="Bangalore", experience_required=3.5),

    dict(title="Data Analyst – Healthcare",
         description="Analyse patient outcome data to identify quality improvement opportunities. Collaborate with clinical teams and deliver presentations to hospital management.",
         required_skills="SQL, Python, Tableau, Statistics, Excel, Healthcare Data",
         location="Chennai", experience_required=2.0),

    dict(title="Analytics Engineer",
         description="Build and maintain our dbt data models, manage the analytics data layer in Snowflake, and partner with data analysts to improve data quality.",
         required_skills="SQL, dbt, Python, Snowflake, Data Modeling, Airflow",
         location="Remote", experience_required=2.5),

    dict(title="Product Analyst",
         description="Track product KPIs, design dashboards, and run quantitative analyses to guide product roadmap decisions. Work closely with PMs and designers.",
         required_skills="SQL, Python, Tableau, Product Analytics, A/B Testing, Excel",
         location="Bangalore", experience_required=1.5),

    dict(title="Data Operations Analyst",
         description="Ensure data quality across pipelines. Write validation scripts, investigate anomalies, and document data lineage for regulatory reporting.",
         required_skills="SQL, Python, Pandas, Data Quality, Excel, ETL",
         location="Hyderabad", experience_required=2.0),

    dict(title="Tableau Developer",
         description="Design, build, and maintain enterprise Tableau dashboards. Optimise performance of complex workbooks and train non-technical users on self-service analytics.",
         required_skills="Tableau, SQL, Data Visualization, ETL, Excel",
         location="Mumbai", experience_required=2.0),

    # ── Clearly off-domain (used as negative signals) ─────────────────
    dict(title="Mobile App Developer – iOS",
         description="Build and maintain native iOS apps using Swift and SwiftUI. Implement push notifications, CoreData persistence, and App Store deployments.",
         required_skills="Swift, SwiftUI, iOS, Xcode, CoreData, REST APIs",
         location="Bangalore", experience_required=2.0),

    dict(title="Embedded Systems Engineer",
         description="Develop firmware for IoT devices using C/C++. Work with RTOS, UART/SPI/I2C protocols, and low-power optimisation techniques.",
         required_skills="C, C++, RTOS, Embedded Systems, IoT, Firmware",
         location="Chennai", experience_required=3.0),

    dict(title="Graphic Designer",
         description="Create visual assets for digital and print media — social media graphics, marketing collateral, and brand guidelines. Proficient in Adobe Creative Suite.",
         required_skills="Photoshop, Illustrator, InDesign, Figma, Branding",
         location="Remote", experience_required=2.0),

    dict(title="Java Spring Boot Developer",
         description="Build enterprise microservices with Spring Boot, Hibernate ORM, and Kafka message queues. Work in an Agile team delivering to financial sector clients.",
         required_skills="Java, Spring Boot, Hibernate, Kafka, PostgreSQL, Microservices",
         location="Pune", experience_required=3.0),

    dict(title="Network Security Engineer",
         description="Configure and monitor firewalls, intrusion detection systems, and VPN gateways. Conduct vulnerability assessments and security audits.",
         required_skills="Network Security, Firewalls, SIEM, Cisco, Penetration Testing",
         location="Mumbai", experience_required=4.0),

    dict(title="Salesforce Developer",
         description="Customise and extend Salesforce CRM using Apex, Visualforce, and Lightning Web Components. Integrate with third-party systems via REST/SOAP APIs.",
         required_skills="Salesforce, Apex, LWC, SOQL, REST APIs, CRM",
         location="Hyderabad", experience_required=2.0),
]


# ── Interaction map ────────────────────────────────────────────────────
# Format: { 'seeker_username': [ (job_title_substring, label), ... ] }
# label 1 = relevant (liked), 0 = not relevant (disliked)

INTERACTION_MAP = {
    'alice_dev': [
        # Positive — Python/Backend/DevOps
        ("Python Backend Developer",         1),
        ("Django Full-Stack Engineer",       1),
        ("Cloud & DevOps Engineer",          1),
        ("API Integration Specialist",       1),
        ("Site Reliability Engineer",        1),
        ("Junior Python Developer",          1),
        ("Backend Lead – E-Commerce",        1),
        ("Senior Python Developer",          1),
        ("Backend Engineer – Fintech",       1),
        # Negative — unrelated
        ("Mobile App Developer",             0),
        ("Embedded Systems Engineer",        0),
        ("Graphic Designer",                 0),
        ("NLP Research Scientist",           0),
        ("Data Analyst",                     0),
        ("Business Intelligence Developer",  0),
        ("Salesforce Developer",             0),
        ("Tableau Developer",                0),
        ("Network Security Engineer",        0),
    ],
    'bob_ml': [
        # Positive — ML/AI/NLP/Research
        ("AI Research Engineer",             1),
        ("Computer Vision Engineer",         1),
        ("ML Platform Engineer",             1),
        ("Conversational AI Developer",      1),
        ("Recommendation Systems Engineer",  1),
        ("Deep Learning Research Intern",    1),
        ("MLOps Engineer",                   1),
        ("Machine Learning Engineer",        1),
        ("NLP Research Scientist",           1),
        # Negative — unrelated
        ("Mobile App Developer",             0),
        ("Embedded Systems Engineer",        0),
        ("Graphic Designer",                 0),
        ("BI Developer – Supply Chain",      0),
        ("Tableau Developer",                0),
        ("Senior Python Developer",          0),
        ("Salesforce Developer",             0),
        ("Network Security Engineer",        0),
        ("Java Spring Boot Developer",       0),
    ],
    'carol_data': [
        # Positive — Data/BI/Analytics
        ("Senior Data Analyst – Growth",     1),
        ("BI Developer – Supply Chain",      1),
        ("Data Analyst – Healthcare",        1),
        ("Analytics Engineer",              1),
        ("Product Analyst",                  1),
        ("Data Operations Analyst",          1),
        ("Tableau Developer",                1),
        ("Data Analyst",                     1),
        ("Business Intelligence Developer",  1),
        # Negative — unrelated
        ("Mobile App Developer",             0),
        ("Embedded Systems Engineer",        0),
        ("Graphic Designer",                 0),
        ("AI Research Engineer",             0),
        ("Computer Vision Engineer",         0),
        ("Django Full-Stack Engineer",       0),
        ("Salesforce Developer",             0),
        ("Network Security Engineer",        0),
        ("Java Spring Boot Developer",       0),
    ],
    'jaise': [
        # Positive — Python/Java/general dev
        ("Python Backend Developer",         1),
        ("Junior Python Developer",          1),
        ("Django Full-Stack Engineer",       1),
        ("Java Spring Boot Developer",       1),
        ("API Integration Specialist",       1),
        ("Backend Lead – E-Commerce",        1),
        ("Site Reliability Engineer",        1),
        # Negative — unrelated
        ("Graphic Designer",                 0),
        ("Embedded Systems Engineer",        0),
        ("Network Security Engineer",        0),
        ("NLP Research Scientist",           0),
        ("BI Developer – Supply Chain",      0),
        ("Tableau Developer",                0),
        ("Senior Data Analyst – Growth",     0),
    ],
}


def seed_extra():
    with app.app_context():
        # ── 1. Insert extra job postings ──────────────────────────────
        print("📝 Adding extra job postings …")

        # Use the first recruiter for all extra jobs
        recruiters = User.query.filter_by(role='recruiter').all()
        recruiter_cycle = [r.id for r in recruiters]

        added_jobs = 0
        for i, j in enumerate(EXTRA_JOBS):
            exists = JobPosting.query.filter_by(title=j['title']).first()
            if exists:
                continue
            recruiter_id = recruiter_cycle[i % len(recruiter_cycle)]
            posting = JobPosting(
                recruiter_id=recruiter_id,
                title=j['title'],
                description=j['description'],
                required_skills=j['required_skills'],
                location=j['location'],
                experience_required=j['experience_required'],
                created_at=datetime.utcnow() - timedelta(days=30 - i),
                is_active=True,
            )
            db.session.add(posting)
            added_jobs += 1

        db.session.commit()
        print(f"  ✅ {added_jobs} new job postings added "
              f"({JobPosting.query.count()} total)")

        # ── 2. Insert interactions ─────────────────────────────────────
        print("\n🤝 Adding training interactions …")

        # Build title → job lookup (lower-cased partial match)
        all_jobs = JobPosting.query.all()

        def find_job(title_substr):
            for job in all_jobs:
                if title_substr.lower() in job.title.lower():
                    return job
            return None

        total_added = 0
        for username, interaction_list in INTERACTION_MAP.items():
            seeker = User.query.filter_by(username=username).first()
            if not seeker:
                print(f"  ⚠️  Seeker '{username}' not found — skipping")
                continue

            user_added = 0
            for title_substr, label in interaction_list:
                job = find_job(title_substr)
                if not job:
                    print(f"  ⚠️  Job not found: '{title_substr}' — skipping")
                    continue

                # Check if interaction already exists
                existing = UserJobInteraction.query.filter_by(
                    user_id=seeker.id, job_id=job.id
                ).first()
                if existing:
                    # Update label if it changed
                    if existing.label != label:
                        existing.label = label
                        user_added += 1
                    continue

                interaction = UserJobInteraction(
                    user_id=seeker.id,
                    job_id=job.id,
                    label=label,
                )
                db.session.add(interaction)
                user_added += 1

            db.session.commit()
            total_count = UserJobInteraction.query.filter_by(user_id=seeker.id).count()
            pos = UserJobInteraction.query.filter_by(user_id=seeker.id, label=1).count()
            neg = UserJobInteraction.query.filter_by(user_id=seeker.id, label=0).count()
            print(f"  ✅ {username:12s} — {total_count} total interactions "
                  f"(👍 {pos} relevant, 👎 {neg} not relevant)")
            total_added += user_added

        print(f"\n  Total new interaction records written: {total_added}")
        print(f"  Grand total interactions in DB: {UserJobInteraction.query.count()}")

        # ── 3. Summary ────────────────────────────────────────────────
        print("\n" + "═" * 52)
        print("  ✅  Training data expansion complete!")
        print("  Now login as any seeker and click 'Re-Train Model'")
        print("  to update the LR rankings with the richer dataset.")
        print("═" * 52)


if __name__ == '__main__':
    seed_extra()
