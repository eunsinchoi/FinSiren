# FinSiren API 명세서

## 1. 설계 개요

| 항목 | 내용 |
| --- | --- |
| 서비스명 | FinSiren (핀사이렌) |
| 앱 이름 | `finsiren` |
| 서비스 개요 | AI 기반 금융 문자 해독·스미싱 방어 음성 비서 |
| Frontend | Vue.js |
| Backend | Django REST Framework |
| AI Server | FastAPI |
| 서비스 Base URL | `/api/v1/finsiren/` |
| 내부 AI Base URL | `/internal/v1/finsiren/` |
| 인증 방식 | JWT (Bearer Token), 내부 서비스 인증 |
| 데이터 형식 | JSON, multipart/form-data, audio/mpeg |

본 문서는 프로젝트 기획서의 기능적 요구사항을 기반으로 작성한 설계 명세이다. 기술 스택, 인증 방식, 대화 저장 및 세부 필드는 구현 제안이며 실제 연동 및 테스트 전 확정이 필요하다. 모든 URL은 소문자로 통일한다. Django 앱 이름과 URL prefix는 별도로 설정한다.

## 2. API 목록

| ID | 구분 | Method | Endpoint | 기능 | 인증 | 우선순위 |
| --- | --- | --- | --- | --- | --- | --- |
| API-001 | 회원관리 | POST | `/api/v1/finsiren/accounts/signup/` | 사용자 계정 생성 | 불필요 | 높음 |
| API-002 | 회원관리 | POST | `/api/v1/finsiren/accounts/login/` | 사용자 인증 및 JWT 발급 | 불필요 | 높음 |
| API-003 | 회원관리 | POST | `/api/v1/finsiren/accounts/logout/` | Refresh Token 무효화 및 로그아웃 | 필요 (Bearer Access Token) | 높음 |
| API-004 | 회원관리 | POST | `/api/v1/finsiren/accounts/token/refresh/` | Access Token 재발급 | Refresh Token 필요 | 높음 |
| API-019 | 회원관리 | GET | `/api/v1/finsiren/accounts/me/` | 내 정보 조회 | 필요 (Bearer Access Token) | 보통 |
| API-020 | 회원관리 | PATCH | `/api/v1/finsiren/accounts/me/` | 내 정보·쉬운 화면 설정 변경 | 필요 (Bearer Access Token) | 보통 |
| API-005 | 챗봇 | POST | `/api/v1/finsiren/chat/sessions/` | 새로운 대화 세션 생성 | 필요 (Bearer Access Token) | 높음 |
| API-006 | 챗봇 | GET | `/api/v1/finsiren/chat/sessions/` | 본인의 대화 목록 조회 | 필요 (Bearer Access Token) | 높음 |
| API-007 | 챗봇 | GET | `/api/v1/finsiren/chat/sessions/{id}/` | 대화 상세 및 메시지 조회 | 필요 (Bearer Access Token, 대화 소유자) | 높음 |
| API-008 | 챗봇 | DELETE | `/api/v1/finsiren/chat/sessions/{id}/` | 대화 및 관련 메시지 삭제 | 필요 (Bearer Access Token, 대화 소유자) | 보통 |
| API-009 | 챗봇 | POST | `/api/v1/finsiren/chat/sessions/{id}/messages/` | 금융 문자 해석, 스미싱 위험 분석 및 챗봇 응답 생성 | 필요 (Bearer Access Token, 대화 소유자) | 높음 |
| API-010 | 음성 처리 | POST | `/api/v1/finsiren/voice/stt/` | 음성 데이터를 텍스트로 변환 | 필요 (Bearer Access Token) | 높음 |
| API-011 | 음성 처리 | POST | `/api/v1/finsiren/voice/tts/` | 챗봇 답변을 음성으로 변환 | 필요 (Bearer Access Token) | 높음 |
| API-012 | FAQ | GET | `/api/v1/finsiren/faq/` | FAQ 목록 및 검색 | 불필요 | 보통 |
| API-013 | FAQ | GET | `/api/v1/finsiren/faq/{id}/` | FAQ 상세 답변 조회 | 불필요 | 보통 |
| API-014 | 금융사기 정보 | GET | `/api/v1/finsiren/fraud/` | 금융사기 정보 목록 조회 | 불필요 | 낮음 |
| API-015 | 금융사기 정보 | GET | `/api/v1/finsiren/fraud/{id}/` | 금융사기 정보 상세 조회 | 불필요 | 낮음 |
| API-016 | 추가 금융정보 | GET | `/api/v1/finsiren/finance/` | 추가 금융정보 목록 조회 | 불필요 | 낮음 |
| API-017 | 추가 금융정보 | GET | `/api/v1/finsiren/finance/{id}/` | 추가 금융정보 상세 조회 | 불필요 | 낮음 |
| API-018 | 챗봇 | PATCH | `/api/v1/finsiren/conversations/{id}/` | AI 답변 모드 변경 | 필요 (Bearer Access Token, 대화 소유자) | 높음 |
| API-031 | 챗봇 | POST | `/api/v1/finsiren/chat/sessions/{id}/recommendations/{recommendation_id}/click/` | 사기 유형 추천 클릭 기록 | 필요 (Bearer Access Token, 대화 소유자) | 보통 |
| AI-001 | 내부 AI | GET | `/internal/v1/finsiren/health` | AI 서버 및 모델 준비 상태 확인 | 내부 네트워크 접근 제한 | 높음 |
| AI-002 | 내부 AI | POST | `/internal/v1/finsiren/chat` | 의도 분류, 금융 문자 해석, 스미싱 분석 및 답변 생성 | 필요 (내부 서비스 인증) | 높음 |
| AI-003 | 내부 AI | POST | `/internal/v1/finsiren/predict/smishing` | 스미싱 분류 모델 추론 | 필요 (내부 서비스 인증) | 높음 |
| AI-004 | 내부 AI | POST | `/internal/v1/finsiren/speech/stt` | 음성 인식 모델 추론 | 필요 (내부 서비스 인증) | 높음 |
| AI-005 | 내부 AI | POST | `/internal/v1/finsiren/speech/tts` | 음성 합성 모델 추론 | 필요 (내부 서비스 인증) | 높음 |

