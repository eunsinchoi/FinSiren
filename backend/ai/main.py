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

from . import chatbot, llm, speech
from .references import KOREAN, SYNTHETIC, reference_index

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
    message: str = Field(min_length=1, max_length=4000)
    history: list[Turn] = Field(max_length=20)
    input_mode: Literal["TEXT", "VOICE"] = "TEXT"
    request_type: Literal["AUTO", "ANALYZE", "QUESTION"] = "AUTO"
    previous_analysis: chatbot.PreviousAnalysis | None = None
    age_group: str | None = Field(default=None, max_length=10)
    scam_type_codes: list[str] = Field(default_factory=list, max_length=200)
    scam_type_names: dict[str, str] = Field(default_factory=dict, max_length=200)
    representative_number: bool = False
    knowledge: list[chatbot.Knowledge] = Field(default_factory=list, max_length=3)


@app.get(prefix + "/health")
def health():
    gms = llm.ready()
    counts = reference_index().counts
    sources = {name: counts[name] for name in (SYNTHETIC, KOREAN)}
    healthy = gms and all(sources.values())
    return JSONResponse(
        {"status": "healthy" if healthy else "degraded", "model_loaded": gms,
         "rules_available": True, "datasets": sources},
        status_code=200 if healthy else 503,
    )


@router.post("/predict/smishing")
def predict(payload: Text):
    result = chatbot.analyze(payload.text, use_llm=False)["analysis"]
    return {key: result[key] for key in ("prediction", "confidence")}


@router.post("/chat")
def chat(payload: Chat):
    return chatbot.respond(
        payload.message, payload.history, payload.previous_analysis, payload.request_type, payload.age_group,
        input_mode=payload.input_mode,
        scam_types={code: payload.scam_type_names.get(code, '') for code in payload.scam_type_codes},
        representative_number=payload.representative_number,
        knowledge=payload.knowledge,
    )


@router.post("/speech/stt")
def stt(audio: UploadFile, language: str = Form("ko")):
    if audio.size and audio.size > 25 * 1024**2:
        raise HTTPException(413, "음성 파일 용량 초과")
    return {"text": speech.transcribe(audio, language), "language": language}


@router.post("/speech/tts")
def tts(payload: Reading):
    return Response(speech.synthesize(payload.text, payload.language, payload.speed), media_type="audio/mpeg")


app.include_router(router)
