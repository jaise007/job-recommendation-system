import os
import uuid
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app, send_from_directory
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from models import db, JobProfile, JobPosting, UserJobInteraction, JobApplication
from recommender import MLRecommender
from lr_recommender import LRRecommender

seeker_bp = Blueprint('seeker', __name__, url_prefix='/seeker')

# Global instances — shared across requests
_cosine_recommender = MLRecommender()
_lr_recommender     = LRRecommender()


# ──────────────────────────────────────────────────────────────────────
# Hybrid Scoring Helper
# ──────────────────────────────────────────────────────────────────────

def _get_hybrid_recommendations(profile, active_jobs, lr_weight=0.6, cosine_weight=0.4):
    """
    Blend this user's personal LR probability (60%) with TF-IDF cosine (40%).

    Per-user LR eliminates cross-user preference bleed entirely.
    Cosine similarity adds a content-matching safety net in case the
    personal model has too few samples for some edge cases.
    """
    # Use this user's personal LR model
    lr_results     = _lr_recommender.get_recommendations(profile, active_jobs)
    cosine_results = _cosine_recommender.get_recommendations(profile, active_jobs)

    lr_scores     = {job.id: score for job, score in lr_results}
    cosine_scores = {job.id: score for job, score in cosine_results}

    blended = []
    for job in active_jobs:
        lr_score     = lr_scores.get(job.id, 0.0)
        cosine_score = cosine_scores.get(job.id, 0.0)
        hybrid_score = round((lr_score * lr_weight) + (cosine_score * cosine_weight), 2)
        blended.append((job, hybrid_score))

    blended.sort(key=lambda x: x[1], reverse=True)
    return blended


# ──────────────────────────────────────────────────────────────────────
# Dashboard
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'seeker':
        return redirect(url_for('index'))

    profile     = current_user.job_profile
    active_jobs = JobPosting.query.filter_by(is_active=True).all()
    recommendations = []
    method          = 'none'

    # ── ?view= query param lets the user force a ranking method ────
    requested_view = request.args.get('view', '').lower()   # 'cosine' | 'lr' | ''

    if profile and active_jobs:
        if requested_view == 'cosine':
            # User explicitly chose TF-IDF Text Matching (pure content match)
            recommendations = _cosine_recommender.get_recommendations(profile, active_jobs)
            method = 'cosine'
        elif _lr_recommender.is_trained_for(current_user.id):
            # Personal LR model exists for this user — use hybrid blend
            # Per-user LR (60%) + cosine similarity (40%)
            recommendations = _get_hybrid_recommendations(profile, active_jobs)
            method = 'lr'
        elif _lr_recommender.is_trained:
            # Other users have models but not this user — cosine fallback
            recommendations = _cosine_recommender.get_recommendations(profile, active_jobs)
            method = 'cosine'
        else:
            # LR not trained at all yet — cosine fallback
            recommendations = _cosine_recommender.get_recommendations(profile, active_jobs)
            method = 'cosine'

    # active_view drives the toggle button highlight in the template
    active_view = requested_view if requested_view in ('cosine', 'lr') else method

    # Build interaction lookup: {job_id: label} so UI can show active button
    raw_interactions = UserJobInteraction.query.filter_by(user_id=current_user.id).all()
    interacted_ids    = {i.job_id for i in raw_interactions}
    interacted_labels = {i.job_id: i.label for i in raw_interactions}  # 1=liked, 0=disliked

    # Build set of job IDs the user has already applied to
    applied_job_ids = {
        a.job_id for a in
        JobApplication.query.filter_by(seeker_id=current_user.id).all()
    }

    lr_info = _lr_recommender.get_training_info()

    # ── Sidebar stats ──
    all_apps = JobApplication.query.filter_by(seeker_id=current_user.id).all()
    stats = {
        'total_applied':   len(all_apps),
        'pending':         sum(1 for a in all_apps if a.status == 'pending'),
        'accepted':        sum(1 for a in all_apps if a.status == 'accepted'),
        'rejected':        sum(1 for a in all_apps if a.status == 'rejected'),
        'liked':           sum(1 for i in raw_interactions if i.label == 1),
        'disliked':        sum(1 for i in raw_interactions if i.label == 0),
        'total_feedback':  len(raw_interactions),
    }
    # Profile completeness
    completeness = 0
    if profile:
        if profile.skills:             completeness += 35
        if profile.experience_years:   completeness += 20
        if profile.preferred_location: completeness += 20
        if profile.resume_text:        completeness += 15
        if profile.resume_filename:    completeness += 10

    return render_template(
        'seeker/dashboard.html',
        profile=profile,
        recommendations=recommendations,
        method=method,
        active_view=active_view,
        interacted_ids=interacted_ids,
        interacted_labels=interacted_labels,
        applied_job_ids=applied_job_ids,
        lr_info=lr_info,
        stats=stats,
        completeness=completeness,
    )