## 3. 서비스 API 상세 명세

인증이 필요한 서비스 요청은 `Authorization: Bearer <access_token>` 헤더를 사용한다. `{id}`는 정수형 경로 변수이며, GET 및 DELETE 요청은 본문을 사용하지 않는다. POST의 JSON 필드는 별도 표기하지 않는 한 필수이며, 대화 제목, 답변 모드, 메시지 입력 방식, STT 언어, TTS 언어 및 속도는 선택 항목이다. 응답 예시는 실제 호출 결과가 아닌 설계용 예시이다.

### 회원관리

#### API-001. 사용자 계정 생성

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/accounts/signup/` |
| 설명 | 사용자 계정 생성 |
| Request | username, password, password_confirm, nickname, age_group (선택) |
| Response | JSON (아래 예시 참조) |
| Status Code | 201 Created |
| 인증 필요 여부 | 불필요 |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "username": "user01",
  "password": "Example1234!",
  "password_confirm": "Example1234!",
  "nickname": "핀사이렌",
  "age_group": "60대 이상"
}
```

**Response 예시**

```json
{
  "id": 1,
  "username": "user01",
  "nickname": "핀사이렌",
  "age_group": "60대 이상",
  "easy_mode": true
}
```

닉네임은 1~30자다. 연령대는 `10대 미만`, `10대`, `20대`, `30대`, `40대`, `50대`, `60대`, `70대`, `80대`, `90대`, `60대 이상` 중 하나를 선택한다. 생략하거나 `null`을 보낼 수 있다. `easy_mode`는 서버가 설정하며 60대 이상은 `true`, 그 외 또는 연령대 미선택은 `false`다.

---

#### API-002. 사용자 인증 및 JWT 발급

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/accounts/login/` |
| 설명 | 사용자 인증 및 JWT 발급 |
| Request | username, password |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "username": "user01",
  "password": "Example1234!"
}
```

**Response 예시**

```json
{
  "access": "access_token",
  "refresh": "refresh_token",
  "user": {
    "id": 1,
    "username": "user01",
    "nickname": "핀사이렌",
    "age_group": "60대 이상",
    "easy_mode": true
  }
}
```

프로필을 입력한 적이 없는 기존 계정은 `nickname`과 `age_group`을 `null`, `easy_mode`를 `false`로 반환한다.

---

#### API-003. Refresh Token 무효화 및 로그아웃

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/accounts/logout/` |
| 설명 | Refresh Token 무효화 및 로그아웃 |
| Request | refresh |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (Bearer Access Token) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "refresh": "refresh_token"
}
```

**Response 예시**

```json
{
  "message": "로그아웃되었습니다."
}
```

---

#### API-004. Access Token 재발급

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/accounts/token/refresh/` |
| 설명 | Access Token 재발급 |
| Request | refresh |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | Refresh Token 필요 |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "refresh": "refresh_token"
}
```

