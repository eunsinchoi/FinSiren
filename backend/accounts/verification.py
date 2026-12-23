from django.core import signing
from django.utils.crypto import constant_time_compare

from finsiren.errors import ServiceError

VERIFICATION_MAX_AGE = 600
VERIFICATION_SALT = "accounts.password-verification"


def issue_password_verification(user):
    return signing.dumps({
        "user_id": user.pk,
        "token_version": user.token_version,
        "password_state": user.get_session_auth_hash(),
    }, salt=VERIFICATION_SALT)


def require_password_verification(request, user):
    token = request.headers.get("X-Password-Verification", "")
    try:
        payload = signing.loads(token, salt=VERIFICATION_SALT, max_age=VERIFICATION_MAX_AGE)
    except signing.SignatureExpired as exc:
        raise ServiceError(403, "PASSWORD_VERIFICATION_EXPIRED", "비밀번호를 다시 확인해 주세요.") from exc
    except signing.BadSignature as exc:
        raise ServiceError(403, "PASSWORD_VERIFICATION_REQUIRED", "비밀번호 확인이 필요합니다.") from exc
    if (
        payload.get("user_id") != user.pk
        or payload.get("token_version") != user.token_version
        or not constant_time_compare(payload.get("password_state", ""), user.get_session_auth_hash())
    ):
        raise ServiceError(403, "PASSWORD_VERIFICATION_REQUIRED", "비밀번호를 다시 확인해 주세요.")
