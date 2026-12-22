// 핀이의 답변을 문장마다 나눔 ('1. 신고'의 번호나 '3.5' 같은 숫자 뒤에서는 나누지 않음)
export function toSentences(content) {
  return content
    .replace(/([가-힣)\]"'”’][.!?]+(?:\*\*)?)\s+/g, '$1\n')
    .split('\n')
    .filter((line) => line.trim())
}