**Response 예시**

```json
{
  "access": "new_access_token"
}
```

---

#### API-019. 내 정보 조회

인증 후 `GET /api/v1/finsiren/accounts/me/`를 호출하면 `200 OK`와 로그인 응답의 `user`와 같은 객체를 반환한다.

```json
{
  "id": 1,
  "username": "user01",
  "nickname": "핀사이렌",
  "age_group": "60대 이상",
  "easy_mode": true
}
```

#### API-020. 내 정보·쉬운 화면 설정 변경

인증 후 `PATCH /api/v1/finsiren/accounts/me/`에 바꿀 필드만 보낸다. `nickname`은 1~30자, `age_group`은 가입과 같은 선택값 또는 `null`, `easy_mode`는 불리언이다. 아이디와 회원 권한은 이 요청으로 변경할 수 없다. 연령대만 바꿔도 기존 쉬운 화면 설정을 유지한다.

```json
{
  "easy_mode": false
}
```

성공하면 `200 OK`와 변경된 내 정보 객체를 반환한다. 잘못된 값은 `400`, 인증 실패는 `401`을 반환한다.

---

### 챗봇

#### API-005. 새로운 대화 세션 생성

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/chat/sessions/` |
| 설명 | 새로운 대화 세션 생성 |
| Request | title (최대 100자, 기본 새로운 대화), reply_mode (CHAT 또는 VOICE, 기본 CHAT) |
| Response | JSON (아래 예시 참조) |
| Status Code | 201 Created |
| 인증 필요 여부 | 필요 (Bearer Access Token) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "title": "새로운 대화",
  "reply_mode": "CHAT"
}
```

**Response 예시**

```json
{
  "id": 1,
  "title": "새로운 대화",
  "reply_mode": "CHAT",
  "created_at": "2026-12-11T12:00:00+09:00"
}
```

---

#### API-006. 본인의 대화 목록 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/chat/sessions/` |
| 설명 | 본인의 대화 목록 조회 |
| Request | 없음 |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (Bearer Access Token) |

**Response 예시**

```json
[
  {
    "id": 1,
    "title": "스미싱 문자 분석",
    "reply_mode": "CHAT",
    "risk_level": "medium",
    "risk_score": 45,
    "updated_at": "2026-12-11T12:00:00+09:00"
  }
]
```

`risk_level`과 `risk_score`는 가장 최근 문자 분석의 값이다. 분석 이력이 없으면 둘 다 `null`이다. 후속 질문은 이 값을 바꾸지 않는다.

---

