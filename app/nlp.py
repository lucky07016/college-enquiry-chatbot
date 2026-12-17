from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MATCH_THRESHOLD = 0.16


def find_best_match(question: str, faqs: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not faqs:
        return None

    faq_texts = [
        " ".join((faq["question"], faq["category"], faq["keywords"] or ""))
        for faq in faqs
    ]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    vectors = vectorizer.fit_transform([*faq_texts, question])
    scores = cosine_similarity(vectors[-1], vectors[:-1]).flatten()
    best_index = int(scores.argmax())
    score = float(scores[best_index])

    if score < MATCH_THRESHOLD:
        return None

    return {**faqs[best_index], "similarity": score}
