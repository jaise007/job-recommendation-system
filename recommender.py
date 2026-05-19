from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pandas as pd

class MLRecommender:
    def __init__(self):
        # We use a standard English stop words list and unigrams + bigrams for better context capture
        self.vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))

    def get_recommendations(self, user_profile, active_jobs):
        """
        Calculate recommendations for a user profile against a list of active jobs.
        
        :param user_profile: JobProfile object
        :param active_jobs: list of JobPosting objects
        :return: list of tuples (JobPosting, float match_percentage_score) sorted by highest score
        """
        if not user_profile or not active_jobs:
            return []

        # Extract text representations
        user_text = user_profile.get_searchable_text()
        job_texts = [job.get_searchable_text() for job in active_jobs]
        
        # We combine user profile and jobs to fit the TF-IDF vectorizer concurrently
        # User is at index 0, followed by jobs
        corpus = [user_text] + job_texts
        
        try:
            # Fit and transform the corpus
            tfidf_matrix = self.vectorizer.fit_transform(corpus)
            
            # Extract user vector and jobs vectors
            user_vector = tfidf_matrix[0:1]
            jobs_matrix = tfidf_matrix[1:]
            
            # Calculate cosine similarity between the user profile and all job postings
            similarity_scores = cosine_similarity(user_vector, jobs_matrix).flatten()
            
            # Create a list of tuples (JobPosting, match_score_percentage)
            recommendations = []
            for i, score in enumerate(similarity_scores):
                # Convert 0-1 score to a 0-100 percentage
                match_percentage = round(score * 100, 2)
                
                # Minimum threshold filter (optional: currently disabled to show all results)
                # if match_percentage > 10.0:
                recommendations.append((active_jobs[i], match_percentage))
                
            # Sort by highest score first
            recommendations.sort(key=lambda x: x[1], reverse=True)
            return recommendations
            
        except Exception as e:
            print(f"Error calculating recommendations: {str(e)}")
            return []