#### API-007. 대화 상세 및 메시지 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/chat/sessions/{id}/` |
| 설명 | 대화 상세 및 메시지 조회 |
| Request | id: Integer (Path Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (Bearer Access Token, 대화 소유자) |

**Response 예시**

```json
{
  "id": 1,
  "title": "스미싱 문자 분석",
  "reply_mode": "CHAT",
  "messages": [
    {
      "id": 1,
      "role": "user",
      "content": "이 문자가 스미싱인가요?",
      "input_mode": "TEXT",
      "analysis": null
    },
    {
      "id": 2,
      "role": "assistant",
      "content": "문자 내용을 입력해 주세요.",
      "input_mode": "TEXT",
      "sources": []
    }
  ]
}
```

---

#### API-008. 대화 및 관련 메시지 삭제

| 항목 | 내용 |
| --- | --- |
| Method | DELETE |
| Endpoint | `/api/v1/finsiren/chat/sessions/{id}/` |
| 설명 | 대화 및 관련 메시지 삭제 |
| Request | id: Integer (Path Parameter) |
| Response | 없음 |
| Status Code | 204 No Content |
| 인증 필요 여부 | 필요 (Bearer Access Token, 대화 소유자) |

---

#### API-009. 금융 문자 해석, 스미싱 위험 분석 및 챗봇 응답 생성

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/chat/sessions/{id}/messages/` |
| 설명 | 금융 문자 해석, 스미싱 위험 분석 및 챗봇 응답 생성 |
| Request | message (최대 4,000자), input_mode (TEXT 또는 VOICE, 기본 TEXT), request_type (ANALYZE, QUESTION 또는 AUTO, 기본 AUTO) |
| Response | JSON (아래 예시 참조) |
| Status Code | 201 Created |
| 인증 필요 여부 | 필요 (Bearer Access Token, 대화 소유자) |
| Request Content-Type | application/json |
| Path Parameter | id: Integer |

**Request 예시**

```json
{
  "message": "고객님 계좌가 정지되었습니다. 본인인증을 진행해 주세요. 이 문자가 스미싱인가요?",
  "input_mode": "TEXT",
  "request_type": "ANALYZE"
}
```

**Response 예시**

```json
{
  "user_message_id": 1,
  "assistant_message_id": 2,
  "intent": "smishing_analysis",
  "answer": "금융기관 사칭이 의심됩니다. 개인정보를 입력하지 말고 공식 고객센터에 확인하세요.",
  "analysis": {
    "prediction": "suspected_smishing",
    "risk_level": "high",
    "confidence": null,
    "risk_score": 78,
    "scam_type": "scam-1",
    "scam_type_id": 1,
    "recommendations": [
      {"id": 1, "scam_type": "scam-1", "scam_type_id": 1, "title": "금융기관 사칭", "score": 0.72, "is_clicked": false}
    ],
    "summary": ["계좌가 정지됐다는 안내입니다.", "본인 확인을 요구합니다.", "금융사 공식 앱에서 확인하세요."],
    "requested_action": "본인인증 진행",
    "glossary": [{"term": "본인인증", "meaning": "본인인지 확인하는 절차"}],
    "action_guide": ["문자 링크를 열지 마세요.", "직접 찾은 금융사 공식 앱을 이용하세요."],
    "analysis_source": "gms",
    "risk_factors": [
      "계좌 정지를 통한 불안감 유발",
      "본인인증 요구"
    ],
    "url_results": []
  },
  "sources": [],
  "answer_source": "gms",
  "created_at": "2026-12-11T12:00:00+09:00"
}
```

`request_type`은 분석과 질문을 구분한다. 음성 입력은 전사된 텍스트를 `message`로, 입력 방식은 `input_mode: "VOICE"`로 보낸다. `AUTO`의 음성 입력은 질문으로 처리한다. 음성으로 받은 문자 원문을 분석하려면 `request_type: "ANALYZE"`를 명시한다. 후속 질문에는 새 분석을 저장하지 않으며 `analysis`는 `null`이다.

---

#### API-018. AI 답변 모드 변경

`PATCH /api/v1/finsiren/conversations/{id}/`에 `{"reply_mode": "VOICE"}`를 보내 대화의 답변 모드를 저장한다. 값은 `CHAT` 또는 `VOICE`이며, 대화 소유자의 Bearer Access Token이 필요하다. 성공하면 `200 OK`와 `{"id": 1, "reply_mode": "VOICE"}`를 반환한다.

`VOICE` 모드에서는 Vue가 챗봇 답변 텍스트를 Django의 API-011(`POST /api/v1/finsiren/voice/tts/`)에 보낸다. Django가 내부 FastAPI에 합성을 요청하고, FastAPI가 GMS 음성 모델을 호출한다. Vue는 Django에서 받은 MP3를 재생한다. GMS 키는 백엔드에서 관리한다.

대화 상세에서 분석은 사용자 메시지에 붙고 출처는 챗봇 메시지에 붙는다. 챗봇 메시지의 `input_mode`에는 그 답변을 요청한 사용자 입력 방식을 기록한다.

---

#### API-031. 사기 유형 추천 클릭 기록

인증한 대화 소유자가 `POST /api/v1/finsiren/chat/sessions/{id}/recommendations/{recommendation_id}/click/`를 호출한다. 요청 본문은 없다. 성공하면 `200 OK`와 `{"id": 1, "is_clicked": true}`를 반환한다. 같은 추천을 다시 호출하면 클릭 상태를 유지한다. 타인 대화에는 `403`, 대화 또는 해당 대화의 추천이 없으면 `404`를 반환한다.

API-009 응답과 API-007의 저장된 사용자 메시지 분석에 `recommendations` 배열을 제공한다. 주의·위험 판정에서 등록된 사기 유형의 설명·키워드·예시와 사용자 메시지의 TF-IDF 유사도를 계산해 관련 유형을 최대 3개 반환한다. 적절한 후보가 없으면 배열은 비어 있다. GMS가 등록된 유형을 지정했지만 유사 검색에 일치 항목이 없는 경우 해당 유형 한 건을 `score: null`로 반환한다. 점수는 유사도이며 사기 확률을 뜻하지 않는다. 추천의 `scam_type_id`로 API-015 상세를 조회할 수 있다.

---

### 음성 처리

#### API-010. 음성 데이터를 텍스트로 변환

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/voice/stt/` |
| 설명 | 음성 데이터를 텍스트로 변환 |
| Request | audio: File (필수), language: String (선택, 기본 ko) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (Bearer Access Token) |
| Request Content-Type | multipart/form-data |

**Response 예시**

```json
{
  "text": "이 문자가 스미싱인지 알려주세요.",
  "language": "ko"
}
```

---

#### API-011. 챗봇 답변을 음성으로 변환

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/api/v1/finsiren/voice/tts/` |
| 설명 | 챗봇 답변을 음성으로 변환 |
| Request | text, language, speed |
| Response | MP3 바이너리 (Content-Type: audio/mpeg) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (Bearer Access Token) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "text": "스미싱이 의심되는 문자입니다.",
  "language": "ko",
  "speed": 1.0
}
```

---

### FAQ

#### API-012. FAQ 목록 및 검색

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/faq/` |
| 설명 | FAQ 목록 및 검색 |
| Request | category, keyword (선택, Query Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
[
  {
    "id": 1,
    "category": "smishing",
    "question": "스미싱이 무엇인가요?"
  }
]
```

---

#### API-013. FAQ 상세 답변 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/faq/{id}/` |
| 설명 | FAQ 상세 답변 조회 |
| Request | id: Integer (Path Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
{
  "id": 1,
  "category": "smishing",
  "question": "스미싱이 무엇인가요?",
  "answer": "문자 메시지를 통해 개인정보 탈취 등을 유도하는 사기 수법입니다."
}
```

---

### 금융사기 정보

#### API-014. 금융사기 정보 목록 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/fraud/` |
| 설명 | 금융사기 정보 목록 조회 |
| Request | category, keyword, page (선택, Query Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "category": "agency",
      "code": "scam-1",
      "title": "금융기관 사칭 스미싱",
      "summary": "계좌 정지 및 본인인증을 사칭한 금융사기 유형"
    }
  ]
}
```


목록은 페이지당 10건이며 `code`는 분석에서 사용하는 유형 코드다.

---

#### API-015. 금융사기 정보 상세 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/fraud/{id}/` |
| 설명 | 금융사기 정보 상세 조회 |
| Request | id: Integer (Path Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
{
  "id": 1,
  "category": "agency",
  "code": "scam-1",
  "title": "금융기관 사칭 스미싱",
  "summary": "계좌 정지 및 본인인증을 사칭한 금융사기 유형",
  "description": "금융기관을 사칭하여 개인정보 입력을 유도하는 유형입니다.",
  "method": "금융기관을 사칭해 개인정보 입력을 유도합니다.",
  "samples": [{"id": 1, "sample_text": "확인 주소 [링크]", "source": "fraud.json"}],
  "prevention": "문자 내 링크를 바로 클릭하지 않습니다.",
  "response_guide": "공식 고객센터에 확인합니다.",
  "source": "한국인터넷진흥원",
  "source_url": "https://www.kisa.or.kr/"
}
```

---

### 추가 금융정보

#### API-016. 추가 금융정보 목록 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/finance/` |
| 설명 | 추가 금융정보 목록 조회 |
| Request | category, keyword, page (선택, Query Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "category": "loan",
      "title": "고정금리와 변동금리의 차이",
      "summary": "금리 적용 방식에 따른 대출 이자의 차이"
    }
  ]
}
```

---

#### API-017. 추가 금융정보 상세 조회

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/api/v1/finsiren/finance/{id}/` |
| 설명 | 추가 금융정보 상세 조회 |
| Request | id: Integer (Path Parameter) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 불필요 |

