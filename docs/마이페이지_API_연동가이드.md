# 마이페이지 API 연동 가이드

## 화면 흐름

로그인한 사용자의 로그아웃 버튼 옆에 마이페이지 링크를 표시한다. 링크를 누르면 비밀번호 재확인 화면으로 이동한다. 재확인 성공 후 회원정보 수정 화면을 열고 최하단에 탈퇴하기 버튼을 표시한다.

모든 요청은 기존 API 기본 주소 `/api/v1/finsiren/`를 사용한다. 아래 표의 경로는 해당 기본 주소 뒤에 붙인다.

| 화면·동작 | Method | 경로 | 추가 조건 |
| --- | --- | --- | --- |
| 비밀번호 재확인 | POST | `accounts/password/verify/` | 현재 비밀번호 |
| 수정 화면 초기 정보 | GET | `accounts/me/` | Access Token |
| 회원정보 저장 | PATCH | `accounts/me/` | 재확인 토큰 |
| 탈퇴 확정 | DELETE | `accounts/me/` | 재확인 토큰과 confirm |
| 기존 쉬운 화면 설정 | PATCH | `accounts/me/` | easy_mode 단독 변경 |

## 공통 인증

모든 마이페이지 API에는 로그인한 사용자의 Access Token을 보낸다. 회원정보 변경과 탈퇴에는 비밀번호 재확인 응답의 토큰을 별도 헤더로 함께 보낸다. GET과 easy_mode 단독 PATCH는 Access Token으로 처리한다.

```http
Authorization: Bearer <access_token>
X-Password-Verification: <verification_token>
Content-Type: application/json
```

재확인 토큰의 유효 시간은 발급 후 600초다. 로그인한 동일 사용자에게만 사용할 수 있으며 비밀번호 변경 후에는 다시 발급해야 한다. Access Token 갱신 후에도 재확인 토큰의 남은 유효 시간 동안 사용할 수 있다.

재확인 토큰은 메모리 등 짧은 수명의 화면 상태로 관리하고, 비밀번호 원문은 제출 후 입력 상태에서 지운다. 로그아웃·탈퇴·비밀번호 변경 시 재확인 토큰도 지운다.

## 비밀번호 재확인

`POST accounts/password/verify/`에는 Access Token과 현재 비밀번호를 보낸다.

```json
{"password": "현재 비밀번호"}
```

성공하면 200과 다음 응답을 반환한다.

```json
{
  "verification_token": "<재확인 토큰>",
  "expires_in": 600
}
```

틀린 비밀번호는 400과 `INVALID_PASSWORD`를 반환한다. 재확인 요청은 기본 프로세스 캐시 기준 사용자당 분당 5회로 제한하며, 초과 시 429를 반환한다.

## 회원정보 수정 화면

재확인 성공 후 `GET accounts/me/`로 폼의 초기 값을 조회한다.

```json
{
  "id": 1,
  "username": "user01",
  "nickname": "핀사이렌",
  "age_group": "60대 이상",
  "easy_mode": true
}
```

비밀번호 입력칸은 빈 값으로 시작한다. 비밀번호 해시·원문은 API 응답에 포함하지 않는다.

`PATCH accounts/me/`에는 변경할 필드만 보낸다.

```json
{
  "username": "new-user01",
  "nickname": "새 닉네임",
  "age_group": "50대",
  "easy_mode": false
}
```

| 필드 | 입력 조건 |
| --- | --- |
| username | 가입과 같은 검증, 최대 150자, 중복 불가 |
| nickname | 공백 제거 후 1~30자 |
| age_group | 가입과 같은 선택값 또는 null |
| easy_mode | Boolean |
| new_password | 비밀번호 변경 시 전송, 가입과 같은 강도 검증 |
| new_password_confirm | new_password와 함께 전송, 동일한 값 |

연령대 선택값은 `10대 미만`, `10대`, `20대`, `30대`, `40대`, `50대`, `60대`, `70대`, `80대`, `90대`, `60대 이상`이다. 연령대만 바꾸면 기존 easy_mode를 유지한다.

