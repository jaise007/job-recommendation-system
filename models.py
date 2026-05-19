from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), nullable=False) # 'seeker' or 'recruiter'
    
    # Relationships
    job_profile = db.relationship('JobProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    postings = db.relationship('JobPosting', backref='recruiter', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class JobProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    skills = db.Column(db.Text, nullable=False) # Comma-separated skills
    experience_years = db.Column(db.Float, nullable=False, default=0.0)
    preferred_location = db.Column(db.String(100))
    resume_text = db.Column(db.Text)          # Pasted resume / extra info
    resume_filename = db.Column(db.String(255))  # Uploaded resume file (optional)

    def get_searchable_text(self):
        return f"{self.skills} {self.resume_text or ''}"

class JobPosting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    recruiter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.Text, nullable=False) # Comma-separated skills
    location = db.Column(db.String(100))
    experience_required = db.Column(db.Float, default=0.0)
    salary_range        = db.Column(db.String(100), nullable=True)   # e.g. "₹8L–12L PA"
    created_at          = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def get_searchable_text(self):
        return f"{self.title} {self.description} {self.required_skills}"


class UserJobInteraction(db.Model):
    """
    Labeled data for Training the Logistic Regression model.
    Each row represents a user's feedback on a specific job:
      label = 1  → user found the job relevant (liked)
      label = 0  → user found the job not relevant (disliked)
    """
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    job_id     = db.Column(db.Integer, db.ForeignKey('job_posting.id'), nullable=False)
    label      = db.Column(db.Integer, nullable=False)   # 1 = relevant, 0 = not relevant
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Prevent duplicate interactions for the same user-job pair
    __table_args__ = (db.UniqueConstraint('user_id', 'job_id', name='uq_user_job'),)

    user = db.relationship('User', backref=db.backref('interactions', lazy='dynamic'))
    job  = db.relationship('JobPosting', backref=db.backref('interactions', lazy='dynamic'))


class JobApplication(db.Model):
    """
    Represents a formal job application from a seeker to a job posting.
    Status lifecycle: pending → accepted / rejected
    """
    id           = db.Column(db.Integer, primary_key=True)
    seeker_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    job_id       = db.Column(db.Integer, db.ForeignKey('job_posting.id'), nullable=False)
    cover_letter = db.Column(db.Text, nullable=True)   # Optional cover letter
    status       = db.Column(db.String(20), default='pending')  # pending / accepted / rejected
    applied_at   = db.Column(db.DateTime, default=datetime.utcnow)

    # Prevent a seeker from applying to the same job twice
    __table_args__ = (db.UniqueConstraint('seeker_id', 'job_id', name='uq_seeker_job_app'),)

    seeker = db.relationship('User', backref=db.backref('applications', lazy='dynamic'))
    job    = db.relationship('JobPosting', backref=db.backref('applications', lazy='dynamic'))
