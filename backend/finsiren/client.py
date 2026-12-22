import requests
from django.conf import settings
from .errors import ServiceError


def call_ai(path, **kwargs):
    if not settings.AI_SERVICE_TOKEN:
        raise ServiceError(503, "AI_SERVER_UNAVAILABLE", "내부 인증 설정이 필요합니다.")
    try:
        result = requests.post(
            f"{settings.AI_BASE_URL.rstrip('/')}/{path}",
            headers={"Authorization": f"Bearer {settings.AI_SERVICE_TOKEN}"},
            timeout=(3, 60), allow_redirects=False, **kwargs,
        )
        if result.status_code != 200:
            status = result.status_code if result.status_code in (413, 422, 429, 503, 504) else 502
            raise ServiceError(status, "AI_SERVER_UNAVAILABLE", "AI 요청을 처리할 수 없습니다.")
        if path == "speech/tts":
            if result.headers.get("Content-Type", "").startswith("audio/mpeg") and result.content:
                return result.content
            raise ValueError()
        data = result.json()
        fields = ("answer", "intent", "analysis", "sources") if path == "chat" else ("text", "language")
        if not isinstance(data, dict) or not all(key in data for key in fields):
            raise ValueError()
        payload = {key: data[key] for key in fields}
        if path == "chat" and data.get("answer_source") in ("gms", "rules"):
            payload["answer_source"] = data["answer_source"]
        return payload
    except requests.Timeout as exc:
        raise ServiceError(504, "AI_TIMEOUT", "AI 응답 시간이 초과되었습니다.") from exc
    except requests.RequestException as exc:
        raise ServiceError(503, "AI_SERVER_UNAVAILABLE", "AI 서버에 연결할 수 없습니다.") from exc
    except ValueError as exc:
        raise ServiceError(502, "INVALID_AI_RESPONSE", "AI 응답 형식이 잘못되었습니다.") from exc
