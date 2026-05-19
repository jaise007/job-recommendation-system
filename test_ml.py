"""
Tests for both ML recommenders:
  1. TF-IDF + Cosine Similarity (original)
  2. TF-IDF + Logistic Regression (new)
"""
from models import JobProfile, JobPosting
from recommender import MLRecommender
from lr_recommender import LRRecommender


# ── Shared mock data ───────────────────────────────────────────────────

def make_jobs():
    job1 = JobPosting(
        id=1,
        title="Python Backend Developer",
        description="Looking for a backend developer strong in Python and web frameworks.",
        required_skills="Python, Flask, API Design, SQL",
        experience_required=2.0,
    )
    job2 = JobPosting(
        id=2,
        title="React Frontend Engineer",
        description="Seeking a dedicated frontend engineer proficient in modern JavaScript.",
        required_skills="React, JavaScript, HTML, CSS",
        experience_required=1.0,
    )
    job3 = JobPosting(
        id=3,
        title="Full Stack ML Engineer",
        description="Build web applications and ML models end-to-end.",
        required_skills="Python, Flask, React, Scikit-learn, Machine Learning",
        experience_required=3.0,
    )
    job4 = JobPosting(
        id=4,
        title="Data Scientist",
        description="Analyse large datasets and build predictive ML models.",
        required_skills="Python, Scikit-learn, Pandas, Statistics, Machine Learning",
        experience_required=2.0,
    )
    return [job1, job2, job3, job4]


def make_profile():
    return JobProfile(
        skills="Python, Flask, React, Machine Learning, Scikit-learn",
        experience_years=3,
        preferred_location="New York",
        resume_text="Full stack developer with ML experience building web applications.",
    )


# ── Test 1: TF-IDF Cosine Similarity (original) ────────────────────────

def test_cosine():
    print("\n" + "="*60)
    print("TEST 1 — TF-IDF + Cosine Similarity Recommender")
    print("="*60)

    profile  = make_profile()
    jobs     = make_jobs()
    rec      = MLRecommender()
    results  = rec.get_recommendations(profile, jobs)

    for rank, (job, score) in enumerate(results, 1):
        print(f"  {rank}. {job.title:<40} Match: {score:.1f}%")

    assert len(results) == len(jobs), "Should return a score for every job"
    assert results[0][1] >= results[-1][1], "Results must be sorted descending"
    print("  ✅ Cosine test passed.")


# ── Test 2: Logistic Regression Recommender ────────────────────────────

class MockInteraction:
    """Simulates a UserJobInteraction ORM object with a related user profile."""

    def __init__(self, user_id, job_id, label, profile):
        self.user_id = user_id
        self.job_id  = job_id
        self.label   = label
        self._profile = profile

    @property
    def user(self):
        class _User:
            def __init__(self, p):
                self.job_profile = p
        return _User(self._profile)


def test_lr():
    print("\n" + "="*60)
    print("TEST 2 — TF-IDF + Logistic Regression Recommender")
    print("="*60)

    profile  = make_profile()
    jobs     = make_jobs()
    jobs_by_id = {j.id: j for j in jobs}

    # ── Training Phase ─────────────────────────────────────────────
    # Step 01: Collect labeled data — positive (ML/Python jobs) and negative (pure frontend)
    interactions = [
        MockInteraction(1, 1, 1, profile),   # Python Backend   → relevant
        MockInteraction(1, 3, 1, profile),   # Full Stack ML    → relevant
        MockInteraction(1, 4, 1, profile),   # Data Scientist   → relevant
        MockInteraction(1, 2, 0, profile),   # React Frontend   → not relevant
    ]

    lr = LRRecommender()

    # Step 02 & 03 & 04: TF-IDF fit + LogisticRegression.fit
    result = lr.train(interactions, jobs_by_id)
    print(f"\n  Training result: {result}")

    assert result['success'], f"Training failed: {result.get('reason')}"
    assert lr.is_trained, "LR model should be marked as trained"

    # ── Inference Phase ────────────────────────────────────────────
    # Step 01 / 02 / 03: vector → predict_proba → ranked list
    recommendations = lr.get_recommendations(profile, jobs)

    print("\n  Ranked recommendations (LR probability):")
    for rank, (job, prob) in enumerate(recommendations, 1):
        print(f"  {rank}. {job.title:<40} Prob: {prob:.1f}%")

    assert len(recommendations) == len(jobs), "Should score every job"
    assert recommendations[0][1] >= recommendations[-1][1], "Must be sorted descending"

    # ML-relevant jobs should rank above the pure frontend job
    top_titles   = [job.title for job, _ in recommendations[:3]]
    bottom_title = recommendations[-1][0].title
    print(f"\n  Bottom ranked: {bottom_title}")
    assert "React" in bottom_title, \
        f"Expected 'React Frontend' at bottom for this ML-focused profile, got: {bottom_title}"

    # Training info
    info = lr.get_training_info()
    print(f"\n  Model info: {info}")
    assert info['trained'] is True
    print("  ✅ LR test passed.")


# ── Test 3: Fallback when not enough data ──────────────────────────────

def test_lr_insufficient_data():
    print("\n" + "="*60)
    print("TEST 3 — LR Training with Insufficient Data (edge case)")
    print("="*60)

    profile   = make_profile()
    jobs      = make_jobs()
    jobs_by_id = {j.id: j for j in jobs}

    lr = LRRecommender()

    # Only 1 sample — not enough to train
    interactions = [MockInteraction(1, 1, 1, profile)]
    result = lr.train(interactions, jobs_by_id)
    print(f"  Result with 1 sample: {result}")
    assert not result['success'], "Should fail with only 1 sample"
    assert not lr.is_trained

    # Not trained → get_recommendations returns empty list (safe fallback)
    recs = lr.get_recommendations(profile, jobs)
    assert recs == [], "Untrained model should return [] — seeker route falls back to cosine"
    print("  ✅ Edge-case test passed (safe fallback confirmed).")


# ── Runner ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    test_cosine()
    test_lr()
    test_lr_insufficient_data()
    print("\n" + "="*60)
    print("ALL TESTS PASSED ✅")
    print("="*60)
