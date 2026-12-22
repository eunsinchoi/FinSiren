from dataclasses import dataclass
import re

from .url_safety import check_links, extract_links

CAUTION = 30
DANGER = 70
_INSTITUTION = re.compile(r"은행|카드사|금융(?:감독원|회사)|경찰청|검찰|공단|국세청|우체국|택배|통신사|공공기관")
_URGENCY = re.compile(r"긴급|즉시|오늘\s*중|기한|정지|미납|만료|제한")
_LINK_ACTION = re.compile(r"클릭|접속|링크.{0,12}(확인|인증|입력)|주소.{0,10}(확인|수정|등록)")
_PRIVATE = re.compile(r"개인정보|본인\s*인증|비밀번호|인증\s*번호|인증서|계좌\s*번호")
_FINANCIAL = re.compile(r"금융|금리|계좌|예금|적금|대출|납부|송금|이체|입금|결제|카드|출금|보험|환급|상품권")
_ROUTINE = re.compile(r"(결제|이체|입금|출금|납부|배송)\s*(완료|내역|예정)|만기\s*(예정|안내)|금리\s*(변경|안내)")
_OFFICIAL = re.compile(
    r"공식\s*(앱|홈페이지|사이트|대표번호|고객센터).{0,20}(직접|확인|이용|문의)|"
    r"(직접|평소).{0,12}(공식\s*앱|공식\s*홈페이지|대표번호)"
)
_NEGATED = re.compile(r"(?:하지|하시면|하면|해서)\s*(?:마|안)|금지|요구하지")
_PHONE_TOKEN = r"(?:\[마스킹\]|(?:\+?82[- .]?)?\d[\d .-]{5,})"
_WORDS = [
    (_INSTITUTION, "기관이나 회사가 언급됩니다.", 8),
    (_URGENCY, "시간을 재촉하거나 불이익을 언급합니다.", 12),
    (_PRIVATE, "인증이나 개인정보 관련 표현이 있습니다.", 10),
]
_ACTIONS = [
    (re.compile(r"(송금|이체|입금|상품권).{0,20}(부탁|해\s*줘|요청|하세요|바랍니다|보내)"), "돈이나 상품권을 보내라고 요청합니다.", 30),
    (re.compile(r"(앱|프로그램|\.apk|원격).{0,20}(설치|실행|제어)|(설치|다운로드).{0,12}\.apk|\.apk\b"), "앱 설치나 원격 제어를 유도합니다.", 28),
    (re.compile(r"(비밀번호|인증\s*번호|계좌\s*번호|개인정보|주민번호).{0,20}(알려|입력|보내|공유)"), "민감한 정보를 입력하거나 보내라고 요청합니다.", 30),
    (re.compile(rf"{_PHONE_TOKEN}\s*(?:으?로)?\s*(전화|연락|문의)|(전화|연락).{{0,12}}{_PHONE_TOKEN}"), "문자에 적힌 번호로 연락하라고 유도합니다.", 24),
]


@dataclass
class RuleResult:
    score: int | None
    reasons: list[str]
    actions: list[str]
    urls: list[dict]
    assessable: bool
    actionable: bool
    confirmed_threat: bool


def _action_matches(pattern, text):
    return any(not _NEGATED.search(text[match.start():match.end() + 12])
               for match in pattern.finditer(text))


def evaluate(text, representative_number=False):
    urls = check_links(extract_links(text))
    body = text.replace("[마스킹]", " [마스킹] ")
    words = [(reason, points) for pattern, reason, points in _WORDS if pattern.search(body)]
    reasons = [reason for reason, _ in words]
    score = min(30, sum(points for _, points in words))
    actions = []
    for index, (pattern, reason, points) in enumerate(_ACTIONS):
        if index == 3 and representative_number and _OFFICIAL.search(body) and body.count("[마스킹]") <= 1:
            continue
        if _action_matches(pattern, body):
            actions.append(reason)
            score += points
    sensitive_request = _action_matches(_ACTIONS[2][0], body)

    if urls:
        higher_link_risk = any(item["is_shortened"] or item["is_ip"] for item in urls)
        if higher_link_risk:
            actions.append("단축 URL 또는 IP 주소 링크가 포함돼 있습니다.")
        elif _action_matches(_LINK_ACTION, body):
            actions.append("문자 속 링크를 열도록 유도합니다.")
        else:
            actions.append("보낸 사람을 확인할 수 없는 링크가 포함돼 있습니다.")
        score += 28 if higher_link_risk else 24 if _action_matches(_LINK_ACTION, body) else 20

    if urls and sensitive_request and _INSTITUTION.search(body) and _URGENCY.search(body):
        reasons.append("기관 안내를 가장한 문구에 긴급 요청과 링크의 민감정보 입력 요구가 함께 나타납니다.")
        score += 24

    normal = bool(_OFFICIAL.search(body) or representative_number or _ROUTINE.search(body))
    if normal and not actions:
        reasons.append("공식 경로 또는 통상적인 안내 표현이 있습니다.")
        score = max(0, score - (16 if _OFFICIAL.search(body) else 10))
    elif normal and not sensitive_request:
        # Official-looking wording is only a weak counter-signal when an action is also requested.
        score = max(0, score - 4)

    threat = any(item["status"] == "threat_found" for item in urls)
    if threat:
        reasons.append("Google Safe Browsing에서 문자 링크의 위협을 확인했습니다.")
        score = 100

    enough_text = len(re.findall(r"[가-힣a-zA-Z]", body)) >= 6
    relevant = bool(_FINANCIAL.search(body) or _INSTITUTION.search(body) or urls or actions)
    assessable = threat or (enough_text and relevant)
    if not assessable:
        return RuleResult(None, reasons + actions, actions, urls, False, bool(actions), threat)
    if not threat and (actions or not normal):
        score = max(CAUTION, score)
    return RuleResult(min(100, score), reasons + actions, actions, urls, True, bool(actions), threat)