**Response 예시**

```json
{
  "id": 1,
  "category": "loan",
  "title": "고정금리와 변동금리의 차이",
  "summary": "금리 적용 방식에 따른 대출 이자의 차이",
  "content": "고정금리는 약정 기간 동안 일정하며 변동금리는 기준 금리에 따라 달라질 수 있습니다.",
  "source": "금융감독원",
  "source_url": "https://www.fss.or.kr/"
}
```

---

## 4. FastAPI 내부 API 상세 명세

내부 API는 Django에서 호출하며 외부에 직접 공개하지 않는다. 내부 서비스 인증 방식은 배포 시 확정한다. AI-002는 동일 서버의 분류 함수를 직접 호출할 수 있으며 AI-003은 독립 추론 및 테스트용으로 제공한다.

#### AI-001. AI 서버 및 모델 준비 상태 확인

| 항목 | 내용 |
| --- | --- |
| Method | GET |
| Endpoint | `/internal/v1/finsiren/health` |
| 설명 | AI 서버 및 모델 준비 상태 확인 |
| Request | 없음 |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK / 503 Service Unavailable |
| 인증 필요 여부 | 내부 네트워크 접근 제한 |

**Response 예시**

```json
{
  "status": "healthy",
  "model_loaded": true,
  "rules_available": true,
  "datasets": {"KR-MOB-SMISHING-100-v1": 103, "meal-bbang/Korean_message": 12730}
}
```