# ──────────────────────────────────────────────────────────────────────
# Profile
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/profile/update', methods=['GET', 'POST'])
@login_required
def update_profile():
    if current_user.role != 'seeker':
        return redirect(url_for('index'))

    profile = current_user.job_profile
    if not profile:
        profile = JobProfile(user_id=current_user.id)
        db.session.add(profile)

    if request.method == 'POST':
        profile.skills = request.form.get('skills', '')
        try:
            profile.experience_years = float(request.form.get('experience_years', 0))
        except ValueError:
            profile.experience_years = 0.0
        profile.preferred_location = request.form.get('preferred_location', '')
        profile.resume_text        = request.form.get('resume_text', '')

        # ── Handle resume file upload ────────────────────────────────
        resume_file = request.files.get('resume_file')
        if resume_file and resume_file.filename:
            allowed = current_app.config.get('ALLOWED_RESUME_EXTENSIONS', {'pdf', 'doc', 'docx'})
            ext = resume_file.filename.rsplit('.', 1)[-1].lower()
            if ext in allowed:
                upload_folder = current_app.config['UPLOAD_FOLDER']
                os.makedirs(upload_folder, exist_ok=True)
                # Unique filename to avoid collisions
                filename = f"user{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
                filepath = os.path.join(upload_folder, secure_filename(filename))
                resume_file.save(filepath)
                profile.resume_filename = filename
                flash('Resume uploaded successfully!', 'success')
            else:
                flash('Invalid file type. Please upload PDF, DOC, or DOCX.', 'danger')
                return redirect(url_for('seeker.update_profile'))

        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('seeker.dashboard'))

    return render_template('seeker/update_profile.html', profile=profile)


# ──────────────────────────────────────────────────────────────────────
# Labeled Data Collection  (Training Phase – Step 01)
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/interact', methods=['POST'])
@login_required
def interact():
    """
    Record a like (label=1) or dislike (label=0) for a job posting.
    This builds the labeled dataset required to train the LR model.
    """
    job_id = request.form.get('job_id', type=int)
    label  = request.form.get('label',  type=int)   # 1 or 0

    if job_id is None or label not in (0, 1):
        flash('Invalid interaction data.', 'danger')
        return redirect(url_for('seeker.dashboard'))

    job = JobPosting.query.get(job_id)
    if not job:
        flash('Job not found.', 'danger')
        return redirect(url_for('seeker.dashboard'))

    try:
        interaction = UserJobInteraction(
            user_id=current_user.id,
            job_id=job_id,
            label=label,
        )
        db.session.add(interaction)
        db.session.commit()

        action = '👍 Marked as Relevant' if label == 1 else '👎 Marked as Not Relevant'
        flash(f'{action} — "{job.title}".', 'info')

    except IntegrityError:
        db.session.rollback()
        # Update existing interaction
        existing = UserJobInteraction.query.filter_by(
            user_id=current_user.id, job_id=job_id
        ).first()
        if existing:
            existing.label = label
            db.session.commit()
            action = '👍 Updated to Relevant' if label == 1 else '👎 Updated to Not Relevant'
            flash(f'{action} — "{job.title}".', 'info')

    # ── Auto-train after every interaction (when enough data exists) ──
    all_interactions = UserJobInteraction.query.all()
    if len(all_interactions) >= 2:
        job_ids    = {i.job_id for i in all_interactions}
        jobs_by_id = {j.id: j for j in JobPosting.query.filter(JobPosting.id.in_(job_ids)).all()}
        result = _lr_recommender.train(all_interactions, jobs_by_id)
        if result['success']:
            flash(f'🤖 AI model auto-updated — {result["samples"]} samples trained.', 'success')

    return redirect(url_for('seeker.dashboard'))


