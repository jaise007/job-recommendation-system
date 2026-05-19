from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, JobPosting, JobApplication

recruiter_bp = Blueprint('recruiter', __name__, url_prefix='/recruiter')

@recruiter_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))

    jobs = current_user.postings.order_by(JobPosting.created_at.desc()).all()

    # Pre-compute stats so Jinja2 doesn't need to call SQLAlchemy methods
    job_stats     = {}   # {job_id: {app_count, pending, accepted, rejected}}
    total_apps    = 0
    pending_total = 0

    for job in jobs:
        apps      = job.applications.all()
        accepted  = sum(1 for a in apps if a.status == 'accepted')
        pending   = sum(1 for a in apps if a.status == 'pending')
        rejected  = sum(1 for a in apps if a.status == 'rejected')
        job_stats[job.id] = {
            'app_count': len(apps),
            'accepted':  accepted,
            'pending':   pending,
            'rejected':  rejected,
        }
        total_apps    += len(apps)
        pending_total += pending

    return render_template(
        'recruiter/dashboard.html',
        jobs=jobs,
        job_stats=job_stats,
        total_apps=total_apps,
        pending_total=pending_total,
    )

@recruiter_bp.route('/job/post', methods=['GET', 'POST'])
@login_required
def post_job():
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        required_skills = request.form.get('required_skills')
        location = request.form.get('location')
        salary_range = request.form.get('salary_range', '').strip() or None
        try:
            experience_required = float(request.form.get('experience_required', 0))
        except ValueError:
            experience_required = 0.0
            
        new_job = JobPosting(
            recruiter_id=current_user.id,
            title=title,
            description=description,
            required_skills=required_skills,
            location=location,
            salary_range=salary_range,
            experience_required=experience_required
        )
        
        db.session.add(new_job)
        db.session.commit()
        
        flash('Job posted successfully!', 'success')
        return redirect(url_for('recruiter.dashboard'))
        
    return render_template('recruiter/post_job.html')


# ──────────────────────────────────────────────────────────────────────
# Toggle Job Active / Closed
# ──────────────────────────────────────────────────────────────────────

@recruiter_bp.route('/job/<int:job_id>/toggle-status', methods=['POST'])
@login_required
def toggle_job_status(job_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))

    job = JobPosting.query.get_or_404(job_id)

    if job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('recruiter.dashboard'))

    job.is_active = not job.is_active
    db.session.commit()

    status_label = 'Active' if job.is_active else 'Closed'
    flash(f'"{job.title}" is now {status_label}.', 'success')
    return redirect(url_for('recruiter.dashboard'))


@recruiter_bp.route('/job/<int:job_id>/applicants')
@login_required
def view_applicants(job_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))

    job = JobPosting.query.get_or_404(job_id)

    # Only the job's owner can see applicants
    if job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('recruiter.dashboard'))

    applications = (
        JobApplication.query
        .filter_by(job_id=job_id)
        .order_by(JobApplication.applied_at.desc())
        .all()
    )
    return render_template('recruiter/applicants.html', job=job, applications=applications)


# ──────────────────────────────────────────────────────────────────────
# Accept / Reject an Application
# ──────────────────────────────────────────────────────────────────────

@recruiter_bp.route('/application/<int:app_id>/status', methods=['POST'])
@login_required
def update_application_status(app_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))

    application = JobApplication.query.get_or_404(app_id)

    # Security: only the job's recruiter can update
    if application.job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('recruiter.dashboard'))

    new_status = request.form.get('status')
    if new_status in ('accepted', 'rejected', 'pending'):
        application.status = new_status
        db.session.commit()
        action = '✅ Accepted' if new_status == 'accepted' else '❌ Rejected'
        flash(f'{action} application from {application.seeker.username}.', 'success')

    return redirect(url_for('recruiter.view_applicants', job_id=application.job_id))


# ──────────────────────────────────────────────────────────────────────
# Download Applicant Resume
# ──────────────────────────────────────────────────────────────────────

@recruiter_bp.route('/application/<int:app_id>/resume')
@login_required
def download_resume(app_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))

    application = JobApplication.query.get_or_404(app_id)

    # Only the job's recruiter can download
    if application.job.recruiter_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('recruiter.dashboard'))

    profile = application.seeker.job_profile
    if not profile or not profile.resume_filename:
        flash('This applicant has not uploaded a resume.', 'warning')
        return redirect(url_for('recruiter.view_applicants', job_id=application.job_id))

    from flask import current_app, send_from_directory
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(
        upload_folder,
        profile.resume_filename,
        as_attachment=True,
        download_name=f"{application.seeker.username}_resume.{profile.resume_filename.rsplit('.', 1)[-1]}"
    )
