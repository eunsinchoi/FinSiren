from .models import Analysis, DetectedURL, Fraud
from .recommendations import recommendation_payload, save_recommendations


def save_analysis(message, data):
    summary = data.get("summary") or []
    code = data.get("scam_type")
    scam_type = Fraud.objects.filter(code=code).first() if isinstance(code, str) else None
    result = Analysis.objects.create(
        message=message,
        scam_type=scam_type,
        risk_level=data.get("risk_level", "unknown"),
        risk_score=data.get("risk_score"),
        summary="\n".join(summary) if isinstance(summary, list) else summary,
        requested_action=data.get("requested_action") or "",
        glossary=data.get("glossary") or [],
        analysis_source=data.get("analysis_source") or "",
        red_flags=data.get("risk_factors", []),
        action_guide=data.get("action_guide") or [],
        prediction=data.get("prediction", "unknown"),
        confidence=data.get("confidence"),
    )
    DetectedURL.objects.bulk_create([
        DetectedURL(
            analysis=result,
            url=entry["url"],
            status=entry.get("status", "unknown"),
            is_shortened=entry.get("is_shortened"),
            threat_type=entry.get("threat_type") or "",
        )
        for entry in data.get("url_results", [])
    ])
    save_recommendations(result, message.content)
    return result


def analysis_response(result):
    return {
        "prediction": result.prediction,
        "risk_level": result.risk_level,
        "confidence": result.confidence,
        "risk_score": result.risk_score,
        "scam_type": result.scam_type.code if result.scam_type_id else None,
        "scam_type_id": result.scam_type_id,
        "recommendations": recommendation_payload(result.recommendations.all()),
        "summary": result.summary.splitlines(),
        "requested_action": result.requested_action,
        "glossary": result.glossary,
        "action_guide": result.action_guide,
        "analysis_source": result.analysis_source or None,
        "risk_factors": result.red_flags,
        "url_results": [
            {"url": item.url, "status": item.status,
             "is_shortened": item.is_shortened, "threat_type": item.threat_type or None}
            for item in result.detected_urls.all()
        ],
    }