# ──────────────────────────────────────────────────────────────────────
# LR Training Trigger  (Training Phase – Steps 02, 03, 04)
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/train-model', methods=['POST'])
@login_required
def train_model():
    """
    Training Phase:
      Step 02 – Convert text using TF-IDF
      Step 03 – Train Logistic Regression model
      Step 04 – Model learns relevance patterns
    Uses ALL interactions from ALL users for a richer training set.
    """
    interactions = UserJobInteraction.query.all()

    if not interactions:
        flash('No interaction data yet. Like or dislike some jobs first!', 'warning')
        return redirect(url_for('seeker.dashboard'))

    # Build a lookup dict {job_id: JobPosting} for efficient access
    job_ids    = {i.job_id for i in interactions}
    jobs_by_id = {j.id: j for j in JobPosting.query.filter(JobPosting.id.in_(job_ids)).all()}

    result = _lr_recommender.train(interactions, jobs_by_id)

    if result['success']:
        # Check if THIS user's personal model was trained
        user_meta = _lr_recommender.get_user_info(current_user.id)
        if user_meta['trained']:
            flash(
                f'✅ AI Model trained! Your personal model used '
                f'{user_meta["samples"]} samples '
                f'(👍 {user_meta["positive"]} relevant, '
                f'👎 {user_meta["negative"]} not relevant). '
                f'Jobs are now ranked by your personal preferences.',
                'success'
            )
        else:
            flash(
                f'✅ AI Model trained for {result["trained_users"]} user(s). '
                f'Like/dislike more jobs to get your personal rankings.',
                'info'
            )
    else:
        flash(f'⚠️ Training failed: {result["reason"]}', 'warning')

    return redirect(url_for('seeker.dashboard'))


# ──────────────────────────────────────────────────────────────────────
# Apply for a Job
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/apply/<int:job_id>', methods=['GET', 'POST'])
@login_required
def apply(job_id):
    if current_user.role != 'seeker':
        return redirect(url_for('index'))

    job     = JobPosting.query.get_or_404(job_id)
    profile = current_user.job_profile

    # Block applications to closed jobs
    if not job.is_active:
        flash(f'⚠️ "{job.title}" is no longer accepting applications.', 'warning')
        return redirect(url_for('seeker.dashboard'))

    # Must have a profile with skills to apply
    if not profile or not profile.skills:
        flash('Please complete your profile with at least your skills before applying.', 'warning')
        return redirect(url_for('seeker.update_profile'))

    # Check if already applied
    existing = JobApplication.query.filter_by(
        seeker_id=current_user.id, job_id=job_id
    ).first()
    if existing:
        flash('You have already applied for this job.', 'warning')
        return redirect(url_for('seeker.dashboard'))

    if request.method == 'POST':
        cover_letter = request.form.get('cover_letter', '').strip() or None
        application = JobApplication(
            seeker_id=current_user.id,
            job_id=job_id,
            cover_letter=cover_letter,   # None if not provided
        )
        db.session.add(application)
        db.session.commit()
        flash(f'✅ Application submitted for "{job.title}"! Good luck!', 'success')
        return redirect(url_for('seeker.my_applications'))

    return render_template('seeker/apply.html', job=job, profile=profile)


# ──────────────────────────────────────────────────────────────────────
# My Applications
# ──────────────────────────────────────────────────────────────────────

@seeker_bp.route('/my-applications')
@login_required
def my_applications():
    if current_user.role != 'seeker':
        return redirect(url_for('index'))

    applications = (
        JobApplication.query
        .filter_by(seeker_id=current_user.id)
        .order_by(JobApplication.applied_at.desc())
        .all()
    )
    return render_template('seeker/my_applications.html', applications=applications)
