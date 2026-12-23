// 회원가입과 마이페이지가 함께 쓰는 비밀번호 조건
export function getPasswordRules(password) {
  return [
    { label: '8자 이상', ok: password.length >= 8 },
    { label: '영문 + 숫자 조합', ok: /[a-zA-Z]/.test(password) && /[0-9]/.test(password) },
  ]
}

export function isValidPassword(password) {
  return getPasswordRules(password).every((rule) => rule.ok)
}

// 서버가 비밀번호를 거절한 이유별 안내 문구
export const PASSWORD_ERRORS = {
  PASSWORD_TOO_SIMILAR: '비밀번호가 아이디와 비슷해요. 다른 비밀번호를 써 주세요.',
  PASSWORD_TOO_COMMON: '너무 흔한 비밀번호예요. 다른 비밀번호를 써 주세요.',
}
