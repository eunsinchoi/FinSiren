# **Git Convention**

## **1. Branch 전략**

기능별 독립 개발 → Pull Request → 상대방 코드 리뷰 → main 병합

| Branch       | 용도               |
| ------------ | ---------------- |
| `main`       | 정상적으로 동작하는 최신 코드 |
| `feature/*`  | 신규 기능 개발         |
| `fix/*`      | 버그 및 오류 수정       |
| `refactor/*` | 기존 코드 구조 개선      |
| `docs/*`     | 문서 작성 및 수정       |
| `chore/*`    | 환경 설정 및 기타 작업    |
| `hotfix/*`   | 긴급 오류 수정         |

### **Branch 네이밍 규칙**

```
{type}/{feature-name}
```

영문 소문자를 사용하며, 단어 사이는 하이픈(`-`)으로 구분한다.

```
feature/login
feature/user-management
feature/dashboard
feature/file-upload
fix/login-validation
fix/dashboard-filter
refactor/api-service
docs/readme
chore/project-setup
```

이슈 번호를 관리하는 경우 다음과 같이 작성한다.

```
feature/12-user-management
fix/15-login-validation
```

**브랜치는 작업자 단위가 아닌 기능 단위로 생성한다.** 동일한 기능을 두 사람이 동시에 수정하는 것은 가급적 지양하며, 병합이 완료된 브랜치는 삭제한다.

## **2. Commit Message 규칙**

### **기본 형식**

```
<type>(<scope>): <subject>
```

- `type`: 작업 유형
- `scope`: 작업 대상 기능 또는 모듈 (생략 가능)
- `subject`: 작업 내용

### **Commit Type**

| Type       | 설명                       |
| ---------- | ------------------------ |
| `feat`     | 새로운 기능 추가                |
| `fix`      | 버그 및 오류 수정               |
| `refactor` | 기능 변경 없는 코드 구조 개선        |
| `style`    | 코드 포맷팅, 공백 등 로직 변경 없는 수정 |
| `design`   | UI, CSS 등 화면 디자인 수정      |
| `docs`     | 문서 작성 및 수정               |
| `test`     | 테스트 코드 추가 및 수정           |
| `chore`    | 기타 작업 및 개발 환경 설정         |
| `build`    | 빌드 설정 및 의존성 변경           |
| `ci`       | CI/CD 관련 설정 변경           |
| `perf`     | 성능 개선                    |
| `revert`   | 이전 커밋 되돌리기               |

### **Commit 작성 예시**

```
feat(auth): 로그인 기능 추가
feat(user): 사용자 정보 조회 API 구현
feat(dashboard): 통계 차트 기능 추가

fix(auth): 로그인 유효성 검증 오류 수정
fix(dashboard): 필터 초기화 오류 수정

design(login): 로그인 화면 레이아웃 수정
design(dashboard): 테이블 간격 및 색상 변경

refactor(api): 중복 API 호출 로직 공통화
style: 코드 들여쓰기 수정

docs: README 설치 가이드 추가
chore: 개발 환경 변수 설정
build: 프로젝트 의존성 업데이트
test(auth): 로그인 API 테스트 코드 추가
```

### **Commit 작성 원칙**

- 하나의 Commit에는 하나의 작업 목적만 포함한다.
- Commit 메시지는 한글로 작성하되 Type과 Scope는 영문으로 작성한다.
- 제목은 가급적 50자 이내로 작성한다.
- 제목 끝에 마침표를 사용하지 않는다.
- 변경 내용을 구체적이고 명확하게 작성한다.
- API Key, 비밀번호, `.env` 등 민감 정보는 Commit하지 않는다.

| 잘못된 예시   | 올바른 예시                        |
| -------- | ----------------------------- |
| `수정`     | `fix(auth): 로그인 오류 수정`        |
| `작업 완료`  | `feat(user): 사용자 등록 기능 추가`    |
| `디자인 변경` | `design(main): 상단 메뉴 레이아웃 수정` |
| `최종진짜최종` | `fix(api): 응답 데이터 누락 오류 수정`   |
| `update` | `build: 패키지 버전 업데이트`          |

## **3. Pull Request 규칙**

### **PR 제목**

Commit 메시지와 동일한 형식을 사용한다.

```
feat(dashboard): 대시보드 통계 조회 기능 구현
```


### **PR 및 Merge 원칙**

| 항목        | 규칙                    |
| --------- | --------------------- |
| PR 생성 시점  | 기능 개발 및 자체 테스트 완료 후   |
| 리뷰 인원     | 상대 개발자 1명             |
| Merge 조건  | 상대방 승인 및 충돌 해결 완료     |
| Merge 방식  | Squash and Merge      |
| 직접 Push   | `main` 브랜치 직접 Push 금지 |
| Branch 삭제 | Merge 완료 후 삭제         |


## **4. 협업 필수 규칙**

- 모든 작업은 `main`의 최신 코드를 기준으로 시작한다.
- 기능별로 브랜치를 생성하며 브랜치 하나에 여러 기능을 혼합하지 않는다.
- 공통 모듈, DB Schema, API 명세 변경 시 사전에 공유한다.
- 동일한 파일을 동시에 수정해야 하는 경우 작업 범위를 협의한다.
- 작업 내용을 가급적 당일 원격 저장소에 Push한다.
- 상대방의 승인 없이 `main`에 병합하지 않는다.
- 병합이 완료된 브랜치는 삭제한다.
- 다른 작업자가 사용하는 브랜치에 Force Push하지 않는다.