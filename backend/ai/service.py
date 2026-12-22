from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from finsiren.errors import ServiceError

from . import chatbot, llm
from .references import KOREAN, SYNTHETIC, reference_index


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


def chat_response(data):
    try:
        payload = Chat.model_validate(data)
    except ValidationError as exc:
        raise ServiceError(400, "INVALID_AI_INPUT", "AI 입력값을 확인해 주세요.") from exc
    return chatbot.respond(
        payload.message, payload.history, payload.previous_analysis, payload.request_type, payload.age_group,
        input_mode=payload.input_mode,
        scam_types={code: payload.scam_type_names.get(code, "") for code in payload.scam_type_codes},
        representative_number=payload.representative_number,
        knowledge=payload.knowledge,
    )


def health_status():
    gms = llm.ready()
    counts = reference_index().counts
    sources = {name: counts[name] for name in (SYNTHETIC, KOREAN)}
    return {
        "status": "healthy" if gms and all(sources.values()) else "degraded",
        "model_loaded": gms, "rules_available": True, "datasets": sources,
    }
