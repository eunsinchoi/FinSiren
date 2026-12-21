import os
import secrets
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, FastAPI, Form, Header, HTTPException, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as HTTPError

from . import speech

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
app = FastAPI(title="FinSiren Internal")
prefix = "/internal/v1/finsiren"


@app.exception_handler(HTTPError)
@app.exception_handler(RequestValidationError)
async def error(request, exc):
    status = getattr(exc, "status_code", 422)
    message = getattr(exc, "detail", "입력값을 확인해 주세요.")
    return JSONResponse({"error": {"code": f"AI_{status}", "message": message}}, status_code=status)


def authorize(authorization: str = Header("")):
    token = os.getenv("AI_SERVICE_TOKEN")
    if not token or not secrets.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(401, "내부 인증 실패")


router = APIRouter(prefix=prefix, dependencies=[Depends(authorize)])


class Text(BaseModel):
    text: str = Field(min_length=1)


class Reading(Text):
    language: str = "ko"
    speed: float = Field(1.0, ge=0.25, le=4)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Chat(BaseModel):
    message: str = Field(min_length=1)
    history: list[Turn]


@app.get(prefix + "/health")
def health():
    return JSONResponse({"status": "degraded", "model_loaded": False}, status_code=503)


@router.post("/predict/smishing")
def predict(payload: Text):
    return {"prediction": "unknown", "confidence": None}


@router.post("/chat")
def chat(payload: Chat):
    # 모델 연결 전에는 실제 위험도나 근거를 생성하지 않는다.
    analysis = {**predict(Text(text=payload.message)), "risk_level": "unknown",
                "risk_factors": [], "url_results": []}
    return {"intent": "smishing_analysis", "answer": "개발용 응답입니다. 현재 스미싱 여부를 판단할 수 없습니다.",
            "analysis": analysis, "sources": []}


@router.post("/speech/stt")
def stt(audio: UploadFile, language: str = Form("ko")):
    if audio.size and audio.size > 25 * 1024**2:
        raise HTTPException(413, "음성 파일 용량 초과")
    return {"text": speech.transcribe(audio, language), "language": language}


@router.post("/speech/tts")
def tts(payload: Reading):
    return Response(speech.synthesize(payload.text, payload.language, payload.speed), media_type="audio/mpeg")


app.include_router(router)