비밀번호를 변경할 때는 다음 두 필드를 함께 보낸다. 변경하지 않는 경우 두 필드를 요청에서 생략한다.

```json
{
  "new_password": "새 비밀번호",
  "new_password_confirm": "새 비밀번호"
}
```

저장 성공 시 200 응답을 반환한다.

```json
{
  "id": 1,
  "username": "new-user01",
  "nickname": "새 닉네임",
  "age_group": "50대",
  "easy_mode": false,
  "reauthentication_required": false
}
```

응답의 id·username·nickname·age_group·easy_mode로 프론트의 로그인 사용자 상태를 갱신한다. 비밀번호를 변경했다면 `reauthentication_required`가 true다. 이때 모든 기기의 기존 Access·Refresh Token이 무효화되므로 토큰과 사용자 상태를 지우고 로그인 화면으로 이동한다. 새 아이디로 변경했다면 다음 로그인부터 변경한 아이디를 사용한다.

## 탈퇴

페이지 최하단 탈퇴하기 버튼을 누르면 다음 확인 문구를 표시한다.

> 되돌릴 수 없습니다. 정말 탈퇴하시겠습니까?

취소 시 수정 화면을 유지한다. 사용자가 확정하면 `DELETE accounts/me/`에 다음 JSON을 보낸다.

```json
{"confirm": true}
```

Axios의 DELETE 본문은 `data` 옵션으로 보낸다. 아래 예시는 기존 공통 API 인스턴스를 사용한다.

```js
await api.delete('accounts/me/', {
  headers: { 'X-Password-Verification': verificationToken },
  data: { confirm: true },
})
```

성공 응답은 204이며 본문이 없다. 프론트는 Access·Refresh Token, 재확인 토큰, 로그인 사용자·대화 상태를 지우고 홈 또는 로그인 화면으로 이동한다.

계정과 함께 소유한 대화·메시지·분석, 작성한 게시글·댓글, 등록한 공감이 영구 삭제된다. 삭제되는 게시글에 달린 다른 사용자의 댓글도 함께 삭제된다. 다른 사용자의 계정과 게시글은 유지된다. 탈퇴한 계정의 기존 토큰과 Refresh 재발급 요청은 401로 차단된다.

## 실패 응답 처리

기존 공통 오류 형식을 사용한다.

```json
{
  "error": {
    "code": "PASSWORD_VERIFICATION_REQUIRED",
    "message": "비밀번호 확인이 필요합니다."
  }
}
```

| 상태 | 처리 |
| --- | --- |
| 400 | 비밀번호·입력값·아이디 중복·탈퇴 확인값을 확인하고 message를 표시 |
| 401 | 기존 Access Token 갱신 흐름 사용, 갱신도 실패하면 로그인 화면으로 이동 |
| 403 + PASSWORD_VERIFICATION_REQUIRED | 비밀번호 재확인 화면으로 이동 |
| 403 + PASSWORD_VERIFICATION_EXPIRED | 비밀번호 재확인 화면으로 이동 |
| 429 | 잠시 후 비밀번호 재확인 재시도 |

`GET accounts/me/`는 로그인 상태의 사용자 요약 조회와 마이페이지 폼 초기 값 조회에 사용한다. 프론트는 마이페이지 진입 시 비밀번호 재확인 화면을 먼저 표시한다. `PATCH accounts/me/`에서 easy_mode만 변경할 때는 Access Token으로 처리하고 그 외 정보 변경과 DELETE에는 재확인 헤더를 함께 보낸다.

## 배포

DB의 `users.token_version` 필드 추가 마이그레이션 `0009_user_token_version`이 필요하다. 기존 계정의 값은 0으로 시작하며 비밀번호를 변경하기 전의 기존 JWT도 사용할 수 있다.

```bash
python backend/manage.py migrate
```

Django CORS 설정에는 `x-password-verification` 헤더를 추가했다. 프론트는 기존 Netlify·Render 주소와 API 기본 주소 설정을 사용한다.
