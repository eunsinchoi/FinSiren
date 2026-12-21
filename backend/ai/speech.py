import os
import requests
from fastapi import HTTPException


def generate(endpoint, **kwargs):
    base = os.getenv("GMS_BASE_URL", "").rstrip("/")
    key = os.getenv("GMS_KEY")
    if not key or not base.startswith("https://"):
        raise HTTPException(503, "GMS 연결 설정이 필요합니다.")
    try:
        response = requests.post(
            f"{base}/audio/{endpoint}", headers={"Authorization": f"Bearer {key}"},
            timeout=(3, 50), allow_redirects=False, **kwargs,
        )
        if response.status_code != 200:
            status = response.status_code if response.status_code in (413, 429, 503, 504) else 502
            raise HTTPException(status, "GMS 요청 실패")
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
        raise HTTPException(504, "GMS 응답 시간 초과") from exc
    except (requests.RequestException, ValueError) as exc:
        raise HTTPException(502, "GMS 응답 오류") from exc


def transcribe(audio, language):
    return generate("transcriptions", data={
        "model": os.getenv("GMS_STT_MODEL", "whisper-1"), "language": language,
    }, files={"file": (audio.filename, audio.file, audio.content_type)})


def synthesize(text, language, speed):
    return generate("speech", json={
        "model": os.getenv("GMS_TTS_MODEL", "gpt-4o-mini-tts"),
        "input": text, "voice": os.getenv("GMS_TTS_VOICE", "alloy"),
        "instructions": f"Read aloud in language {language}.",
        "speed": speed, "response_format": "mp3",
    })
