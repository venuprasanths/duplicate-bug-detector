"""
Duplicate detection using TF-IDF + Cosine Similarity.

How it works (for viva):
1. Preprocess the text  -> lowercase, remove punctuation & stopwords,
   and normalise synonyms (e.g. "unable" / "cannot" -> "not",
   "responding" / "functioning" -> "working", "sign in" -> "login").
2. Convert every bug report into a TF-IDF vector. Words that are rare
   across reports (like "login", "checkout") get a higher weight than
   common words.
3. Cosine similarity measures the angle between two vectors:
   1.0 = identical wording, 0.0 = nothing in common.
4. Thresholds decide the verdict:
      score >= 0.55  -> duplicate
      score >= 0.32  -> possible duplicate (grouped for review)
      otherwise      -> new bug
"""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DUPLICATE_THRESHOLD = 0.55
POSSIBLE_THRESHOLD = 0.32

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "it", "its", "this", "that",
    "when", "while", "on", "in", "at", "to", "of", "for", "and", "or", "i",
    "we", "my", "me", "after", "before", "with", "without", "from", "by",
    "page", "app", "application", "screen", "user", "users",
}

# Different words, same meaning -> one common word, so reports written
# differently still match each other.
SYNONYMS = {
    "unable": "not", "cannot": "not", "cant": "not", "doesnt": "not",
    "dont": "not", "isnt": "not", "wont": "not", "never": "not",
    "responding": "working", "functioning": "working", "works": "working",
    "signin": "login", "sign": "login",
    "crashes": "crash", "crashed": "crash", "crashing": "crash",
    "closes": "crash", "freezes": "crash", "frozen": "crash", "hangs": "crash",
    "fails": "fail", "failed": "fail", "failing": "fail", "failure": "fail",
    "error": "fail", "errors": "fail",
    "slowly": "slow", "laggy": "slow", "delay": "slow",
    "paying": "payment", "pay": "payment", "checkout": "payment",
    "uploading": "upload", "uploads": "upload",
    "button": "button", "btn": "button",
}


def preprocess(text: str) -> str:
    """Lowercase, strip punctuation, drop stopwords, normalise synonyms."""
    text = text.lower().replace("sign in", "login").replace("log in", "login")
    words = re.findall(r"[a-z0-9]+", text)
    cleaned = []
    for word in words:
        if word in STOPWORDS:
            continue
        cleaned.append(SYNONYMS.get(word, word))
    return " ".join(cleaned)


def similarity_scores(new_text: str, existing_texts: list[str]) -> list[float]:
    """Return the cosine similarity of new_text against each existing text."""
    if not existing_texts:
        return []
    corpus = [preprocess(t) for t in existing_texts] + [preprocess(new_text)]
    # If every report became empty after cleaning, nothing can match.
    if not any(corpus):
        return [0.0] * len(existing_texts)
    vectors = TfidfVectorizer().fit_transform(corpus)
    scores = cosine_similarity(vectors[-1], vectors[:-1])[0]
    return [round(float(s), 4) for s in scores]


def verdict_for(score: float) -> str:
    if score >= DUPLICATE_THRESHOLD:
        return "duplicate"
    if score >= POSSIBLE_THRESHOLD:
        return "possible"
    return "new"