---

#### AI-002. 의도 분류, 금융 문자 해석, 스미싱 분석 및 답변 생성

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/internal/v1/finsiren/chat` |
| 설명 | 의도 분류, 금융 문자 해석, 스미싱 분석 및 답변 생성 |
| Request | message, history (최근 최대 20 메시지), input_mode, request_type, previous_analysis, age_group, scam_type_codes, scam_type_names, representative_number |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (내부 서비스 인증) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "message": "변동금리가 무엇인가요?",
  "history": [],
  "request_type": "QUESTION"
}
```

**Response 예시**

```json
{
  "intent": "finance_explanation",
  "answer": "변동금리는 기준 금리 등에 따라 달라질 수 있는 이자율입니다.",
  "analysis": null,
  "sources": [],
  "answer_source": "gms"
}
```

---

#### AI-003. 스미싱 분류 모델 추론

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/internal/v1/finsiren/predict/smishing` |
| 설명 | 스미싱 분류 모델 추론 |
| Request | text |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (내부 서비스 인증) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "text": "고객님 계좌가 정지되었습니다. 본인인증을 진행해 주세요."
}
```

**Response 예시**

```json
{
  "prediction": "suspected_smishing",
  "confidence": 0.95
}
```

---

#### AI-004. 음성 인식 모델 추론

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/internal/v1/finsiren/speech/stt` |
| 설명 | 음성 인식 모델 추론 |
| Request | audio: File (필수), language: String (선택, 기본 ko) |
| Response | JSON (아래 예시 참조) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (내부 서비스 인증) |
| Request Content-Type | multipart/form-data |

**Response 예시**

```json
{
  "text": "이 문자가 스미싱인지 알려주세요.",
  "language": "ko"
}
```

---

#### AI-005. 음성 합성 모델 추론

| 항목 | 내용 |
| --- | --- |
| Method | POST |
| Endpoint | `/internal/v1/finsiren/speech/tts` |
| 설명 | 음성 합성 모델 추론 |
| Request | text, language, speed |
| Response | MP3 바이너리 (Content-Type: audio/mpeg) |
| Status Code | 200 OK |
| 인증 필요 여부 | 필요 (내부 서비스 인증) |
| Request Content-Type | application/json |

**Request 예시**

```json
{
  "text": "스미싱이 의심되는 문자입니다.",
  "language": "ko",
  "speed": 1.0
}
```

---

## 5. 챗봇 응답 필드 정의

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| intent | String | 질문 의도 |
| answer | String | 챗봇 답변 |
| analysis | Object / Null | 스미싱 분석 결과 (일반 질문은 null) |
| prediction | String | suspected_smishing, not_detected, unknown |
| risk_level | String | high, medium, low, unknown |
| confidence | Float / Null | 모델 분류 점수 (0~1), 판단 불가 시 null |
| risk_score | Integer / Null | 규칙·유사 사례와 모델 판단으로 계산한 0~100 위험 점수. 판단 불가 시 null |
| summary | Array[String] | 문자 내용 세 줄 요약 |
| requested_action | String | 문자에서 요구하는 행동 |
| glossary | Array[Object] | 용어 풀이(term, meaning) |
| action_guide | Array[String] | 사용자가 안전하게 취할 행동 |
| analysis_source, answer_source | String | gms 또는 rules |
| risk_factors | Array[String] | 위험 판단 근거 |
| url_results | Array[Object] | URL 검사 결과 (url, status). 단축 여부와 위협 유형을 함께 반환할 수 있다. |
| scam_type, scam_type_id | String / Integer / Null | 분류한 사기 유형 코드와 금융사기 상세 API-015용 ID. 등록된 유형에 해당하지 않으면 둘 다 null |
| sources | Array[Object] | 참고 자료(title, url). 로컬 합성 자료의 url은 null |

의도 값: `smishing_analysis`, `finance_explanation`, `fraud_response`, `general_question`, `out_of_scope`. 위험 수준은 high(위험), medium(주의), low(뚜렷한 위험 미탐지), unknown(판단 불가)로 구분한다. low는 안전을 보장하지 않으며 confidence는 실제 사기 발생 확률이 아니다. URL status는 `threat_found`, `no_threat_found`, `unknown`으로 구분한다. Safe Browsing 키가 없거나 조회에 실패하면 URL 상태는 `unknown`이다. 목록에서 위협이 확인되면 `high` 및 100점으로 확정한다. 조회 결과가 비어 있어도 안전을 보장하지 않는다.

규칙은 단어 신호를 최대 30점, 행동 유도를 건당 20~30점으로 계산한다. 기관명·긴급 표현·링크·민감정보 입력 요구가 함께 나타나면 가산하고, 공식 경로 안내 등 정상 신호는 감점한다. 최종 점수는 규칙·유사 사례와 LLM 점수 중 큰 값을 유지한다. 행동 근거와 확인된 위협이 모두 없으면 위험 등급을 부여하지 않는다. 금융과 관련이 없거나 판단할 정보가 부족하면 점수 없이 `unknown`, 분석 대상이지만 근거가 애매하면 `medium`이다.

## 6. 외부 API 연동 후보

| ID | API | 제공기관 | 활용 목적 | 공식 문서 |
| --- | --- | --- | --- | --- |
| EXT-001 | Safe Browsing API | Google | 악성 URL 검사 | [공식 문서](https://developers.google.com/safe-browsing) |
| EXT-002 | 금융상품 통합비교공시 API | 금융감독원 | 금융상품 및 금리 정보 수집 | [공식 사이트](https://finlife.fss.or.kr/) |

외부 API는 자체 구현 API와 구분한다. 이용 조건, 인증키, 호출 제한 및 실제 연동 여부는 추가 검증이 필요하다. API 키는 서버에서만 관리한다.

## 7. API 호출 흐름

AI 요청은 Vue → Django REST Framework → 내부 FastAPI → GMS로 처리한다. Django는 인증과 대화 기록을 관리한다. FastAPI는 서버에 보관한 GMS 키로 `POST /responses`를 호출해 문자 분석과 답변 생성을 처리한다. STT·TTS는 별도 음성 모델을 호출한다. Safe Browsing 연동 위치도 FastAPI로 정한다.

```mermaid
flowchart TD
    U[사용자 / Vue.js] --> D[Django REST Framework]
    D --> DB[(Database)]
    D --> F[FastAPI AI Server]
    F --> M[스미싱 분류 / LLM / STT / TTS]
    F --> G[Safe Browsing API]
    D --> E[금융감독원 API]
