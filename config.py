import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    # PostgreSQL via Unix socket (no password needed on local dev).
    # Override via DATABASE_URL env var for production.
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get('DATABASE_URL') or
        'postgresql+psycopg2://jaise@/job_recommender?host=/var/run/postgresql'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Resume upload settings
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'resumes')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024          # 5 MB max upload size
    ALLOWED_RESUME_EXTENSIONS = {'pdf', 'doc', 'docx'}

