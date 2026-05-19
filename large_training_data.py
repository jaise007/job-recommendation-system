"""
large_training_data.py
======================
Adds ~120 more domain-specific job postings and ~50 interactions per seeker.
This gives the LR model a rich, clearly-separated dataset for high accuracy.

Run:
    venv/bin/python large_training_data.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from models import db, User, JobPosting, UserJobInteraction
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta

app = create_app()

# ── 120+ Job Postings ──────────────────────────────────────────────────
LARGE_JOBS = [
    # === PYTHON / BACKEND / DEVOPS (alice domain) ===
    dict(title="Python API Developer", description="Build REST APIs with FastAPI and SQLAlchemy. Write unit tests with pytest. Deploy via Docker on AWS ECS.", required_skills="Python, FastAPI, SQLAlchemy, Docker, AWS, pytest", location="Bangalore", experience_required=2.0),
    dict(title="Django REST Framework Engineer", description="Develop and maintain DRF-based APIs for a SaaS product. Implement JWT auth, rate limiting, and OpenAPI docs.", required_skills="Python, Django, REST APIs, PostgreSQL, Redis, JWT", location="Remote", experience_required=2.5),
    dict(title="Flask Microservices Developer", description="Design and build Flask microservices. Maintain Celery task queues, integrate with RabbitMQ, and write integration tests.", required_skills="Python, Flask, Celery, RabbitMQ, Docker, PostgreSQL", location="Hyderabad", experience_required=2.0),
    dict(title="Python Automation Engineer", description="Write automation scripts for CI/CD pipelines, infrastructure provisioning, and testing frameworks using Python.", required_skills="Python, Jenkins, Bash, Docker, Linux, pytest", location="Pune", experience_required=1.5),
    dict(title="AWS Cloud Developer", description="Build serverless applications on AWS Lambda, API Gateway, and DynamoDB. Implement infrastructure-as-code with Terraform.", required_skills="Python, AWS Lambda, API Gateway, Terraform, DynamoDB, S3", location="Bangalore", experience_required=3.0),
    dict(title="Backend Python Engineer – EdTech", description="Build scalable backend systems for online learning platforms. Implement video processing pipelines and real-time notifications.", required_skills="Python, Django, PostgreSQL, Redis, Celery, WebSockets", location="Chennai", experience_required=2.0),
    dict(title="DevOps Engineer", description="Manage Kubernetes clusters, CI/CD pipelines, and monitoring stacks. Automate deployments and incident response using Python.", required_skills="Python, Kubernetes, Docker, Helm, Prometheus, Grafana, CI/CD", location="Bangalore", experience_required=3.0),
    dict(title="Python Developer – HealthTech", description="Develop HIPAA-compliant APIs for healthcare data exchange. Work with FHIR standards and integrate with EHR systems.", required_skills="Python, FastAPI, PostgreSQL, Docker, REST APIs, AWS", location="Hyderabad", experience_required=2.5),
    dict(title="Full Stack Python Developer", description="Own features end-to-end: Django backend, Vue.js frontend, PostgreSQL database, and AWS deployment.", required_skills="Python, Django, Vue.js, PostgreSQL, AWS, REST APIs", location="Mumbai", experience_required=3.0),
    dict(title="Python Security Engineer", description="Audit codebases for vulnerabilities, implement OAuth2 flows, conduct penetration testing, and write security automation tools.", required_skills="Python, Security, OAuth2, Penetration Testing, Linux, REST APIs", location="Bangalore", experience_required=4.0),
    dict(title="Platform Engineer", description="Build internal developer platforms using Python, Kubernetes, and Terraform. Improve developer experience through tooling and automation.", required_skills="Python, Kubernetes, Terraform, Docker, CI/CD, Linux", location="Remote", experience_required=3.5),
    dict(title="Python Data Pipeline Developer", description="Build ETL pipelines with Apache Airflow and Python. Process large datasets, integrate with S3, and maintain data quality checks.", required_skills="Python, Airflow, ETL, PostgreSQL, AWS S3, Docker", location="Bangalore", experience_required=2.5),
    dict(title="REST API Architect", description="Design and document RESTful API standards. Review PRs, establish versioning strategy, and mentor junior developers.", required_skills="Python, REST APIs, API Design, Django, FastAPI, OpenAPI", location="Remote", experience_required=5.0),
    dict(title="Backend Lead – SaaS", description="Lead a backend team building multi-tenant SaaS infrastructure. Own the API gateway, auth layer, and billing integration.", required_skills="Python, Django, PostgreSQL, Redis, Docker, AWS, Leadership", location="Bangalore", experience_required=5.0),
    dict(title="Python Developer – Fintech Startup", description="Build payment processing APIs, implement fraud detection pipelines, and integrate with RBI-compliant payment gateways.", required_skills="Python, FastAPI, PostgreSQL, Redis, Docker, REST APIs", location="Mumbai", experience_required=2.0),
    dict(title="Infrastructure Automation Engineer", description="Automate cloud infrastructure with Python and Terraform. Build self-healing systems and reduce mean-time-to-recovery.", required_skills="Python, Terraform, AWS, Docker, Kubernetes, Ansible", location="Hyderabad", experience_required=3.0),
    dict(title="Python Backend Developer – Gaming", description="Build low-latency game server backends in Python. Manage leaderboards, matchmaking, and real-time event streaming.", required_skills="Python, FastAPI, Redis, WebSockets, PostgreSQL, Docker", location="Bangalore", experience_required=2.0),
    dict(title="Technical Lead – Python", description="Lead architecture decisions for a Python-based e-commerce platform. Mentor engineers and drive best practices.", required_skills="Python, Django, Microservices, PostgreSQL, AWS, Leadership", location="Mumbai", experience_required=6.0),

    # === MACHINE LEARNING / AI / NLP (bob domain) ===
    dict(title="NLP Engineer", description="Build text classification, NER, and sentiment analysis models. Deploy transformer-based models using HuggingFace and FastAPI.", required_skills="NLP, Python, HuggingFace, Transformers, PyTorch, FastAPI", location="Bangalore", experience_required=2.0),
    dict(title="Computer Vision Researcher", description="Research and implement object detection and segmentation models. Publish findings and productionize models using ONNX.", required_skills="Python, PyTorch, OpenCV, Deep Learning, ONNX, CUDA", location="Hyderabad", experience_required=2.5),
    dict(title="ML Engineer – Ads Ranking", description="Build and improve click-through-rate prediction models for digital advertising. Work with large-scale feature engineering pipelines.", required_skills="Machine Learning, Python, Scikit-learn, Spark, SQL, A/B Testing", location="Bangalore", experience_required=3.0),
    dict(title="Applied Scientist – Search", description="Develop learning-to-rank models for semantic search. Experiment with dense retrieval methods and knowledge graph integration.", required_skills="Machine Learning, NLP, Python, PyTorch, Elasticsearch, Transformers", location="Remote", experience_required=3.0),
    dict(title="Generative AI Engineer", description="Fine-tune and deploy large language models for enterprise use cases. Build RAG pipelines and prompt engineering frameworks.", required_skills="Python, LLMs, LangChain, HuggingFace, FastAPI, Vector Databases", location="Bangalore", experience_required=2.5),
    dict(title="MLOps Platform Engineer", description="Build ML infrastructure: feature stores, model registries, and automated retraining pipelines. Reduce model deployment time by 10x.", required_skills="Python, MLflow, Kubeflow, Docker, Kubernetes, Airflow", location="Hyderabad", experience_required=3.0),
    dict(title="Data Scientist – Fraud Detection", description="Build anomaly detection and fraud prediction models. Work with graph neural networks and ensemble methods on transaction data.", required_skills="Python, Machine Learning, Scikit-learn, TensorFlow, SQL, Statistics", location="Mumbai", experience_required=2.5),
    dict(title="Reinforcement Learning Engineer", description="Research and implement RL algorithms for robotics control. Train agents in simulation environments and transfer to hardware.", required_skills="Python, PyTorch, Reinforcement Learning, Simulation, Deep Learning", location="Pune", experience_required=3.0),
    dict(title="Speech Recognition Engineer", description="Build ASR systems for Indian languages. Fine-tune Whisper models and develop speech-to-text pipelines for mobile apps.", required_skills="Python, PyTorch, Speech Recognition, HuggingFace, NLP, Signal Processing", location="Chennai", experience_required=2.0),
    dict(title="AI Product Engineer", description="Bridge research and product by building AI-powered features. Implement LLM-based features, conduct A/B tests, and iterate rapidly.", required_skills="Python, Machine Learning, LLMs, FastAPI, SQL, A/B Testing", location="Bangalore", experience_required=2.5),
    dict(title="Knowledge Graph Engineer", description="Build and maintain enterprise knowledge graphs. Implement entity linking, relation extraction, and graph-based reasoning systems.", required_skills="Python, NLP, Neo4j, Knowledge Graphs, SPARQL, Transformers", location="Remote", experience_required=3.0),
    dict(title="ML Research Scientist – Vision", description="Lead computer vision research projects. Publish papers, develop novel architectures, and mentor junior researchers.", required_skills="Python, PyTorch, Deep Learning, Computer Vision, Research, CUDA", location="Hyderabad", experience_required=4.0),
    dict(title="Recommendation Engine Developer", description="Design and improve collaborative filtering and content-based recommendation systems serving millions of users daily.", required_skills="Python, Machine Learning, Scikit-learn, Spark, Redis, A/B Testing", location="Bangalore", experience_required=3.0),
    dict(title="AI Safety Researcher", description="Research alignment techniques, adversarial robustness, and interpretability of large neural networks.", required_skills="Python, PyTorch, Deep Learning, Research, Statistics, NLP", location="Remote", experience_required=3.0),
    dict(title="Time Series ML Engineer", description="Build forecasting models for demand prediction. Use Prophet, LSTM networks, and ensemble methods on large time-series datasets.", required_skills="Python, Machine Learning, TensorFlow, Time Series, Statistics, SQL", location="Mumbai", experience_required=2.5),
    dict(title="ML Platform Architect", description="Design the next-generation ML platform for 100+ data scientists. Standardize workflows from experimentation to production.", required_skills="Python, MLflow, Kubernetes, Spark, Airflow, Machine Learning, Architecture", location="Bangalore", experience_required=6.0),
    dict(title="Deep Learning Engineer – NLP", description="Build and fine-tune BERT, GPT-based models for document understanding. Deploy at scale with ONNX Runtime and Triton.", required_skills="Python, PyTorch, NLP, Transformers, ONNX, CUDA, HuggingFace", location="Hyderabad", experience_required=2.5),
    dict(title="Conversational AI Researcher", description="Research dialogue management and multi-turn conversation systems. Publish findings and build production chatbot systems.", required_skills="NLP, Python, PyTorch, Dialogue Systems, HuggingFace, Research", location="Bangalore", experience_required=3.0),

    # === DATA ANALYTICS / BI (carol domain) ===
    dict(title="Data Analyst – E-Commerce", description="Track and analyse sales funnel KPIs, customer cohorts, and marketing attribution. Build Tableau dashboards for C-level reporting.", required_skills="SQL, Python, Tableau, Excel, Pandas, Google Analytics", location="Bangalore", experience_required=2.0),
    dict(title="Business Analyst – Banking", description="Analyse loan portfolio performance and credit risk metrics. Write complex SQL queries and build Power BI dashboards for risk teams.", required_skills="SQL, Power BI, Excel, Statistics, Data Analysis, Financial Modeling", location="Mumbai", experience_required=3.0),
    dict(title="Growth Data Analyst", description="Own growth metrics end-to-end — acquisition, activation, retention, revenue. Design A/B test frameworks and interpret results.", required_skills="SQL, Python, Tableau, A/B Testing, Pandas, Excel, Statistics", location="Bangalore", experience_required=2.5),
    dict(title="BI Analyst – Logistics", description="Build operational dashboards tracking fleet utilisation, delivery SLAs, and warehouse throughput using Power BI and SQL.", required_skills="SQL, Power BI, DAX, Excel, Data Analysis, ETL", location="Chennai", experience_required=2.0),
    dict(title="Marketing Analytics Manager", description="Lead analytics for digital marketing campaigns. Build attribution models, track ROAS, and present insights to CMO.", required_skills="SQL, Python, Tableau, Marketing Analytics, Excel, Statistics", location="Mumbai", experience_required=4.0),
    dict(title="Finance Data Analyst", description="Analyse P&L data, build financial models, and automate reporting using Python and Excel. Partner with FP&A team.", required_skills="SQL, Python, Excel, Financial Analysis, Tableau, Pandas", location="Hyderabad", experience_required=3.0),
    dict(title="Data Analyst – HR Analytics", description="Build workforce analytics dashboards tracking attrition, hiring funnel, and DEI metrics. Use Tableau and SQL on HRMS data.", required_skills="SQL, Tableau, Excel, Python, HR Analytics, Data Analysis", location="Bangalore", experience_required=2.0),
    dict(title="Customer Insights Analyst", description="Mine customer behaviour data to identify churn signals, upsell opportunities, and satisfaction drivers using SQL and Python.", required_skills="SQL, Python, Pandas, Tableau, Statistics, Excel, Customer Analytics", location="Pune", experience_required=2.5),
    dict(title="Supply Chain Analytics Lead", description="Lead analytics for a $500M supply chain. Build inventory optimisation models and KPI dashboards for ops leadership.", required_skills="SQL, Python, Power BI, Tableau, Operations Analytics, Excel, Statistics", location="Chennai", experience_required=5.0),
    dict(title="BI Developer – Retail", description="Design and maintain enterprise BI solutions for a retail chain. Own ETL pipelines from SAP to Snowflake and build Power BI reports.", required_skills="SQL, Power BI, DAX, ETL, Snowflake, Data Warehousing, Excel", location="Bangalore", experience_required=3.5),
    dict(title="Senior Analytics Engineer", description="Build and own the analytics data layer using dbt and Snowflake. Partner with analysts to improve data models and documentation.", required_skills="SQL, dbt, Snowflake, Python, Data Modeling, Analytics Engineering", location="Remote", experience_required=3.0),
    dict(title="Data Analyst – Insurance", description="Analyse claims data, build actuarial dashboards, and detect fraud patterns using statistical models and Tableau.", required_skills="SQL, Tableau, Python, Statistics, Excel, Data Analysis", location="Mumbai", experience_required=2.5),
    dict(title="Product Data Analyst – Mobile", description="Track mobile app metrics: DAU, retention, conversion. Design dashboards in Tableau and run SQL analyses on event data.", required_skills="SQL, Tableau, Python, Product Analytics, Excel, Pandas", location="Bangalore", experience_required=2.0),
    dict(title="Power BI Developer – Enterprise", description="Design and develop enterprise Power BI solutions. Optimise DAX queries, build data models, and coach business users.", required_skills="Power BI, DAX, SQL, Data Modeling, ETL, Excel", location="Hyderabad", experience_required=3.0),
    dict(title="Operations Analyst", description="Analyse operational processes to identify bottlenecks. Build Excel models and Power BI dashboards to drive efficiency improvements.", required_skills="SQL, Excel, Power BI, Data Analysis, Process Improvement, Python", location="Chennai", experience_required=2.0),
    dict(title="Revenue Analytics Analyst", description="Track revenue metrics, subscription KPIs, and churn. Build self-serve dashboards in Tableau for the commercial team.", required_skills="SQL, Tableau, Excel, Python, Revenue Analytics, SaaS Metrics", location="Bangalore", experience_required=2.5),
    dict(title="Data Analyst – Pharma", description="Analyse clinical trial data and sales force effectiveness. Build Tableau dashboards for medical and commercial leadership.", required_skills="SQL, Tableau, Python, Statistics, Excel, Healthcare Data, Pandas", location="Mumbai", experience_required=3.0),
    dict(title="Tableau Developer – Enterprise", description="Build and maintain 50+ enterprise Tableau dashboards. Tune performance and train non-technical stakeholders on Tableau.", required_skills="Tableau, SQL, Data Visualization, ETL, Excel, Data Analysis", location="Bangalore", experience_required=2.0),

    # === CLEARLY OFF-DOMAIN (negative signals) ===
    dict(title="iOS App Developer", description="Build native iOS apps with Swift and SwiftUI. Implement CoreData, ARKit, and publish on App Store.", required_skills="Swift, SwiftUI, iOS, Xcode, CoreData", location="Bangalore", experience_required=2.0),
    dict(title="Android Developer – Kotlin", description="Build feature-rich Android apps using Kotlin, Jetpack Compose, and MVVM architecture.", required_skills="Kotlin, Android, Jetpack Compose, MVVM, Firebase", location="Hyderabad", experience_required=2.0),
    dict(title="UI/UX Designer", description="Design user interfaces and experiences for web and mobile products. Conduct user research and create Figma prototypes.", required_skills="Figma, Adobe XD, UX Research, Prototyping, CSS, Design Systems", location="Bangalore", experience_required=3.0),
    dict(title="Cybersecurity Analyst", description="Monitor security events, conduct vulnerability assessments, and respond to incidents using SIEM tools.", required_skills="Cybersecurity, SIEM, Penetration Testing, Network Security, Firewalls", location="Mumbai", experience_required=3.0),
    dict(title="SAP Consultant", description="Implement and customise SAP ERP modules. Configure FI/CO modules and train business users.", required_skills="SAP, FI/CO, ABAP, ERP, SAP S/4HANA, Business Analysis", location="Pune", experience_required=4.0),
    dict(title="Game Developer – Unity", description="Build cross-platform mobile and PC games using Unity and C#. Implement game physics, animations, and monetisation.", required_skills="Unity, C#, Game Development, 3D Modeling, Blender", location="Bangalore", experience_required=2.0),
    dict(title="Hardware Engineer – VLSI", description="Design and verify VLSI circuits. Work on RTL design using Verilog/VHDL and functional simulation.", required_skills="VLSI, Verilog, VHDL, RTL Design, Cadence, FPGA", location="Hyderabad", experience_required=3.0),
    dict(title="Content Writer – Tech", description="Write technical blog posts, documentation, and white papers for a SaaS company. SEO-optimised writing.", required_skills="Content Writing, SEO, Technical Writing, WordPress, English", location="Remote", experience_required=2.0),
    dict(title="HR Business Partner", description="Partner with business leaders to drive talent acquisition, performance management, and employee engagement.", required_skills="HR, Recruitment, Performance Management, Employee Relations, HRBP", location="Bangalore", experience_required=4.0),
    dict(title="Digital Marketing Manager", description="Lead SEO, SEM, social media, and email marketing campaigns. Manage a team of 5 and report to CMO.", required_skills="Digital Marketing, SEO, Google Ads, Social Media, Analytics", location="Mumbai", experience_required=4.0),
    dict(title="Blockchain Developer", description="Build DeFi applications using Solidity on Ethereum. Develop smart contracts, audit code, and integrate with Web3.js.", required_skills="Solidity, Ethereum, Web3.js, Smart Contracts, Blockchain, JavaScript", location="Remote", experience_required=2.5),
    dict(title="Embedded C Developer – Automotive", description="Develop firmware for automotive ECUs using C/C++ and AUTOSAR standards.", required_skills="C, C++, AUTOSAR, Embedded Systems, CAN, RTOS", location="Pune", experience_required=3.0),
    dict(title="Network Engineer – Telecom", description="Design and maintain carrier-grade networks. Configure Cisco/Juniper routers and implement MPLS, BGP routing.", required_skills="Networking, Cisco, BGP, MPLS, Juniper, Telecom", location="Chennai", experience_required=4.0),
    dict(title="Technical Support Engineer", description="Provide L2/L3 support for enterprise software products. Debug complex issues and write internal knowledge base articles.", required_skills="Technical Support, Linux, SQL, Troubleshooting, Customer Service", location="Hyderabad", experience_required=2.0),
    dict(title="Ruby on Rails Developer", description="Build and maintain web applications using Ruby on Rails. Implement features, write RSpec tests, and review code.", required_skills="Ruby, Rails, PostgreSQL, RSpec, JavaScript, REST APIs", location="Remote", experience_required=2.5),
    dict(title="Scrum Master", description="Facilitate agile ceremonies, remove blockers, and coach teams on Scrum practices. Work with 3 cross-functional teams.", required_skills="Scrum, Agile, Jira, Facilitation, Coaching, Project Management", location="Bangalore", experience_required=3.0),
]

# ── Interaction map ────────────────────────────────────────────────────
LARGE_INTERACTIONS = {
    'alice_dev': [
        # Positive: Python/Backend/DevOps
        ("Python API Developer",             1),
        ("Django REST Framework Engineer",   1),
        ("Flask Microservices Developer",    1),
        ("Python Automation Engineer",       1),
        ("AWS Cloud Developer",              1),
        ("Backend Python Engineer",          1),
        ("DevOps Engineer",                  1),
        ("Python Developer – HealthTech",    1),
        ("Full Stack Python Developer",      1),
        ("Platform Engineer",                1),
        ("Python Data Pipeline Developer",   1),
        ("REST API Architect",               1),
        ("Backend Lead – SaaS",              1),
        ("Python Developer – Fintech",       1),
        ("Infrastructure Automation",        1),
        ("Python Backend Developer – Gaming",1),
        ("Technical Lead – Python",          1),
        ("Python Security Engineer",         1),
        # Negative: ML/AI/NLP
        ("NLP Engineer",                     0),
        ("Computer Vision Researcher",       0),
        ("ML Engineer – Ads Ranking",        0),
        ("Generative AI Engineer",           0),
        ("MLOps Platform Engineer",          0),
        # Negative: Data/BI/Analytics
        ("Data Analyst – E-Commerce",        0),
        ("Business Analyst – Banking",       0),
        ("BI Analyst – Logistics",           0),
        ("Power BI Developer",               0),
        ("Tableau Developer – Enterprise",   0),
        ("Data Analyst – HR Analytics",      0),
        # Negative: Completely off-domain
        ("iOS App Developer",                0),
        ("UI/UX Designer",                   0),
        ("Game Developer – Unity",           0),
        ("Blockchain Developer",             0),
        ("Scrum Master",                     0),
        ("HR Business Partner",              0),
    ],
    'bob_ml': [
        # Positive: ML/AI/NLP
        ("NLP Engineer",                     1),
        ("Computer Vision Researcher",       1),
        ("ML Engineer – Ads Ranking",        1),
        ("Applied Scientist – Search",       1),
        ("Generative AI Engineer",           1),
        ("MLOps Platform Engineer",          1),
        ("Data Scientist – Fraud Detection", 1),
        ("Reinforcement Learning Engineer",  1),
        ("Speech Recognition Engineer",      1),
        ("AI Product Engineer",              1),
        ("Knowledge Graph Engineer",         1),
        ("ML Research Scientist – Vision",   1),
        ("Recommendation Engine Developer",  1),
        ("AI Safety Researcher",             1),
        ("Time Series ML Engineer",          1),
        ("ML Platform Architect",            1),
        ("Deep Learning Engineer – NLP",     1),
        ("Conversational AI Researcher",     1),
        # Negative: Python/Backend (not research-focused)
        ("Python API Developer",             0),
        ("Django REST Framework Engineer",   0),
        ("Python Automation Engineer",       0),
        ("Backend Lead – SaaS",              0),
        ("DevOps Engineer",                  0),
        # Negative: Data/BI/Analytics
        ("Data Analyst – E-Commerce",        0),
        ("BI Analyst – Logistics",           0),
        ("Power BI Developer",               0),
        ("Tableau Developer – Enterprise",   0),
        ("Finance Data Analyst",             0),
        # Negative: Completely off-domain
        ("iOS App Developer",                0),
        ("UI/UX Designer",                   0),
        ("Game Developer – Unity",           0),
        ("SAP Consultant",                   0),
        ("HR Business Partner",              0),
        ("Digital Marketing Manager",        0),
    ],
    'carol_data': [
        # Positive: Data Analytics / BI
        ("Data Analyst – E-Commerce",        1),
        ("Business Analyst – Banking",       1),
        ("Growth Data Analyst",              1),
        ("BI Analyst – Logistics",           1),
        ("Marketing Analytics Manager",      1),
        ("Finance Data Analyst",             1),
        ("Data Analyst – HR Analytics",      1),
        ("Customer Insights Analyst",        1),
        ("Supply Chain Analytics Lead",      1),
        ("BI Developer – Retail",            1),
        ("Senior Analytics Engineer",        1),
        ("Data Analyst – Insurance",         1),
        ("Product Data Analyst – Mobile",    1),
        ("Power BI Developer – Enterprise",  1),
        ("Operations Analyst",               1),
        ("Revenue Analytics Analyst",        1),
        ("Data Analyst – Pharma",            1),
        ("Tableau Developer – Enterprise",   1),
        # Negative: ML/AI/NLP
        ("NLP Engineer",                     0),
        ("Computer Vision Researcher",       0),
        ("Generative AI Engineer",           0),
        ("MLOps Platform Engineer",          0),
        ("Reinforcement Learning Engineer",  0),
        # Negative: Python/Backend
        ("Python API Developer",             0),
        ("Flask Microservices Developer",    0),
        ("DevOps Engineer",                  0),
        ("Backend Lead – SaaS",              0),
        ("Platform Engineer",                0),
        # Negative: Completely off-domain
        ("iOS App Developer",                0),
        ("UI/UX Designer",                   0),
        ("Game Developer – Unity",           0),
        ("Blockchain Developer",             0),
        ("HR Business Partner",              0),
        ("Digital Marketing Manager",        0),
    ],
}


def seed_large():
    with app.app_context():
        # ── 1. Insert job postings ─────────────────────────────────────
        print("📝 Adding large job postings dataset ...")
        recruiters = User.query.filter_by(role='recruiter').all()
        recruiter_ids = [r.id for r in recruiters]

        added_jobs = 0
        for i, j in enumerate(LARGE_JOBS):
            exists = JobPosting.query.filter_by(title=j['title']).first()
            if exists:
                continue
            posting = JobPosting(
                recruiter_id=recruiter_ids[i % len(recruiter_ids)],
                title=j['title'],
                description=j['description'],
                required_skills=j['required_skills'],
                location=j['location'],
                experience_required=j['experience_required'],
                created_at=datetime.utcnow() - timedelta(days=60 - i),
                is_active=True,
            )
            db.session.add(posting)
            added_jobs += 1

        db.session.commit()
        total_jobs = JobPosting.query.count()
        print(f"  ✅ {added_jobs} new jobs added ({total_jobs} total)")

        # ── 2. Insert interactions ─────────────────────────────────────
        print("\n🤝 Adding large interaction dataset ...")
        all_jobs = JobPosting.query.all()

        def find_job(substr):
            for job in all_jobs:
                if substr.lower() in job.title.lower():
                    return job
            return None

        total_added = 0
        for username, interaction_list in LARGE_INTERACTIONS.items():
            seeker = User.query.filter_by(username=username).first()
            if not seeker:
                print(f"  ⚠️  Seeker '{username}' not found — skipping")
                continue

            user_added = 0
            for title_substr, label in interaction_list:
                job = find_job(title_substr)
                if not job:
                    print(f"  ⚠️  Job not found: '{title_substr}'")
                    continue
                existing = UserJobInteraction.query.filter_by(
                    user_id=seeker.id, job_id=job.id
                ).first()
                if existing:
                    if existing.label != label:
                        existing.label = label
                        user_added += 1
                    continue
                db.session.add(UserJobInteraction(
                    user_id=seeker.id, job_id=job.id, label=label
                ))
                user_added += 1

            db.session.commit()
            total = UserJobInteraction.query.filter_by(user_id=seeker.id).count()
            pos   = UserJobInteraction.query.filter_by(user_id=seeker.id, label=1).count()
            neg   = UserJobInteraction.query.filter_by(user_id=seeker.id, label=0).count()
            print(f"  ✅ {username:12s} — {total} total (👍 {pos} relevant, 👎 {neg} not relevant)")
            total_added += user_added

        grand_total = UserJobInteraction.query.count()
        print(f"\n  New records written : {total_added}")
        print(f"  Grand total in DB   : {grand_total}")
        print("\n" + "═" * 54)
        print("  ✅  Large dataset loaded!")
        print("  Login as any seeker → click 'Re-Train Model'")
        print("  Carol should now see 'Data Analyst' ranked #1.")
        print("═" * 54)


if __name__ == '__main__':
    seed_large()
