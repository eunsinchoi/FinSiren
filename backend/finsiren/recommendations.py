from collections import Counter
from math import log, sqrt
import re

from ai.url_safety import redact_urls

from .models import AnalysisRecommendation, Fraud

_MAX_RECOMMENDATIONS = 3
_MIN_SIMILARITY = 0.08
_MIN_RELATIVE_SIMILARITY = 0.55
_GENERIC_WORDS = {"사칭", "사기", "위장", "문자", "링크", "업체", "확인", "발신", "주세요"}
_WORD_PATTERN = re.compile(r"[가-힣a-z]+")


def _ngrams(text):
    text = redact_urls(text).replace("[링크]", " ").replace("[마스킹]", " ").lower()
    words = _WORD_PATTERN.findall(text)
    return Counter(
        word[index:index + size]
        for word in words
        for size in (2, 3)
        for index in range(len(word) - size + 1)
    )


def _document(scam_type):
    parts = [scam_type.title, scam_type.title, scam_type.summary, scam_type.method or scam_type.description]
    if isinstance(scam_type.keywords, list):
        parts.extend(keyword for keyword in scam_type.keywords if isinstance(keyword, str))
    parts.extend(item.sample_text for item in scam_type.samples.all())
    return _ngrams("\n".join(parts))


def _matches_type(message, candidate):
    title_terms = (
        term for term in _WORD_PATTERN.findall(candidate.title.lower())
        if len(term) >= 2 and term not in _GENERIC_WORDS
    )
    keywords = (
        keyword.strip().lower() for keyword in candidate.keywords
        if isinstance(keyword, str) and len(keyword.strip()) >= 2
        and keyword.strip().lower() not in _GENERIC_WORDS
    ) if isinstance(candidate.keywords, list) else ()
    return any(term in message for term in (*title_terms, *keywords))


def _vector(terms, weights):
    return {term: (1 + log(count)) * weights[term] for term, count in terms.items() if term in weights}


def _norm(vector):
    return sqrt(sum(value ** 2 for value in vector.values()))


def _rank(message, candidates):
    documents = [(item, _document(item)) for item in candidates]
    frequency = Counter(term for _, doc in documents for term in doc)
    weights = {term: log((1 + len(documents)) / (1 + count)) + 1 for term, count in frequency.items()}
    message = redact_urls(message).lower()
    query = _vector(_ngrams(message), weights)
    query_norm = _norm(query)
    if not query_norm:
        return []

    ranked = []
    for candidate, document in documents:
        if not _matches_type(message, candidate):
            continue
        vector = _vector(document, weights)
        vector_norm = _norm(vector)
        if not vector_norm:
            continue
        relevance = sum(weight * query.get(term, 0) for term, weight in vector.items()) / (vector_norm * query_norm)
        if relevance >= _MIN_SIMILARITY:
            ranked.append((candidate, round(min(1.0, relevance), 4)))
    ranked.sort(key=lambda row: (-row[1], row[0].code))
    if not ranked:
        return []
    cutoff = ranked[0][1] * _MIN_RELATIVE_SIMILARITY
    return [row for row in ranked[:_MAX_RECOMMENDATIONS] if row[1] >= cutoff]


def save_recommendations(analysis, message):
    if analysis.risk_level not in ("medium", "high"):
        return
    candidates = Fraud.objects.order_by("code").prefetch_related("samples")
    ranked = _rank(message, candidates)
    if not ranked and analysis.scam_type_id:
        # Retain a model-selected catalog match when TF-IDF finds no lexical match.
        ranked = [(analysis.scam_type, None)]
    AnalysisRecommendation.objects.bulk_create([
        AnalysisRecommendation(analysis=analysis, scam_type=candidate, score=score)
        for candidate, score in ranked
    ])


def ordered_recommendations():
    return AnalysisRecommendation.objects.select_related("scam_type").order_by(
        "-score", "scam_type__code",
    )


def recommendation_payload(rows):
    return [
        {
            "id": item.pk,
            "scam_type": item.scam_type.code,
            "scam_type_id": item.scam_type_id,
            "title": item.scam_type.title,
            "score": item.score,
            "is_clicked": item.is_clicked,
        }
        for item in rows
    ]