```

음성 모드에서는 API-010(STT)으로 변환한 결과를 API-009에 전달한다. 텍스트 입력은 API-009로 바로 보낸다. 분석과 후속 질문은 `request_type`으로 구분한다. 답변 모드가 `VOICE`이면 Vue가 Django의 API-011에 합성을 요청하고 반환된 MP3를 재생한다.

## 8. 공통 오류 응답

| 상태 코드 | 설명 |
| --- | --- |
| 400 | 잘못된 요청 |
| 401 | 인증 실패 |
| 403 | 접근 권한 없음 |
| 404 | 리소스 없음 |
| 413 | 음성 파일 크기 초과 |
| 422 | FastAPI 입력 검증 실패 |
| 429 | 호출 제한 초과 |
| 500 | 서버 내부 오류 |
| 502 | 연동 서버 오류 |
| 503 | 서비스 이용 불가 |
| 504 | 응답 시간 초과 |

```json
{
  "error": {
    "code": "AI_SERVER_UNAVAILABLE",
    "message": "현재 AI 분석 서비스를 이용할 수 없습니다."
  }
}
```

공통 오류 형식은 Django 및 FastAPI의 별도 예외 처리로 구현한다. 로그아웃 시 Refresh Token을 무효화하고 클라이언트의 토큰을 삭제한다. 기존 Access Token은 만료 전까지 유효할 수 있으므로 만료 시간을 짧게 설정한다.

## 9. 비기능적 요구사항

| 요구사항 | 적용 방안 |
| --- | --- |
| 동시 사용자 20명 | 동시 요청 부하 테스트 및 추론 요청 관리 |
| 화면 전환 6초 이내 | 페이지 조회와 AI 추론 분리, 로딩 상태 표시 |
| 개인정보 보호 | 민감정보 마스킹, 로그 최소화, 음성 파일 미보관 |
| 접근 제어 | 사용자별 대화 소유권 검증, 내부 AI 서버 접근 제한 |
| 안정성 | Health Check, 타임아웃 및 외부 API 실패 처리 |
| 문서 관리 | OpenAPI 및 FastAPI Swagger UI 활용 |

## 10. 구현 범위 및 확인 사항

- 서비스 API 21개, 내부 AI API 5개, 외부 API 연동 후보 2개로 구성한다.
- 원본 기획서의 로그인, 회원가입, 챗봇, FAQ, 금융사기 정보, 추가 금융정보 기능을 반영한다.
- 1차 구현은 GMS 텍스트 모델·Whisper-1·GPT-4o mini TTS를 사용한다. 별도 스미싱 분류 모델 학습·평가와 AI-003 실추론 연결은 일정에 여유가 있을 때 진행한다.
- 본 명세는 구현 전 설계 문서이며 API 호출 테스트 및 성능 검증은 수행하지 않았다.


## 커뮤니티 수정 및 수정 표시

게시글과 댓글의 목록·작성·수정 응답에 Boolean 필드 `is_edited`를 제공한다. 게시글 상세 응답에도 같은 필드를 제공한다. 프론트는 `is_edited: true`일 때 `수정됨`을 표시한다. 해당 필드는 읽기 전용이다.

게시글 수정은 `PATCH /api/v1/finsiren/community/posts/{id}/`를 사용한다. 변경할 `title`, `content`, `category`, `scam_type`을 보낼 수 있다.

댓글 수정은 `PATCH /api/v1/finsiren/community/posts/{post_id}/comments/{comment_id}/`를 사용한다. 요청 예시는 다음과 같다.

```json
{"content": "수정한 댓글 내용"}
```

성공하면 `200 OK`와 댓글 객체를 반환한다. 응답에는 `id`, `author`, `content`, `is_edited`, `created_at`이 포함된다. `author`는 `id`, `nickname`을 포함한다. `created_at`은 작성 시각이다.

게시글과 댓글 수정에는 작성자의 Bearer Access Token이 필요하다. 미인증 요청은 `401`, 다른 작성자의 수정 요청은 `403`, 없는 게시글·댓글 또는 URL의 게시글에 속하지 않는 댓글은 `404`, 잘못된 입력은 `400`을 반환한다.

개인정보를 마스킹한 최종 저장 값이 실제로 바뀌면 `is_edited`를 `true`로 저장한다. 게시글의 제목·내용·분류·연결 사기 유형 변경과 댓글의 내용 변경에 적용한다. 같은 값으로 재요청하거나 빈 PATCH를 보내면 기존 수정 표시를 유지한다. 조회수·공감 변경은 수정 표시를 바꾸지 않는다. 수정한 내용을 원래대로 되돌려도 수정 표시는 유지된다.

기존 데이터는 마이그레이션에서 `is_edited: false`로 초기화한다. 과거 수정 이력은 소급 판별하지 않는다.


## 후속 답변의 참고 자료와 출처

API-009의 QUESTION 요청은 현재 질문, 최근 최대 20개 메시지, 이전 분석의 요약·위험도·요구 행동·판단 근거·행동 가이드를 GMS에 전달한다. AUTO 요청이 질문으로 분류된 경우에도 같은 답변 경로를 사용한다.

Django는 등록된 FAQ와 사기 유형의 수법·예방·대응 안내를 현재 질문과 이전 분석 요약으로 검색한다. TF-IDF 기반 문자 n-gram 유사도가 기준을 넘는 자료를 최대 3개 선정하여 내부 AI-002의 선택 필드 `knowledge`로 전달한다. 기존 호출은 해당 필드를 생략할 수 있다. 관련 자료가 없으면 빈 배열을 전달한다.

`knowledge` 항목은 `id`, `title`, `url`, `text`를 포함한다. GMS에는 자료 ID·제목·본문을 전달하고, GMS가 반환한 `source_ids`에서 실제 제공한 ID만 선택한다. 공개 응답 `sources`는 기존 형식인 `[{"title": "자료 제목", "url": "자료 주소"}]`를 유지한다. FAQ 주소는 해당 FAQ 상세 API이며 사기 유형 주소는 등록된 출처 URL을 우선 사용한다. 자료 검색 순위는 해당 사기 유형 판정을 의미하지 않는다.

후속 답변은 질문에 대한 직접 답변, 해당 문자·대화의 근거, 현재 필요한 행동 순서를 따른다. 사용자 발언의 실제 행동과 가정·부정을 구분하고, 링크 클릭·앱 설치·정보 입력·송금 단계에 맞게 답하도록 지시한다. 중요한 행동 여부가 불분명하면 확인 질문 하나를 한다. 이러한 행동 해석은 GMS 프롬프트로 수행한다. 모델 장애 시 기존 규칙 기반 대체 답변을 사용한다.
