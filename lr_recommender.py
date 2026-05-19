"""
Logistic Regression Recommender
================================
Pipeline (Training Phase):
  01. Collect labeled job-user data  (UserJobInteraction rows from DB)
  02. For EACH user: build a personal TF-IDF + LR pipeline
      Feature text = user_skills_text + job_text
  03. Train each user's LR model independently
  04. Each model learns THAT user's personal relevance patterns

Pipeline (Inference Phase):
  01. Look up the current user's personal LR model
  02. Generate relevance probability for each job via predict_proba
  03. Rank jobs by predicted score (descending probability order)

Why per-user models?
--------------------
A single global model trained on all users together causes
"cross-user bleed" — Alice's Python preferences corrupt Carol's
Data Analyst recommendations. Per-user models eliminate this completely.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


class LRRecommender:
    """
    Per-user Logistic Regression-based job recommender.

    Each user gets their own TF-IDF + LR pipeline trained only on
    their own interactions. This prevents cross-user preference bleed.

    Requires at least MIN_SAMPLES labeled interactions per user
    (with both positive and negative labels) before a user's model
    can be trained. Falls back gracefully for untrained users.
    """

    MIN_SAMPLES = 4   # minimum interactions needed per user to train
    MIN_CLASSES = 2   # need both 0 (disliked) and 1 (liked) labels

    def __init__(self):
        # {user_id: fitted sklearn Pipeline}
        self._user_pipelines: dict = {}
        # {user_id: metadata dict}
        self._user_meta: dict = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def is_trained(self) -> bool:
        """True when at least one user's model has been trained."""
        return len(self._user_pipelines) > 0

    def is_trained_for(self, user_id: int) -> bool:
        """True when THIS specific user has a trained personal model."""
        return user_id in self._user_pipelines

    def train(self, interactions, jobs_by_id: dict) -> dict:
        """
        Training Phase
        --------------
        Builds one personal LR model per user.

        Step 01 – Group interactions by user_id
        Step 02 – For each user: build combined feature texts
                  feature_text = user_skills_text + ' ' + job_text
        Step 03 – Fit a personal TF-IDF + LR pipeline per user
        Step 04 – Each model learns THAT user's personal relevance patterns

        :param interactions: list of UserJobInteraction ORM objects
        :param jobs_by_id:   dict {job_id: JobPosting}
        :return: summary dict
        """
        if not interactions:
            return {'success': False, 'reason': 'No interaction data found.'}

        # Group by user
        by_user: dict = {}
        for interaction in interactions:
            by_user.setdefault(interaction.user_id, []).append(interaction)

        trained_users = 0
        skipped_users = 0
        total_samples = 0

        for user_id, user_interactions in by_user.items():
            texts, labels = [], []

            for interaction in user_interactions:
                job = jobs_by_id.get(interaction.job_id)
                if job is None:
                    continue
                user_text = _get_user_text(interaction)
                job_text  = job.get_searchable_text()
                texts.append(f"{user_text} {job_text}")
                labels.append(interaction.label)

            # Need enough samples with both classes
            if len(texts) < self.MIN_SAMPLES:
                skipped_users += 1
                continue
            if len(set(labels)) < self.MIN_CLASSES:
                skipped_users += 1
                continue

            # Build and fit a personal pipeline for this user
            pipeline = _build_pipeline()
            pipeline.fit(texts, labels)

            self._user_pipelines[user_id] = pipeline
            self._user_meta[user_id] = {
                'samples':   len(texts),
                'positive':  labels.count(1),
                'negative':  labels.count(0),
                'vocab_size': len(pipeline.named_steps['tfidf'].vocabulary_),
            }
            trained_users += 1
            total_samples += len(texts)

        if trained_users == 0:
            return {
                'success': False,
                'reason': (
                    f'No user had enough data. '
                    f'Each user needs at least {self.MIN_SAMPLES} interactions '
                    f'with both liked and disliked jobs.'
                ),
            }

        return {
            'success':       True,
            'trained_users': trained_users,
            'skipped_users': skipped_users,
            'samples':       total_samples,
            'positive':      sum(m['positive'] for m in self._user_meta.values()),
            'negative':      sum(m['negative']  for m in self._user_meta.values()),
        }

    def get_recommendations(self, user_profile, active_jobs: list) -> list:
        """
        Inference Phase
        ---------------
        Uses this user's PERSONAL LR model to rank jobs.

        Step 01 – Retrieve the user's personal pipeline
        Step 02 – Build combined feature texts (user + each job)
        Step 03 – Predict relevance probability with predict_proba
        Step 04 – Return jobs ranked by probability (highest first)

        :param user_profile: JobProfile ORM object (has user_id)
        :param active_jobs:  list of JobPosting ORM objects
        :return: list of (JobPosting, confidence_percentage) tuples
        """
        if not active_jobs or user_profile is None:
            return []

        user_id  = user_profile.user_id
        pipeline = self._user_pipelines.get(user_id)

        if pipeline is None:
            # This user has no personal model yet
            return []

        user_text = user_profile.get_searchable_text()
        feature_texts = [
            f"{user_text} {job.get_searchable_text()}"
            for job in active_jobs
        ]

        try:
            # predict_proba → [[p_class0, p_class1], ...]
            probs = pipeline.predict_proba(feature_texts)
            # Index 1 = probability of class 1 (relevant)
            relevance_probs = probs[:, 1]

            recommendations = [
                (job, round(float(prob) * 100, 2))
                for job, prob in zip(active_jobs, relevance_probs)
            ]
            recommendations.sort(key=lambda x: x[1], reverse=True)
            return recommendations

        except Exception as e:
            print(f"[LRRecommender] Inference error for user {user_id}: {e}")
            return []

    def get_training_info(self) -> dict:
        """Return metadata about the current training state."""
        if not self._user_pipelines:
            return {'trained': False}
        return {
            'trained':       True,
            'trained_users': len(self._user_pipelines),
            'user_meta':     self._user_meta,
        }

    def get_user_info(self, user_id: int) -> dict:
        """Return training metadata for a specific user."""
        if user_id not in self._user_meta:
            return {'trained': False}
        meta = self._user_meta[user_id]
        return {'trained': True, **meta}


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _build_pipeline() -> Pipeline:
    """Create a fresh TF-IDF + LR pipeline for one user."""
    return Pipeline([
        ('tfidf', TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            sublinear_tf=True,    # log(1+tf) for smoother term frequencies
            max_features=5000,
        )),
        ('lr', LogisticRegression(
            max_iter=1000,
            C=1.0,
            solver='lbfgs',
            class_weight='balanced',  # handles imbalanced liked/disliked data
        )),
    ])


def _get_user_text(interaction) -> str:
    """
    Extract user skills text from an interaction's related user's job profile.
    Safely handles missing profile (returns empty string).
    """
    try:
        profile = interaction.user.job_profile
        if profile:
            return profile.get_searchable_text()
    except Exception:
        pass
    return ''
