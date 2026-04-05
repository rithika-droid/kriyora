from model_utils import get_recommendations, predict_category


def main():
    sample_text = "electrician for wiring and fan repair work"
    sample_worker = {"skills": sample_text}
    sample_jobs = [
        {"required_skill": "electrical wiring fan repair", "category": "", "title": "", "description": ""},
        {"required_skill": "home cleaning mopping", "category": "", "title": "", "description": ""},
    ]
    recommendations = get_recommendations(sample_worker, sample_jobs)
    print(f"Category: {predict_category(sample_text)}")
    print(f"Top similarity: {recommendations[0]['score']}")


if __name__ == "__main__":
    main()
