"""Retrieve curated FAQ and fraud guidance for follow-up answers."""
from collections import Counter
from math import log, sqrt

from .models import FAQ, Fraud
from .recommendations import _ngrams


def retrieve_knowledge(message, summary=()):
    documents = []
    for faq in FAQ.objects.order_by("pk")[:200]:
        documents.append({
            "id": f"faq-{faq.pk}", "title": faq.question,
            "url": f"/api/v1/finsiren/faq/{faq.pk}/",
            "text": faq.answer[:3000],
        })
    for fraud in Fraud.objects.order_by("pk")[:200]:
        documents.append({
            "id": f"fraud-{fraud.pk}", "title": fraud.title,
            "url": fraud.source_url or f"/api/v1/finsiren/fraud/{fraud.pk}/",
            "text": "\n".join([
                fraud.summary, fraud.method or fraud.description,
                fraud.prevention, fraud.response_guide,
            ])[:3000],
        })
    terms = [_ngrams(item["title"] + " " + item["title"] + " " + item["text"]) for item in documents]
    frequency = Counter(term for document in terms for term in document)
    weights = {term: log((len(documents) + 1) / (count + 1)) + 1 for term, count in frequency.items()}
    query = _ngrams(message)
    query.update({term: count * 0.25 for term, count in _ngrams(" ".join(summary)).items()})
    query = {term: count * weights[term] for term, count in query.items() if term in weights}
    query_norm = sqrt(sum(value ** 2 for value in query.values()))
    if not query_norm:
        return []
    ranked = []
    for item, document in zip(documents, terms):
        vector = {term: (1 + log(count)) * weights[term] for term, count in document.items()}
        norm = sqrt(sum(value ** 2 for value in vector.values()))
        score = sum(value * query.get(term, 0) for term, value in vector.items()) / (norm * query_norm) if norm else 0
        if score >= 0.15:
            ranked.append((score, item))
    ranked.sort(key=lambda row: (-row[0], row[1]["id"]))
    return [item for _, item in ranked[:3]]
