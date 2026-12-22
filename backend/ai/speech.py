import os
import requests
from finsiren.errors import ServiceError


def generate(endpoint, **kwargs):
    base = os.getenv("GMS_BASE_URL", "").rstrip("/")
    key = os.getenv("GMS_KEY")
    if not key or not base.startswith("https://"):
        raise ServiceError(503, "GMS_NOT_CONFIGURED", "GMS 연결 설정이 필요합니다.")
    try:
        response = requests.post(
            f"{base}/audio/{endpoint}", headers={"Authorization": f"Bearer {key}"},
            timeout=(3, 50), allow_redirects=False, **kwargs,
        )
        if response.status_code != 200:
            status = response.status_code if response.status_code in (413, 429, 503, 504) else 502
            raise ServiceError(status, "GMS_REQUEST_FAILED", "GMS 요청 실패")
        if endpoint == "speech":
            if response.content and response.headers.get("Content-Type", "").split(";")[0] in (
                "audio/mpeg", "audio/mp3", "application/octet-stream"
            ):
                return response.content
        else:
            data = response.json()
            if isinstance(data, dict) and isinstance(data.get("text"), str):
                return data["text"]
        raise ValueError()
    except requests.Timeout as exc:
        raise ServiceError(504, "AI_TIMEOUT", "GMS 응답 시간이 초과되었습니다.") from exc
    except (requests.RequestException, ValueError) as exc:
        raise ServiceError(502, "INVALID_AI_RESPONSE", "GMS 응답 형식이 잘못되었습니다.") from exc


def transcribe(audio, language):
    return generate("transcriptions", data={
        "model": os.getenv("GMS_STT_MODEL", "whisper-1"), "language": language,
    }, files={"file": (audio.name, audio, audio.content_type)})


def synthesize(text, language, speed):
    instructions = f"Read aloud in language {language}."
    if language.lower().replace("_", "-").split("-", 1)[0] == "ko":
        instructions = (
            "또렷하고 자연스러운 한국어 존댓말로 읽어 주세요. "
            "친근하고 다정하게, 살짝 귀여운 느낌으로 말하되 과장하지 마세요. "
            "위험 경고와 행동 안내는 차분하고 분명하게 전달해 주세요."
        )
    return generate("speech", json={
        "model": os.getenv("GMS_TTS_MODEL", "gpt-4o-mini-tts"),
        "input": text, "voice": os.getenv("GMS_TTS_VOICE", "alloy"),
        "instructions": instructions,
        "speed": speed, "response_format": "mp3",
    })
