try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError:  # pragma: no cover
    TfidfVectorizer = None
    cosine_similarity = None


def _default_category(text):
    normalized = (text or "").lower()
    keywords = {
        "Electrical": ["electrical", "electrician", "wiring", "switch", "fan"],
        "Cleaning": ["clean", "sweep", "mop", "wash", "housekeeping"],
        "Repairs": ["repair", "plumber", "pipe", "fix", "maintenance"],
        "Domestic Help": ["cook", "maid", "babysit", "elder care", "household"],
        "Construction": ["paint", "mason", "tile", "carpenter", "construction"],
    }
    for category, words in keywords.items():
        if any(word in normalized for word in words):
            return category
    return "General Services"


def ensure_model():
    return None


def predict_category(text):
    return _default_category(text)


def _simple_similarity(worker_skills, job_skill):
    worker_text = (worker_skills or "").strip().lower()
    job_text = (job_skill or "").strip().lower()
    if not worker_text or not job_text:
        return 0.0

    if TfidfVectorizer and cosine_similarity:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        matrix = vectorizer.fit_transform([worker_text, job_text])
        return float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])

    worker_tokens = set(worker_text.replace("/", ",").split(","))
    job_tokens = set(job_text.replace("/", ",").split(","))
    cleaned_worker = {token.strip() for token in worker_tokens if token.strip()}
    cleaned_job = {token.strip() for token in job_tokens if token.strip()}
    if not cleaned_worker or not cleaned_job:
        return 0.0
    return len(cleaned_worker.intersection(cleaned_job)) / max(len(cleaned_job), 1)


def get_recommendations(worker, jobs):
    worker_text = worker["skills"]
    worker_category = predict_category(worker_text)
    recommendations = []

    for job in jobs:
        job_text = job["required_skill"]
        job_category = job["category"] or predict_category(job_text)
        total_score = round(_simple_similarity(worker["skills"], job["required_skill"]) * 100, 2)
        recommendations.append(
            {
                "job": job,
                "score": total_score,
                "worker_category": worker_category,
                "job_category": job_category,
            }
        )

    recommendations.sort(key=lambda item: item["score"], reverse=True)
    return recommendations
